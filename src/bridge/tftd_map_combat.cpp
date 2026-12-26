#include "bridge/tftd_pool.h"
// Visibility, shooting and terrain destruction for TftdMapNode.
// Rules follow OpenXcom (GPL-3.0); weapon numbers are placeholders until rulesets are loaded.
#include "bridge/tftd_map_node.h"
#include "game/blast.h"
#include "game/dice.h"
#include "game/line_of_sight.h"
#include "game/pathfinder.h"
#include "mesh/voxel_mesh_builder.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstring>
#include <godot_cpp/classes/scene_tree.hpp>
#include <godot_cpp/classes/scene_tree_timer.hpp>
#include <godot_cpp/variant/packed_byte_array.hpp>

using namespace godot;

static constexpr uint8_t FOG_UNSEEN = 0, FOG_EXPLORED = 128, FOG_VISIBLE = 255;

using tftd::roll;

namespace {
// OpenXcom xcom2 STR_BIODRONE_CORPSE. DOS OBDATA record 56 is the
// recoverable shell and carries no usable detonation power.
constexpr int DRONE_POWER = 120, DRONE_RADIUS = 6;
constexpr int DRONE_BLAST = -1; // outside the unsigned MCD he_type range

bool can_observe(const TftdUnitNode *u) {
    return u->is_conscious();
}

bool drone_trigger(int type) {
    using D = tftd::DamageType;
    return type == int(D::AP) || type == int(D::Gauss) || type == int(D::Sonic);
}
}

// From the middle of one unit to the middle of another.
static int direction_to(const Vector3i &from, const Vector3i &to, int from_size = 1, int to_size = 1) {
    const int dx = to.x * 2 + to_size - from.x * 2 - from_size, dy = to.y * 2 + to_size - from.y * 2 - from_size;
    const double ang = std::atan2(static_cast<double>(dx), static_cast<double>(-dy));
    return (static_cast<int>(std::llround(ang / (3.14159265358979323846 / 4.0))) % 8 + 8) % 8;
}

// Highest ground under a unit, in voxels above the level.
int TftdMapNode::ground_height(const Vector3i &tile, int size) const {
    const tftd::Pathfinder pf(_map_data, _mcd_table);
    int h = 0;
    for (int i = 0; i < size * size; ++i) h = std::max(h, -pf.tile_t_level(tile + Vector3i(i % size, i / size, 0)));
    return h;
}

std::vector<tftd::UnitVoxelBox> TftdMapNode::unit_boxes() const {
    std::vector<tftd::UnitVoxelBox> boxes;
    boxes.reserve(_units.size());
    for (int i = 0; i < static_cast<int>(_units.size()); ++i) {
        const TftdUnitNode *u = _units[i];
        const Vector3i pos = u->get_grid_pos();
        boxes.push_back({i, pos, ground_height(pos, u->get_size()),
            u->get_loft_id(), u->has_meta("unconscious") ? 5 : u->get_stand_height(), u->is_alive(), u->get_size()});
    }
    return boxes;
}

int TftdMapNode::unit_index(const TftdUnitNode *unit) const {
    for (int i = 0; i < static_cast<int>(_units.size()); ++i) {
        if (_units[i] == unit) return i;
    }
    return -1;
}

// The unit on a tile: one on his feet before one lying there unconscious (as in the game, a body can be stood over).
TftdUnitNode *TftdMapNode::unit_at(const Vector3i &tile) const {
    TftdUnitNode *lying = nullptr;
    for (TftdUnitNode *u : _units) {
        if (!u->is_alive() || !u->covers(tile)) continue;
        if (u->is_conscious()) return u;
        if (!lying) lying = u;
    }
    return lying;
}

// As in the game an unconscious unit is a body on the floor, and another may stand on its tile. If it comes round
// while someone stands there, it gets up on the nearest free tile it could stand on (one size-one unit only).
void TftdMapNode::make_room_on_waking(TftdUnitNode *unit) {
    if (!unit || !unit->is_conscious() || unit->get_size() != 1) return;
    const Vector3i at = unit->get_grid_pos();
    auto taken = [&](const Vector3i &t) {
        for (TftdUnitNode *u : _units)
            if (u != unit && u->is_conscious() && u->covers(t)) return true;
        return false;
    };
    if (!taken(at)) return;
    for (int ring = 1; ring <= 4; ++ring) {
        for (int dy = -ring; dy <= ring; ++dy) {
            for (int dx = -ring; dx <= ring; ++dx) {
                if (std::max(std::abs(dx), std::abs(dy)) != ring) continue;
                const Vector3i t = at + Vector3i(dx, dy, 0);
                if (t.x < 0 || t.y < 0 || t.x >= _map_data.cols || t.y >= _map_data.rows) continue;
                if (!is_standable(t) || taken(t)) continue;
                unit->set_grid_pos(t);
                unit->set_position(world_pos_of(unit, t));
                return;
            }
        }
    }
}

bool TftdMapNode::can_see(TftdUnitNode *viewer, TftdUnitNode *target) const {
    const int vi = unit_index(viewer), ti = unit_index(target);
    if (vi < 0 || ti < 0 || !can_observe(viewer) || !target->is_alive()) return false;
    if (hidden_by_dark(viewer, target->get_grid_pos())) return false;
    const auto boxes = unit_boxes();
    return tftd::unit_sees_unit(_map_data, _mcd_table, _loftemps, boxes[vi], viewer->get_facing(), boxes[ti]);
}

// Everything in view (as the game's own debug switch shows it): for tests and pictures, until the next look round.
void TftdMapNode::reveal_map() {
    if (_map_data.tiles.empty() || !_fog_image.is_valid()) return;
    for (uint8_t &v : _fog) {
        v = FOG_VISIBLE;
    }
    std::fill(_seen.begin(), _seen.end(), tftd::SEEN_ALL);
    upload_fog();
    show_ground_items();
    show_terrain_models();
}

// fog_tex: the seen bits of every tile, for shaders/terrain_seen.gdshaderinc.
void TftdMapNode::upload_fog() {
    if (!_fog_image.is_valid() || _seen.size() != _fog.size()) return;
    PackedByteArray bytes;
    bytes.resize(static_cast<int64_t>(_seen.size()));
    std::memcpy(bytes.ptrw(), _seen.data(), _seen.size());
    _fog_image->set_data(_map_data.cols, _map_data.rows * _map_data.levels, false, Image::FORMAT_R8, bytes);
    _fog_texture->update(_fog_image);
}

// Whether a part of a tile is drawn in its colours, by the original's rule (shaders/terrain_seen.gdshaderinc): once
// the tile's floor has been seen; a door in a wall also once that wall has been seen.
bool TftdMapNode::part_seen(const Vector3i &t, int slot, uint16_t part) const {
    const int bits = get_tile_seen(t);
    if (bits & tftd::SEEN_GROUND) return true;
    const bool door = part != 0 && part < _mcd_table.size() && (_mcd_table[part].rec.door || _mcd_table[part].rec.ufo_door);
    return door && ((slot == 1 && (bits & tftd::SEEN_WEST)) || (slot == 2 && (bits & tftd::SEEN_NORTH)));
}

// The game has the selected aquanaut look up or down when the player moves the view a level that way in X-COM's turn
// (TACTICAL 00029bb0; tftd::look_vertically). What it sees stays seen.
void TftdMapNode::look_up_or_down(TftdUnitNode *unit, int up) {
    if (!unit || !unit->is_alive() || unit->get_faction() != 0 || _active_faction != 0 || up == 0) return;
    if (_seen.size() != _fog.size()) return;
    std::vector<uint8_t> now(_seen.size(), 0);
    tftd::look_vertically(_map_data, _mcd_table, unit->get_grid_pos(), unit->get_facing(), up, 20, now);
    for (size_t i = 0; i < now.size(); ++i) _seen[i] |= now[i];
    update_visibility(); // shows it, and what lies there
}

void TftdMapNode::show_seen(const PackedByteArray &bits) {
    if (bits.size() != static_cast<int64_t>(_seen.size())) return;
    for (size_t i = 0; i < _seen.size(); ++i) {
        _seen[i] = bits[static_cast<int64_t>(i)] & tftd::SEEN_ALL;
        _fog[i] = (_seen[i] & tftd::SEEN_GROUND) ? FOG_VISIBLE : FOG_UNSEEN;
    }
    upload_fog();
    show_ground_items();
    show_terrain_models();
}

int TftdMapNode::get_tile_seen(const Vector3i &t) const {
    if (t.x < 0 || t.x >= _map_data.cols || t.y < 0 || t.y >= _map_data.rows || t.z < 0 || t.z >= _map_data.levels) return 0;
    const size_t i = (static_cast<size_t>(t.z) * _map_data.rows + t.y) * _map_data.cols + t.x;
    return i < _seen.size() ? _seen[i] : 0;
}

bool TftdMapNode::squad_sees(const std::vector<tftd::UnitVoxelBox> &boxes, const tftd::UnitVoxelBox &target) const {
    for (size_t j = 0; j < _units.size(); ++j) {
        const TftdUnitNode *v = _units[j];
        if (v->get_faction() != 0 || !can_observe(v) || hidden_by_dark(v, target.tile)) continue;
        if (tftd::unit_sees_unit(_map_data, _mcd_table, _loftemps, boxes[j], v->get_facing(), target)) return true;
    }
    return false;
}

// The logical tile changes at arrival. Never interpolate a model from or into fog.
bool TftdMapNode::squad_sees_step(const TftdUnitNode *unit) const {
    const int i = unit_index(unit);
    if (i < 0 || unit->_path_idx + 1 >= unit->_path_tiles.size()) return false;
    const auto boxes = unit_boxes();
    auto next = boxes[i];
    next.tile = unit->_path_tiles[unit->_path_idx + 1];
    next.base_z_offset = ground_height(next.tile, unit->get_size());
    return squad_sees(boxes, boxes[i]) && squad_sees(boxes, next);
}

int TftdMapNode::update_visibility() {
    if (_map_data.tiles.empty() || !_fog_image.is_valid()) return 0;
    update_light(); // units have moved, flares lie somewhere else, terrain has gone

    for (uint8_t &v : _fog) {
        if (v == FOG_VISIBLE) v = FOG_EXPLORED;
    }
    const auto boxes = unit_boxes();
    auto fog_idx = [&](const Vector3i &p) -> size_t {
        return (static_cast<size_t>(p.z) * _map_data.rows + p.y) * _map_data.cols + p.x;
    };

    // Each aquanaut's look round by the original's rules (docs/original_sight.md); the light plays no part in it.
    if (_seen.size() != _fog.size()) _seen.assign(_fog.size(), 0);
    std::vector<uint8_t> now(_seen.size(), 0);
    for (size_t i = 0; i < _units.size(); ++i) {
        const TftdUnitNode *u = _units[i];
        if (u->get_faction() != 0 || !can_observe(u)) continue;
        tftd::look_round(_map_data, _mcd_table, u->get_grid_pos(), u->get_facing(), 20, now);
    }
    for (const size_t cell : _craft_fog) now[cell] = tftd::SEEN_ALL; // the player's own craft is always in full view
    for (size_t i = 0; i < now.size(); ++i) {
        _seen[i] |= now[i];
        if (now[i] & tftd::SEEN_GROUND) _fog[i] = FOG_VISIBLE;
        else if (_seen[i] & tftd::SEEN_GROUND) _fog[i] = FOG_EXPLORED;
    }

    _alien_sight.resize(_units.size());
    int newly_spotted = 0;
    for (size_t i = 0; i < _units.size(); ++i) {
        TftdUnitNode *u = _units[i];
        const bool civilian = u->get_faction() == 2;
        if (!civilian && u->get_faction() != 1) continue;
        if (!u->is_alive()) { // corpses stay on show once they or their tile have been seen
            // Not before it lies there: one hidden alien must not show up while the torpedo is still on its way.
            if (!u->has_meta("corpse_item") && !u->is_visible() && !u->is_dying()) u->set_visible(_fog[fog_idx(u->get_grid_pos())] != FOG_UNSEEN);
            continue;
        }
        const bool seen = !civilian && u->is_moving() && u->_step_progress > 0.f
            ? squad_sees_step(u) : squad_sees(boxes, boxes[i]);
        // Only genuine hostile sightings interrupt a move.
        AlienSight &contact = _alien_sight[i];
        if (!civilian && u->is_conscious() && seen && !contact.in_view) ++newly_spotted;
        contact.in_view = seen;
        u->set_meta("in_sight", seen);
        if (seen) contact.last_round = _turn_number;
        // Civilian memory lasts the round. An alien contact can only be
        // remembered while stationary during the player's own turn.
        else if (!civilian && (_active_faction != 0 || u->is_moving())) contact.last_round = 0;
        u->set_visible(contact.last_round == _turn_number);
    }

    upload_fog();
    for (const auto &[tile, node] : _bubble_columns) node->set_visible(_fog[fog_idx(tile)] != FOG_UNSEEN);
    show_ground_items();
    show_terrain_models();
    note_new_sightings();
    return newly_spotted;
}

void TftdMapNode::_on_unit_fallen() {
    for (TftdUnitNode *u : _units) {
        if (u && !u->is_alive() && !u->is_dying() && u->uses_items()) u->clear_held_item(); // its weapon lies on the floor as an item now
    }
    update_visibility();
    refresh_ground_items();
}

int TftdMapNode::get_tile_fog(const Vector3i &t) const {
    if (t.x < 0 || t.x >= _map_data.cols || t.y < 0 || t.y >= _map_data.rows || t.z < 0 || t.z >= _map_data.levels) return 0;
    return _fog[(static_cast<size_t>(t.z) * _map_data.rows + t.y) * _map_data.cols + t.x];
}

// One unit of the squad's size standing on `tile`, facing `facing`, on a map nobody has looked at yet: per tile, bits
// 0-2 what the original's look round marks seen (tftd::SEEN_*), bit 3 whether a ray from the eye to the tile's middle
// reaches it (the rule before the original's). For the sight probe (tests/sight_probe.gd).
PackedByteArray TftdMapNode::compare_sight(const Vector3i &tile, int facing) const {
    PackedByteArray out;
    if (_map_data.tiles.empty() || tile.x < 0 || tile.y < 0 || tile.z < 0 || tile.x >= _map_data.cols ||
        tile.y >= _map_data.rows || tile.z >= _map_data.levels) return out;
    std::vector<uint8_t> seen(_map_data.tiles.size(), 0);
    tftd::look_round(_map_data, _mcd_table, tile, facing, 20, seen);
    tftd::UnitVoxelBox box;
    box.tile = tile;
    box.base_z_offset = ground_height(tile, 1);
    const Vector3i eye = tftd::unit_eye_voxel(box);
    out.resize(static_cast<int64_t>(seen.size()));
    for (int z = 0; z < _map_data.levels; ++z) {
        for (int y = 0; y < _map_data.rows; ++y) {
            for (int x = 0; x < _map_data.cols; ++x) {
                const size_t i = (static_cast<size_t>(z) * _map_data.rows + y) * _map_data.cols + x;
                const bool ray = tftd::tile_visible(_map_data, _mcd_table, _loftemps, tile, eye, facing, Vector3i(x, y, z));
                out[static_cast<int64_t>(i)] = static_cast<uint8_t>(seen[i] | (ray ? 8 : 0));
            }
        }
    }
    return out;
}

// What is drawn for one tile part (MCD index): for tests that look for parts drawn as nothing.
Dictionary TftdMapNode::get_part_info(int part) const {
    Dictionary d;
    if (part <= 0 || part >= static_cast<int>(_tile_shapes.size()) || part >= static_cast<int>(_mcd_table.size())) return d;
    d["special"] = int(_mcd_table[part].rec.special);
    const tftd::TileShape &sh = _tile_shapes[part];
    int solid = 0, lowest = 99;
    for (size_t i = 0; i < sh.voxels.size(); ++i) {
        if (sh.voxels[i] != tftd::TileShape::EMPTY) { ++solid; lowest = std::min(lowest, static_cast<int>(i / 256)); }
    }
    const tftd::McdRecord &r = _mcd_table[part].rec;
    d["voxels"] = solid;
    d["lowest_layer"] = lowest;
    // corner columns at its lowest layer, in tile x/y: (0,0) north-west, (15,0), (0,15), (15,15) south-east
    if (lowest < 99) {
        String c;
        for (const auto &xy : {std::pair{0, 0}, std::pair{15, 0}, std::pair{0, 15}, std::pair{15, 15}}) {
            c += sh.at(xy.first, xy.second, lowest) == tftd::TileShape::EMPTY ? "." : "#";
        }
        d["corners"] = c;
    }
    d["ground"] = sh.ground;
    d["door"] = r.door || r.ufo_door;
    d["big_wall"] = r.big_wall != 0;
    d["stop_los"] = r.stop_los != 0; // for the sight check
    d["no_floor"] = r.no_floor != 0;
    d["art_row"] = sh.art_row;
    d["tile_type"] = r.tile_type;
    d["armor"] = r.armor;
    d["fuel"] = r.fuel;
    d["flammable"] = r.flammable;
    d["block_fire"] = r.block_fire != 0;
    d["he_block"] = r.he_block;
    d["material"] = r.u51;
    d["he_strength"] = r.he_strength;
    d["he_type"] = r.he_type;
    d["die"] = r.die_mcd ? static_cast<int>(_mcd_table[part].mcd_offset + r.die_mcd) : 0;
    d["frame0"] = r.frame[0];
    d["frame1"] = r.frame[1];
    d["t_level"] = r.t_level;
    d["loft0"] = r.loft[0];
    d["set_first"] = static_cast<int>(_mcd_table[part].mcd_offset);
    d["p_object"] = r.p_object;
    d["firm"] = sh.firm;
    d["bushy"] = sh.bushy;
    d["middle_top"] = sh.middle_height();
    d["modelled"] = sh.modelled;
    return d;
}

Vector3i TftdMapNode::get_tile_parts_xyz(const Vector3i &t) const {
    const auto &tile = _map_data.at(t.x, t.y, t.z);
    return Vector3i(tile.floor, tile.object, tile.west_wall * 65536 + tile.north_wall);
}

// Some weapons know only the aimed shot.
// OpenXcom standard/xcom2/items.rul underwaterOnly. Hand items are
// OBDATA indices, whereas platform weapons are built into the unit.
bool TftdMapNode::weapon_blocked_on_land(TftdUnitNode *unit) const {
    if (_depth != 0 || !unit) return false;
    const String key = unit->get_type_key();
    if (key == "TANK01J" || key == "TANK01P") return true;
    if (!unit->uses_items()) return false;
    const int id = weapon_item(unit);
    if (id < 0) return false;
    const int type = _items[id].type;
    return type == 8 || type == 12 || type == 40; // Hydro-Jet, Torpedo Launcher, Disruptor Pulse Launcher
}

bool TftdMapNode::can_shoot(TftdUnitNode *shooter, bool aimed) const {
    if (!shooter || !shooter->is_conscious() || weapon_blocked_on_land(shooter)) return false;
    if (int(shooter->get_meta("sws_ammo", 1)) <= 0) return false;
    if (shooter->uses_items()) { // a weapon in hand, with rounds in it if it takes any
        const int w = weapon_item(shooter);
        if (w < 0) return false;
        if (_item_types[_items[w].type].needs_ammo() && (_items[w].clip < 0 || _items[_items[w].clip].rounds <= 0)) return false;
    }
    const auto &w = shooter->get_weapon_type();
    return (aimed ? w.aimed_tu_pct : w.snap_tu_pct) > 0;
}

int TftdMapNode::get_max_waypoints(TftdUnitNode *shooter) const {
    return shooter && !weapon_blocked_on_land(shooter) ? shooter->get_weapon_type().waypoints : 0;
}

int TftdMapNode::get_shot_tu(TftdUnitNode *shooter, bool aimed) const {
    if (!shooter) return 0;
    const auto &w = shooter->get_weapon_type();
    return std::max(1, shooter->get_max_tu() * (aimed ? w.aimed_tu_pct : w.snap_tu_pct) / 100);
}

int TftdMapNode::get_hit_chance(TftdUnitNode *shooter, bool aimed) const {
    if (!shooter) return 0;
    const auto &w = shooter->get_weapon_type();
    if (w.waypoints) return tftd::GUIDED_ACCURACY;
    return adjusted_accuracy(shooter, aimed ? w.aimed_accuracy : w.snap_accuracy);
}

int TftdMapNode::adjusted_accuracy(TftdUnitNode *shooter, int accuracy) const {
    const auto &w = shooter->get_weapon_type();
    const int skill = w.melee ? shooter->get_melee_skill() : shooter->get_firing_accuracy();
    const int steady = !w.melee && shooter->is_kneeling() ? 115 : 100; // on one knee
    // A wound to the head or an arm takes a tenth of the aim each.
    const int hurt_aim = w.melee ? 100 : std::max(10, 100 - 10 * (shooter->get_wounds(TftdUnitNode::WOUND_HEAD) +
        shooter->get_wounds(TftdUnitNode::WOUND_RIGHT_ARM) + shooter->get_wounds(TftdUnitNode::WOUND_LEFT_ARM)));
    return std::clamp(skill * accuracy * steady / 10000 * hurt_aim / 100, 5, 100);
}

// Voxel to aim at: the first of chest, head, legs that the shooter has a clear line to.
bool TftdMapNode::find_aim_point(
    const std::vector<tftd::UnitVoxelBox> &boxes, int shooter, const Vector3i &tile, Vector3i &aim
) const {
    if (tile.x < 0 || tile.y < 0 || tile.z < 0 || tile.x >= _map_data.cols ||
        tile.y >= _map_data.rows || tile.z >= _map_data.levels) return false;
    const Vector3i eye = tftd::unit_eye_voxel(boxes[shooter]);
    const TftdUnitNode *victim = unit_at(tile);
    if (!victim) {
        const auto &t = _map_data.at(tile.x, tile.y, tile.z);
        aim = Vector3i(tile.x * 16 + 8, tile.y * 16 + 8, tile.z * 24 + (t.object ? 8 : 1));
        // Empty or last-known tile. Stop at the aim point so a wall beyond
        // the destination cannot veto the shot.
        const Vector3i d = aim - eye;
        const int steps = std::abs(d.x) + std::abs(d.y) + std::abs(d.z) + 1;
        const auto hit = tftd::trace_voxel_ray(_map_data, _mcd_table, _loftemps, boxes, eye,
            Vector3(d), steps, shooter, boxes[shooter].tile, boxes[shooter].size);
        return hit.type == tftd::VoxelHitType::NONE || hit.tile == tile;
    }
    const int vi = unit_index(victim);
    for (const int h : {12, 19, 4}) {
        aim = tftd::unit_middle_voxel(boxes[vi], h);
        const auto hit = tftd::trace_voxel_ray(_map_data, _mcd_table, _loftemps, boxes, eye,
            Vector3(aim - eye), 1000, shooter, boxes[shooter].tile, boxes[shooter].size);
        if (hit.type == tftd::VoxelHitType::UNIT && hit.unit_index == vi) return true;
    }
    aim = tftd::unit_middle_voxel(boxes[vi], 12);
    return false;
}

bool TftdMapNode::has_clear_shot(TftdUnitNode *shooter, const Vector3i &tile) const {
    const int si = unit_index(shooter);
    if (si < 0) return false;
    if (shooter->is_melee()) {
        const TftdUnitNode *victim = unit_at(tile);
        return victim && victim->is_alive() && victim->get_faction() != shooter->get_faction() &&
               pathfinder_for(shooter).can_strike(shooter->get_grid_pos(), victim->get_grid_pos(), victim->get_size());
    }
    Vector3i aim;
    return find_aim_point(unit_boxes(), si, tile, aim);
}

// Would the shooter have a clear line to the target if it stood on another tile?
bool TftdMapNode::has_shot_from(TftdUnitNode *shooter, const Vector3i &from, const Vector3i &target) const {
    const int si = unit_index(shooter);
    if (si < 0) return false;
    if (shooter->is_melee()) {
        const TftdUnitNode *victim = unit_at(target);
        return pathfinder_for(shooter).can_strike(from, victim ? victim->get_grid_pos() : target, victim ? victim->get_size() : 1);
    }
    auto boxes = unit_boxes();
    boxes[si].tile = from;
    boxes[si].base_z_offset = ground_height(from, shooter->get_size());
    Vector3i aim;
    return find_aim_point(boxes, si, target, aim);
}

// OBDATA carries independent automatic accuracy and a percentage TU cost for
// the complete burst. Only a loaded weapon in the active hand can fire.
Dictionary TftdMapNode::auto_shot_info(TftdUnitNode *shooter) const {
    Dictionary info;
    if (!shooter || !shooter->is_alive() || !can_shoot(shooter, false)) return info;
    int percent = 0, accuracy = 0, rounds = 3;
    if (shooter->uses_items()) {
        const int id = weapon_item(shooter);
        if (id < 0) return info;
        const auto &item = _items[id];
        const auto &type = _item_types[item.type];
        percent = type.tu_auto;
        accuracy = type.accuracy_auto;
        if (item.clip >= 0) rounds = std::min(rounds, _items[item.clip].rounds);
    } else if (shooter->get_type_key() == "DEEPONE") {
        // OpenXcom DEEP_ONE_WEAPON is intrinsic and has no OBDATA record.
        percent = 35;
        accuracy = 50;
    }
    if (percent <= 0 || accuracy <= 0 || rounds <= 0) return info;
    info["tu"] = std::max(1, shooter->get_max_tu() * percent / 100);
    info["chance"] = adjusted_accuracy(shooter, accuracy);
    info["rounds"] = rounds;
    return info;
}

Dictionary TftdMapNode::fire_auto_shot(const Vector3i &tile, bool force_fire) {
    return unit_auto_shot(_selected_unit, tile, force_fire);
}

Dictionary TftdMapNode::unit_auto_shot(TftdUnitNode *u, const Vector3i &tile, bool force_fire) {
    Dictionary res;
    res["fired"] = false;
    if (!u || unit_index(u) < 0 || u->get_faction() != _active_faction || any_unit_moving() ||
        u->covers(tile) || tile.x < 0 || tile.y < 0 || tile.z < 0 || tile.x >= _map_data.cols ||
        tile.y >= _map_data.rows || tile.z >= _map_data.levels) return res;
    const Dictionary info = auto_shot_info(u);
    if (info.is_empty() || u->get_tu() < int(info["tu"])) return res;
    // OpenXcom validates the first round before committing to a burst.
    force_fire = force_fire && u->get_faction() == 0 && !u->is_melee();
    if (!force_fire && !has_clear_shot(u, tile)) {
        res["blocked"] = true;
        return res;
    }
    u->spend_tu(info["tu"]);
    int fired = 0;
    for (; fired < int(info["rounds"]) && u->is_alive() && can_shoot(u, false); ++fired)
        res = execute_shot(u, tile, false, fired, force_fire);
    res["rounds"] = fired;
    return res;
}

Dictionary TftdMapNode::fire_shot(const Vector3i &target_tile, bool aimed, bool force_fire) {
    return unit_fire(_selected_unit, target_tile, aimed, force_fire);
}

Dictionary TftdMapNode::unit_fire(TftdUnitNode *shooter, const Vector3i &target_tile, bool aimed, bool force_fire) {
    Dictionary res;
    res["fired"] = false;
    const int si = unit_index(shooter);
    if (si < 0 || !shooter->is_alive() || any_unit_moving() || shooter->get_faction() != _active_faction ||
        shooter->covers(target_tile) || target_tile.x < 0 || target_tile.x >= _map_data.cols ||
        target_tile.y < 0 || target_tile.y >= _map_data.rows || target_tile.z < 0 || target_tile.z >= _map_data.levels) {
        return res;
    }
    if (!can_shoot(shooter, aimed) || shooter->get_tu() < get_shot_tu(shooter, aimed)) return res;
    if (shooter->get_weapon_type().waypoints) return execute_launch(shooter, {target_tile});
    force_fire = force_fire && shooter->get_faction() == 0 && !shooter->is_melee();
    if (!force_fire && !has_clear_shot(shooter, target_tile)) {
        res["blocked"] = true;
        return res;
    }
    return execute_shot(shooter, target_tile, aimed, -1, force_fire);
}

// Misses the aim point by some voxels, as OpenXcom's Projectile::applyAccuracy does.
static Vector3i scattered(const Vector3i &eye, Vector3i aim, int hit_chance) {
    const int dx = std::abs(eye.x - aim.x), dy = std::abs(eye.y - aim.y), dz = std::abs(eye.z - aim.z);
    const int dxy = (dx / 2 <= dy) ? dx / 4 + dy : (dx + dy) / 2;
    const int dist = (dxy <= dz) ? dxy / 2 + dz : dxy + dz / 2;
    int dev = roll(0, 100) - hit_chance;
    dev += (dev >= 0) ? 50 : 10;
    dev = std::max(1, dist * dev / 200);
    aim.x += roll(0, dev) - dev / 2;
    aim.y += roll(0, dev) - dev / 2;
    aim.z += roll(0, dev / 2) / 2 - dev / 8;
    if (aim == eye) aim.x += 1;
    return aim;
}

// The rules know only rough heights: where the hit is on what is drawn.
Vector3 TftdMapNode::drawn_hit(const tftd::VoxelHit &hit, const std::vector<tftd::UnitVoxelBox> &boxes, const Vector3i &from) const {
    Vector3 struck = tftd::voxel_to_world(hit.voxel);
    if (hit.type == tftd::VoxelHitType::UNIT) {
        const TftdUnitNode *victim = _units[hit.unit_index];
        const auto &box = boxes[hit.unit_index];
        struck.y += world_pos_of(victim, victim->get_grid_pos()).y - (box.tile.z * 24 + box.base_z_offset) * tftd::TILE_Z / 24.0f;
    } else if (hit.type == tftd::VoxelHitType::TERRAIN) {
        const Vector3 back = (tftd::voxel_to_world(from) - struck).normalized() * 0.05f;
        for (int i = 0; i < 40 && drawn_solid(struck); ++i) struck += back;
    }
    return struck;
}

// Whoever a shot passes close by winces as it goes past: not the one who fired, not the one it hit.
void TftdMapNode::flinch_near(const Vector3 &from, const Vector3 &to, float flight, float launch_delay, const TftdUnitNode *shooter, const TftdUnitNode *victim) {
    const Vector3 line = to - from;
    const float len2 = line.length_squared();
    if (len2 < 1.0f) return;
    for (TftdUnitNode *u : _units) {
        if (u == shooter || u == victim || !u->is_alive()) continue;
        const Vector3 chest = u->get_global_position() + Vector3(0.f, .061f * u->get_stand_height(), 0.f);
        const float t = std::clamp(static_cast<float>((chest - from).dot(line)) / len2, 0.0f, 1.0f);
        const Vector3 nearest = from + line * t;
        if (t * std::sqrt(len2) < 2.5f) continue; // beside the muzzle: his own side's shot going out
        Vector3 offset = nearest - chest;
        // A large alien is centered between four tiles. Measure clearance from the
        // inner footprint so a round skimming the outer edge still registers.
        if (u->get_size() > 1) {
            const float radius = .5f * tftd::TILE_XY * (u->get_size() - 1);
            offset.x -= std::clamp(float(offset.x), -radius, radius);
            offset.z -= std::clamp(float(offset.z), -radius, radius);
        }
        if (offset.length_squared() > 1.42f * 1.42f) continue;
        u->flinch_from(offset, launch_delay + flight * t + .065f);
    }
}

// The shot itself, shared by orders and reaction fire. The caller has checked that it is allowed.
Dictionary TftdMapNode::execute_shot(TftdUnitNode *shooter, const Vector3i &target_tile, bool aimed, int burst_index, bool force_fire) {
    Dictionary res;
    // Snapshot before damage updates sight or removes the intended target.
    if (shooter->get_faction() == 1) {
        const auto *defender = unit_at(target_tile);
        if (defender && defender->get_faction() == 0) {
            res["defended_tile"] = target_tile;
            res["shooter_seen"] = shooter->is_visible();
        }
    }
    const int si = unit_index(shooter);
    const int chance = burst_index >= 0 ? int(auto_shot_info(shooter)["chance"]) : get_hit_chance(shooter, aimed);
    const float launch_delay = .14f * std::max(0, burst_index);
    if (burst_index >= 0) {
        res["burst_index"] = burst_index;
        res["burst_delay"] = launch_delay;
    }
    if (!shooter->is_melee()) use_round(shooter);
    const TftdUnitNode *target = unit_at(target_tile);
    shooter->set_facing(direction_to(shooter->get_grid_pos(), target ? target->get_grid_pos() : target_tile,
        shooter->get_size(), target ? target->get_size() : 1));
    if (burst_index < 0) shooter->spend_tu(get_shot_tu(shooter, aimed));
    if (shooter->is_melee()) return execute_strike(shooter, target_tile);

    const auto boxes = unit_boxes();
    Vector3i aim;
    // Force fire aims at the tile centre, never at a hidden occupant.
    // Scatter and collision still apply, including the first intervening unit.
    if (force_fire)
        aim = Vector3i(target_tile.x * 16 + 8, target_tile.y * 16 + 8, target_tile.z * 24 + 12);
    else
        find_aim_point(boxes, si, target_tile, aim);
    const Vector3i eye = tftd::unit_eye_voxel(boxes[si]);

    aim = scattered(eye, aim, chance);
    const auto hit = tftd::trace_voxel_ray(
        _map_data, _mcd_table, _loftemps, boxes, eye, Vector3(aim - eye), 1000, si, boxes[si].tile, boxes[si].size);
    const int power = shooter->get_weapon_type().power;
    const int damage = roll(power / 2, power * 3 / 2);

    res["fired"] = true;
    res["melee"] = false;
    res["arc"] = shooter->get_weapon_type().arcing; // only the tracer curves, the hit test is straight
    const Vector3 struck = drawn_hit(hit, boxes, eye);
    const Vector3 muzzle = shooter->aim_at(struck);
    res["start_world"] = muzzle;
    res["end_world"] = struck;
    const float flight = (shooter->get_weapon_type().arcing ? std::clamp(muzzle.distance_to(struck) / 16.0f, 0.35f, 0.9f)
        : std::clamp(muzzle.distance_to(struck) / 42.0f, 0.06f, 0.5f)) / float(get_meta("projectile_rate", 1.0));
    res["flight_time"] = flight; // the damage is done at once, but he falls when the shot arrives
    res["shot"] = static_cast<int>(shooter->get_weapon_type().shot);
    res["underwater"] = _depth > 0;
    res["hit_type"] = static_cast<int>(hit.type);
    res["hit_tile"] = hit.tile;
    res["damage"] = damage;
    res["unit"] = Variant();

    const tftd::WeaponType &wt = shooter->get_weapon_type();
    if (wt.blast_radius > 0 && hit.type != tftd::VoxelHitType::NONE) {
        // High explosive and phosphor go off where they strike, also on a unit (docs/original_terrain_damage.md).
        const Vector3 back = Vector3(eye - hit.voxel).normalized() * 2.0f;
        Vector3i center(hit.voxel.x / 16, hit.voxel.y / 16, hit.tile.z);
        if (hit.type == tftd::VoxelHitType::TERRAIN) {
            const Vector3i v(Vector3(hit.voxel) + back + Vector3(0.5f, 0.5f, 0.5f));
            center = Vector3i(std::clamp(v.x / 16, 0, _map_data.cols - 1), std::clamp(v.y / 16, 0, _map_data.rows - 1),
                std::clamp(v.z / 24, 0, _map_data.levels - 1));
        }
        res["shot"] = static_cast<int>(tftd::Shot::Torpedo); // drawn as a blast
        res["victims"] = Array();
        explode(center, wt, shooter, flight, res);
        if (hit.type == tftd::VoxelHitType::UNIT) res["unit"] = _units[hit.unit_index];
    } else if (hit.type == tftd::VoxelHitType::UNIT) {
        TftdUnitNode *victim = _units[hit.unit_index];
        victim->set_death_delay(flight);
        { // the game's way: how far down the body, and which side of it, from where in its tile the shot struck
            const tftd::UnitVoxelBox &box = boxes[hit.unit_index];
            const int top = box.tile.z * 24 + box.base_z_offset + box.height;
            const int down = (top - hit.voxel.z) * 10 / std::max(1, box.height);
            _hit_band = down < 2 ? 0 : down < 6 ? 1 : 2;
            // Use the whole footprint, including the far half of a 2x2 unit.
            const int dx = hit.voxel.x - box.tile.x * 16 - victim->get_size() * 8;
            const int dy = hit.voxel.y - box.tile.y * 16 - victim->get_size() * 8;
            _hit_side = tftd::impact_plate(dx, dy, victim->get_facing(), roll(0, 2));
        }
        const bool armed = victim->is_alive() && victim->get_type_key() == "BIODRON" &&
            drone_trigger(tftd::terrain_damage_type(wt));
        // hurt() can settle a dead hovering unit onto the deck below.
        const Vector3i impact_tile = victim->get_grid_pos();
        const int type = wt.shot == tftd::Shot::Acid ? 7 : tftd::terrain_damage_type(wt);
        hurt(victim, damage, shooter, false, nullptr, type);
        if (armed && !victim->is_alive()) {
            Array victims;
            victims.push_back(victim);
            res["victims"] = victims;
            blasts({{impact_tile, DRONE_POWER, DRONE_BLAST}}, DRONE_RADIUS, 2, shooter, flight, res);
        }
        res["unit"] = victim;
    } else if (hit.type == tftd::VoxelHitType::TERRAIN) { // the game's own roll for terrain, not the one for units
        res["hit_part"] = hit.part;
        const int type = tftd::terrain_damage_type(wt);
        const int pct = terrain_modifier(type, hit.tile, hit.part);
        const int dealt = type == 5 ? -1 : tftd::roll_terrain_hit(wt.power, pct); // stun does nothing to terrain
        res["destroyed"] = dealt >= 0 && damage_terrain(hit.tile, hit.part, dealt, pct, flight, shooter);
    }
    if (!shooter->get_weapon_type().arcing && shooter->get_weapon_type().blast_radius == 0) {
        flinch_near(muzzle, struck, flight, launch_delay, shooter, hit.type == tftd::VoxelHitType::UNIT ? _units[hit.unit_index] : nullptr);
    }
    update_visibility();
    emit_signal("shot_fired", shooter, res);
    return res;
}

Dictionary TftdMapNode::launch(const Array &waypoints) {
    return unit_launch(_selected_unit, waypoints);
}

// Sends a steered shot from tile to tile; it blows up on whatever it meets.
Dictionary TftdMapNode::unit_launch(TftdUnitNode *shooter, const Array &waypoints) {
    Dictionary res;
    res["fired"] = false;
    if (unit_index(shooter) < 0 || any_unit_moving() || shooter->get_faction() != _active_faction || !can_shoot(shooter, true) ||
        shooter->get_tu() < get_shot_tu(shooter, true) || waypoints.is_empty() || waypoints.size() > get_max_waypoints(shooter)) {
        return res;
    }
    std::vector<Vector3i> way;
    for (int i = 0; i < waypoints.size(); ++i) {
        const Vector3i t = waypoints[i];
        if (t.x < 0 || t.y < 0 || t.z < 0 || t.x >= _map_data.cols || t.y >= _map_data.rows || t.z >= _map_data.levels) return res;
        if (i == 0 ? shooter->covers(t) : t == way.back()) return res;
        way.push_back(t);
    }
    return execute_launch(shooter, way);
}

Dictionary TftdMapNode::execute_launch(TftdUnitNode *shooter, const std::vector<Vector3i> &way) {
    Dictionary res;
    // Snapshot before damage updates sight or removes the intended target.
    if (shooter->get_faction() == 1) {
        const auto *defender = unit_at(way.back());
        if (defender && defender->get_faction() == 0) {
            res["defended_tile"] = way.back();
            res["shooter_seen"] = shooter->is_visible();
        }
    }
    const int si = unit_index(shooter);
    const auto &weapon = shooter->get_weapon_type();
    shooter->spend_tu(get_shot_tu(shooter, true));
    use_round(shooter);
    shooter->set_facing(direction_to(shooter->get_grid_pos(), way[0], shooter->get_size()));

    const auto boxes = unit_boxes();
    Vector3i from = tftd::unit_eye_voxel(boxes[si]);
    tftd::VoxelHit hit;
    PackedVector3Array path;
    path.push_back(Vector3()); // the muzzle, once the turret has turned
    for (size_t i = 0; i < way.size(); ++i) {
        const bool last = i + 1 == way.size();
        Vector3i aim(way[i].x * 16 + 8, way[i].y * 16 + 8, way[i].z * 24 + 16);
        const TftdUnitNode *target = last ? unit_at(way[i]) : nullptr;
        if (target) aim = tftd::unit_middle_voxel(boxes[unit_index(target)], 10);
        aim = scattered(from, aim, tftd::GUIDED_ACCURACY);
        aim.z = std::clamp(static_cast<int>(aim.z), 0, _map_data.levels * 24 - 1);
        const Vector3i d = aim - from;
        // Only the last leg goes on past its waypoint.
        const int steps = last ? 1000 : std::abs(d.x) + std::abs(d.y) + std::abs(d.z);
        // What the shooter stands on and in does not stop it, unless it aims down through its own floor.
        const bool own = i == 0 && way[0].z >= boxes[si].tile.z;
        hit = tftd::trace_voxel_ray(_map_data, _mcd_table, _loftemps, boxes, from, Vector3(d), steps, i == 0 ? si : -1,
            own ? boxes[si].tile : Vector3i(-1, -1, -1), boxes[si].size);
        if (hit.type != tftd::VoxelHitType::NONE || last) break;
        path.push_back(tftd::voxel_to_world(hit.voxel));
        from = hit.voxel;
    }
    const Vector3 struck = drawn_hit(hit, boxes, from);
    path.push_back(struck);
    path.set(0, shooter->aim_at(path[1]));
    float length = 0.0f;
    for (int i = 1; i < path.size(); ++i) length += static_cast<float>(path[i - 1].distance_to(path[i]));
    const float flight = std::clamp(length / 15.0f, 0.3f, 4.0f) / float(get_meta("projectile_rate", 1.0));

    res["fired"] = true;
    res["melee"] = false;
    res["arc"] = false;
    res["start_world"] = path[0];
    res["end_world"] = struck;
    res["path"] = path;
    res["flight_time"] = flight;
    res["shot"] = static_cast<int>(weapon.shot);
    res["underwater"] = _depth > 0;
    res["hit_type"] = static_cast<int>(hit.type);
    res["hit_tile"] = hit.tile;
    res["damage"] = weapon.power;
    res["destroyed"] = false;
    res["unit"] = Variant();
    res["victims"] = Array();
    if (hit.type != tftd::VoxelHitType::NONE) { // otherwise it has left the map
        // It goes off just in front of what it strikes.
        const Vector3 back = Vector3(from - hit.voxel).normalized() * 2.0f;
        Vector3i center(hit.voxel.x / 16, hit.voxel.y / 16, hit.tile.z); // of a large unit the tile that was struck
        if (hit.type == tftd::VoxelHitType::TERRAIN) {
            const Vector3i v(Vector3(hit.voxel) + back + Vector3(0.5f, 0.5f, 0.5f));
            center = Vector3i(std::clamp(v.x / 16, 0, _map_data.cols - 1), std::clamp(v.y / 16, 0, _map_data.rows - 1),
                std::clamp(v.z / 24, 0, _map_data.levels - 1));
        }
        explode(center, weapon, shooter, flight, res);
        if (hit.type == tftd::VoxelHitType::UNIT) res["unit"] = _units[hit.unit_index];
    }
    update_visibility();
    emit_signal("shot_fired", shooter, res);
    return res;
}

// Terrain and everybody around; `delay` is the time until it is seen. Adds "destroyed" and "victims" to the result.
void TftdMapNode::explode(const Vector3i &center, const tftd::WeaponType &weapon, const TftdUnitNode *attacker, float delay, Dictionary &res) {
    blasts({{center, weapon.power, 0}}, weapon.blast_radius, tftd::terrain_damage_type(weapon), attacker, delay, res);
}

Dictionary TftdMapNode::smoke_tiles() const {
    Dictionary result;
    for (const auto &[pos,density] : _smoke) result[pos]=density;
    return result;
}

Dictionary TftdMapNode::fire_tiles() const {
    Dictionary result;
    for (const auto &[tile, turns] : _fires) result[tile] = turns;
    return result;
}

// Silicate seabeds and steel decks cannot sustain fire. Phosphor brings its
// own oxidizer, so its residue can still burn briefly on those surfaces.
void TftdMapNode::ignite(const Vector3i &tile, int power, bool phosphor) {
    if (power <= 0 || (_depth && !phosphor)) return;
    const auto &cell = _map_data.at(tile.x, tile.y, tile.z);
    if (!cell.object && (!cell.floor || _mcd_table[cell.floor].rec.no_floor)) return;
    int turns = phosphor ? std::clamp(1 + power / 25, 2, 4) : 0;
    if (!_depth) {
        int fuel = 0, resistance = 255;
        for (auto part : {cell.object, cell.floor}) {
            if (!part || part >= _mcd_table.size()) continue;
            const auto &r = _mcd_table[part].rec;
            if (!r.fuel || r.flammable == 255) continue;
            resistance = std::min(resistance, int(r.flammable));
            fuel = std::max(fuel, int(r.fuel));
        }
        if (fuel && (phosphor || power >= resistance || roll(0, 255) < power - resistance / 2))
            turns = std::max(turns, std::clamp(fuel + 1, 2, 10));
    }
    if (turns) _fires[tile] = std::max(_fires[tile], turns);
}

void TftdMapNode::expose_to_fire(TftdUnitNode *u, bool round_start) {
    if (!u->is_alive() || u->get_type_key() == "BIODRON") return;
    int burning = int(u->get_meta("burn_rounds", 0));
    if ((_fires.empty() && !burning) || !u->_protection->modifier[1]) return;
    bool touching = false;
    const int n = u->get_size();
    for (int k = 0; k < n * n && !touching; ++k)
        touching = _fires.count(u->get_grid_pos() + Vector3i(k % n, k / n, 0)) != 0;
    if (!touching && (!round_start || !burning)) return;
    // One exposure for the whole footprint, even across multiple burning tiles.
    if (int(u->get_meta("fire_contact", -1)) == _turn_number) return;
    u->set_meta("fire_contact", _turn_number);
    if (touching && !tftd::gait_has_turret(u->get_type().gait))
        burning = std::max(burning, _depth ? 1 : 2);
    else if (round_start && burning) --burning;
    u->set_meta("burn_rounds", burning);
    // Environmental fire bypasses plates but respects suit/species resistance.
    const int damage = u->_protection->modified(roll(5, 10), 1);
    if (!damage) return;
    prepare_death(u);
    u->set_death_delay(0.f);
    u->set_death_blow(Vector3(), 0);
    u->lose_health(damage);
    if (u->is_alive() && !u->is_conscious()) u->sync_stun();
    if (!u->is_alive()) {
        if (u == _selected_unit) _selected_unit = nullptr;
        if (u->is_flying()) settle(u, 0.f);
    }
}

void TftdMapNode::advance_fires() {
    const auto units = _units; // a death can spawn another unit
    for (auto *u : units) expose_to_fire(u, true);
    if (_fires.empty()) return;
    const auto previous = _fires;
    std::vector<Vector3i> spent;
    for (const auto &[t, remaining] : previous) {
        if (--_fires[t] <= 0) {
            _fires.erase(t);
            if (!_depth) spent.push_back(t);
        }
        if (_depth) continue;
        const auto &src = _map_data.at(t.x, t.y, t.z);
        auto blocks = [&](uint16_t part) { return part && _mcd_table[part].rec.block_fire; };
        if (blocks(src.object)) continue;
        for (const auto &d : {Vector3i(1,0,0), Vector3i(-1,0,0), Vector3i(0,1,0), Vector3i(0,-1,0)}) {
            const Vector3i next = t + d;
            if (next.x < 0 || next.y < 0 || next.x >= _map_data.cols || next.y >= _map_data.rows ||
                previous.count(next) || _fires.count(next)) continue;
            const auto &dst = _map_data.at(next.x, next.y, next.z);
            const auto wall = d.x ? (d.x > 0 ? dst.west_wall : src.west_wall)
                                  : (d.y > 0 ? dst.north_wall : src.north_wall);
            if (!blocks(wall)) ignite(next, roll(12, 64), false);
        }
    }
    // Burn through fuel only on land. Use the ordinary destruction path for
    // replacements, secondary explosions, redraw and falling through decks.
    for (const auto &t : spent) {
        const auto cell = _map_data.at(t.x, t.y, t.z);
        for (int slot : {3, 0}) {
            const auto part = slot ? cell.object : cell.floor;
            if (!part || part >= _mcd_table.size()) continue;
            const auto &r = _mcd_table[part].rec;
            if (!r.fuel || r.flammable == 255 || r.armor == 255) continue;
            const auto &now = _map_data.at(t.x, t.y, t.z);
            if ((slot ? now.object : now.floor) == part)
                damage_terrain(t, slot, 2 * r.armor, 100, 0.f);
        }
    }
}

// One blast after the other: the first of the given radius and damage type, then those of the parts it broke that the
// game queues (HE type not 0, radius power / 10: smoke, which is not made yet; a high explosive part broken by a blast
// does not go off in the original). By the original's rules,
// docs/original_terrain_damage.md: high explosive breaks terrain, phosphor and stun do not.
void TftdMapNode::blasts(std::vector<tftd::SecondaryBlast> queue, int radius, int damage_type, const TftdUnitNode *attacker, float delay, Dictionary &res) {
    Array victims = res.has("victims") ? Array(res["victims"]) : Array();
    std::vector<Vector3i> broken;
    Array drone_events;
    std::vector<float> arrival(queue.size(), delay);
    for (size_t q = 0; q < queue.size() && q < 50; ++q) {
        const tftd::SecondaryBlast b = queue[q];
        const float impact_time = arrival[q];
        const bool drone = b.kind == DRONE_BLAST;
        if (drone) {
            radius = DRONE_RADIUS;
            damage_type = 2;
            Dictionary event;
            event["tile"] = b.tile;
            event["world"] = unit_world_pos(b.tile) + Vector3(0, 1.1f, 0);
            event["delay"] = impact_time;
            drone_events.push_back(event);
        } else if (q > 0) {
            if (b.kind != 0) continue;
            radius = b.power / 10, damage_type = 2;
        }
        const auto blast = tftd::spread_blast(_map_data, _mcd_table, b.tile, b.power, radius);
        if (damage_type==9) {
            for (const auto &t : blast) {
                if (t.tile.z!=b.tile.z || t.power<=0) continue;
                if (_smoke[t.tile]<10) {
                    _fires.erase(t.tile);
                    _smoke[t.tile]=tftd::roll(7,15);
                }
            }
            continue;
        }
        if (b.tile.z>=0 && b.tile.z<int(_level_roots.size())) {
            if (auto *pool=TftdPool::find(_level_roots[b.tile.z]))
                pool->splash(b.tile.x+.5f,b.tile.y+.5f,std::clamp(b.power*.027f,1.2f,3.f),impact_time);
        }
        const std::vector<TftdUnitNode *> units = _units; // what a body sets free is not hurt any more
        std::vector<int> power(units.size(), 0); // a large unit takes the worst of its tiles, once
        for (const tftd::BlastTile &t : blast) {
            if (damage_type == 1 || (damage_type == 2 && !_depth))
                ignite(t.tile, t.power, damage_type == 1);
            for (size_t i = 0; i < units.size(); ++i) {
                if (units[i]->is_alive() && units[i]->covers(t.tile)) power[i] = std::max(power[i], t.power);
            }
        }
        if (damage_type == 2) {
            std::vector<int> at(_map_data.tiles.size(), 0);
            for (const tftd::BlastTile &t : blast) at[(static_cast<size_t>(t.tile.z) * _map_data.rows + t.tile.y) * _map_data.cols + t.tile.x] = t.power;
            tftd::for_each_blasted_part(_map_data,
                [&](int x, int y, int z) { return at[(static_cast<size_t>(z) * _map_data.rows + y) * _map_data.cols + x]; },
                [&](const Vector3i &t, int part, int p) {
                    if (tftd::blast_part(_map_data, _mcd_table, t, part, p, &queue)) broken.push_back(t);
                });
        }
        // Terrain secondaries inherit the parent impact time.
        arrival.resize(queue.size(), impact_time);
        const Vector3 middle = tile_to_world(b.tile);
        for (size_t i = 0; i < units.size(); ++i) {
            if (power[i] <= 0) continue;
            const Vector3i impact_tile = units[i]->get_grid_pos();
            const float away = static_cast<float>(Vector3(impact_tile - b.tile).length());
            const float impact = impact_time + 0.03f * away;
            units[i]->set_death_delay(impact);
            const Vector3i delta = b.tile - impact_tile;
            _hit_side = away < 2.f || units[i]->covers(b.tile) ? tftd::Under :
                tftd::impact_plate(delta.x, delta.y, units[i]->get_facing(), roll(0, 2));
            _hit_band = 1;
            const int damage = damage_type == 1 ? roll(5, 10) : roll(power[i] / 2, power[i] * 3 / 2);
            hurt(units[i], damage, attacker, false, &middle, damage_type);
            // Deliberate chain exception to the HE exclusion. Only a drone's
            // own blast can set off another drone, once on a live-to-dead transition.
            if (drone && !units[i]->is_alive() && units[i]->get_type_key() == "BIODRON") {
                queue.push_back({impact_tile, DRONE_POWER, DRONE_BLAST});
                arrival.push_back(impact + 0.10f);
            }
            if (!victims.has(units[i])) victims.push_back(units[i]);
        }
    }
    if (!broken.empty()) {
        std::sort(broken.begin(), broken.end());
        broken.erase(std::unique(broken.begin(), broken.end()), broken.end());
        show_broken(broken, delay);
        settle_units(delay);
    }
    if (!drone_events.is_empty()) res["drone_blasts"] = drone_events;
    res["destroyed"] = bool(res.get("destroyed", false)) || !broken.empty();
    res["victims"] = victims;
}

// Directions with an open tile on the same level, no wall between and nobody standing there; or, if not `open`, with
// a body lying there.
int TftdMapNode::directions_around(const Vector3i &from, bool open) const {
    static constexpr int DX[8] = {0, 1, 1, 1, 0, -1, -1, -1}, DY[8] = {-1, -1, 0, 1, 1, 1, 0, -1};
    const tftd::Pathfinder pf(_map_data, _mcd_table);
    const float here = unit_world_pos(from).y + bush_height(from);
    int mask = 0;
    for (int k = 0; k < 8; ++k) {
        const Vector3i to = from + Vector3i(DX[k], DY[k], 0);
        if (to.x < 0 || to.y < 0 || to.x >= _map_data.cols || to.y >= _map_data.rows) continue;
        if (open) {
            if (pf.is_standable(to) && pf.has_support(to) && pf.can_strike(from, to) && !unit_at(to) &&
                    std::abs(unit_world_pos(to).y + bush_height(to) - here) < 0.25f) mask |= 1 << k;
            continue;
        }
        for (const TftdUnitNode *u : _units) {
            if (!u->is_alive() && !u->has_vanished() && u->covers(to)) mask |= 1 << k;
        }
    }
    return mask;
}

// Tells a victim, before the damage, where its body can fall.
void TftdMapNode::prepare_death(TftdUnitNode *victim) {
    Vector3i ground = victim->get_grid_pos();
    if (victim->is_flying()) { // it sinks to the bottom
        const tftd::Pathfinder pf(_map_data, _mcd_table, victim->get_size(), false);
        while (ground.z > 0 && !pf.has_support(ground)) --ground.z;
        victim->set_fall_height(world_pos_of(victim, victim->get_grid_pos()).y - world_pos_of(victim, ground).y);
    }
    float floor = bush_height(ground);
    for (const TftdUnitNode *u : _units) {
        if (u != victim && !u->is_alive() && !u->has_vanished() && u->covers(ground)) floor += 0.2f; // on top of another
    }
    if (victim->get_size() == 1) {
        victim->set_corpse_floor(floor);
        victim->set_corpse_room(directions_around(ground, true));
        victim->set_corpse_neighbours(directions_around(ground, false));
    }
}

// Damage to a unit, and what may come of its death. by_hand: a blow of claws or tentacles.
// blast: where it came from, if not from the attacker himself.
// Experience belongs to the acting soldier, never the selected HUD unit.
static void credit_action(const TftdUnitNode *actor, const char *key) {
    if (!actor || !actor->has_meta("soldier_id")) return;
    Dictionary record = actor->get_meta("career", Dictionary());
    record[key] = int(record.get(key, 0)) + 1;
    const_cast<TftdUnitNode *>(actor)->set_meta("career", record);
}

TftdUnitNode *TftdMapNode::medikit_target(TftdUnitNode *actor) const {
    if (!actor || unit_index(actor) < 0 || !actor->is_conscious() || actor->get_size() != 1 ||
        actor->get_faction() != 0 || _active_faction != 0 || any_unit_moving() || has_meta("equipment_pool")) return nullptr;
    const auto at = actor->get_grid_pos();
    TftdUnitNode *ahead = nullptr;
    for (auto *u : _units) {
        if (!u || u == actor || !u->is_alive() || u->get_faction() != 0 || !u->can_be_wounded()) continue;
        const auto tile = u->get_grid_pos();
        if (tile == at && !u->is_conscious()) return u;
        if (direction_to(at, tile) == actor->get_facing() && pathfinder_for(actor).can_strike(at, tile)) ahead = u;
    }
    return ahead;
}

Dictionary TftdMapNode::use_medikit(TftdUnitNode *actor, TftdUnitNode *patient, int item, int action, int part) {
    Dictionary result;
    result["ok"] = false;
    result["message"] = "Face an adjacent aquanaut with the Medi-Kit in hand";
    if (!patient || medikit_target(actor) != patient || item < 0 || item >= int(_items.size()) ||
        action < 0 || action > 2) return result;
    auto &kit = _items[item];
    if (kit.type != 24 || kit.owner != actor || !tftd::is_hand(kit.container)) return result;
    result["message"] = "No doses left";
    if (kit.doses[action] <= 0) return result;
    result["message"] = "Not enough time units";
    if (actor->get_tu() < 10) return result;
    const Dictionary stats = patient->get_meta("campaign_stats", Dictionary());
    const int stamina = stats.get("stamina", 60);
    const int stun = patient->get_meta("stun_points", 0);
    const int energy = patient->get_meta("energy", stamina);
    const int lost = patient->_max_health - patient->_health;
    const int restored = patient->get_meta("morale_restored", 0);
    const int morale = patient->get_meta("morale", 100);
    result["message"] = "No treatment needed";
    if (action == 0) {
        if (!stun && energy >= stamina) return result;
        patient->set_meta("stun_points", std::max(0, stun - 4));
        patient->set_meta("energy", std::min(stamina, energy + 10));
    } else if (action == 1) {
        if (patient->get_wounds(part) <= 0) return result;
        --patient->_wounds[part];
        patient->_health = std::min(patient->_max_health, patient->_health + 3);
    } else {
        if (lost <= restored || morale >= 100) return result;
        patient->set_meta("morale", std::min(100, morale + lost - restored));
        patient->set_meta("morale_restored", lost);
    }
    --kit.doses[action];
    actor->spend_tu(10);
    result["ok"] = true;
    result["message"] = "Treatment applied";
    patient->sync_stun();
    make_room_on_waking(patient);
    update_visibility();
    return result;
}

void TftdMapNode::hurt(TftdUnitNode *victim, int damage, const TftdUnitNode *attacker, bool by_hand, const Vector3 *blast, int damage_type) {
    if (!victim->is_alive() || (victim->debug_invincible && victim->get_faction() == 0)) return;
    const int before = victim->get_health();
    const bool hostile_hit = before > 0 && attacker && victim->get_faction() == 1 && attacker->get_faction() == 0;
    if (hostile_hit && (!blast || !attacker->has_meta("grenade_blast")))
        credit_action(attacker, by_hand ? "melee" : "firing");
    // Apply the damage-class modifier before subtracting the struck plate.
    damage = damage_type == 1 ? victim->_protection->modified(damage, 1) :
        tftd::penetrate(*victim->_protection, victim->_plates, _hit_side, damage_type, damage);
    if (damage <= 0) return;
    const bool stun = damage_type == 5 || damage_type == 8;
    const TftdUnitNode *striker = by_hand ? attacker : nullptr;
    if (stun) {
        victim->set_meta("stun_points", int(victim->get_meta("stun_points", 0)) + damage);
    } else {
        if (blast || attacker) {
            Vector3 travel = victim->get_position() - (blast ? *blast : attacker->get_position());
            travel.y = 0.0f;
            victim->set_death_blow(travel, damage);
        }
        prepare_death(victim);
        victim->lose_health(damage);
        // OpenXcom BattleUnit::damage rolls stun on penetrating, non-incendiary hits.
        if (victim->is_alive() && damage_type != 1 && victim->_protection->modifier[5] > 0 && damage >= 4)
            victim->set_meta("stun_points", int(victim->get_meta("stun_points", 0)) + tftd::roll(0, damage / 4));
    }
    // Stun is compared with remaining HP, including after a later penetrating hit.
    if (victim->is_alive() && !can_observe(victim)) {
        victim->sync_stun();
        if (victim == _selected_unit) _selected_unit = nullptr;
        update_visibility();
    }
    if (stun) return;
    if (before>0 && !victim->is_alive() && attacker)
        victim->set_meta("killed_by",attacker->get_faction());
    if (before>0 && !victim->is_alive()) {
        for(auto *ally:_units) if(ally->is_alive() && ally->get_size()==1 && ally->get_faction()==victim->get_faction()) {
            const Dictionary st=ally->get_meta("campaign_stats",Dictionary());
            ally->set_meta("morale",std::max(0,int(ally->get_meta("morale",100))-(110-int(st.get("bravery",50)))/5));
        }
        if(attacker && attacker->get_faction()!=victim->get_faction() && victim->get_faction()!=2)
            const_cast<TftdUnitNode *>(attacker)->set_meta("morale",std::min(100,int(attacker->get_meta("morale",100))+20));
    }
    if (hostile_hit && !victim->is_alive()) credit_action(attacker, "kills");
    // A fatal wound: only the squad's own people, only from what got through the armour and did not kill.
    const int through = before - victim->get_health();
    if(through>0 && victim->get_size()==1)
        victim->set_meta("morale",std::max(0,int(victim->get_meta("morale",100))-through));
    if (victim->is_alive() && through > 0 && damage_type != 1 && victim->can_be_wounded() && tftd::roll(0, 10) < through) {
        const int side = _hit_side;
        int part = TftdUnitNode::WOUND_HEAD;
        if (_hit_band == 1) {
            part = side == 1 ? TftdUnitNode::WOUND_RIGHT_ARM : side == 3 ? TftdUnitNode::WOUND_LEFT_ARM : TftdUnitNode::WOUND_TORSO;
        } else if (_hit_band == 2) {
            part = side == 1 ? TftdUnitNode::WOUND_RIGHT_LEG : side == 3 ? TftdUnitNode::WOUND_LEFT_LEG
                : tftd::roll(0, 1) ? TftdUnitNode::WOUND_RIGHT_LEG : TftdUnitNode::WOUND_LEFT_LEG;
        }
        victim->add_wounds(part, tftd::roll(0, 2) + 1);
    }
    const char *rises = victim->get_type().leaves;
    if (striker && *striker->get_type().victim_becomes && victim->get_health() < before &&
            victim->get_faction() != 1 && victim->get_size() == 1) {
        victim->take_damage(100000); // one wound is enough
        rises = striker->get_type().victim_becomes;
    }
    if (victim->is_alive()) return;
    if (victim->is_flying()) settle(victim, 0.0f); // the body belongs to the ground now; it is seen sinking there
    if (victim == _selected_unit) _selected_unit = nullptr;
    if (!*rises) return;
    TftdUnitNode *risen = create_unit(rises, victim->get_grid_pos(), victim->get_facing());
    if (!risen) return;
    // The host is consumed. Leave the equipment but no second, lootable body.
    if (victim->has_meta("corpse_item")) {
        const int id = victim->get_meta("corpse_item");
        if (id >= 0 && id < int(_items.size())) _items[id].type = -1;
        victim->remove_meta("corpse_item");
    }
    place_unit(risen);
    victim->play_transformation(risen);
    risen->spend_tu(risen->get_max_tu()); // it acts from its next turn on
}

// Hand-to-hand attack on a neighbouring tile; TUs are already spent.
Dictionary TftdMapNode::execute_strike(TftdUnitNode *attacker, const Vector3i &target_tile) {
    Dictionary res;
    TftdUnitNode *victim = unit_at(target_tile);
    if (victim && attacker->get_faction() == 1 && victim->get_faction() == 0) {
        res["defended_tile"] = victim->get_grid_pos();
        res["shooter_seen"] = attacker->is_visible();
    }
    const bool hit = victim && roll(0, 99) < get_hit_chance(attacker, false);
    // DOS melee items carry fixed power. Innate attacks use strength.
    const auto &weapon = attacker->get_weapon_type();
    const int power = weapon.melee && weapon.power > 0 ? weapon.power : attacker->get_strength();
    const int damage = hit ? roll(power / 2, power * 3 / 2) : 0;

    const Vector3 chest(0.0f, 1.2f, 0.0f);
    const Vector3 from = world_pos_of(attacker, attacker->get_grid_pos()) + chest;
    Vector3 at = (victim ? world_pos_of(victim, victim->get_grid_pos()) : unit_world_pos(target_tile)) + chest;
    if (victim) { // on the side that faces the attacker, not inside the body
        Vector3 d = from - at;
        d.y = 0.0f;
        const float gap = d.length(), out = std::min(victim->get_size() > 1 ? 1.5f : 0.55f, gap * 0.6f);
        if (gap > 0.01f) at += d / gap * out;
    }
    // Each weapon and each creature has its own blow (tftd_unit_strike.cpp); what it does lands when the blade does.
    const float impact = attacker->play_strike(at);
    res["fired"] = true;
    res["melee"] = true;
    res["shot"] = static_cast<int>(attacker->get_weapon_type().shot);
    res["strike"] = attacker->get_strike_name();
    res["strike_time"] = attacker->get_strike_time();
    res["hold"] = attacker->get_strike_hold();
    res["attacker"] = attacker;
    res["flight_time"] = impact; // until the blow lands
    res["underwater"] = _depth > 0;
    res["arc"] = false;
    res["start_world"] = from;
    res["end_world"] = at;
    res["hit_type"] = static_cast<int>(hit ? tftd::VoxelHitType::UNIT : tftd::VoxelHitType::NONE);
    res["hit_tile"] = target_tile;
    res["damage"] = damage;
    res["unit"] = Variant();
    if (hit) {
        victim->set_death_delay(impact);
        const Vector3i delta = attacker->get_grid_pos() - victim->get_grid_pos();
        _hit_side = tftd::impact_plate(delta.x, delta.y, victim->get_facing(), roll(0, 2));
        _hit_band = 1;
        hurt(victim, damage, attacker, true, nullptr, weapon.damage_type == 5 ? 5 : 6);
        res["unit"] = victim;
        if (victim->is_alive()) victim->flinch_from((from - at).normalized() * .36f, impact); // he reels from it as it lands
    }
    if (victim && victim->has_vanished()) res["transformation"] = true;
    update_visibility();
    emit_signal("shot_fired", attacker, res);
    return res;
}

// A direct hit of `damage` (after the modifier, compared with twice the armour) on one part of a tile.
bool TftdMapNode::apply_terrain_damage(const Vector3i &tile, int part, int damage) {
    return damage_terrain(tile, part, damage, 100, 0.0f);
}

// What a shot of `power` and damage type does to one part, rolled as the game does; -1: nothing.
int TftdMapNode::terrain_hit_damage(int power, int damage_type, const Vector3i &tile, int part) const {
    return damage_type == 5 ? -1 : tftd::roll_terrain_hit(power, terrain_modifier(damage_type, tile, part));
}

Dictionary TftdMapNode::explode_at(const Vector3i &center, int power, int damage_type) {
    Dictionary res;
    res["destroyed"] = false;
    res["victims"] = Array();
    if (center.x < 0 || center.y < 0 || center.z < 0 || center.x >= _map_data.cols || center.y >= _map_data.rows || center.z >= _map_data.levels) return res;
    tftd::WeaponType blast{};
    blast.key = "blast";
    blast.power = power;
    blast.damage_type = damage_type;
    blast.blast_radius = power / (damage_type == 1 ? 30 : 20);
    explode(center, blast, nullptr, 0.0f, res);
    update_visibility();
    return res;
}

// For tests: puts a part (a number of the combined MCD table) in a tile.
void TftdMapNode::set_tile_part(const Vector3i &tile, int part, int mcd) {
    if (tile.x < 0 || tile.y < 0 || tile.z < 0 || tile.x >= _map_data.cols || tile.y >= _map_data.rows || tile.z >= _map_data.levels) return;
    if (part < 0 || part > 3 || mcd < 0 || mcd >= static_cast<int>(_mcd_table.size())) return;
    auto &t = _map_data.at(tile.x, tile.y, tile.z);
    uint16_t *slots[4] = { &t.floor, &t.west_wall, &t.north_wall, &t.object };
    *slots[part] = static_cast<uint16_t>(mcd); // the rules only: it is drawn when its chunk is next rebuilt
}

// The percentage of a direct hit the part takes, by the game's table of damage type and material.
int TftdMapNode::terrain_modifier(int damage_type, const Vector3i &tile, int part) const {
    if (tile.x < 0 || tile.y < 0 || tile.z < 0 || tile.x >= _map_data.cols || tile.y >= _map_data.rows || tile.z >= _map_data.levels) return 100;
    const auto &t = _map_data.at(tile.x, tile.y, tile.z);
    const uint16_t slot = part == 0 ? t.floor : part == 1 ? t.west_wall : part == 2 ? t.north_wall : t.object;
    return slot && slot < _mcd_table.size() ? _damage_modifiers.get(damage_type, _mcd_table[slot].rec.u51) : 100;
}

bool TftdMapNode::damage_terrain(const Vector3i &tile, int part, int damage, int modifier_pct, float delay, const TftdUnitNode *attacker) {
    std::vector<tftd::SecondaryBlast> blasts_set_off;
    if (!tftd::hit_part(_map_data, _mcd_table, tile, part, damage, modifier_pct, &blasts_set_off)) return false;
    show_broken({tile}, delay);
    settle_units();
    if (!blasts_set_off.empty() && blasts_set_off[0].kind == 0) { // the part blew up
        Dictionary res;
        const tftd::SecondaryBlast b = blasts_set_off[0];
        blasts(std::move(blasts_set_off), b.power / 10, 2, attacker, delay, res);
    }
    return true;
}

// The rules change at once, the picture when the shot arrives.
void TftdMapNode::show_broken(const std::vector<Vector3i> &tiles, float delay) {
    if (_no_redraw) return;
    std::vector<int32_t> chunks;
    for (const Vector3i &t : tiles) chunks_around(t, chunks);
    std::sort(chunks.begin(), chunks.end());
    chunks.erase(std::unique(chunks.begin(), chunks.end()), chunks.end());
    PackedInt32Array list;
    for (const int32_t c : chunks) list.push_back(c);
    if (delay > 0.0f && is_inside_tree()) {
        get_tree()->create_timer(delay)->connect("timeout", callable_mp(this, &TftdMapNode::rebuild_chunks).bind(list));
    } else {
        rebuild_chunks(list);
    }
}

void TftdMapNode::rebuild_chunks(const PackedInt32Array &chunks) {
    for (const int32_t i : chunks) rebuild_chunk(i % _chunks_x, i / _chunks_x % _chunks_y, i / (_chunks_x * _chunks_y));
}

// Drop units whose support was shot away, and fit the rest to the new ground height. The rules know it at once; after
// `delay` it is seen.
void TftdMapNode::settle_units(float delay) {
    for (TftdUnitNode *u : _units) settle(u, delay);
    bool dropped = false;
    for (auto &item : _items) {
        if (item.type < 0 || item.owner || item.loaded_in >= 0 || item.tile.z <= 0) continue;
        const Vector3i below = landing_tile(item.tile);
        if (below == item.tile) continue;
        item.tile = below;
        dropped = true;
    }
    if (dropped && !_no_redraw) refresh_ground_items();
    if (delay > 0.0f && is_inside_tree()) get_tree()->create_timer(delay)->connect("timeout", callable_mp(this, &TftdMapNode::show_settled));
}

void TftdMapNode::settle(TftdUnitNode *u, float delay) {
    if (u->is_moving()) return;
    const tftd::Pathfinder pf(_map_data, _mcd_table, u->get_size(), u->is_flying() && u->is_alive());
    Vector3i p = u->get_grid_pos();
    while (p.z > 0 && !pf.has_support(p)) --p.z;
    if (p != u->get_grid_pos()) {
        const int size = u->get_size();
        for (int i = 0; i < size * size && u->is_alive(); ++i) { // not on top of somebody else: beside him
            const TftdUnitNode *below = unit_at(p + Vector3i(i % size, i / size, 0));
            if (!below || below == u || !below->is_conscious()) continue; // landing on a body on the floor is fine
            find_room(u, p);
            break;
        }
        u->set_grid_pos(p);
    }
    if (delay <= 0.0f || !is_inside_tree()) show_place(u);
}

void TftdMapNode::show_place(TftdUnitNode *u) {
    const Vector3i p = u->get_grid_pos();
    if (u->get_parent() != _level_roots[p.z]) u->reparent(_level_roots[p.z]);
    u->set_position(world_pos_of(u, p));
}

void TftdMapNode::show_settled() {
    for (TftdUnitNode *u : _units) {
        if (!u->is_moving()) show_place(u);
    }
}

void TftdMapNode::rebuild_chunk(int cx, int cy, int level) {
    if (cx < 0 || cx >= _chunks_x || cy < 0 || cy >= _chunks_y ||
        level < 0 || level >= _map_data.levels) {
        return;
    }
    const size_t idx = (static_cast<size_t>(level) * _chunks_y + cy) * _chunks_x + cx;
    MeshInstance3D *mesh_inst = _chunk_meshes[idx];
    if (!mesh_inst) return;

    auto mesh = tftd::build_chunk_mesh(_map_data, _mcd_table, _tile_shapes, _sprite_count, cx, cy, level);
    mesh_inst->set_mesh(mesh);
    if (mesh.is_valid() && mesh->get_surface_count() > 0) {
        mesh_inst->set_surface_override_material(0, _terrain_mat);
    }
    show_tops(cx * tftd::CHUNK_TILES, cy * tftd::CHUNK_TILES, (cx + 1) * tftd::CHUNK_TILES, (cy + 1) * tftd::CHUNK_TILES, level);
    place_chunk_models(cx, cy, level);
}

// The chunks whose picture a change on this tile may alter, as indices into _chunk_meshes.
void TftdMapNode::chunks_around(const Vector3i &tile, std::vector<int32_t> &out) const {
    const int cx = tile.x / tftd::CHUNK_TILES, cy = tile.y / tftd::CHUNK_TILES;
    const int lx = tile.x % tftd::CHUNK_TILES, ly = tile.y % tftd::CHUNK_TILES;
    auto add = [&](int x, int y, int z) {
        if (x >= 0 && x < _chunks_x && y >= 0 && y < _chunks_y && z < _map_data.levels) out.push_back((z * _chunks_y + y) * _chunks_x + x);
    };
    add(cx, cy, tile.z);
    if (lx == 0) add(cx - 1, cy, tile.z);
    if (lx == tftd::CHUNK_TILES - 1) add(cx + 1, cy, tile.z);
    if (ly == 0) add(cx, cy - 1, tile.z);
    if (ly == tftd::CHUNK_TILES - 1) add(cx, cy + 1, tile.z);
    // Top faces at level boundaries are always emitted, so the level below never changes; the one above may, if the old
    // or the new part reaches up to it.
    add(cx, cy, tile.z + 1);
}

bool TftdMapNode::order_turn(const Vector3i &toward) {
    return unit_turn(_selected_unit, toward);
}

bool TftdMapNode::unit_turn(TftdUnitNode *unit, const Vector3i &toward) {
    if (!unit || !unit->is_conscious() || any_unit_moving() || unit->get_faction() != _active_faction) return false;
    if (unit->covers(toward)) return false;
    const int dir = direction_to(unit->get_grid_pos(), toward, unit->get_size());
    const int cost = tftd::turn_tu_cost(unit->get_facing(), dir);
    if (cost == 0) return open_door_faced(unit); // as in the game: a right-click the way one faces opens the door there
    if (cost > unit->get_tu()) return false;
    unit->spend_tu(cost);
    unit->set_facing(dir);
    update_visibility();
    return true;
}

bool TftdMapNode::sees_any_enemy(TftdUnitNode *unit) const {
    for (TftdUnitNode *u : _units) {
        if (u->get_faction() == (unit->get_faction() == 1 ? 0 : 1) && can_see(unit, u)) return true;
    }
    return false;
}

// The enemy with the best reaction score gets one snap shot if it beats the mover's.
bool TftdMapNode::check_reaction_fire(TftdUnitNode *mover) {
    TftdUnitNode *best = nullptr;
    if (!mover->is_conscious()) return false;
    float best_score = mover->reaction_score();
    for (TftdUnitNode *e : _units) {
        // In DOS TFTD the Deep One only uses its built-in attack on its turn.
        if (e->get_type_key() == "DEEPONE") continue;
        if (!e->is_conscious() || e->get_faction() == mover->get_faction() || e->get_faction() == 2 || mover->get_faction() == 2) continue;
        if (!can_shoot(e, false) || e->get_tu() < get_shot_tu(e, false) || e->reaction_score() <= best_score) continue;
        if (!can_see(e, mover) || !has_clear_shot(e, mover->get_grid_pos())) continue;
        best = e;
        best_score = e->reaction_score();
    }
    if (!best) return false;
    credit_action(best, "reactions");
    execute_shot(best, mover->get_grid_pos(), false);
    return true;
}

void TftdMapNode::_on_unit_step(const Vector3i &tile, TftdUnitNode *unit) {
    const int motion = unit->get_size()>1 ? 30 : unit->get_stand_height()>16 ? 4 : 3;
    unit->set_meta("motion_points", int(unit->get_meta("motion_points",0))+motion);
    const bool new_level = unit->get_parent() != _level_roots[tile.z];
    if (new_level) unit->reparent(_level_roots[tile.z]);
    // As in the game, the view goes up or down a level with a unit one sees stepping onto another (onto a rock's top,
    // the craft's wing): nothing of the levels above the view is drawn, and the unit's own would be hidden under it.
    if (new_level && unit->get_faction() == 0 && unit->is_visible() && tile.z != _visible_level) set_visible_level(tile.z);
    if (!unit->is_flying() && unit->is_visible())
        if (auto *pool=TftdPool::find(_level_roots[tile.z])) pool->splash(tile.x+.5f,tile.y+.5f,.84f,0);
    // UnitWalkBState burns the destination on completed steps. Do not
    // project a trail through empty air onto a lower storey.
    if (unit->is_alive() && unit->get_type_key() == "BIODRON" && !_depth) {
        const auto floor = _map_data.at(tile.x, tile.y, tile.z).floor;
        if (floor && floor < _mcd_table.size() && !_mcd_table[floor].rec.no_floor) {
            // Tile::ignite(1) uses the lowest flammability and highest fuel
            // across all four parts. A hot trail does not refresh an existing fire.
            const auto &cell = _map_data.at(tile.x, tile.y, tile.z);
            int resistance = 255, fuel = 0;
            for (auto part : {floor, cell.west_wall, cell.north_wall, cell.object}) {
                if (!part || part >= _mcd_table.size()) continue;
                const auto &r = _mcd_table[part].rec;
                resistance = std::min(resistance, int(r.flammable));
                fuel = std::max(fuel, int(r.fuel));
            }
            if (fuel && !_fires.count(tile) && roll(0, 99) < 16 - resistance / 10)
                _fires[tile] = std::min(12, fuel + 1);
            // OpenXcom rolls 25Ã¢â‚¬â€œ75% of strength against armour. hit_part
            // in this engine compares against double armour.
            damage_terrain(tile, 0, 2 * roll(30, 90), 100, 0.f, unit);
            const auto left = _map_data.at(tile.x, tile.y, tile.z).floor;
            if (left && left < _mcd_table.size() && !_mcd_table[left].rec.no_floor) {
                Dictionary trail = get_meta("drone_trail", Dictionary());
                trail[tile] = int(left);
                set_meta("drone_trail", trail);
            } else {
                _fires.erase(tile);
            }
        }
    }
    proximity_check(unit, tile);
    if (unit->is_alive() && !_fires.empty()) expose_to_fire(unit, false);
    if (!unit->is_alive()) return;
    const int spotted = update_visibility();
    if (unit->get_faction() == 0) {
        if (spotted > 0) {
            unit->cancel_path();
            emit_signal("enemy_spotted", unit, spotted);
        }
    } else if (!_mover_saw_enemy && sees_any_enemy(unit)) {
        unit->cancel_path();
    }
    Vector3i next;
    const int size = unit->get_size();
    for (int i = 0; i < size * size && unit->next_tile(next); ++i) {
        const TftdUnitNode *other = unit_at(next + Vector3i(i % size, i / size, 0));
        if (other && other != unit && other->is_conscious()) unit->cancel_path(); // walked up to a unit nobody had seen
    }
    if (check_reaction_fire(unit)) unit->cancel_path(); // being shot at stops the walk
    if (unit->get_faction() == 0 && spotted == 0 && unit->next_tile(next) && look_before_step(unit, next)) {
        unit->cancel_path(); // stops on this tile, the step just finished
        return;
    }
    open_doors_ahead(unit);
}

// An aquanaut turns to the next tile before stepping on, and what comes into view on turning stops the walk
// there, as in the game, rather than a tile later.
// Turns `unit` to face `next` and says whether that showed an alien nobody had seen; the caller stops the walk.
// As the game (TACTICAL.elf 0x3d970) it turns an eighth at a time, the shorter way round, and looks after each: it
// stops facing the way it first saw the alien from.
bool TftdMapNode::look_before_step(TftdUnitNode *unit, const Vector3i &next) {
    if (unit->get_faction() != 0 || !unit->is_alive()) return false;
    const Vector3i at = unit->get_grid_pos();
    const int dx = next.x - at.x, dy = next.y - at.y;
    if (dx == 0 && dy == 0) return false; // up or down: no turn
    static constexpr int lut[3][3] = {{7, 0, 1}, {6, -1, 2}, {5, 4, 3}};
    const int dir = lut[std::clamp(dy, -1, 1) + 1][std::clamp(dx, -1, 1) + 1];
    if (dir < 0 || dir == unit->get_facing()) return false;
    const int from = unit->get_facing(), round = (dir - from + 8) % 8;
    const int turn = round < 4 ? 1 : round > 4 ? -1 : (dir > from ? 1 : -1); // half way round: as the game picks
    while (unit->get_facing() != dir) {
        unit->set_facing(unit->get_facing() + turn);
        const int spotted = update_visibility();
        if (spotted == 0) continue;
        emit_signal("enemy_spotted", unit, spotted);
        return true;
    }
    return false;
}

void TftdMapNode::open_doors_ahead(TftdUnitNode *unit) {
    Vector3i next;
    if (!unit->is_alive() || !unit->next_tile(next)) return;
    // As the game: the door opens as the step through it begins, and the step is taken; what it shows is seen on arriving.
    const Vector3i from = unit->get_grid_pos();
    doors_before_move();
    const auto closed = tftd::DoorKeeper::close_for_step(_map_data, _mcd_table, from, next, unit->get_size());
    if (!closed.empty()) {
        show_broken(closed, 0.0f);
        doors_moved(false);
        emit_signal("door_moved", unit_world_pos(closed.front()), false);
    }
    open_doors_between(unit, from, next);
}

bool TftdMapNode::open_doors_between(TftdUnitNode *unit, const Vector3i &from, const Vector3i &to) {
    doors_before_move();
    const auto opened = _doors.open_for_step(_map_data, _mcd_table, from, to, unit->get_size());
    if (opened.empty()) return false;
    show_broken(opened, 0.0f);
    doors_moved(true); // the leaf seen moving: tftd_map_door_anim.cpp
    show_craft_doors(false);
    // As the game: its sound 46 for a sliding door, 47 for a hinged one; a door closing makes none.
    play_sound(_doors.opened_sliding ? 46 : 47, unit_world_pos(opened.front()));
    emit_signal("door_moved", unit_world_pos(opened.front()), true);
    return true;
}

// Opens the door the unit stands in front of and faces squarely, without going through. As in the game it costs
// nothing; a door on the slant does not open.
bool TftdMapNode::open_door_faced(TftdUnitNode *unit) {
    static constexpr int DX[8] = {0, 1, 1, 1, 0, -1, -1, -1}, DY[8] = {-1, -1, 0, 1, 1, 1, 0, -1};
    const Vector3i from = unit->get_grid_pos();
    const Vector3i to = from + Vector3i(DX[unit->get_facing() & 7], DY[unit->get_facing() & 7], 0);
    if (!open_doors_between(unit, from, to)) return false;
    const int spotted = update_visibility();
    if (unit->get_faction() == 0 && spotted > 0) emit_signal("enemy_spotted", unit, spotted);
    check_reaction_fire(unit);
    return true;
}

void TftdMapNode::close_doors() {
    tftd::OccupiedSet living;
    for (const TftdUnitNode *u : _units) {
        for (int i = 0; u->is_alive() && i < u->get_size() * u->get_size(); ++i) {
            if (u->get_size() > 1) living.insert(u->get_grid_pos() + Vector3i(i % u->get_size(), i / u->get_size(), 0)); // only a large unit across a door holds it
        }
    }
    doors_before_move();
    const auto closed = _doors.close_all(_map_data, _mcd_table, living);
    if (closed.empty()) return;
    show_broken(closed, 0.0f);
    doors_moved(false);
    show_craft_doors(false);
    emit_signal("door_moved", unit_world_pos(closed.front()), false);
}

void TftdMapNode::_on_unit_finished(const Vector3i &tile, TftdUnitNode *unit) {
    emit_signal("unit_moved", unit, tile);
}
