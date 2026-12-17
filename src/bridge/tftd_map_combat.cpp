// Visibility, shooting and terrain destruction for TftdMapNode.
// Rules follow OpenXcom (GPL-3.0); weapon numbers are placeholders until rulesets are loaded.
#include "bridge/tftd_map_node.h"
#include "game/line_of_sight.h"
#include "game/pathfinder.h"
#include "mesh/voxel_mesh_builder.h"

#include <algorithm>
#include <cmath>
#include <cstring>
#include <godot_cpp/classes/scene_tree.hpp>
#include <godot_cpp/classes/scene_tree_timer.hpp>
#include <godot_cpp/variant/packed_byte_array.hpp>
#include <random>

using namespace godot;

static constexpr uint8_t FOG_UNSEEN = 0, FOG_EXPLORED = 128, FOG_VISIBLE = 255;

static std::mt19937 &rng() {
    static std::mt19937 gen{std::random_device{}()};
    return gen;
}

static int roll(int lo, int hi) {
    return hi <= lo ? lo : std::uniform_int_distribution<int>(lo, hi)(rng());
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
            u->get_loft_id(), u->get_stand_height(), u->is_alive(), u->get_size()});
    }
    return boxes;
}

int TftdMapNode::unit_index(const TftdUnitNode *unit) const {
    for (int i = 0; i < static_cast<int>(_units.size()); ++i) {
        if (_units[i] == unit) return i;
    }
    return -1;
}

TftdUnitNode *TftdMapNode::unit_at(const Vector3i &tile) const {
    for (TftdUnitNode *u : _units) {
        if (u->is_alive() && u->covers(tile)) return u;
    }
    return nullptr;
}

bool TftdMapNode::can_see(TftdUnitNode *viewer, TftdUnitNode *target) const {
    const int vi = unit_index(viewer), ti = unit_index(target);
    if (vi < 0 || ti < 0 || !viewer->is_alive() || !target->is_alive()) return false;
    const auto boxes = unit_boxes();
    return tftd::unit_sees_unit(_map_data, _mcd_table, _loftemps, boxes[vi], viewer->get_facing(), boxes[ti]);
}

int TftdMapNode::update_visibility() {
    if (_map_data.tiles.empty() || !_fog_image.is_valid()) return 0;

    for (uint8_t &v : _fog) {
        if (v == FOG_VISIBLE) v = FOG_EXPLORED;
    }
    const auto boxes = unit_boxes();
    auto fog_idx = [&](const Vector3i &p) -> size_t {
        return (static_cast<size_t>(p.z) * _map_data.rows + p.y) * _map_data.cols + p.x;
    };

    for (size_t i = 0; i < _units.size(); ++i) {
        const TftdUnitNode *u = _units[i];
        if ((!u->is_alive() && !u->is_dying()) || u->get_faction() != 0) continue; // he sees until he is down
        const Vector3i eye = tftd::unit_eye_voxel(boxes[i]);
        for (int z = 0; z < _map_data.levels; ++z) {
            for (int y = 0; y < _map_data.rows; ++y) {
                for (int x = 0; x < _map_data.cols; ++x) {
                    const Vector3i t(x, y, z);
                    uint8_t &cell = _fog[fog_idx(t)];
                    if (cell != FOG_VISIBLE && tftd::tile_visible(
                            _map_data, _mcd_table, _loftemps, boxes[i].tile, eye, u->get_facing(), t)) {
                        cell = FOG_VISIBLE;
                    }
                }
            }
        }
    }

    int newly_spotted = 0;
    for (size_t i = 0; i < _units.size(); ++i) {
        TftdUnitNode *u = _units[i];
        if (u->get_faction() != 1) continue;
        if (!u->is_alive()) { // corpses stay on show once they or their tile have been seen
            if (!u->is_visible()) u->set_visible(_fog[fog_idx(u->get_grid_pos())] != FOG_UNSEEN);
            continue;
        }
        bool seen = false;
        for (size_t j = 0; j < _units.size() && !seen; ++j) {
            const TftdUnitNode *v = _units[j];
            seen = (v->is_alive() || v->is_dying()) && v->get_faction() == 0 &&
                tftd::unit_sees_unit(_map_data, _mcd_table, _loftemps, boxes[j], v->get_facing(), boxes[i]);
        }
        if (seen && !u->is_visible()) ++newly_spotted;
        u->set_visible(seen);
    }

    PackedByteArray bytes;
    bytes.resize(static_cast<int64_t>(_fog.size()));
    std::memcpy(bytes.ptrw(), _fog.data(), _fog.size());
    _fog_image->set_data(_map_data.cols, _map_data.rows * _map_data.levels, false, Image::FORMAT_R8, bytes);
    _fog_texture->update(_fog_image);
    for (const auto &[tile, node] : _bubble_columns) node->set_visible(_fog[fog_idx(tile)] != FOG_UNSEEN);
    return newly_spotted;
}

void TftdMapNode::_on_unit_fallen() {
    update_visibility();
}

int TftdMapNode::get_tile_fog(const Vector3i &t) const {
    if (t.x < 0 || t.x >= _map_data.cols || t.y < 0 || t.y >= _map_data.rows || t.z < 0 || t.z >= _map_data.levels) return 0;
    return _fog[(static_cast<size_t>(t.z) * _map_data.rows + t.y) * _map_data.cols + t.x];
}

Vector3i TftdMapNode::get_tile_parts_xyz(const Vector3i &t) const {
    const auto &tile = _map_data.at(t.x, t.y, t.z);
    return Vector3i(tile.floor, tile.object, tile.west_wall * 256 + tile.north_wall);
}

int TftdMapNode::get_shot_tu(TftdUnitNode *shooter, bool aimed) const {
    if (!shooter) return 0;
    const auto &w = shooter->get_weapon_type();
    return std::max(1, shooter->get_max_tu() * (aimed ? w.aimed_tu_pct : w.snap_tu_pct) / 100);
}

int TftdMapNode::get_hit_chance(TftdUnitNode *shooter, bool aimed) const {
    if (!shooter) return 0;
    const auto &w = shooter->get_weapon_type();
    const int skill = w.melee ? shooter->get_melee_skill() : shooter->get_firing_accuracy();
    return std::clamp(skill * (aimed ? w.aimed_accuracy : w.snap_accuracy) / 100, 5, 100);
}

// Voxel to aim at: the first of chest, head, legs that the shooter has a clear line to.
bool TftdMapNode::find_aim_point(
    const std::vector<tftd::UnitVoxelBox> &boxes, int shooter, const Vector3i &tile, Vector3i &aim
) const {
    const Vector3i eye = tftd::unit_eye_voxel(boxes[shooter]);
    const TftdUnitNode *victim = unit_at(tile);
    if (!victim) {
        const auto &t = _map_data.at(tile.x, tile.y, tile.z);
        aim = Vector3i(tile.x * 16 + 8, tile.y * 16 + 8, tile.z * 24 + (t.object ? 8 : 1));
        return true;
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

Dictionary TftdMapNode::fire_shot(const Vector3i &target_tile, bool aimed) {
    return unit_fire(_selected_unit, target_tile, aimed);
}

Dictionary TftdMapNode::unit_fire(TftdUnitNode *shooter, const Vector3i &target_tile, bool aimed) {
    Dictionary res;
    res["fired"] = false;
    const int si = unit_index(shooter);
    if (si < 0 || !shooter->is_alive() || any_unit_moving() || shooter->get_faction() != _active_faction ||
        shooter->covers(target_tile) || target_tile.x < 0 || target_tile.x >= _map_data.cols ||
        target_tile.y < 0 || target_tile.y >= _map_data.rows || target_tile.z < 0 || target_tile.z >= _map_data.levels) {
        return res;
    }
    if (shooter->get_tu() < get_shot_tu(shooter, aimed)) return res;
    if (shooter->is_melee() && !has_clear_shot(shooter, target_tile)) return res;
    return execute_shot(shooter, target_tile, aimed);
}

// The shot itself, shared by orders and reaction fire. The caller has checked that it is allowed.
Dictionary TftdMapNode::execute_shot(TftdUnitNode *shooter, const Vector3i &target_tile, bool aimed) {
    Dictionary res;
    const int si = unit_index(shooter);
    const int cost = get_shot_tu(shooter, aimed);
    const TftdUnitNode *target = unit_at(target_tile);
    shooter->set_facing(direction_to(shooter->get_grid_pos(), target ? target->get_grid_pos() : target_tile,
        shooter->get_size(), target ? target->get_size() : 1));
    shooter->spend_tu(cost);
    if (shooter->is_melee()) return execute_strike(shooter, target_tile);

    const auto boxes = unit_boxes();
    Vector3i aim;
    find_aim_point(boxes, si, target_tile, aim);
    const Vector3i eye = tftd::unit_eye_voxel(boxes[si]);

    // Scatter the aim point, as OpenXcom's Projectile::applyAccuracy does.
    const int dx = std::abs(eye.x - aim.x), dy = std::abs(eye.y - aim.y), dz = std::abs(eye.z - aim.z);
    const int dxy = (dx / 2 <= dy) ? dx / 4 + dy : (dx + dy) / 2;
    const int dist = (dxy <= dz) ? dxy / 2 + dz : dxy + dz / 2;
    int dev = roll(0, 100) - get_hit_chance(shooter, aimed);
    dev += (dev >= 0) ? 50 : 10;
    dev = std::max(1, dist * dev / 200);
    aim.x += roll(0, dev) - dev / 2;
    aim.y += roll(0, dev) - dev / 2;
    aim.z += roll(0, dev / 2) / 2 - dev / 8;
    if (aim == eye) aim.x += 1;

    const auto hit = tftd::trace_voxel_ray(
        _map_data, _mcd_table, _loftemps, boxes, eye, Vector3(aim - eye), 1000, si, boxes[si].tile, boxes[si].size);
    const int damage = roll(0, shooter->get_weapon_type().power * 2);

    res["fired"] = true;
    res["melee"] = false;
    res["arc"] = shooter->get_weapon_type().arcing; // only the tracer curves, the hit test is straight
    // The rules know only rough heights: show the hit on what is drawn.
    Vector3 struck = tftd::voxel_to_world(hit.voxel);
    if (hit.type == tftd::VoxelHitType::UNIT) {
        const TftdUnitNode *victim = _units[hit.unit_index];
        const auto &box = boxes[hit.unit_index];
        struck.y += world_pos_of(victim, victim->get_grid_pos()).y - (box.tile.z * 24 + box.base_z_offset) * tftd::TILE_Z / 24.0f;
    } else if (hit.type == tftd::VoxelHitType::TERRAIN) {
        const Vector3 back = (tftd::voxel_to_world(eye) - struck).normalized() * 0.05f;
        for (int i = 0; i < 40 && drawn_solid(struck); ++i) struck += back;
    }
    const Vector3 muzzle = shooter->aim_at(struck);
    res["start_world"] = muzzle;
    res["end_world"] = struck;
    const float flight = shooter->get_weapon_type().arcing ? std::clamp(muzzle.distance_to(struck) / 16.0f, 0.35f, 0.9f)
        : std::clamp(muzzle.distance_to(struck) / 42.0f, 0.06f, 0.5f);
    res["flight_time"] = flight; // the damage is done at once, but he falls when the shot arrives
    res["shot"] = static_cast<int>(shooter->get_weapon_type().shot);
    res["underwater"] = _depth > 0;
    res["hit_type"] = static_cast<int>(hit.type);
    res["hit_tile"] = hit.tile;
    res["damage"] = damage;
    res["unit"] = Variant();

    if (hit.type == tftd::VoxelHitType::UNIT) {
        TftdUnitNode *victim = _units[hit.unit_index];
        victim->set_death_delay(flight);
        hurt(victim, damage, shooter, false);
        res["unit"] = victim;
    } else if (hit.type == tftd::VoxelHitType::TERRAIN) {
        res["destroyed"] = damage_terrain(hit.tile, hit.part, damage, flight);
    }
    update_visibility();
    emit_signal("shot_fired", shooter, res);
    return res;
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
void TftdMapNode::hurt(TftdUnitNode *victim, int damage, const TftdUnitNode *attacker, bool by_hand) {
    const int before = victim->get_health();
    const TftdUnitNode *striker = by_hand ? attacker : nullptr;
    if (attacker) victim->set_death_blow(victim->get_position() - attacker->get_position(), damage);
    prepare_death(victim);
    victim->take_damage(damage);
    const char *rises = victim->get_type().leaves;
    if (striker && *striker->get_type().victim_becomes && victim->get_health() < before &&
            victim->get_faction() != 1 && victim->get_size() == 1) {
        victim->take_damage(100000); // one wound is enough
        rises = striker->get_type().victim_becomes;
    }
    if (victim->is_alive()) return;
    if (victim->is_flying()) settle_units(); // the body belongs to the ground now; it is seen sinking there
    if (victim == _selected_unit) _selected_unit = nullptr;
    if (!*rises) return;
    TftdUnitNode *risen = create_unit(rises, victim->get_grid_pos(), victim->get_facing());
    if (!risen) return;
    victim->vanish();
    place_unit(risen);
    risen->set_rise_delay(victim->get_death_delay());
    risen->spend_tu(risen->get_max_tu()); // it acts from its next turn on
}

// Hand-to-hand attack on a neighbouring tile; TUs are already spent.
Dictionary TftdMapNode::execute_strike(TftdUnitNode *attacker, const Vector3i &target_tile) {
    Dictionary res;
    TftdUnitNode *victim = unit_at(target_tile);
    const bool hit = victim && roll(0, 99) < get_hit_chance(attacker, false);
    const int damage = hit ? roll(0, attacker->get_strength() * 2) : 0;
    attacker->play_lunge();

    const Vector3 chest(0.0f, 1.2f, 0.0f);
    res["fired"] = true;
    res["melee"] = true;
    res["shot"] = static_cast<int>(attacker->get_weapon_type().shot);
    res["flight_time"] = 0.12f; // until the arms have swung
    res["underwater"] = _depth > 0;
    res["arc"] = false;
    const Vector3 from = world_pos_of(attacker, attacker->get_grid_pos()) + chest;
    Vector3 at = (victim ? world_pos_of(victim, victim->get_grid_pos()) : unit_world_pos(target_tile)) + chest;
    if (victim) { // on the side that faces the attacker, not inside the body
        Vector3 d = from - at;
        d.y = 0.0f;
        const float gap = d.length(), out = std::min(victim->get_size() > 1 ? 1.5f : 0.55f, gap * 0.6f);
        if (gap > 0.01f) at += d / gap * out;
    }
    res["start_world"] = from;
    res["end_world"] = at;
    res["hit_type"] = static_cast<int>(hit ? tftd::VoxelHitType::UNIT : tftd::VoxelHitType::NONE);
    res["hit_tile"] = target_tile;
    res["damage"] = damage;
    res["unit"] = Variant();
    if (hit) {
        victim->set_death_delay(0.12f);
        hurt(victim, damage, attacker, true);
        res["unit"] = victim;
    }
    update_visibility();
    emit_signal("shot_fired", attacker, res);
    return res;
}

bool TftdMapNode::apply_terrain_damage(const Vector3i &tile, int part, int damage) {
    return damage_terrain(tile, part, damage, 0.0f);
}

bool TftdMapNode::damage_terrain(const Vector3i &tile, int part, int damage, float delay) {
    if (tile.x < 0 || tile.x >= _map_data.cols || tile.y < 0 || tile.y >= _map_data.rows ||
        tile.z < 0 || tile.z >= _map_data.levels) {
        return false;
    }
    auto &t = _map_data.at(tile.x, tile.y, tile.z);
    uint8_t *slots[4] = { &t.floor, &t.west_wall, &t.north_wall, &t.object };
    if (part < 0 || part > 3) return false;
    uint8_t &slot = *slots[part];
    if (slot == 0 || slot >= _mcd_table.size()) return false;

    const auto &mcd = _mcd_table[slot];
    if (mcd.rec.armor == 255 || damage < mcd.rec.armor) return false;

    // die_mcd is local to its own MCD file; 0 means nothing is left.
    const uint32_t next = mcd.rec.die_mcd ? mcd.mcd_offset + mcd.rec.die_mcd : 0;
    slot = next < _mcd_table.size() ? static_cast<uint8_t>(next) : 0;
    if (part == 0 && tile.z == 0 && slot == 0) slot = 1; // ground level always keeps a floor (BLANKS 1, scorched earth)

    const bool top_layer_changed = true; // the old or the new part may reach the next level
    if (delay > 0.0f && is_inside_tree()) { // the rules at once, the picture when the shot arrives
        get_tree()->create_timer(delay)->connect("timeout", callable_mp(this, &TftdMapNode::rebuild_chunks_for_tile).bind(tile, top_layer_changed));
    } else {
        rebuild_chunks_for_tile(tile, top_layer_changed);
    }
    settle_units();
    return true;
}

// Drop units whose support was shot away, and fit the rest to the new ground height.
void TftdMapNode::settle_units() {
    for (TftdUnitNode *u : _units) {
        if (u->is_moving()) continue;
        const tftd::Pathfinder pf(_map_data, _mcd_table, u->get_size(), u->is_flying() && u->is_alive());
        Vector3i p = u->get_grid_pos();
        while (p.z > 0 && !pf.has_support(p)) --p.z;
        if (p != u->get_grid_pos()) {
            u->set_grid_pos(p);
            if (u->get_parent() != _level_roots[p.z]) u->reparent(_level_roots[p.z]);
        }
        u->set_position(world_pos_of(u, p));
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
}

void TftdMapNode::rebuild_chunks_for_tile(const Vector3i &tile, bool top_layer_changed) {
    const int cx = tile.x / tftd::CHUNK_TILES;
    const int cy = tile.y / tftd::CHUNK_TILES;
    const int lx = tile.x % tftd::CHUNK_TILES;
    const int ly = tile.y % tftd::CHUNK_TILES;

    rebuild_chunk(cx, cy, tile.z);

    if (lx == 0 && cx > 0) rebuild_chunk(cx - 1, cy, tile.z);
    if (lx == tftd::CHUNK_TILES - 1 && cx + 1 < _chunks_x) rebuild_chunk(cx + 1, cy, tile.z);
    if (ly == 0 && cy > 0) rebuild_chunk(cx, cy - 1, tile.z);
    if (ly == tftd::CHUNK_TILES - 1 && cy + 1 < _chunks_y) rebuild_chunk(cx, cy + 1, tile.z);

    // Top faces at level boundaries are always emitted, so level - 1 never changes.
    // Level + 1 only changes if the old or the new part reaches voxel layer 11 (affecting -Y culling above).
    if (top_layer_changed && tile.z + 1 < _map_data.levels) {
        rebuild_chunk(cx, cy, tile.z + 1);
    }
}

bool TftdMapNode::order_turn(const Vector3i &toward) {
    return unit_turn(_selected_unit, toward);
}

bool TftdMapNode::unit_turn(TftdUnitNode *unit, const Vector3i &toward) {
    if (!unit || !unit->is_alive() || any_unit_moving() || unit->get_faction() != _active_faction) return false;
    if (unit->covers(toward)) return false;
    const int dir = direction_to(unit->get_grid_pos(), toward, unit->get_size());
    const int cost = tftd::turn_tu_cost(unit->get_facing(), dir);
    if (cost == 0 || cost > unit->get_tu()) return false;
    unit->spend_tu(cost);
    unit->set_facing(dir);
    update_visibility();
    return true;
}

bool TftdMapNode::sees_any_enemy(TftdUnitNode *unit) const {
    for (TftdUnitNode *u : _units) {
        if (u->get_faction() != unit->get_faction() && u->get_faction() != 2 && can_see(unit, u)) return true;
    }
    return false;
}

// The enemy with the best reaction score gets one snap shot if it beats the mover's.
bool TftdMapNode::check_reaction_fire(TftdUnitNode *mover) {
    TftdUnitNode *best = nullptr;
    float best_score = mover->reaction_score();
    for (TftdUnitNode *e : _units) {
        if (!e->is_alive() || e->get_faction() == mover->get_faction() || e->get_faction() == 2 || mover->get_faction() == 2) continue;
        if (e->get_tu() < get_shot_tu(e, false) || e->reaction_score() <= best_score) continue;
        if (!can_see(e, mover) || !has_clear_shot(e, mover->get_grid_pos())) continue;
        best = e;
        best_score = e->reaction_score();
    }
    if (!best) return false;
    execute_shot(best, mover->get_grid_pos(), false);
    return true;
}

void TftdMapNode::_on_unit_step(const Vector3i &tile, TftdUnitNode *unit) {
    if (unit->get_parent() != _level_roots[tile.z]) unit->reparent(_level_roots[tile.z]);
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
        if (other && other != unit) unit->cancel_path(); // walked up to a unit nobody had seen
    }
    if (check_reaction_fire(unit)) unit->cancel_path(); // being shot at stops the walk
}

void TftdMapNode::_on_unit_finished(const Vector3i &tile, TftdUnitNode *unit) {
    emit_signal("unit_moved", unit, tile);
}
