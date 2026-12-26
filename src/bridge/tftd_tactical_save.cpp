#include "bridge/sws_wear.h"
// Data only. Scene objects, resources, signal connections and native pointers
// are rebuilt from the installed assets. Item links and owners use stable indices.
#include "bridge/tftd_map_node.h"
#include <algorithm>
using namespace godot;

namespace {
template<class... T> Array fields(const T &...values) {
    Array a;
    (a.push_back(values), ...);
    return a;
}
PackedByteArray bytes_of(const std::vector<uint8_t> &v) {
    PackedByteArray b;
    b.resize(v.size());
    if (!v.empty()) std::copy(v.begin(), v.end(), b.ptrw());
    return b;
}
}

Dictionary TftdMapNode::tactical_snapshot() const {
    Dictionary out;
    if (_active_faction || _units.empty() || any_unit_moving() || get_door_motion_count()) return out;
    Array soldiers, items, doors;
    Dictionary alien_state, bodies, identities, service, status;
    for (size_t i = 0; i < _units.size(); ++i) {
        auto *u = _units[i];
        if (u->_dying || u->_rise_delay > 0) return Dictionary();
        PackedByteArray wounds;
        for (auto w : u->_wounds) wounds.push_back(w);
        const auto sight = i < _alien_sight.size() ? _alien_sight[i] : AlienSight{};
        PackedInt32Array seen;
        for (int j = 0; j < int(_units.size()); ++j)
            if (u->has_sighted(_units[j]->get_instance_id())) seen.push_back(j);
        Dictionary meta;
        for(const char *key:{"motion_points","energy","morale","morale_restored","original_side","killed_by","panic_turn","campaign_stats","magnetic_ion","stun_points","sws_ammo"})
            if(u->has_meta(key)) meta[key]=u->get_meta(key);
        PackedInt32Array plates;
        for (int value : u->_plates) plates.push_back(value);
        meta["plates"] = plates;
        status[int(i)]=meta;
        if (u->has_meta("soldier_id")) service[int(i)] = fields(Dictionary(u->get_meta("career", Dictionary())).duplicate(true), u->get_meta("campaign_stats", Dictionary()));
        if (u->has_meta("soldier_id")) identities[int(i)] = u->get_meta("soldier_id");
        if (u->has_meta("corpse_item")) bodies[int(i)] = u->get_meta("corpse_item");
        if (u->has_meta("alien_role"))
            alien_state[int(i)] = fields(u->get_meta("alien_role"), u->get_meta("stun_points", 0), u->has_meta("captured"));
        soldiers.push_back(fields(u->get_type_key(), u->_grid_pos, u->_facing, u->_tu, u->_max_tu,
            u->_health, u->_max_health, u->_kneeling, u->_look, wounds, u->is_visible(), u->_uses_items,
            u->_vanished, sight.in_view, sight.last_round, u->get_armor(), u->_firing_accuracy, u->_reactions,
            u->_strength, u->_melee_skill, u->_faction, seen, String(u->get_name()), u->_blow, u->_blow_damage));
    }
    for (const auto &it : _items) {
        items.push_back(fields(it.type, unit_index(static_cast<TftdUnitNode *>(it.owner)), it.container,
            it.x, it.y, it.tile, it.clip, it.loaded_in, it.rounds, it.fuse, it.doses));
    }
    for (const auto &door : _doors._open_doors) {
        Array leaves;
        for (const auto &leaf : door.leaves)
            leaves.push_back(fields(Vector3i(leaf.x, leaf.y, leaf.z), leaf.north, leaf.closed_index, leaf.open_index));
        doors.push_back(leaves);
    }
    PackedInt32Array tiles;
    for (const auto &t : _map_data.tiles) {
        tiles.push_back(t.floor); tiles.push_back(t.west_wall);
        tiles.push_back(t.north_wall); tiles.push_back(t.object);
    }
    out["tiles"] = tiles;
    out["smoke"] = smoke_tiles();
    out["fires"] = fire_tiles();
    out["drone_trail"] = Dictionary(get_meta("drone_trail", Dictionary())).duplicate();
    Dictionary burning;
    for (int i = 0; i < int(_units.size()); ++i) {
        const auto *u = _units[i];
        if (u->is_alive() && (u->has_meta("burn_rounds") || u->has_meta("fire_contact")))
            burning[i] = fields(u->get_meta("burn_rounds", 0), u->get_meta("fire_contact", -1));
    }
    out["burning"] = burning;
    out["shape"] = Vector3i(_map_data.cols, _map_data.rows, _map_data.levels);
    out["soldier_ids"] = identities;
    out["status"]=status;
    out["service"] = service;
    out["bodies"] = bodies;
    out["alien_state"] = alien_state;
    out["units"] = soldiers; out["items"] = items; out["doors"] = doors;
    out["fog"] = bytes_of(_fog); out["seen"] = bytes_of(_seen);
    out["selected"] = unit_index(_selected_unit); out["turn"] = _turn_number;
    out["level"] = _visible_level; out["squads"] = _squads;
    return out;
}

bool TftdMapNode::restore_tactical(const Dictionary &s) {
    // Called only on a freshly constructed map, before spawning or replaying damage.
    if (!_units.empty() || _map_data.tiles.empty() || !load_items()) return false;
    const Vector3i size(_map_data.cols, _map_data.rows, _map_data.levels);
    auto valid = [&](Vector3i t) { return t.x >= 0 && t.y >= 0 && t.z >= 0 && t.x < size.x && t.y < size.y && t.z < size.z; };
    const Array units = s.get("units", Array()), items = s.get("items", Array()), doors = s.get("doors", Array());
    const PackedByteArray fog = s.get("fog", PackedByteArray()), seen = s.get("seen", PackedByteArray());
    const PackedInt32Array tiles = s.get("tiles", PackedInt32Array());
    const int count = int(_map_data.tiles.size());
    if (Vector3i(s.get("shape", Vector3i())) != size || !units.size() || units.size() > 512 ||
        items.size() > 65536 || fog.size() != count || seen.size() != count || tiles.size() != 4 * count) return false;
    const int selected = s.get("selected", -1);
    if (selected < -1 || selected >= units.size()) return false;
    std::vector<Vector3i> changed;
    for (int i = 0; i < count; ++i) {
        auto &t = _map_data.tiles[i];
        int j = 4*i;
        for (auto *slot : {&t.floor,&t.west_wall,&t.north_wall,&t.object}) {
            const int value = tiles[j++];
            if (value == *slot) continue;
            if (value < 0 || value >= int(_mcd_table.size())) return false;
            *slot = uint16_t(value);
            changed.emplace_back(i % size.x, i / size.x % size.y, i / (size.x*size.y));
        }
    }
    for (int i = 0; i < doors.size(); ++i) {
        const Array leaves = doors[i];
        auto &door = _doors._open_doors.emplace_back();
        for (int j = 0; j < leaves.size(); ++j) {
            const Array row = leaves[j];
            if (row.size()!=4 || !valid(row[0]) || int(row[2])<0 || int(row[3])<0 ||
                int(row[2]) >= int(_mcd_table.size()) || int(row[3]) >= int(_mcd_table.size())) return false;
            const Vector3i p = row[0];
            door.leaves.push_back({p.x,p.y,p.z,bool(row[1]),uint16_t(int(row[2])),uint16_t(int(row[3]))});
        }
    }
    if (!changed.empty()) show_broken(changed, 0);
    _turn_number = std::max(1, int(s.get("turn", 1)));
    const Dictionary fires = s.get("fires", Dictionary()), burning = s.get("burning", Dictionary());
    Dictionary trail;
    const Dictionary saved_trail = s.get("drone_trail", Dictionary());
    const Array marks = saved_trail.keys();
    for (int j = 0; j < marks.size(); ++j) {
        const Vector3i t = marks[j];
        if (valid(t) && _map_data.at(t.x,t.y,t.z).floor == int(saved_trail[t])) trail[t] = saved_trail[t];
    }
    set_meta("drone_trail", trail);
    _smoke.clear();
    const Dictionary smoke = s.get("smoke", Dictionary());
    const Array clouds = smoke.keys();
    for (int i=0;i<clouds.size();++i) {
        Vector3i t=clouds[i];
        if (valid(t) && int(smoke[t])>0) _smoke[t]=std::min(15,int(smoke[t]));
    }
    _fires.clear();
    const Array sites = fires.keys();
    for (int j = 0; j < sites.size(); ++j) {
        const Vector3i t = sites[j];
        if (valid(t) && int(fires[t]) > 0) _fires[t] = std::min(12, int(fires[t]));
    }
    _squads = s.get("squads", 0);
    _alien_sight.resize(units.size());
    for (int i = 0; i < units.size(); ++i) {
        const Array a = units[i];
        if (a.size()!=25 || !valid(a[1]) || int(a[2])<0 || int(a[2])>7 || PackedByteArray(a[9]).size()!=6) return false;
        String key = a[0];
        if (!_depth && key.begins_with("TDXCOM_")) key += "L";
        auto *u = create_unit(key, a[1], a[2]);
        if (!u) return false;
        u->set_name(String(a[22]));
        const Dictionary identities = s.get("soldier_ids", Dictionary());
        if (identities.has(i)) u->set_meta("soldier_id", identities[i]);
        const Dictionary service = s.get("service", Dictionary());
        if (service.has(i)) {
            const Array entry = service[i];
            u->set_meta("career", entry[0]);
            u->set_meta("campaign_stats", entry[1]);
        }
        const Dictionary alien_state = s.get("alien_state", Dictionary());
        if (alien_state.has(i) && u->get_faction() == 1) {
            const Array data = alien_state[i];
            if (data.size() != 3) { memdelete(u); return false; }
            u->set_meta("alien_role", data[0]);
            u->set_meta("stun_points", int(data[1]));
            if (bool(data[2])) u->set_meta("captured", true);
        }
        if (key.begins_with("TDXCOM_")) u->set_look(int(a[8]));
        const Dictionary status=s.get("status",Dictionary());
        const Dictionary meta=status.get(i,Dictionary());
        for(const char *key:{"motion_points","energy","morale","morale_restored","original_side","killed_by","panic_turn","campaign_stats","magnetic_ion","stun_points"})
            if(meta.has(key)) u->set_meta(key,meta[key]);
        if (u->has_meta("sws_capacity") && meta.has("sws_ammo"))
            u->set_meta("sws_ammo", std::clamp(int(meta["sws_ammo"]), 0, int(u->get_meta("sws_capacity"))));
        // Older saves only have a pristine front value. Reconstruct the
        // remaining sides using the spawn difficulty, without resetting stats.
        const int front = int(a[15]);
        int percent = 100;
        if (u->get_type().faction == 1) {
            for (int scale : {40, 70, 100, 110, 120})
                if (u->get_type().front_armor * scale / 100 == front) { percent = scale; break; }
        }
        u->reset_armor(percent);
        if (meta.has("plates")) {
            const PackedInt32Array plates = meta["plates"];
            if (plates.size() != 5) { memdelete(u); return false; }
            for (int side = 0; side < 5; ++side)
                u->_plates[side] = std::clamp(plates[side], 0, 255);
        } else {
            u->_plates[tftd::Front] = std::clamp(front, 0, 255);
        }
        place_unit(u);
        if (burning.has(i)) {
            const Array state = burning[i];
            if (state.size() == 2) {
                u->set_meta("burn_rounds", std::clamp(int(state[0]), 0, 3));
                u->set_meta("fire_contact", int(state[1]));
            }
        }
        u->_tu = a[3]; u->_max_tu = a[4]; u->_health = a[5]; u->_max_health = a[6];
        if (tftd::gait_has_turret(u->get_type().gait) && u->_health > 0)
            u->set_part_parameter("burnt", tftd::sws_wear(u->_health, u->_max_health));
        u->_kneeling = a[7]; u->_kneel = u->_kneeling ? 1.0f : 0.0f;
        const PackedByteArray wounds = a[9];
        for (int j=0; j<6; ++j) u->_wounds[j]=wounds[j];
        u->set_visible(bool(a[10])); u->_uses_items = a[11];
        _alien_sight[i] = {bool(a[13]), int(a[14])};
        u->_firing_accuracy=a[16]; u->_reactions=a[17]; u->_strength=a[18]; u->_melee_skill=a[19]; u->_faction=a[20];
        if (u->_faction == 2 && u->_health > 0) {
            // Older saves stored civilian visibility but no sighting round.
            auto &contact = _alien_sight[i];
            if (contact.last_round == 0 && u->is_visible())
                contact = {true, int(s.get("turn", 1))};
            u->set_meta("in_sight", contact.in_view);
        }
        u->_blow=a[23]; u->_blow_damage=a[24];
        if (u->_health > 0 && !u->is_conscious()) {
            u->sync_stun();
            u->set_meta("stun_pose", .99f);
        }
        if (u->_health <= 0) {
            const Dictionary bodies = s.get("bodies", Dictionary());
            if (!s.has("bodies")) u->set_meta("legacy_corpse", true);
            else if (bodies.has(i)) {
                const int id = bodies[i];
                if (id < 0 || id >= items.size()) return false;
                u->set_meta("corpse_item", id);
            }
            u->clear_held_item();
            u->begin_death(); u->animate_death(100.0f); u->_dying=false; u->_dead=true;
            if (bool(a[12])) u->vanish();
        }
    }
    _items.clear();
    for (int i=0; i<items.size(); ++i) {
        const Array a=items[i];
        if (a.size()!=10 && a.size()!=11) return false;
        int type=a[0], owner=a[1], clip=a[6], gun=a[7];
        if (type < -1 || type >= int(_item_types.size()) || owner < -1 || owner >= units.size() ||
            clip < -1 || gun < -1 || clip >= items.size() || gun >= items.size() ||
            (type>=0 && owner<0 && !valid(a[5]))) return false;
        new_item(type, owner<0 ? nullptr : _units[owner], a[2], a[3], a[4], a[5]);
        auto &it=_items.back();
        it.clip=clip; it.loaded_in=gun; it.rounds=a[8]; it.fuse=a[9];
        if (a.size() == 11 && it.type == 24) {
            if (a[10].get_type() != Variant::VECTOR3I) return false;
            it.doses = a[10];
            for (int j = 0; j < 3; ++j) if (it.doses[j] < 0 || it.doses[j] > 10) return false;
        }
    }
    for (int i=0; i<items.size(); ++i) {
        const auto &it=_items[i];
        if (it.type<0) continue;
        if (it.clip>=0 && (_items[it.clip].type<0 || _items[it.clip].loaded_in!=i)) return false;
        if (it.loaded_in>=0 && (_items[it.loaded_in].type<0 || _items[it.loaded_in].clip!=i)) return false;
    }
    for (int i=0; i<units.size(); ++i) {
        auto *u=_units[i];
        const Array a=units[i];
        const PackedInt32Array known=a[21];
        for (int j=0; j<known.size(); ++j)
            if (known[j]>=0 && known[j]<units.size()) u->_sighted.push_back(_units[known[j]]->get_instance_id());
        if (u->is_alive()) sync_unit_weapon(u);
    }
    _selected_unit=selected<0 || !_units[selected]->is_conscious() ? nullptr : _units[selected];
    _seen.assign(seen.ptr(),seen.ptr()+count); _fog.assign(fog.ptr(),fog.ptr()+count);
    update_light(); upload_fog(); show_terrain_models(); refresh_ground_items();
    set_visible_level(int(s.get("level",0)));
    return true;
}
