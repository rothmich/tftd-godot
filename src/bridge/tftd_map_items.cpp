// Items for the inventory: the 3D models of the item pictures, written out for the Blender script that renders the
// inventory pictures (tools/blender/item_icons.py). They come from the player's own game files and are written only
// to the cache the caller names, never into the project.
#include "bridge/tftd_map_node.h"
#include "mesh/item_model_builder.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <godot_cpp/classes/project_settings.hpp>
#include <godot_cpp/variant/utility_functions.hpp>

using namespace godot;

namespace {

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
    const std::string held = type->item;
    int weapon = -1, clip = -1;
    if (held == "gauss rifle") weapon = 17, clip = 48;
    else if (held == "sonic-blasta rifle") weapon = 36, clip = 37;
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
        if (!made.melee && (dmg == tftd::DamageType::HE || dmg == tftd::DamageType::Phosphor)) {
            made.blast_radius = std::clamp(made.power / 20, 1, 6); // shells and torpedoes burst
            if (weapon == 12) made.shot = tftd::Shot::Torpedo, made.fire_sound = 26, made.hit_sound = 29;
        }
    } else if (a) {
        made.power = a->power; // the clip's (the same as the table's for the clips these weapons came with)
    }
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
        unit->clear_held_item();
        return;
    }
    const int clip = _items[w].clip;
    unit->set_weapon_type(item_weapon(_items[w].type, clip >= 0 ? _items[clip].type : -1));
    const tftd::ItemType &t = _item_types[_items[w].type];
    if (ensure_bigobs() && !unit->is_dying() && unit->is_alive()) {
        unit->set_held_item(tftd::get_cached_item_model(t.bigobs, _bigobs, t.two_handed));
    }
}

// A shot takes a round from the clip; an empty clip is thrown away, as in the game.
void TftdMapNode::use_round(TftdUnitNode *unit) {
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

// The dead drop what they carry where they fall, and their body lies there too.
void TftdMapNode::_on_unit_died(TftdUnitNode *unit) {
    if (!unit || _item_types.empty()) return;
    const Vector3i at = unit->get_grid_pos();
    for (int i = 0; i < static_cast<int>(_items.size()); ++i) {
        tftd::Item &it = _items[i];
        if (it.type < 0 || it.owner != unit || it.loaded_in >= 0) continue;
        set_item_place(i, nullptr, tftd::GROUND, 0, 0, at);
    }
    static const std::pair<const char *, int> BODIES[] = {{"TDXCOM_0", 31}, {"TDXCOM_0F", 31}, {"TDXCOM_1", 32}, {"TDXCOM_1F", 32},
        {"TDXCOM_2", 33}, {"TDXCOM_2F", 33}, {"AQUA", 50}, {"GILLMAN", 51}, {"LOBSTER", 52}, {"TASOTH", 53}, {"TASOTHS", 53},
        {"CALCIN", 54}, {"DEEPONE", 55}, {"BIODRON", 56}, {"TENTAC", 57}, {"CIVIL_1", 78}, {"CIVIL_2", 79}};
    const std::string key = unit->get_type_key().utf8().get_data();
    for (const auto &[k, body] : BODIES) {
        if (key == k && body < static_cast<int>(_item_types.size())) new_item(body, nullptr, tftd::GROUND, 0, 0, at);
    }
}

Dictionary TftdMapNode::item_info(int item) const {
    Dictionary d;
    const tftd::Item &it = _items[item];
    d["id"] = item;
    d["type"] = it.type;
    d["container"] = it.container;
    d["x"] = it.x;
    d["y"] = it.y;
    d["rounds"] = it.rounds;
    d["clip_type"] = it.clip >= 0 ? _items[it.clip].type : -1;
    d["clip_rounds"] = it.clip >= 0 ? _items[it.clip].rounds : 0;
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

Array TftdMapNode::get_ground_items(const Vector3i &tile) const {
    Array out;
    for (int i = 0; i < static_cast<int>(_items.size()); ++i) {
        const tftd::Item &it = _items[i];
        if (it.type >= 0 && !it.owner && it.loaded_in < 0 && it.tile == tile) out.push_back(item_info(i));
    }
    return out;
}

int TftdMapNode::get_move_cost(int from, int to) const {
    return tftd::move_cost(from, to);
}

// Moves an item of the unit, or from the ground under it, as the game's inventory does. A clip dropped on the weapon
// in a hand loads it. Answers ok, and what went wrong ("message"), and the time units it took ("tu").
Dictionary TftdMapNode::inventory_move(TftdUnitNode *unit, int item, int container, int x, int y) {
    Dictionary res;
    res["ok"] = false;
    res["tu"] = 0;
    res["message"] = "";
    if (!unit || !unit->is_alive() || item < 0 || item >= static_cast<int>(_items.size()) || container == 1 ||
        container < 0 || container >= tftd::CONTAINERS) return res;
    tftd::Item &it = _items[item];
    const Vector3i at = unit->get_grid_pos();
    const bool mine = it.owner == unit;
    if (it.type < 0 || it.loaded_in >= 0 || (!mine && (it.owner || it.tile != at))) return res;
    const tftd::ItemType &t = _item_types[it.type];
    const int from = mine ? it.container : tftd::GROUND;
    auto spend = [&](int tu) {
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
            return res;
        }
    }
    if (!item_fits(unit, item, container, x, y)) {
        res["message"] = "No room there";
        return res;
    }
    if (!spend(from == container ? 0 : tftd::move_cost(from, container))) return res;
    if (container == tftd::GROUND) set_item_place(item, nullptr, tftd::GROUND, 0, 0, at);
    else set_item_place(item, unit, container, x, y, at);
    sync_unit_weapon(unit);
    return res;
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
    if (unit->get_tu() < tftd::UNLOAD_TU) {
        res["message"] = "Not Enough Time Units!";
        return res;
    }
    unit->spend_tu(tftd::UNLOAD_TU);
    const int clip = w.clip;
    w.clip = -1;
    set_item_place(item, unit, tftd::RIGHT_HAND, 0, 0, unit->get_grid_pos());
    _items[clip].loaded_in = -1;
    set_item_place(clip, unit, tftd::LEFT_HAND, 0, 0, unit->get_grid_pos());
    sync_unit_weapon(unit);
    res["ok"] = true;
    return res;
}
