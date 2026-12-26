// Items for the inventory: the 3D models of the item pictures, written out for the Blender script that renders the
// inventory pictures (tools/blender/item_icons.py). They come from the player's own game files and are written only
// to the cache the caller names, never into the project.
#include "bridge/tftd_map_node.h"
#include "game/dice.h"
#include "mesh/item_model_builder.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <godot_cpp/classes/camera3d.hpp>
#include <godot_cpp/classes/project_settings.hpp>
#include <godot_cpp/classes/viewport.hpp>
#include <godot_cpp/variant/utility_functions.hpp>

using namespace godot;

namespace {

using tftd::roll;

// From one tile toward another, as the facing numbers count (0 north, clockwise).
int facing_to(const Vector3i &from, const Vector3i &to) {
    const double ang = std::atan2(static_cast<double>(to.x - from.x), static_cast<double>(from.y - to.y));
    return (static_cast<int>(std::llround(ang / (3.14159265358979323846 / 4.0))) % 8 + 8) % 8;
}

// Paint as the inventory should show it, in sRGB: the picture's own colours for models made from the picture,
// the shader's colour of the strongest material for sculpted ones (which carry no paint of their own).
Color sculpt_colour(const Ref<ShaderMaterial> &mat, const uint8_t *w0, const uint8_t *w1) {
    struct Part {
        const char *param, *fallback;
        Color def;
    };
    static const Part parts[8] = {
        {"col_cloth", nullptr, Color(0.008f, 0.36f, 0.52f)}, {"col_hard", nullptr, Color(0.03f, 0.56f, 0.42f)},
        {"col_rubber", nullptr, Color(0.03f, 0.04f, 0.05f)}, {"col_metal", nullptr, Color(0.42f, 0.48f, 0.52f)},
        {"col_glass", nullptr, Color(0.02f, 0.14f, 0.20f)}, {"col_lamp", nullptr, Color(0.95f, 0.65f, 0.15f)},
        {"col_claw", "col_skin", Color(0.025f, 0.56f, 0.42f)}, {"col_darkskin", nullptr, Color(0.02f, 0.14f, 0.14f)},
    };
    int best = 1;
    int most = -1;
    for (int i = 0; i < 8; ++i) {
        const int w = i < 4 ? w0[i] : w1[i - 4];
        if (w > most) {
            most = w;
            best = i;
        }
    }
    Color c = parts[best].def;
    for (const char *name : {parts[best].param, parts[best].fallback}) {
        if (!name) continue;
        const Variant v = mat.is_valid() ? mat->get_shader_parameter(name) : Variant();
        if (v.get_type() == Variant::VECTOR3) {
            const Vector3 l = v;
            c = Color(l.x, l.y, l.z);
            break;
        }
    }
    return c.linear_to_srgb();
}

int dominant(const uint8_t *w0, const uint8_t *w1) {
    int best = 1, most = -1;
    for (int i = 0; i < 8; ++i) {
        const int w = i < 4 ? w0[i] : w1[i - 4];
        if (w > most) {
            most = w;
            best = i;
        }
    }
    return best;
}

} // namespace

// Writes one binary PLY for each picture of UNITS/BIGOBS.PCK into `dir` (item_NN.ply): position, sRGB paint and the
// material (0 cloth, 1 hard, 2 rubber, 3 metal, 4 glass, 5 lamp, 6 skin, 7 dark skin). Answers how many it wrote.
// The model stands as it is held: muzzle toward -Z, top up (+Y), thickness along X.
int TftdMapNode::export_item_meshes(const String &dir) {
    if (_bigobs.empty()) {
        try {
            _bigobs = tftd::load_bigobs(_tftd_root + "/UNITS/BIGOBS.PCK", _tftd_root + "/UNITS/BIGOBS.TAB", _palette);
        } catch (const std::exception &e) {
            UtilityFunctions::push_error("Item pictures: ", e.what());
            return 0;
        }
    }
    const String out_dir = ProjectSettings::get_singleton()->globalize_path(dir);
    int written = 0;
    // Where each picture is painted in its 32 x 48 frame (x0 y0 x1 y1, ends included), for lining the render up.
    FILE *boxes = std::fopen((out_dir + String("/frames.txt")).utf8().get_data(), "wb");
    for (int i = 0; i < static_cast<int>(_bigobs.size()); ++i) {
        // Made from the picture with its paint as painted, the sculpted weapons too: the truest to the original.
        const tftd::ItemModel model = tftd::build_item_model(_bigobs[i], false, 0.022f, true);
        if (model.near_mesh.is_null() || model.near_mesh->get_surface_count() == 0) continue;
        const Array arrays = model.near_mesh->surface_get_arrays(0);
        const PackedVector3Array verts = arrays[Mesh::ARRAY_VERTEX];
        const PackedColorArray cols = arrays[Mesh::ARRAY_COLOR];
        const PackedByteArray c0 = arrays[Mesh::ARRAY_CUSTOM0];
        const PackedByteArray c1 = arrays[Mesh::ARRAY_CUSTOM1];
        const PackedInt32Array inds = arrays[Mesh::ARRAY_INDEX];
        if (verts.is_empty() || inds.size() < 3) continue;
        const bool sculpted = false;
        const bool weights = c0.size() >= verts.size() * 4 && c1.size() >= verts.size() * 4;

        char name[32];
        std::snprintf(name, sizeof(name), "/item_%02d.ply", i);
        const std::string path = (out_dir + String(name)).utf8().get_data();
        FILE *f = std::fopen(path.c_str(), "wb");
        if (!f) {
            UtilityFunctions::push_error("Cannot write ", String(path.c_str()));
            continue;
        }
        std::fprintf(f, "ply\nformat binary_little_endian 1.0\nelement vertex %d\n"
                        "property float x\nproperty float y\nproperty float z\n"
                        "property uchar red\nproperty uchar green\nproperty uchar blue\nproperty uchar material\n"
                        "element face %d\nproperty list uchar int vertex_indices\nend_header\n",
            static_cast<int>(verts.size()), static_cast<int>(inds.size() / 3));
        for (int v = 0; v < verts.size(); ++v) {
            const Vector3 p = verts[v];
            const float xyz[3] = {p.x, p.y, p.z};
            std::fwrite(xyz, sizeof(float), 3, f);
            const uint8_t zero[4] = {0, 255, 0, 0};
            const uint8_t *w0 = weights ? c0.ptr() + v * 4 : zero;
            const uint8_t *w1 = weights ? c1.ptr() + v * 4 : zero;
            Color c = sculpted || v >= cols.size() ? sculpt_colour(model.material, w0, w1) : cols[v];
            const uint8_t rgbm[4] = {static_cast<uint8_t>(std::lround(std::clamp(c.r, 0.0f, 1.0f) * 255.0f)),
                static_cast<uint8_t>(std::lround(std::clamp(c.g, 0.0f, 1.0f) * 255.0f)),
                static_cast<uint8_t>(std::lround(std::clamp(c.b, 0.0f, 1.0f) * 255.0f)), static_cast<uint8_t>(dominant(w0, w1))};
            std::fwrite(rgbm, 1, 4, f);
        }
        for (int t = 0; t + 2 < inds.size(); t += 3) {
            const uint8_t three = 3;
            const int32_t tri[3] = {inds[t], inds[t + 1], inds[t + 2]};
            std::fwrite(&three, 1, 1, f);
            std::fwrite(tri, sizeof(int32_t), 3, f);
        }
        std::fclose(f);
        ++written;
        if (boxes) {
            int x0 = 99, y0 = 99, x1 = -1, y1 = -1;
            const tftd::BigPicture &pic = _bigobs[i];
            for (int y = 0; y < tftd::BigPicture::HEIGHT; ++y) {
                for (int x = 0; x < tftd::BigPicture::WIDTH; ++x) {
                    if (pic.pixels[y * tftd::BigPicture::WIDTH + x].a == 0) continue;
                    x0 = std::min(x0, x), y0 = std::min(y0, y), x1 = std::max(x1, x), y1 = std::max(y1, y);
                }
            }
            if (x1 >= 0) std::fprintf(boxes, "%d %d %d %d %d\n", i, x0, y0, x1, y1);
        }
    }
    if (boxes) std::fclose(boxes);
    return written;
}

// ---------------------------------------------------------------------------------------------------------------
// The items of the battle.

bool TftdMapNode::load_items() {
    if (_item_types.empty() && !_tftd_root.empty()) {
        _item_types = tftd::load_item_types(_tftd_root + "/GEODATA/OBDATA.DAT", _tftd_root + "/GEODATA/ENGLISH2.DAT");
    }
    return !_item_types.empty();
}

bool TftdMapNode::ensure_bigobs() {
    if (!_bigobs.empty()) return true;
    try {
        _bigobs = tftd::load_bigobs(_tftd_root + "/UNITS/BIGOBS.PCK", _tftd_root + "/UNITS/BIGOBS.TAB", _palette);
    } catch (const std::exception &e) {
        UtilityFunctions::push_error("Item pictures: ", e.what());
    }
    return !_bigobs.empty();
}

int TftdMapNode::spawn_item(int type, const Vector3i &tile) {
    if (!load_items() || type < 0 || type >= static_cast<int>(_item_types.size())) return -1;
    const int id = new_item(type, nullptr, tftd::GROUND, 0, 0, tile);
    refresh_ground_items();
    return id;
}

int TftdMapNode::new_item(int type, TftdUnitNode *owner, int container, int x, int y, const Vector3i &tile) {
    tftd::Item it;
    it.type = type;
    it.owner = owner;
    it.container = container;
    it.x = x;
    it.y = y;
    it.tile = tile;
    if (type >= 0 && type < static_cast<int>(_item_types.size())) it.rounds = _item_types[type].rounds;
    _items.push_back(it);
    return static_cast<int>(_items.size()) - 1;
}

// What a unit carries into the battle: its weapon loaded, and for the aquanauts spare clips and a grenade on the belt.
void TftdMapNode::give_kit(TftdUnitNode *unit) {
    if (!unit || !load_items()) return;
    const tftd::UnitType *type = tftd::find_unit_type(unit->get_type_key().utf8().get_data());
    if (!type || !*type->item) return;
    if (type->faction == 0 && has_meta("craft_stock") && !_field.squad.empty()) {
        unit->set_uses_items(true);
        return;
    }
    if (type->faction == 1 && unit->has_meta("alien_kit")) {
        const Array kit = unit->get_meta("alien_kit");
        if (!kit.is_empty()) {
            unit->set_uses_items(true);
            const Vector3i tile = unit->get_grid_pos();
            int primary = -1;
            for (int i = 0; i < kit.size(); ++i) {
                const int id = kit[i];
                if (id < 0 || id >= int(_item_types.size())) continue;
                if (primary < 0) {
                    primary = new_item(id, unit, tftd::RIGHT_HAND, 0, 0, tile);
                } else if (_items[primary].clip < 0 && _item_types[_items[primary].type].takes(id)) {
                    const int clip = new_item(id, unit, -1, 0, 0, tile);
                    _items[primary].clip = clip;
                    _items[clip].loaded_in = primary;
                } else {
                    const int spare = new_item(id, unit, -1, 0, 0, tile);
                    bool packed = false;
                    for (int bag : {tftd::BACKPACK, tftd::BELT, tftd::LEFT_HAND}) {
                        for (const auto &cell : tftd::container_cells(bag)) {
                            if (!item_fits(unit, spare, bag, cell.x, cell.y)) continue;
                            set_item_place(spare, unit, bag, cell.x, cell.y, tile);
                            packed = true;
                            break;
                        }
                        if (packed) break;
                    }
                    if (!packed) set_item_place(spare, nullptr, tftd::GROUND, 0, 0, tile);
                }
            }
            sync_unit_weapon(unit);
            return;
        }
    }
    const std::string held = type->item;
    int weapon = -1, clip = -1;
    if (held == "gauss rifle") weapon = 17, clip = 48;
    else if (held == "sonic-blasta rifle") weapon = 36, clip = 37;
    // Standalone starter mission. OBDATA indices, with AP ammunition for the
    // two heavy weapons. place_unit has already appended this aquanaut.
    if (type->faction == 0 && has_meta("starter_triton") && bool(get_meta("starter_triton"))) {
        const size_t seat = _units.size();
        weapon = seat == 3 ? 4 : seat == 6 ? 8 : 2;
        clip = weapon + 1;
    }
    if (weapon < 0 || weapon >= static_cast<int>(_item_types.size())) return;
    unit->set_uses_items(true);
    const Vector3i at = unit->get_grid_pos();
    const int w = new_item(weapon, unit, tftd::RIGHT_HAND, 0, 0, at);
    const int c = new_item(clip, unit, -1, 0, 0, at);
    _items[w].clip = c;
    _items[c].loaded_in = w;
    if (type->faction == 0) {
        new_item(clip, unit, tftd::BELT, 0, 0, at);
        new_item(clip, unit, tftd::BELT, 1, 0, at);
        new_item(19, unit, tftd::BELT, 2, 0, at); // Magna Blast Grenade
    } else {
        new_item(clip, unit, tftd::BACKPACK, 0, 0, at);
    }
    sync_unit_weapon(unit);
}

int TftdMapNode::weapon_item(const TftdUnitNode *unit) const {
    int fallback = -1;
    for (const int hand : {tftd::RIGHT_HAND, tftd::LEFT_HAND}) {
        const int i = item_at(unit, hand, 0, 0);
        if (i < 0) continue;
        const tftd::ItemType &t = _item_types[_items[i].type];
        if (t.firearm || t.melee || t.guided) return i;
    }
    return fallback;
}

// The item covering a cell of a container (a hand has one place, which its item fills whatever its size).
int TftdMapNode::item_at(const TftdUnitNode *unit, int container, int x, int y, int ignore) const {
    for (int i = 0; i < static_cast<int>(_items.size()); ++i) {
        const tftd::Item &it = _items[i];
        if (i == ignore || it.type < 0 || it.owner != unit || it.container != container || it.loaded_in >= 0) continue;
        if (tftd::is_hand(container)) return i;
        const tftd::ItemType &t = _item_types[it.type];
        if (x >= it.x && x < it.x + t.width && y >= it.y && y < it.y + t.height) return i;
    }
    return -1;
}

bool TftdMapNode::item_fits(const TftdUnitNode *unit, int item, int container, int x, int y) const {
    if (container == tftd::GROUND) return true;
    if (tftd::is_hand(container)) return item_at(unit, container, 0, 0, item) < 0;
    const auto &cells = tftd::container_cells(container);
    const tftd::ItemType &t = _item_types[_items[item].type];
    for (int dy = 0; dy < t.height; ++dy) {
        for (int dx = 0; dx < t.width; ++dx) {
            const Vector2i c(x + dx, y + dy);
            if (std::find(cells.begin(), cells.end(), c) == cells.end()) return false;
            if (item_at(unit, container, c.x, c.y, item) >= 0) return false;
        }
    }
    return true;
}

// Puts an item somewhere; a loaded clip goes along with its weapon.
void TftdMapNode::set_item_place(int item, TftdUnitNode *owner, int container, int x, int y, const Vector3i &tile) {
    tftd::Item &it = _items[item];
    it.owner = owner;
    it.container = container;
    it.x = x;
    it.y = y;
    it.tile = tile;
    if (it.clip >= 0) {
        _items[it.clip].owner = owner;
        _items[it.clip].tile = tile;
    }
}

// The shots of a weapon with a clip in it, from OBDATA. The gauss rifle, the sonic-blasta and the gas cannon keep the
// values the battle had before items (the same numbers, and their sounds and pictures).
const tftd::WeaponType *TftdMapNode::item_weapon(int weapon, int ammo) {
    const int key = weapon * 256 + (ammo < 0 ? 255 : ammo);
    const auto found = _item_weapon_of.find(key);
    if (found != _item_weapon_of.end()) return found->second;
    const tftd::ItemType &w = _item_types[weapon];
    const char *known = weapon == 17 ? "gauss rifle" : weapon == 36 ? "sonic-blasta rifle" : weapon == 4 ? "gas cannon"
        : w.guided ? "displacer torpedo" : nullptr;
    tftd::WeaponType made{};
    if (const tftd::WeaponType *base = known ? tftd::find_weapon_type(known) : nullptr) made = *base;
    const bool has_ammo = ammo >= 0 && ammo < static_cast<int>(_item_types.size());
    const tftd::ItemType *a = has_ammo ? &_item_types[ammo] : nullptr;
    const tftd::DamageType dmg = a ? a->damage : w.damage;
    if (!known) {
        made.power = w.melee ? w.melee_power : a ? a->power : w.power;
        made.snap_accuracy = w.melee ? w.melee_accuracy : w.accuracy_snap;
        made.snap_tu_pct = w.melee ? w.melee_tu : w.tu_snap;
        made.aimed_accuracy = w.melee ? w.melee_accuracy : w.accuracy_aimed;
        made.aimed_tu_pct = w.melee ? w.melee_tu : w.tu_aimed;
        made.melee = w.melee && !w.firearm;
        switch (dmg) {
            case tftd::DamageType::Gauss: made.shot = tftd::Shot::Gauss, made.fire_sound = 34, made.hit_sound = 31; break;
            case tftd::DamageType::Sonic:
            case tftd::DamageType::Stun: made.shot = tftd::Shot::Sonic, made.fire_sound = 36, made.hit_sound = 31; break;
            case tftd::DamageType::Melee: made.shot = tftd::Shot::Claw, made.fire_sound = 16; break;
            default: made.shot = tftd::Shot::Harpoon, made.fire_sound = 24, made.hit_sound = 21; break;
        }
        if (!made.melee && (dmg == tftd::DamageType::HE || dmg == tftd::DamageType::Phosphor) && weapon == 12) {
            made.shot = tftd::Shot::Torpedo, made.fire_sound = 26, made.hit_sound = 29;
        }
    } else if (a) {
        made.power = a->power; // the clip's (the same as the table's for the clips these weapons came with)
    }
    if (dmg != tftd::DamageType::None) made.damage_type = static_cast<int>(dmg);
    if (!made.melee && (dmg == tftd::DamageType::HE || dmg == tftd::DamageType::Phosphor)) {
        made.blast_radius = made.power / (dmg == tftd::DamageType::HE ? 20 : 30); // shells, bolts and torpedoes burst
    }
    // OBDATA 42/43: Thermal Shok detonates on the impact tile, including
    // misses. The tazer uses the same damage class but is a contact attack.
    if (weapon == 42 && ammo == 43 && dmg == tftd::DamageType::Stun)
        made.blast_radius = made.power / 20;
    // Tactical sound numbers, before the depth-specific SAMPLE.CAT translation.
    // A projectile's damage class alone cannot identify the firing mechanism.
    switch (weapon) {
        case 0: made.fire_sound = 20; break; // dart pistol
        case 2: made.fire_sound = 19; break; // jet harpoon
        case 4: made.fire_sound = 24; break; // gas cannon
        case 8: case 12: made.fire_sound = 23; break; // hydro-jet and torpedo launcher
        case 16: made.fire_sound = 35; break;
        case 17: made.fire_sound = 34; break;
        case 18: made.fire_sound = 33; break;
        case 34: made.fire_sound = 37; break;
        case 36: made.fire_sound = 36; break;
        case 38: made.fire_sound = 38; break;
        case 40: made.fire_sound = 26; break;
        case 42: made.fire_sound = 41; break;
    }
    if (ammo == 3) made.hit_sound = 16;
    if (ammo == 1 || ammo == 5 || ammo == 9) made.hit_sound = 21;
    if (made.blast_radius > 0) made.hit_sound = 29;
    _item_weapon_names.push_back(w.name);
    made.key = _item_weapon_names.back().c_str();
    if (known && std::string(known) != "displacer torpedo") made.key = known;
    _item_weapons.push_back(made);
    _item_weapon_of[key] = &_item_weapons.back();
    return &_item_weapons.back();
}

// The unit fights with what it has in hand, and holds its model.
void TftdMapNode::sync_unit_weapon(TftdUnitNode *unit) {
    if (!unit || !unit->uses_items()) return;
    const int w = weapon_item(unit);
    if (w < 0) {
        unit->set_weapon_type(tftd::find_weapon_type("unarmed"));
    } else {
        const int clip = _items[w].clip;
        unit->set_weapon_type(item_weapon(_items[w].type, clip >= 0 ? _items[clip].type : -1));
    }
    if (!unit->is_alive() || !ensure_bigobs()) return;
    using Carry = TftdUnitNode::Carry;
    const tftd::ItemModel *models[2] = {};
    Carry poses[2] = {};
    int active = -1;
    for (int side = 0; side < 2; ++side) {
        const int id = item_at(unit, side ? tftd::RIGHT_HAND : tftd::LEFT_HAND, 0, 0);
        if (id < 0) continue;
        const auto &t = _item_types[_items[id].type];
        if (id == w) active = side;
        models[side] = &tftd::get_cached_item_model(t.bigobs, _bigobs, t.two_handed);
        if (t.grenade) poses[side] = Carry::Grenade;
        else if (t.melee) poses[side] = Carry::Blade;
        else if (t.firearm || t.guided) poses[side] = t.two_handed ? Carry::LongGun : Carry::Pistol;
        else switch (_items[id].type) {
            case 23: case 46: poses[side] = Carry::Scanner; break;
            case 24: poses[side] = Carry::Kit; break;
            case 27: poses[side] = Carry::Flare; break;
            default: poses[side] = Carry::Other; break;
        }
    }
    unit->set_inventory_hands(models[0], poses[0], models[1], poses[1], active);
}

// A shot takes a round from the clip; an empty clip is thrown away, as in the game.
void TftdMapNode::use_round(TftdUnitNode *unit) {
    if (unit && unit->has_meta("sws_ammo")) {
        unit->set_meta("sws_ammo", std::max(0, int(unit->get_meta("sws_ammo")) - 1));
        return;
    }
    if (!unit || !unit->uses_items()) return;
    const int w = weapon_item(unit);
    if (w < 0 || _items[w].clip < 0) return;
    tftd::Item &clip = _items[_items[w].clip];
    if (--clip.rounds > 0) return;
    clip.type = -1;
    clip.loaded_in = -1;
    _items[w].clip = -1;
}

// Loads a clip the unit carries into the weapon in its hand (the aliens do so at the start of their turn).
bool TftdMapNode::reload(TftdUnitNode *unit, bool pay) {
    const int w = weapon_item(unit);
    if (w < 0 || _items[w].clip >= 0) return false;
    const tftd::ItemType &wt = _item_types[_items[w].type];
    if (!wt.needs_ammo() || (pay && unit->get_tu() < tftd::LOAD_TU)) return false;
    for (int i = 0; i < static_cast<int>(_items.size()); ++i) {
        tftd::Item &it = _items[i];
        if (it.type < 0 || it.owner != unit || it.loaded_in >= 0 || !wt.takes(it.type)) continue;
        if (pay) unit->spend_tu(tftd::LOAD_TU);
        it.loaded_in = w;
        it.container = -1;
        _items[w].clip = i;
        sync_unit_weapon(unit);
        return true;
    }
    return false;
}

bool TftdMapNode::unit_reload(TftdUnitNode *unit) {
    return unit && unit->uses_items() && reload(unit, true);
}

static int corpse_type(TftdUnitNode *unit) {
    static const std::pair<const char *, int> BODIES[] = {{"TDXCOM_0", 31}, {"TDXCOM_0F", 31}, {"TDXCOM_1", 32}, {"TDXCOM_1F", 32},
        {"TDXCOM_2", 33}, {"TDXCOM_2F", 33}, {"AQUA", 50}, {"GILLMAN", 51}, {"LOBSTER", 52}, {"TASOTH", 53}, {"TASOTHS", 53},
        {"CALCIN", 54}, {"DEEPONE", 55}, {"BIODRON", 56}, {"TENTAC", 57}, {"CIVIL_1", 78}, {"CIVIL_2", 79}};
    const std::string key = unit->get_type_key().utf8().get_data();
    for (const auto &[k, body] : BODIES) if (key == k) return body;
    return -1;
}

// The dead drop what they carry where they fall, and their body lies there too.
void TftdMapNode::_on_unit_died(TftdUnitNode *unit) {
    // Revoke vision immediately, before the death animation finishes.
    if (unit && unit->get_faction() == 0) {
        for (size_t i = 0; i < _alien_sight.size() && i < _units.size(); ++i) {
            if (_units[i]->get_faction() == 1 && _alien_sight[i].in_view) _alien_sight[i].last_round = 0;
        }
        update_visibility();
    }
    if (!unit || _item_types.empty()) return;
    const Vector3i at = unit->get_grid_pos();
    for (int i = 0; i < static_cast<int>(_items.size()); ++i) {
        tftd::Item &it = _items[i];
        if (it.type < 0 || it.owner != unit || it.loaded_in >= 0) continue;
        set_item_place(i, nullptr, tftd::GROUND, 0, 0, at);
    }
    if (unit->has_meta("captured")) return;
    const int body = corpse_type(unit);
    if (body >= 0 && body < int(_item_types.size())) {
        const int id = new_item(body, nullptr, tftd::GROUND, 0, 0, landing_tile(at));
        unit->set_meta("corpse_item", id);
    }
}

Dictionary TftdMapNode::item_info(int item) const {
    Dictionary d;
    const tftd::Item &it = _items[item];
    if (it.type == 24) d["doses"] = it.doses;
    d["id"] = item;
    d["type"] = it.type;
    d["container"] = it.container;
    d["x"] = it.x;
    d["y"] = it.y;
    d["rounds"] = it.rounds;
    d["clip_type"] = it.clip >= 0 ? _items[it.clip].type : -1;
    d["clip_rounds"] = it.clip >= 0 ? _items[it.clip].rounds : 0;
    d["fuse"] = it.fuse;
    return d;
}

Array TftdMapNode::get_item_types() const {
    Array out;
    for (const tftd::ItemType &t : _item_types) {
        Dictionary d;
        d["name"] = String(t.name.c_str());
        d["bigobs"] = t.bigobs;
        d["width"] = t.width;
        d["height"] = t.height;
        d["weight"] = t.weight;
        d["rounds"] = t.rounds;
        d["power"] = t.power;
        d["clip"] = t.clip;
        d["firearm"] = t.firearm;
        d["melee"] = t.melee;
        d["damage"] = static_cast<int>(t.melee ? t.melee_damage : t.damage); // 5: stuns
        d["two_handed"] = t.two_handed;
        d["corpse"] = t.corpse;
        d["grenade"] = t.grenade;
        Array ammo;
        for (const int a : t.ammo) {
            if (a >= 0) ammo.push_back(a);
        }
        d["ammo"] = ammo;
        out.push_back(d);
    }
    return out;
}

Array TftdMapNode::get_unit_items(TftdUnitNode *unit) const {
    Array out;
    for (int i = 0; i < static_cast<int>(_items.size()); ++i) {
        const tftd::Item &it = _items[i];
        if (it.type >= 0 && unit && it.owner == unit && it.loaded_in < 0) out.push_back(item_info(i));
    }
    return out;
}

// Count remaining items once, including loaded ammunition through its weapon.
// A single sweep avoids scanning the entire inventory for every map square.
Dictionary TftdMapNode::recovery_inventory() const {
    Dictionary out, parts;
    Array items;
    for (int i = 0; i < int(_items.size()); ++i) {
        const auto &it = _items[i];
        if (it.type < 0 || it.loaded_in >= 0) continue;
        const auto *owner = static_cast<TftdUnitNode *>(it.owner);
        // Stunned aliens keep their inventory until revival. On a secured
        // battlefield recover it once, including the weapon's loaded magazine.
        if (owner && owner->get_faction()!=0 && !owner->has_meta("captured")) continue;
        if (!it.owner && it.container != tftd::GROUND) continue;
        items.push_back(item_info(i));
    }
    for (const auto &t : _map_data.tiles) {
        for (const uint16_t id : {t.floor, t.west_wall, t.north_wall, t.object}) {
            if (!id || id >= _mcd_table.size()) continue;
            const int kind = _mcd_table[id].rec.special;
            if (kind >= 2 && kind <= 11) parts[kind] = int(parts.get(kind, 0)) + 1;
        }
    }
    out["items"] = items;
    out["parts"] = parts;
    return out;
}

Array TftdMapNode::get_ground_items(const Vector3i &tile) const {
    Array out;
    const bool preparing = has_meta("equipment_pool");
    const Dictionary pool = get_meta("equipment_pool", Dictionary());
    for (int i = 0; i < static_cast<int>(_items.size()); ++i) {
        const tftd::Item &it = _items[i];
        if (it.type >= 0 && !it.owner && it.loaded_in < 0 && (preparing ? pool.has(i) : it.tile == tile)) out.push_back(item_info(i));
    }
    return out;
}

int TftdMapNode::get_move_cost(int from, int to) const {
    return tftd::move_cost(from, to);
}

// The inventory's sounds are heard where the camera is (the game pans them by the pointer, about the middle).
static int inventory_sound(TftdMapNode *map, TftdUnitNode *unit, int sound) {
    Vector3 at = unit->get_global_position();
    if (Viewport *vp = map->get_viewport()) {
        if (Camera3D *cam = vp->get_camera_3d()) at = cam->get_global_position();
    }
    return map->play_sound(sound, at);
}

// Moves an item of the unit, or from the ground under it, as the game's inventory does. A clip dropped on the weapon
// in a hand loads it. Answers ok, and what went wrong ("message"), and the time units it took ("tu").
Dictionary TftdMapNode::inventory_move(TftdUnitNode *unit, int item, int container, int x, int y) {
    Dictionary res;
    res["ok"] = false;
    res["tu"] = 0;
    res["message"] = "";
    if (!unit || !unit->is_conscious() || item < 0 || item >= static_cast<int>(_items.size()) || container == 1 ||
        container < 0 || container >= tftd::CONTAINERS) return res;
    tftd::Item &it = _items[item];
    const Vector3i at = unit->get_grid_pos();
    const bool mine = it.owner == unit;
    const bool preparing = has_meta("equipment_pool");
    Dictionary pool = get_meta("equipment_pool", Dictionary());
    if (preparing && (unit->get_faction() != 0 || unit->get_size() != 1)) return res;
    if (it.type < 0 || it.loaded_in >= 0 || (!mine && (it.owner || (preparing ? !pool.has(item) : it.tile != at)))) return res;
    const tftd::ItemType &t = _item_types[it.type];
    const int from = mine ? it.container : tftd::GROUND;
    auto spend = [&](int tu) {
        if (preparing) tu = 0;
        if (unit->get_tu() < tu) {
            res["message"] = "Not Enough Time Units!";
            return false;
        }
        unit->spend_tu(tu);
        res["tu"] = tu;
        res["ok"] = true;
        return true;
    };
    // A clip onto the weapon in a hand.
    if (tftd::is_hand(container)) {
        const int there = item_at(unit, container, 0, 0, item);
        if (there >= 0) {
            const tftd::ItemType &wt = _item_types[_items[there].type];
            if (!t.clip || !wt.takes(it.type)) {
                res["message"] = t.clip ? "Wrong Ammunition for this Weapon!" : "No room there";
                return res;
            }
            if (_items[there].clip >= 0) {
                res["message"] = "Weapon already loaded";
                return res;
            }
            if (!spend(tftd::LOAD_TU)) return res;
            set_item_place(item, unit, -1, 0, 0, at);
            it.loaded_in = there;
            _items[there].clip = item;
            sync_unit_weapon(unit);
            res["sound"] = inventory_sound(this, unit, tftd::ITEM_LOAD_SOUND);
            return res;
        }
    }
    if (!item_fits(unit, item, container, x, y)) {
        res["message"] = "No room there";
        return res;
    }
    if (!spend(from == container ? 0 : tftd::move_cost(from, container))) return res;
    if (container == tftd::GROUND) {
        if (preparing) pool[item] = true;
        const Vector3i pile = preparing && !_field.squad.empty() ? _field.squad.front() : at;
        set_item_place(item, nullptr, tftd::GROUND, 0, 0, pile);
    }
    else set_item_place(item, unit, container, x, y, at);
    sync_unit_weapon(unit);
    if (from == tftd::GROUND || container == tftd::GROUND) refresh_ground_items();
    res["sound"] = inventory_sound(this, unit, tftd::ITEM_MOVE_SOUND);
    return res;
}

// Deployment only. Like OpenXcom InventoryState, move actual items through
// the shared pile. A layout never supplies ammunition or creates an item.
Array TftdMapNode::apply_equipment_layouts(const Array &crew, const Array &layouts) {
    Array missing;
    if (!has_meta("equipment_pool") || crew.size() != layouts.size()) return missing;
    Dictionary pool = get_meta("equipment_pool");
    std::vector<TftdUnitNode *> targets;
    for (int n = 0; n < crew.size(); ++n) {
        TftdUnitNode *u = Object::cast_to<TftdUnitNode>(static_cast<Object *>(crew[n]));
        if (!u || unit_index(u) < 0 || !u->is_alive() || u->get_faction() != 0 || u->get_size() != 1 ||
            std::find(targets.begin(), targets.end(), u) != targets.end() || layouts[n].get_type() != Variant::ARRAY)
            return Array();
        targets.push_back(u);
    }
    auto put_down = [&](int i, const Vector3i &at) {
        pool[i] = true;
        set_item_place(i, nullptr, tftd::GROUND, 0, 0, at);
    };
    // Pool all participating kits first. Other soldiers and fixed mounts
    // are never donors, even when a requested weapon is unavailable.
    for (int i = 0; i < int(_items.size()); ++i) {
        const auto &it = _items[i];
        if (it.type < 0 || !it.owner || it.loaded_in >= 0) continue;
        auto *u = static_cast<TftdUnitNode *>(it.owner);
        if (std::find(targets.begin(), targets.end(), u) != targets.end())
            put_down(i, _field.squad.empty() ? u->get_grid_pos() : _field.squad.front());
    }
    auto available = [&](int i) {
        const auto &it = _items[i];
        return it.type >= 0 && !it.owner && it.loaded_in < 0 && pool.has(i);
    };
    for (int n = 0; n < int(targets.size()); ++n) {
        auto *u = targets[n];
        const Array plan = layouts[n];
        Array shortfall;
        for (int j = 0; j < plan.size(); ++j) {
            const Dictionary row = plan[j];
            const int type = row.get("type", -1), slot = row.get("container", -1);
            const int x = row.get("x", 0), y = row.get("y", 0), ammo = row.get("clip_type", -1);
            if (type < 0 || type >= int(_item_types.size()) || slot < 2 || slot >= tftd::CONTAINERS ||
                x < 0 || y < 0 || x > 3 || y > 2 || ammo < -1 || ammo >= int(_item_types.size()) ||
                (ammo >= 0 && !_item_types[type].takes(ammo))) continue;
            int item = -1, clip = -1, best = -1;
            for (int i = 0; i < int(_items.size()); ++i) {
                const auto &it = _items[i];
                if ((it.type != type && it.type != ammo) || !available(i)) continue;
                if (it.type == ammo) {
                    if (clip < 0 || it.rounds > _items[clip].rounds) clip = i;
                    continue;
                }
                const int loaded = it.clip < 0 ? -1 : _items[it.clip].type;
                const int score = loaded == ammo ? 2 : loaded < 0 ? 1 : 0;
                if (score > best) { best = score; item = i; }
            }
            if (item < 0 || !item_fits(u, item, slot, x, y)) {
                shortfall.push_back(type);
                continue;
            }
            auto &it = _items[item];
            if (best != 2) {
                if (ammo >= 0 && clip < 0) {
                    shortfall.push_back(ammo);
                    continue;
                }
                if (it.clip >= 0) {
                    _items[it.clip].loaded_in = -1;
                    put_down(it.clip, it.tile);
                }
                it.clip = clip;
                if (clip >= 0) {
                    _items[clip].loaded_in = item;
                    set_item_place(clip, u, -1, 0, 0, u->get_grid_pos());
                }
            }
            if (_item_types[type].grenade) it.fuse = std::clamp(int(row.get("fuse", -1)), -1, 23);
            set_item_place(item, u, slot, x, y, u->get_grid_pos());
        }
        sync_unit_weapon(u);
        missing.push_back(shortfall);
    }
    refresh_ground_items();
    return missing;
}

// Takes the clip out of a weapon: the weapon to the right hand, the clip to the left, both of which must be free.
Dictionary TftdMapNode::inventory_unload(TftdUnitNode *unit, int item) {
    Dictionary res;
    res["ok"] = false;
    res["message"] = "";
    if (!unit || item < 0 || item >= static_cast<int>(_items.size())) return res;
    tftd::Item &w = _items[item];
    if (w.type < 0 || w.clip < 0 || w.owner != unit) return res;
    if (item_at(unit, tftd::RIGHT_HAND, 0, 0, item) >= 0 || item_at(unit, tftd::LEFT_HAND, 0, 0, item) >= 0) {
        res["message"] = "Both hands must be empty";
        return res;
    }
    const bool preparing = has_meta("equipment_pool");
    if (preparing && (unit->get_faction() != 0 || unit->get_size() != 1)) return res;
    if (!preparing && unit->get_tu() < tftd::UNLOAD_TU) {
        res["message"] = "Not Enough Time Units!";
        return res;
    }
    if (!preparing) unit->spend_tu(tftd::UNLOAD_TU);
    const int clip = w.clip;
    w.clip = -1;
    set_item_place(item, unit, tftd::RIGHT_HAND, 0, 0, unit->get_grid_pos());
    _items[clip].loaded_in = -1;
    set_item_place(clip, unit, tftd::LEFT_HAND, 0, 0, unit->get_grid_pos());
    sync_unit_weapon(unit);
    res["ok"] = true;
    return res;
}

// ---------------------------------------------------------------------------------------------------------------
// Items lying on the map, grenades.

// On each tile the item that matters most (the game's draw priority), lying on its side, turned at random; not the
// bodies, which lie there themselves, and nothing where somebody is still falling.
void TftdMapNode::refresh_ground_items() {
    for (auto &[tile, node] : _ground_item_nodes) {
        if (node) node->queue_free();
    }
    _ground_item_nodes.clear();
    if (_item_types.empty() || _level_roots.empty()) return;
    // Inventory slots keep stable indices, even after a clip or grenade is consumed.
    // A linked corpse uses the original pose rather than a second ground mesh.
    std::vector<bool> linked(_items.size(), false);
    for (auto *u : _units) {
        if (u->is_alive() || u->has_meta("captured") || u->has_vanished()) continue;
        const int id = int(u->get_meta("corpse_item", -1));
        if (id >= 0 && id < int(_items.size())) linked[id] = true;
    }
    for (auto *u : _units) {
        if (u->is_alive() || u->is_dying() || u->has_meta("captured") || u->has_vanished()) continue;
        int id = int(u->get_meta("corpse_item", -1));
        if (id < 0 && u->has_meta("legacy_corpse")) {
            // Pre-link saves: prefer an exact match, then a moved body of the same type.
            const int type = corpse_type(u);
            u->remove_meta("legacy_corpse");
            if (type < 0) continue;
            for (int i = 0; i < int(_items.size()); ++i) {
                if (linked[i] || _items[i].type != type) continue;
                id = i;
                if (!_items[i].owner && _items[i].tile == u->get_grid_pos()) break;
            }
            if (id < 0) continue;
            linked[id] = true;
            u->set_meta("corpse_item", id);
        }
        if (id < 0 || id >= int(_items.size())) continue;
        const auto &body = _items[id];
        const bool down = body.type >= 0 && !body.owner && body.container == tftd::GROUND &&
                body.tile.z >= 0 && body.tile.z < int(_level_roots.size());
        if (down && body.tile != u->get_grid_pos()) {
            u->set_grid_pos(body.tile);
            show_place(u);
        }
        u->set_meta("corpse_carried", !down);
        u->set_visible(down && get_tile_fog(body.tile) != 0);
    }
    if (!ensure_bigobs()) return;
    std::unordered_map<Vector3i, int, tftd::Vec3iHash> top;
    for (int i = 0; i < static_cast<int>(_items.size()); ++i) {
        const tftd::Item &it = _items[i];
        if (it.type < 0 || it.owner || it.loaded_in >= 0) continue;
        const tftd::ItemType &t = _item_types[it.type];
        if (linked[i] || it.tile.z < 0 || it.tile.z >= static_cast<int>(_level_roots.size())) continue;
        auto found = top.find(it.tile);
        if (found == top.end() || _item_types[_items[found->second].type].priority < t.priority) top[it.tile] = i;
    }
    for (const auto &[tile, i] : top) {
        bool falling = false;
        for (const TftdUnitNode *u : _units) falling |= u->is_dying() && u->covers(tile);
        if (falling) continue;
        const tftd::ItemType &t = _item_types[_items[i].type];
        const tftd::ItemModel &model = tftd::get_cached_item_model(t.bigobs, _bigobs, t.two_handed);
        if (model.near_mesh.is_null()) continue;
        auto *mi = memnew(MeshInstance3D);
        mi->set_mesh(model.near_mesh);
        if (model.material.is_valid()) mi->set_material_override(model.material);
        const uint32_t h = static_cast<uint32_t>(tile.x * 73856093) ^ static_cast<uint32_t>(tile.y * 19349663) ^ static_cast<uint32_t>(tile.z * 83492791);
        const float yaw = static_cast<float>(h % 628u) / 100.0f;
        const Basis lying = Basis(Vector3(0, 1, 0), yaw) * Basis(Vector3(0, 0, 1), 1.5707963f); // thickness up
        Transform3D xf(lying, unit_world_pos(tile) + Vector3(0.0f, 0.04f, 0.0f));
        // Centred on the tile: the model's middle, not its grip.
        const AABB box = model.near_mesh->get_aabb();
        xf.origin -= lying.xform(box.get_center()) - Vector3(0.0f, lying.xform(box.get_center()).y, 0.0f);
        xf.origin.y += box.size.x * 0.5f;
        mi->set_transform(xf);
        _level_roots[tile.z]->add_child(mi);
        _ground_item_nodes[tile] = mi;
    }
    show_ground_items();
}

void TftdMapNode::show_ground_items() {
    for (auto *u : _units) {
        if (u->has_meta("corpse_item") && !u->is_dying() && !u->has_vanished()) {
            u->set_visible(!bool(u->get_meta("corpse_carried", false)) && get_tile_fog(u->get_grid_pos()) != 0);
        }
    }
    for (auto &[tile, node] : _ground_item_nodes) {
        if (node) node->set_visible(get_tile_fog(tile) != 0);
    }
}

Vector3i TftdMapNode::landing_tile(Vector3i t) const {
    t.x = std::clamp(t.x, 0, _map_data.cols - 1);
    t.y = std::clamp(t.y, 0, _map_data.rows - 1);
    t.z = std::clamp(t.z, 0, _map_data.levels - 1);
    const tftd::Pathfinder pf(_map_data, _mcd_table);
    while (t.z > 0 && !pf.has_support(t)) --t.z; // it sinks to the floor
    return t;
}

int TftdMapNode::get_throw_range(TftdUnitNode *unit, int item, const Vector3i &target) const {
    if (!unit || item < 0 || item >= static_cast<int>(_items.size()) || _items[item].type < 0) return 0;
    const tftd::UnitType *type = tftd::find_unit_type(unit->get_type_key().utf8().get_data());
    const int strength = type && type->strength > 0 ? type->strength : 35; // aquanauts have none in the table yet
    const int reach = std::clamp((strength + 20) / std::max(1, _item_types[_items[item].type].weight), 1, 20);
    if (_depth > 0 || target.x < 0) return reach;
    // In air calibrate v^2/g to the strength/weight range on a level floor.
    // The envelope at height h is x^2 <= (v^2/g)^2 - 2*h*v^2/g.
    const float hand = .08f * unit->get_stand_height();
    const float speed_length = std::hypot(reach * 2.f, hand) - hand;
    const float rise = unit_world_pos(landing_tile(target)).y - unit_world_pos(unit->get_grid_pos()).y - hand;
    const float square = speed_length * (speed_length - 2.f * rise);
    return square < 0 ? -1 : int(std::round(std::sqrt(square) * .5f));
}

Dictionary TftdMapNode::prime_item(TftdUnitNode *unit, int item, int turns) {
    Dictionary res;
    res["ok"] = false;
    res["message"] = "";
    if (!unit || !unit->is_conscious() || unit->get_faction() != _active_faction || any_unit_moving() ||
        turns < 0 || turns > 23 || item < 0 || item >= static_cast<int>(_items.size())) return res;
    tftd::Item &it = _items[item];
    if (it.type < 0 || it.owner != unit || !tftd::is_hand(it.container) || it.fuse >= 0) return res;
    const tftd::ItemType &t = _item_types[it.type];
    if (t.grenade <= 0) return res;
    const int cost = unit->get_max_tu() * tftd::PRIME_TU_PCT / 100;
    if (unit->get_tu() < cost) {
        res["message"] = "Not Enough Time Units!";
        return res;
    }
    unit->spend_tu(cost);
    it.fuse = t.grenade == 2 ? 0 : turns; // a proximity grenade is armed; it goes off when it is passed
    res["ok"] = true;
    return res;
}

// Throws what is in a hand toward a tile within reach; it may go astray, and lands on the floor where it comes down.
Dictionary TftdMapNode::throw_item(TftdUnitNode *unit, int item, const Vector3i &target) {
    Dictionary res;
    res["ok"] = false;
    res["message"] = "";
    if (!unit || !unit->is_conscious() || any_unit_moving() || unit->get_faction() != _active_faction || item < 0 ||
        item >= static_cast<int>(_items.size())) return res;
    tftd::Item &it = _items[item];
    if (it.type < 0 || it.owner != unit || !tftd::is_hand(it.container)) return res;
    const Vector3i from = unit->get_grid_pos();
    const float far = Vector2(target.x - from.x, target.y - from.y).length();
    if (far > get_throw_range(unit, item, target) + 0.5f) {
        res["message"] = "Out of range";
        return res;
    }
    const int cost = unit->get_max_tu() * tftd::THROW_TU_PCT / 100;
    if (unit->get_tu() < cost) {
        res["message"] = "Not Enough Time Units!";
        return res;
    }
    unit->spend_tu(cost);
    unit->set_facing(facing_to(from, target));
    Vector3i lands = target;
    const Dictionary stats = unit->get_meta("campaign_stats", Dictionary());
    if (unit->has_meta("soldier_id")) {
        Dictionary record = unit->get_meta("career", Dictionary());
        record["throwing"] = int(record.get("throwing", 0)) + 1;
        if (_item_types[it.type].grenade) {
            for (auto *other : _units) if (other->has_meta("career")) {
                Dictionary prior = other->get_meta("career");
                prior.erase(item);
            }
            record[item] = true;
        }
        unit->set_meta("career", record);
    }
    if (roll(0, 99) >= int(stats.get("throwing", unit->get_firing_accuracy()))) { // astray, the more the farther
        const int spread = 1 + static_cast<int>(far / 4.0f);
        lands.x += roll(-spread, spread);
        lands.y += roll(-spread, spread);
    }
    lands = landing_tile(lands);
    unit->set_meta("throw_from_left", it.container == tftd::LEFT_HAND);
    set_item_place(item, nullptr, tftd::GROUND, 0, 0, lands);
    sync_unit_weapon(unit);
    res["ok"] = true;
    res["type"] = it.type;
    res["tile"] = lands;
    res["from"] = unit->get_global_position() + Vector3(0.0f, unit->get_stand_height() * 0.1f * 0.8f, 0.0f); // voxels: 24 to a level of 2.4
    res["to"] = unit_world_pos(lands) + Vector3(0.0f, 0.05f, 0.0f);
    res["underwater"] = _depth > 0;
    if (unit->get_faction() == 1) {
        auto *defender = unit_at(target);
        if (defender && defender->get_faction() == 0) {
            res["defended_tile"] = target;
            res["shooter_seen"] = unit->is_visible();
        }
    }
    const bool animated = has_connections("item_thrown");
    emit_signal("item_thrown", unit, res); // the animation refreshes the floor on landing
    if (!animated) refresh_ground_items();
    return res;
}

// Only an armed item on the floor can detonate.
void TftdMapNode::grenade_goes_off(int item) {
    tftd::Item &it = _items[item];
    if (it.type < 0 || it.owner || it.container != tftd::GROUND || it.fuse != 0) return;
    const tftd::ItemType &t = _item_types[it.type];
    const Vector3i center = it.tile;
    tftd::WeaponType blast{};
    blast.key = "grenade";
    blast.power = t.power;
    blast.damage_type = t.damage == tftd::DamageType::None ? 2 : static_cast<int>(t.damage);
    blast.blast_radius = t.power / (blast.damage_type == 1 ? 30 : 20); // the game's radius (docs/original_terrain_damage.md)
    blast.shot = tftd::Shot::Torpedo;
    it.type = -1; // consume before resolving casualties
    it.owner = nullptr;
    Dictionary res;
    res["center"] = center;
    res["world"] = unit_world_pos(center);
    TftdUnitNode *thrower = nullptr;
    for (auto *person : _units) if (person->has_meta("career")) {
        Dictionary record = person->get_meta("career");
        if (record.has(item)) {
            thrower = person;
            record.erase(item);
            break;
        }
    }
    if (thrower) thrower->set_meta("grenade_blast", true);
    // DOS stores a low-power HE record for dye. TFTD items.rul
    // explicitly replaces it with radius-five non-destructive smoke.
    if (t.grenade == 3) blasts({{center,60,0}},5,9,thrower,0.f,res);
    else explode(center, blast, thrower, 0.0f, res);
    if (thrower) thrower->remove_meta("grenade_blast");
    update_visibility();
    refresh_ground_items();
    emit_signal("item_exploded", res);
}

// OpenXcom BattlescapeGame::endTurn: resolve hot floor items before ticking
// positive fuses, once per side. A blast can drop another live grenade.
void TftdMapNode::grenades_at_turn_end() {
    for (;;) {
        int next = -1;
        for (int i = 0; i < static_cast<int>(_items.size()); ++i) {
            const auto &it = _items[i];
            if (it.type < 0 || it.owner || it.container != tftd::GROUND || it.fuse != 0) continue;
            const int kind = _item_types[it.type].grenade;
            if (kind && kind != 2) {
                next = i;
                break;
            }
        }
        if (next < 0) break;
        grenade_goes_off(next);
    }
    for (auto &it : _items)
        if (it.type >= 0 && it.fuse > 0 && _item_types[it.type].grenade) --it.fuse;
}

// One trigger per step, including the far corners of a large unit.
void TftdMapNode::proximity_check(TftdUnitNode *unit, const Vector3i &tile) {
    const int size = unit->get_size();
    for (int i = 0; i < static_cast<int>(_items.size()); ++i) {
        const auto &it = _items[i];
        if (it.type < 0 || it.owner || it.container != tftd::GROUND || it.fuse != 0 ||
            _item_types[it.type].grenade != 2) continue;
        const Vector3i delta = it.tile - tile;
        if (!delta.z && delta.x >= -1 && delta.x <= size && delta.y >= -1 && delta.y <= size) {
            unit->cancel_path();
            grenade_goes_off(i);
            return;
        }
    }
}

Ref<ArrayMesh> TftdMapNode::get_item_type_mesh(int type) {
    if (type < 0 || type >= static_cast<int>(_item_types.size()) || !ensure_bigobs()) return Ref<ArrayMesh>();
    const tftd::ItemType &t = _item_types[type];
    return tftd::get_cached_item_model(t.bigobs, _bigobs, t.two_handed).near_mesh;
}

// A single finite manifest. Give each soldier a weapon before distributing
// spares. Unissued gear stays on the transport's first deployment square.
void TftdMapNode::issue_manifest(const Dictionary &stock) {
    if (!load_items() || _field.squad.empty()) return;
    std::vector<int> left(_item_types.size(), 0);
    for (int i = 0; i < int(left.size()); ++i)
        left[i] = std::clamp(int(stock.get(i, 0)), 0, 999);
    const Vector3i pile = _field.squad.front();
    // Record only unissued manifest items, never battlefield loot or alien gear.
    Dictionary stock_ids;
    set_meta("deployment_stock", stock_ids);
    auto reserve = [&](int type, const Vector3i &tile) {
        const int id = new_item(type, nullptr, tftd::GROUND, 0, 0, tile);
        stock_ids[id] = true;
        return id;
    };
    size_t store_index = 0;
    if (has_meta("stage_inventory")) {
        // Rebuild the actual hand, belt and pack layouts, including attached clips.
        const Dictionary carried=get_meta("stage_inventory");
        for(auto *u:_units) if(u->has_meta("soldier_id")) {
            const Array gear=carried.get(String::num_int64(int(u->get_meta("soldier_id"))),Array());
            for(int i=0;i<gear.size();++i) {
                const Dictionary row=gear[i];
                const int type=row["type"], slot=row["container"], clip=row["clip_type"];
                if(type<0 || type>=int(left.size()) || !left[type] || slot<2 || slot>=tftd::CONTAINERS) continue;
                const auto p=u->get_grid_pos();
                const int item=new_item(type,u,slot,row["x"],row["y"],p);
                --left[type];
                _items[item].rounds=std::max(0,int(row["rounds"]));
                _items[item].fuse=int(row["fuse"]);
                if (type == 24 && row.has("doses")) _items[item].doses = row["doses"];
                if(clip>=0 && clip<int(left.size()) && left[clip]) {
                    const int ammo=new_item(clip,u,-1,0,0,p);
                    --left[clip];
                    _items[item].clip=ammo;
                    _items[ammo].loaded_in=item;
                    _items[ammo].rounds=std::max(0,int(row["clip_rounds"]));
                }
            }
            sync_unit_weapon(u);
        }
        const Array ground=get_meta("remaining_rounds",Array());
        for(int i=0;i<ground.size();++i){
            const Array entry=ground[i];
            const int type=entry[0];
            if(type<0 || type>=int(left.size()) || !left[type]) continue;
            --left[type];
            const int item=reserve(type, pile);
            _items[item].rounds=std::max(0,int(entry[1]));
            if (type == 24 && entry.size() > 2) _items[item].doses = entry[2];
        }
        for(int i=0;i<int(left.size());++i)
            for(int j=0;j<left[i];++j) reserve(i, pile);
        refresh_ground_items();
        return;
    }
    std::vector<std::pair<TftdUnitNode *, int>> issued;
    for (auto *u : _units) {
        if (u->get_faction() != 0) continue;
        int ammo = -1;
        std::vector<int> order = {2, 4, 8, 0, 12, 17, 16, 18, 36, 34, 38};
        if (issued.size() == 2) order.insert(order.begin(), 4);
        if (issued.size() == 5) order.insert(order.begin(), 8);
        for (int w : order) {
            if (w >= int(left.size()) || !left[w]) continue;
            for (int a : _item_types[w].ammo)
                if (a >= 0 && a < int(left.size()) && left[a]) { ammo = a; break; }
            if (ammo < 0 && _item_types[w].needs_ammo()) continue;
            const int gun = new_item(w, u, tftd::RIGHT_HAND, 0, 0, u->get_grid_pos());
            --left[w];
            if (ammo >= 0) {
                const int clip = new_item(ammo, u, -1, 0, 0, u->get_grid_pos());
                _items[gun].clip = clip;
                _items[clip].loaded_in = gun;
                --left[ammo];
            }
            break;
        }
        issued.emplace_back(u, ammo);
        sync_unit_weapon(u);
    }
    for (auto [u, a] : issued) {
        if (a >= 0 && left[a] > 0) { --left[a]; new_item(a, u, tftd::BELT, 0, 0, u->get_grid_pos()); }
        if (left.size() > 19 && left[19]) { --left[19]; new_item(19, u, tftd::BELT, 2, 0, u->get_grid_pos()); }
    }
    for (int i = 0; i < int(left.size()); ++i)
        for (int j = 0; j < left[i]; ++j) {
            const auto location = has_meta("base_modules") ? _field.squad[store_index++ % _field.squad.size()] : pile;
            reserve(i, location);
        }
    refresh_ground_items();
}
