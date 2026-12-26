#include "game/dice.h"
#include "bridge/tftd_map_node.h"
#include "game/pathfinder.h"
#include "mesh/voxel_mesh_builder.h"

#include <algorithm>
#include <cmath>
#include <godot_cpp/classes/cpu_particles3d.hpp>
#include <godot_cpp/classes/file_access.hpp>
#include <godot_cpp/classes/mesh_instance3d.hpp>
#include <godot_cpp/classes/omni_light3d.hpp>
#include <godot_cpp/classes/resource_loader.hpp>
#include <godot_cpp/classes/shader.hpp>
#include <godot_cpp/classes/sphere_mesh.hpp>
#include <godot_cpp/variant/callable_method_pointer.hpp>
#include <godot_cpp/variant/packed_byte_array.hpp>
#include <godot_cpp/variant/utility_functions.hpp>

using namespace godot;

void TftdMapNode::_bind_methods() {
    ClassDB::bind_method(D_METHOD("use_mc_reader", "actor", "target", "item"), &TftdMapNode::use_mc_reader);
    ClassDB::bind_method(D_METHOD("molecular_attack","actor","target","panic"), &TftdMapNode::molecular_attack);
    ClassDB::bind_method(D_METHOD("objective_count","special"), &TftdMapNode::objective_count);
    ClassDB::bind_method(D_METHOD("tactical_snapshot"), &TftdMapNode::tactical_snapshot);
    ClassDB::bind_method(D_METHOD("restore_tactical", "state"), &TftdMapNode::restore_tactical);
    bind_gesture_methods();
    bind_door_motion_methods();
    ClassDB::bind_method(
        D_METHOD("load_map_block", "tftd_root", "mcd_names", "map_name", "depth"),
        &TftdMapNode::load_map_block
    );
    ClassDB::bind_method(D_METHOD("spawn_demo_units", "map_name"), &TftdMapNode::spawn_demo_units);
    ClassDB::bind_static_method("TftdMapNode", D_METHOD("build_craft_model", "tftd_root", "craft"), &TftdMapNode::build_craft_model);
    ClassDB::bind_static_method("TftdMapNode", D_METHOD("craft_footprint", "tftd_root", "craft"), &TftdMapNode::craft_footprint);
    ClassDB::bind_static_method("TftdMapNode", D_METHOD("build_uso_model", "tftd_root", "uso_type", "depth"), &TftdMapNode::build_uso_model, DEFVAL(1));
    ClassDB::bind_static_method("TftdMapNode", D_METHOD("uso_map", "uso_type"), &TftdMapNode::uso_map);
    ClassDB::bind_static_method("TftdMapNode", D_METHOD("build_uso_target", "tftd_root", "uso_type", "depth"), &TftdMapNode::build_uso_target, DEFVAL(1));
    ClassDB::bind_method(D_METHOD("set_alien_sub", "uso_type"), &TftdMapNode::set_alien_sub);
    ClassDB::bind_method(D_METHOD("get_alien_sub"), &TftdMapNode::get_alien_sub);
    ADD_PROPERTY(PropertyInfo(Variant::STRING, "alien_sub"), "set_alien_sub", "get_alien_sub");
    ClassDB::bind_method(D_METHOD("get_uso_origin"), &TftdMapNode::get_uso_origin);
    ClassDB::bind_method(D_METHOD("get_uso_map_name"), &TftdMapNode::get_uso_map_name);
    ClassDB::bind_method(D_METHOD("apply_uso_hits", "hits"), &TftdMapNode::apply_uso_hits);
    ClassDB::bind_method(D_METHOD("get_tile_part_names", "tile"), &TftdMapNode::get_tile_part_names);
    ClassDB::bind_method(D_METHOD("set_visible_level", "max_level"), &TftdMapNode::set_visible_level);
    ClassDB::bind_method(D_METHOD("get_visible_level"), &TftdMapNode::get_visible_level);
    ClassDB::bind_method(D_METHOD("get_level_count"), &TftdMapNode::get_level_count);
    ClassDB::bind_method(D_METHOD("get_map_cols"), &TftdMapNode::get_map_cols);
    ClassDB::bind_method(D_METHOD("get_map_rows"), &TftdMapNode::get_map_rows);
    ClassDB::bind_method(D_METHOD("rebuild_chunk", "cx", "cy", "level"), &TftdMapNode::rebuild_chunk);
    ClassDB::bind_method(D_METHOD("pick_tile", "ray_origin", "ray_dir"), &TftdMapNode::pick_tile);
    ClassDB::bind_method(D_METHOD("pick_wall_front", "ray_origin", "ray_dir"), &TftdMapNode::pick_wall_front);
    ClassDB::bind_method(D_METHOD("tile_to_world", "tile"), &TftdMapNode::tile_to_world);
    ClassDB::bind_method(D_METHOD("unit_world_pos", "tile"), &TftdMapNode::unit_world_pos);
    ClassDB::bind_method(D_METHOD("set_alien_race", "key"), &TftdMapNode::set_alien_race);
    ClassDB::bind_method(D_METHOD("get_alien_race"), &TftdMapNode::get_alien_race);
    ADD_PROPERTY(PropertyInfo(Variant::STRING, "alien_race"), "set_alien_race", "get_alien_race");
    ClassDB::bind_method(D_METHOD("set_craft_model", "name"), &TftdMapNode::set_craft_model);
    ClassDB::bind_method(D_METHOD("get_craft_model"), &TftdMapNode::get_craft_model);
    ADD_PROPERTY(PropertyInfo(Variant::STRING, "craft_model"), "set_craft_model", "get_craft_model");
    ClassDB::bind_method(D_METHOD("set_squad_craft", "name"), &TftdMapNode::set_squad_craft);
    ClassDB::bind_method(D_METHOD("get_squad_craft"), &TftdMapNode::get_squad_craft);
    ADD_PROPERTY(PropertyInfo(Variant::STRING, "squad_craft"), "set_squad_craft", "get_squad_craft");
    ClassDB::bind_method(D_METHOD("set_xcom_armour", "key"), &TftdMapNode::set_xcom_armour);
    ClassDB::bind_method(D_METHOD("get_xcom_armour"), &TftdMapNode::get_xcom_armour);
    ADD_PROPERTY(PropertyInfo(Variant::STRING, "xcom_armour"), "set_xcom_armour", "get_xcom_armour");
    ClassDB::bind_method(D_METHOD("create_unit", "key", "tile", "facing"), &TftdMapNode::create_unit);
    ClassDB::bind_method(D_METHOD("get_item_mesh", "name"), &TftdMapNode::get_item_mesh);
    ClassDB::bind_method(D_METHOD("export_item_meshes", "dir"), &TftdMapNode::export_item_meshes);
    ClassDB::bind_method(D_METHOD("get_item_types"), &TftdMapNode::get_item_types);
    ClassDB::bind_method(D_METHOD("get_unit_items", "unit"), &TftdMapNode::get_unit_items);
    ClassDB::bind_method(D_METHOD("recovery_inventory"), &TftdMapNode::recovery_inventory);
    ClassDB::bind_method(D_METHOD("get_ground_items", "tile"), &TftdMapNode::get_ground_items);
    ClassDB::bind_method(D_METHOD("medikit_target", "actor"), &TftdMapNode::medikit_target);
    ClassDB::bind_method(D_METHOD("use_medikit", "actor", "patient", "item", "action", "part"), &TftdMapNode::use_medikit);
    ClassDB::bind_method(D_METHOD("inventory_move", "unit", "item", "container", "x", "y"), &TftdMapNode::inventory_move);
    ClassDB::bind_method(D_METHOD("spawn_item", "type", "tile"), &TftdMapNode::spawn_item);
    ClassDB::bind_method(D_METHOD("apply_equipment_layouts", "crew", "layouts"), &TftdMapNode::apply_equipment_layouts);
    ClassDB::bind_method(D_METHOD("inventory_unload", "unit", "item"), &TftdMapNode::inventory_unload);
    ClassDB::bind_method(D_METHOD("unit_reload", "unit"), &TftdMapNode::unit_reload);
    ClassDB::bind_method(D_METHOD("get_move_cost", "from", "to"), &TftdMapNode::get_move_cost);
    ClassDB::bind_method(D_METHOD("prime_item", "unit", "item", "turns"), &TftdMapNode::prime_item);
    ClassDB::bind_method(D_METHOD("throw_item", "unit", "item", "target"), &TftdMapNode::throw_item);
    ClassDB::bind_method(D_METHOD("get_throw_range", "unit", "item", "target"), &TftdMapNode::get_throw_range, DEFVAL(Vector3i(-1, -1, -1)));
    ClassDB::bind_method(D_METHOD("refresh_ground_items"), &TftdMapNode::refresh_ground_items);
    ClassDB::bind_method(D_METHOD("get_item_type_mesh", "type"), &TftdMapNode::get_item_type_mesh);
    ADD_SIGNAL(MethodInfo("item_thrown", PropertyInfo(Variant::OBJECT, "unit"), PropertyInfo(Variant::DICTIONARY, "result")));
    ADD_SIGNAL(MethodInfo("item_exploded", PropertyInfo(Variant::DICTIONARY, "result")));
    ClassDB::bind_method(D_METHOD("get_item_material", "name"), &TftdMapNode::get_item_material);
    ClassDB::bind_method(D_METHOD("is_standable", "tile"), &TftdMapNode::is_standable);
    ClassDB::bind_method(D_METHOD("get_unit_count"), &TftdMapNode::get_unit_count);
    ClassDB::bind_method(D_METHOD("select_unit_at", "tile"), &TftdMapNode::select_unit_at);
    ClassDB::bind_method(D_METHOD("get_selected_unit"), &TftdMapNode::get_selected_unit);
    ClassDB::bind_method(D_METHOD("get_reachable_tiles"), &TftdMapNode::get_reachable_tiles);
    ClassDB::bind_method(D_METHOD("preview_path", "dest"), &TftdMapNode::preview_path);
    ClassDB::bind_method(D_METHOD("order_move", "dest"), &TftdMapNode::order_move);
    ClassDB::bind_method(D_METHOD("debug_place_unit", "unit", "tile"), &TftdMapNode::debug_place_unit);
    ClassDB::bind_method(D_METHOD("order_move_toward", "dest", "keep_tu"), &TftdMapNode::order_move_toward);
    ClassDB::bind_method(D_METHOD("end_turn"), &TftdMapNode::end_turn);
    ClassDB::bind_method(D_METHOD("smoke_tiles"), &TftdMapNode::smoke_tiles);
    ClassDB::bind_method(D_METHOD("use_sensor","actor","item"), &TftdMapNode::use_sensor);
    ClassDB::bind_method(D_METHOD("fire_tiles"), &TftdMapNode::fire_tiles);
    ClassDB::bind_method(D_METHOD("get_turn_number"), &TftdMapNode::get_turn_number);
    ClassDB::bind_method(D_METHOD("get_active_faction"), &TftdMapNode::get_active_faction);

    ClassDB::bind_method(D_METHOD("any_unit_moving"), &TftdMapNode::any_unit_moving);
    ClassDB::bind_method(D_METHOD("any_unit_dying"), &TftdMapNode::any_unit_dying);
    ClassDB::bind_method(D_METHOD("pick_unit", "ray_origin", "ray_dir"), &TftdMapNode::pick_unit);

    ClassDB::bind_method(D_METHOD("unit_turn", "unit", "toward"), &TftdMapNode::unit_turn);
    ClassDB::bind_method(D_METHOD("has_shot_from", "shooter", "from", "target"), &TftdMapNode::has_shot_from);
    ClassDB::bind_method(D_METHOD("get_units"), &TftdMapNode::get_units);
    ClassDB::bind_method(D_METHOD("play_sound", "sound", "world_pos"), &TftdMapNode::play_sound);
    ClassDB::bind_method(D_METHOD("get_sound_count"), &TftdMapNode::get_sound_count);
    ClassDB::bind_method(D_METHOD("set_textures_enhanced", "enhanced"), &TftdMapNode::set_textures_enhanced);
    ClassDB::bind_method(D_METHOD("get_textures_enhanced"), &TftdMapNode::get_textures_enhanced);
    ADD_PROPERTY(PropertyInfo(Variant::BOOL, "textures_enhanced"), "set_textures_enhanced", "get_textures_enhanced");
    ClassDB::bind_method(D_METHOD("set_wear", "wear"), &TftdMapNode::set_wear);
    ClassDB::bind_method(D_METHOD("get_wear"), &TftdMapNode::get_wear);
    ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "wear", PROPERTY_HINT_RANGE, "0,1,0.05"), "set_wear", "get_wear");
    ClassDB::bind_method(D_METHOD("get_battle_music"), &TftdMapNode::get_battle_music);
    ClassDB::bind_method(D_METHOD("set_sound_enhanced", "enhanced"), &TftdMapNode::set_sound_enhanced);
    ClassDB::bind_method(D_METHOD("set_debug_free_tu", "on"), &TftdMapNode::set_debug_free_tu);
    ClassDB::bind_method(D_METHOD("get_debug_free_tu"), &TftdMapNode::get_debug_free_tu);
    ClassDB::bind_method(D_METHOD("set_debug_invincible", "on"), &TftdMapNode::set_debug_invincible);
    ClassDB::bind_method(D_METHOD("get_debug_invincible"), &TftdMapNode::get_debug_invincible);
    ClassDB::bind_method(D_METHOD("get_sound_enhanced"), &TftdMapNode::get_sound_enhanced);
    ClassDB::bind_method(D_METHOD("get_sound_stream", "entry", "enhanced"), &TftdMapNode::get_sound_stream);
    ClassDB::bind_method(D_METHOD("reachable_tiles_for", "unit", "max_tu"), &TftdMapNode::reachable_tiles_for);
    ClassDB::bind_method(D_METHOD("path_cost_for", "unit", "dest"), &TftdMapNode::path_cost_for);
    ClassDB::bind_method(D_METHOD("update_visibility"), &TftdMapNode::update_visibility);
    ClassDB::bind_method(D_METHOD("get_tile_fog", "tile"), &TftdMapNode::get_tile_fog);
    ClassDB::bind_method(D_METHOD("compare_sight", "tile", "facing"), &TftdMapNode::compare_sight);
    ClassDB::bind_method(D_METHOD("get_tile_seen", "tile"), &TftdMapNode::get_tile_seen);
    ClassDB::bind_method(D_METHOD("look_up_or_down", "unit", "up"), &TftdMapNode::look_up_or_down);
    ClassDB::bind_method(D_METHOD("show_seen", "bits"), &TftdMapNode::show_seen);
    ClassDB::bind_method(D_METHOD("reveal_map"), &TftdMapNode::reveal_map);
    ClassDB::bind_method(D_METHOD("get_part_info", "part"), &TftdMapNode::get_part_info);
    ClassDB::bind_method(D_METHOD("load_battlefield", "tftd_root", "mcd_names", "terrain", "seed", "blocks_x", "blocks_y", "depth"), &TftdMapNode::load_battlefield);
    ClassDB::bind_method(D_METHOD("spawn_battlefield_units", "count"), &TftdMapNode::spawn_battlefield_units);
    ClassDB::bind_method(D_METHOD("get_tile_parts_xyz", "tile"), &TftdMapNode::get_tile_parts_xyz);
    ClassDB::bind_method(D_METHOD("unit_at", "tile"), &TftdMapNode::unit_at);
    ClassDB::bind_method(D_METHOD("can_see", "viewer", "target"), &TftdMapNode::can_see);
    ClassDB::bind_method(D_METHOD("set_battle_time", "hour", "minute"), &TftdMapNode::set_battle_time);
    ClassDB::bind_method(D_METHOD("get_battle_hour"), &TftdMapNode::get_battle_hour);
    ClassDB::bind_method(D_METHOD("get_battle_minute"), &TftdMapNode::get_battle_minute);
    ClassDB::bind_method(D_METHOD("get_sun_shade"), &TftdMapNode::get_sun_shade);
    ClassDB::bind_method(D_METHOD("get_tile_shade", "tile"), &TftdMapNode::get_tile_shade);
    ClassDB::bind_method(D_METHOD("update_light"), &TftdMapNode::update_light);
    ClassDB::bind_method(D_METHOD("get_flare_tiles"), &TftdMapNode::get_flare_tiles);
    ClassDB::bind_method(D_METHOD("get_glow_sources"), &TftdMapNode::get_glow_sources);
    ClassDB::bind_method(D_METHOD("get_part_glow_materials", "part"), &TftdMapNode::get_part_glow_materials);
    ClassDB::bind_method(D_METHOD("has_clear_shot", "shooter", "tile"), &TftdMapNode::has_clear_shot);
    ClassDB::bind_method(D_METHOD("weapon_blocked_on_land", "unit"), &TftdMapNode::weapon_blocked_on_land);
    ClassDB::bind_method(D_METHOD("can_shoot", "shooter", "aimed"), &TftdMapNode::can_shoot);
    ClassDB::bind_method(D_METHOD("get_max_waypoints", "shooter"), &TftdMapNode::get_max_waypoints);
    ClassDB::bind_method(D_METHOD("launch", "waypoints"), &TftdMapNode::launch);
    ClassDB::bind_method(D_METHOD("unit_launch", "shooter", "waypoints"), &TftdMapNode::unit_launch);
    ClassDB::bind_method(D_METHOD("get_shot_tu", "shooter", "aimed"), &TftdMapNode::get_shot_tu);
    ClassDB::bind_method(D_METHOD("get_hit_chance", "shooter", "aimed"), &TftdMapNode::get_hit_chance);
    ClassDB::bind_method(D_METHOD("auto_shot_info", "shooter"), &TftdMapNode::auto_shot_info);
    ClassDB::bind_method(D_METHOD("unit_auto_shot", "unit", "target_tile", "force_fire"), &TftdMapNode::unit_auto_shot, DEFVAL(false));
    ClassDB::bind_method(D_METHOD("fire_auto_shot", "target_tile", "force_fire"), &TftdMapNode::fire_auto_shot, DEFVAL(false));
    ClassDB::bind_method(D_METHOD("fire_shot", "target_tile", "aimed", "force_fire"), &TftdMapNode::fire_shot, DEFVAL(false));
    ClassDB::bind_method(D_METHOD("unit_fire", "shooter", "target_tile", "aimed", "force_fire"), &TftdMapNode::unit_fire, DEFVAL(false));
    ClassDB::bind_method(D_METHOD("apply_terrain_damage", "tile", "part", "damage"), &TftdMapNode::apply_terrain_damage);
    ClassDB::bind_method(D_METHOD("terrain_hit_damage", "power", "damage_type", "tile", "part"), &TftdMapNode::terrain_hit_damage);
    ClassDB::bind_method(D_METHOD("explode_at", "center", "power", "damage_type"), &TftdMapNode::explode_at);
    ClassDB::bind_method(D_METHOD("set_tile_part", "tile", "part", "mcd"), &TftdMapNode::set_tile_part);
    ClassDB::bind_method(D_METHOD("terrain_modifier", "damage_type", "tile", "part"), &TftdMapNode::terrain_modifier);
    ClassDB::bind_method(D_METHOD("order_turn", "toward"), &TftdMapNode::order_turn);
    ClassDB::bind_method(D_METHOD("order_kneel"), &TftdMapNode::order_kneel);
    ClassDB::bind_method(D_METHOD("order_spend_all"), &TftdMapNode::order_spend_all);
    ClassDB::bind_method(D_METHOD("is_craft_tile", "tile"), &TftdMapNode::is_craft_tile);
    ClassDB::bind_method(D_METHOD("unit_move", "unit", "dest"), &TftdMapNode::unit_move);

    ADD_SIGNAL(MethodInfo("enemy_spotted", PropertyInfo(Variant::OBJECT, "unit"), PropertyInfo(Variant::INT, "count")));
    ADD_SIGNAL(MethodInfo("shot_fired", PropertyInfo(Variant::OBJECT, "shooter"), PropertyInfo(Variant::DICTIONARY, "result")));
    ADD_SIGNAL(MethodInfo("unit_selected", PropertyInfo(Variant::OBJECT, "unit")));
    ADD_SIGNAL(MethodInfo("turn_changed",
        PropertyInfo(Variant::INT, "turn_number"),
        PropertyInfo(Variant::INT, "active_faction")));
    ADD_SIGNAL(MethodInfo("door_moved", PropertyInfo(Variant::VECTOR3, "where"), PropertyInfo(Variant::BOOL, "open")));
    ADD_SIGNAL(MethodInfo("unit_moved",
        PropertyInfo(Variant::OBJECT, "unit"),
        PropertyInfo(Variant::VECTOR3I, "new_tile")));
}

void TftdMapNode::load_map_block(
    const String &tftd_root,
    const PackedStringArray &mcd_names,
    const String &map_name,
    int depth
) {
    _field = {};
    try {
        std::vector<std::string> sets;
        for (int i = 0; i < mcd_names.size(); ++i) sets.push_back(mcd_names[i].utf8().get_data());
        const std::string path = std::string(tftd_root.utf8().get_data()) + "/MAPS/" + map_name.utf8().get_data() + ".MAP";
        if (has_meta("interior_blocks")) {
            const Array blocks=get_meta("interior_blocks");
            const Vector3i dims=get_meta("interior_size");
            tftd::MapData interior;
            interior.cols=dims.x; interior.rows=dims.y; interior.levels=dims.z;
            interior.tiles.resize(dims.x*dims.y*dims.z);
            for (int i=0;i<blocks.size();++i) {
                const Array block=blocks[i];
                const int bx=10*int(block[1]), by=10*int(block[2]);
                const auto part=tftd::load_map(std::string(tftd_root.utf8().get_data())+"/MAPS/"+String(block[0]).utf8().get_data()+".MAP");
                if (bx<0 || by<0 || bx+part.cols>dims.x || by+part.rows>dims.y || part.levels!=dims.z)
                    throw std::runtime_error("Invalid mission block dimensions");
                for(int z=0;z<dims.z;++z) for(int y=0;y<part.rows;++y) for(int x=0;x<part.cols;++x)
                    interior.at(bx+x,by+y,z)=part.at(x,y,z);
            }
            // OpenXcom mapScripts.rul digTunnel levels. Preserve internal seams of large rooms.
            const int drill=map_name.begins_with("A_BASE")?3:
                (map_name.begins_with("ALSHIP") || map_name.begins_with("GRUNGE"))?1:0;
            for(int i=0;i<blocks.size() && drill;++i) {
                const Array b=blocks[i];
                int x=10*int(b[1]), y=10*int(b[2]);
                const int width=String(b[0]).right(2).to_int()>=11?20:10;
                for(int z=0;z<drill;++z) for(int k=0;k<width;++k) {
                    if(k%10<3 || k%10>5) continue;
                    if(x>0) {
                        auto &l=interior.at(x-1,y+k,z), &r=interior.at(x,y+k,z);
                        if(l.floor && r.floor){l.object=r.object=r.west_wall=0;}
                    }
                    if(y>0) {
                        auto &a=interior.at(x+k,y-1,z), &b2=interior.at(x+k,y,z);
                        if(a.floor && b2.floor){a.object=b2.object=b2.north_wall=0;}
                    }
                }
            }
            show_map(tftd_root,sets,std::move(interior),depth,map_name);
        } else if (map_name == "XBASESPEN" || map_name == "XBASESDEF") {
            // Standalone base-defense exercise or the original four-quadrant gallery pen.
            const bool defense = map_name == "XBASESDEF";
            const Array layout = get_meta("base_modules", Array());
            const bool campaign = defense && layout.size() == 36;
            const int side = campaign ? 6 : defense ? 3 : 2;
            const int modules[3][3] = {{16,17,2}, {18,19,8}, {1,3,0}};
            auto module = [&](int x, int y) {
                return campaign ? std::clamp(int(layout[y*6+x]),0,20) : modules[y][x];
            };
            tftd::MapData pen;
            pen.rows = pen.cols = side*10;
            pen.levels = 4;
            pen.tiles.resize(pen.rows*pen.cols*4);
            for (int by=0; by<side; ++by) for (int bx=0; bx<side; ++bx) {
                const auto name = std::to_string(100+module(bx,by)).substr(1);
                const auto part = tftd::load_map(std::string(tftd_root.utf8().get_data()) +
                        "/MAPS/XBASES" + name + ".MAP");
                if (part.cols!=10 || part.rows!=10 || part.levels!=4)
                    throw std::runtime_error("Invalid base facility dimensions");
                for (int z=0; z<4; ++z) for (int y=0; y<10; ++y) for (int x=0; x<10; ++x)
                    pen.at(x+10*bx, y+10*by, z) = part.at(x,y,z);
            }
            if (campaign) {
                const auto sample = tftd::load_map(std::string(tftd_root.utf8().get_data()) + "/MAPS/XBASES16.MAP");
                const auto deck = sample.at(4,4,1).floor;
                for (int y=0; y<6; ++y) for (int x=0; x<6; ++x) {
                    const int id=module(x,y);
                    if (id==20) continue;
                    for (int i : {4,5}) for (int j : {9,10}) {
                        if (x<5 && module(x+1,y)!=20 && !(id==16 || id==18))
                            pen.at(10*x+j,10*y+i,1)={deck,0,0,0};
                        if (y<5 && module(x,y+1)!=20 && !(id==16 || id==17))
                            pen.at(10*x+i,10*y+j,1)={deck,0,0,0};
                    }
                }
            } else if (defense) {
                // Join the two-wide service corridors on the pen deck. The pen's
                // internal quadrants already meet, including the open water.
                const auto deck = pen.at(4,4,1).floor;
                for (int seam : {10,20}) for (int wing=0; wing<3; ++wing) {
                    if (seam==10 && wing<2) continue;
                    for (int t : {wing*10+4,wing*10+5}) for (int line : {seam-1,seam}) {
                        pen.at(line,t,1) = {deck,0,0,0};
                        pen.at(t,line,1) = {deck,0,0,0};
                    }
                }
            }
            show_map(tftd_root, sets, std::move(pen), depth, map_name);
        } else {
            show_map(tftd_root, sets, tftd::load_map(path), depth, map_name);
        }
    } catch (const std::exception &e) {
        UtilityFunctions::push_error("TFTD load failed: ", e.what());
    }
}

void TftdMapNode::load_battlefield(
    const String &tftd_root,
    const PackedStringArray &mcd_names,
    const String &terrain,
    int seed,
    int blocks_x,
    int blocks_y,
    int depth
) {
    _battle_seed = seed;
    try {
        std::vector<std::string> sets;
        for (int i = 0; i < mcd_names.size(); ++i) sets.push_back(mcd_names[i].utf8().get_data());
        _field = tftd::make_battlefield(tftd_root.utf8().get_data(), terrain.utf8().get_data(), sets, static_cast<uint32_t>(seed), blocks_x, blocks_y, _squad_craft.utf8().get_data(), (_alien_sub == "NONE" ? String("NONE") : uso_map(_alien_sub)).utf8().get_data());
        show_map(tftd_root, _field.sets, std::move(_field.map), depth, terrain + String(" battlefield ") + String::num_int64(seed) + ": " + _field.plan.c_str());
    } catch (const std::exception &e) {
        UtilityFunctions::push_error("TFTD load failed: ", e.what());
    }
}

void TftdMapNode::show_map(const String &tftd_root, const std::vector<std::string> &sets, tftd::MapData &&map, int depth, const String &map_name) {
    for (Node3D *root_node : _level_roots) {
        if (root_node) {
            root_node->queue_free();
        }
    }
    _level_roots.clear();
    _units.clear();
    _alien_sight.clear();
    _items.clear();
    _ground_item_nodes.clear(); // their level roots are gone
    _chunk_meshes.clear();
    _bubble_columns.clear();
    _selected_unit = nullptr;
    _fires.clear();
    _smoke.clear();
    set_meta("drone_trail", Dictionary());
    _turn_number = 1;
    _active_faction = 0;
    _doors.clear();

    _tftd_root = tftd_root.utf8().get_data();
    _damage_modifiers = tftd::load_damage_modifiers(_tftd_root + "/UFO2EXE/TACTICAL.EXE");
    if (!_model_only) get_sound_count(); // starts cleaning up the sounds
    const int clamped_depth = std::clamp(depth, 0, 3);
    _depth = clamped_depth;

    try {
        const std::string lbm_path = _tftd_root + "/UFOGRAPH/D" + std::to_string(clamped_depth) + ".LBM";
        _palette = tftd::load_lbm_palette(lbm_path);
        auto loftemps = tftd::load_loftemps(_tftd_root + "/GEODATA/LOFTEMPS.DAT");

        auto &mcd_table = _mcd_table;
        mcd_table.clear();
        _mcd_names.clear();
        std::vector<tftd::Sprite32x40> all_sprites;
        std::vector<std::string> set_of_sprite;

        for (const std::string &name : sets) {
            const uint32_t sprite_offset = static_cast<uint32_t>(all_sprites.size());

            auto set_sprites = tftd::load_pck(
                _tftd_root + "/TERRAIN/" + name + ".PCK",
                _tftd_root + "/TERRAIN/" + name + ".TAB",
                _palette
            );
            all_sprites.insert(all_sprites.end(), set_sprites.begin(), set_sprites.end());
            set_of_sprite.resize(all_sprites.size(), name);

            auto set_mcd = tftd::load_mcd(_tftd_root + "/TERRAIN/" + name + ".MCD");
            // Data fix from OpenXcom mcdPatches.rul: these low coral slopes are not walls.
            if (name == "CORAL") {
                for (size_t s = 9; s <= 14 && s < set_mcd.size(); ++s) set_mcd[s].big_wall = 0;
            }
            const uint32_t mcd_offset = static_cast<uint32_t>(mcd_table.size());
            for (const auto &rec : set_mcd) {
                char nm[64];
                std::snprintf(nm, sizeof nm, "%s_%02d", name.c_str(), static_cast<int>(mcd_table.size() - mcd_offset));
                _mcd_names.emplace_back(nm);
                mcd_table.push_back({rec, sprite_offset, mcd_offset});
            }
            tftd::mark_extra_climbs(mcd_table, name, mcd_offset); // our departures from the original's steps
        }

        _map_data = std::move(map);
        _tile_shapes = tftd::build_tile_shapes(mcd_table, loftemps, all_sprites);
        _loftemps = loftemps;
        keep_craft_art(all_sprites);
        hide_craft_tiles();
        load_terrain_models();
        auto built = tftd::build_voxel_map(_map_data, mcd_table, _tile_shapes, all_sprites);

        _loftemps = loftemps;
        _sprite_count = static_cast<int>(all_sprites.size());

        _fog.assign(static_cast<size_t>(_map_data.cols) * _map_data.rows * _map_data.levels, 0);
        _seen.assign(_fog.size(), 0);
        PackedByteArray fog_bytes;
        fog_bytes.resize(static_cast<int64_t>(_fog.size()));
        fog_bytes.fill(0);
        _fog_image = Image::create_from_data(
            _map_data.cols, _map_data.rows * _map_data.levels, false, Image::FORMAT_R8, fog_bytes
        );
        _fog_texture = ImageTexture::create_from_image(_fog_image);

        _terrain_mat.instantiate();
        _terrain_mat->set_shader_parameter("albedo_tex", built.atlas);
        _terrain_mat->set_shader_parameter("fog_tex", _fog_texture);
        _terrain_mat->set_shader_parameter("map_cols", static_cast<int>(_map_data.cols));
        _terrain_mat->set_shader_parameter("map_rows", static_cast<int>(_map_data.rows));
        _terrain_mat->set_shader_parameter("map_levels", static_cast<int>(_map_data.levels));
        if (!_model_only || _model_pictures) { // the tiles' pictures: build_craft_model takes only the Blender models
            make_tile_art(all_sprites, set_of_sprite);
            make_glow(all_sprites); // what shines (tftd_map_glow.cpp; its lights: scripts/terrain_glow.gd)
            apply_terrain_shader();
        }

        _chunks_x = built.chunks_x;
        _chunks_y = built.chunks_y;
        _chunk_meshes.assign(
            static_cast<size_t>(_map_data.levels) * _chunks_y * _chunks_x,
            nullptr
        );

        _level_roots.resize(_map_data.levels, nullptr);
        for (int z = 0; z < _map_data.levels; ++z) {
            auto *level_root = memnew(Node3D);
            level_root->set_name(String("Level_") + String::num_int64(z));
            add_child(level_root);
            _level_roots[z] = level_root;
        }

        for (const auto &ch : built.chunks) {
            auto *mesh_inst = memnew(MeshInstance3D);
            mesh_inst->set_name(
                String("Chunk_") + String::num_int64(ch.cx) + "_" + String::num_int64(ch.cy)
            );
            mesh_inst->set_mesh(ch.mesh);
            if (ch.mesh.is_valid() && ch.mesh->get_surface_count() > 0) {
                mesh_inst->set_surface_override_material(0, _terrain_mat);
            }
            _level_roots[ch.level]->add_child(mesh_inst);
            const size_t idx = (static_cast<size_t>(ch.level) * _chunks_y + ch.cy) * _chunks_x + ch.cx;
            _chunk_meshes[idx] = mesh_inst;
        }

        // The parts modelled in Blender: shown once their tile has been seen, as the game draws its tiles.
        _chunk_models.assign(_chunk_meshes.size(), nullptr);
        for (int level = 0; level < _map_data.levels; ++level) {
            for (int cy = 0; cy < _chunks_y; ++cy) {
                for (int cx = 0; cx < _chunks_x; ++cx) place_chunk_models(cx, cy, level);
            }
        }

        // The MCD light sources (built.lights) shine through make_glow and scripts/terrain_glow.gd.

        if (!_model_only) add_bubble_columns();
        add_craft();
        _visible_level = std::max(0, static_cast<int>(_map_data.levels) - 1);
        set_visible_level(_visible_level);

        UtilityFunctions::print(
            "Loaded TFTD map: ", map_name,
            " (depth ", clamped_depth, ")",
            " | Levels: ", (int64_t)_map_data.levels,
            " | Sprites: ", (int64_t)all_sprites.size(),
            " | Lights: ", (int64_t)built.lights.size()
        );
    } catch (const std::exception &e) {
        UtilityFunctions::push_error("TFTD load failed: ", e.what());
    }
}

// An aquanaut's key with an L at the end ("TDXCOM_0L", "TDXCOM_1FL"): the same unit without the helmet, for battles
// above water (meshes/creatures/tdxcom_0l_near.bin ...); without that model, the one with the helmet.
TftdUnitNode *TftdMapNode::create_unit(const String &key, const Vector3i &tile, int facing) {
    const bool bare = key.begins_with("TDXCOM_") && key.length() > 8 && key.ends_with("L");
    const String type_key = bare ? key.substr(0, key.length() - 1) : key;
    const tftd::UnitType *type = tftd::find_unit_type(type_key.utf8().get_data());
    if (!type) {
        UtilityFunctions::push_error("Unknown unit type: ", key);
        return nullptr;
    }
    std::string model_key = type->key;
    if (bare && FileAccess::file_exists(String("res://meshes/creatures/") + key.to_lower() + String("_near.bin"))) model_key = key.utf8().get_data();
    static const std::vector<tftd::Sprite32x40> no_sprites; // all types are sculpted
    auto *unit = memnew(TftdUnitNode);
    unit->set_name(type->name);
    unit->setup_from_model(tftd::get_cached_unit_model(model_key, no_sprites, false), tile, facing, *type);
    const int magazine = model_key == "TANK01" ? 30 : model_key == "TANK01S" ? 100 :
        (model_key == "TANK01J" || model_key == "TANK01P") ? 8 : 0;
    if (magazine) {
        unit->set_meta("sws_capacity", magazine);
        unit->set_meta("sws_ammo", magazine);
    }
    if (type->faction == 0) unit->set_look(0);
    if (type->faction == 1 && has_meta("alien_difficulty"))
        unit->apply_alien_difficulty(int(get_meta("alien_difficulty")));
    if (*type->item) {
        if (const auto *item = item_model(type->item)) unit->set_held_item(*item);
    }
    return unit;
}

void TftdMapNode::place_unit(TftdUnitNode *unit) {
    if(!unit->has_meta("energy")){
        const Dictionary stats=unit->get_meta("campaign_stats",Dictionary());
        unit->set_meta("energy",stats.get("stamina",60));
        unit->set_meta("morale",100);
    }
    const Vector3i tile = unit->get_grid_pos();
    unit->set_position(world_pos_of(unit, tile));
    _level_roots[tile.z]->add_child(unit);
    _units.push_back(unit);
    unit->connect("footfall", callable_mp(this, &TftdMapNode::_on_unit_footfall).bind(unit));
    unit->connect("step_completed", callable_mp(this, &TftdMapNode::_on_unit_step).bind(unit));
    unit->connect("death_finished", callable_mp(this, &TftdMapNode::_on_unit_fallen));
    unit->connect("movement_finished", callable_mp(this, &TftdMapNode::_on_unit_finished).bind(unit));
    unit->connect("unit_died", callable_mp(this, &TftdMapNode::_on_unit_died).bind(unit));
    give_kit(unit);
}

// The nearest free place for a unit around `tile`.
bool TftdMapNode::find_room(const TftdUnitNode *unit, Vector3i &tile) const {
    const tftd::Pathfinder pf(_map_data, _mcd_table, unit->get_size()); // on the ground, even for swimmers
    const int size = unit->get_size();
    for (int r = 0; r < 12; ++r) {
        for (int y = -r; y <= r; ++y) {
            for (int x = -r; x <= r; ++x) {
                if (std::max(std::abs(x), std::abs(y)) != r) continue;
                const Vector3i at = tile + Vector3i(x, y, 0);
                bool room = pf.is_standable(at);
                for (int i = 0; i < size * size && room; ++i) room = !unit_at(at + Vector3i(i % size, i / size, 0));
                if (!room) continue;
                tile = at;
                return true;
            }
        }
    }
    return false;
}

// Keep actual RMP destinations separate from fallback deployment tiles.
static Array patrol_points(const std::vector<Vector3i> &nodes) {
    Array points;
    for (const auto &pos : nodes) points.push_back(pos);
    return points;
}

void TftdMapNode::spawn_demo_units(const String &map_name) {
    set_meta("patrol_points", Array());
    if (has_meta("interior_blocks")) {
        const Array blocks=get_meta("interior_blocks");
        _field.squad.clear(); _field.aliens.clear(); _field.aliens_inside=0;
        for(int i=0;i<blocks.size();++i) {
            const Array b=blocks[i];
            try {
                for(const auto &n:tftd::load_rmp(_tftd_root+"/ROUTES/"+String(b[0]).utf8().get_data()+".RMP",_map_data.levels)) {
                    Vector3i p(10*int(b[1])+n.x,10*int(b[2])+n.y,n.z);
                    if(is_standable(p)) _field.aliens.push_back(p);
                }
            } catch(const std::exception &) {}
        }
        set_meta("patrol_points", patrol_points(_field.aliens));
        for(int z=0;z<_map_data.levels;++z) for(int y=0;y<_map_data.rows;++y) for(int x=0;x<_map_data.cols;++x) {
            Vector3i p(x,y,z);
            const auto id=_map_data.at(x,y,z).floor;
            if(!id || id>=_mcd_table.size()) continue;
            if(_mcd_table[id].rec.special==1 || (map_name=="CRYPT01" && x<20 && y<20 && _mcd_table[id].rec.special==13)) {
                if(is_standable(p)) _field.squad.push_back(p);
            } else if((x*97+y*43+z)%37==0 && is_standable(p)) _field.aliens.push_back(p);
        }
        std::erase_if(_field.aliens,[&](Vector3i p){
            for(auto start:_field.squad) if((p-start).length_squared()<36) return true;
            return false;
        });
        spawn_battlefield_units(Array(get_meta("campaign_crew",Array())).size());
        return;
    }
    if (map_name=="XBASESDEF" && _map_data.cols==60) {
        const Array layout = get_meta("base_modules", Array());
        if (layout.size()!=36) return;
        std::vector<Vector3i> defenders, attackers, reserve, stores;
        for (int k=0; k<36; ++k) {
            const int id=layout[k];
            if (id==20) continue;
            const int x=10*(k%6), y=10*(k/6);
            const auto file=_tftd_root + "/ROUTES/XBASES"+std::to_string(100+id).substr(1)+".RMP";
            try {
                for (const auto &n:tftd::load_rmp(file,4)) {
                    const Vector3i p(x+n.x,y+n.y,n.z);
                    if (n.x>=10 || n.y>=10 || !is_standable(p)) continue;
                    (n.rank==1 ? defenders : attackers).push_back(p);
                }
            } catch (const std::exception &) {} // standable positions below remain available
            for (int i=0; i<100; ++i) {
                int n=(i*37+44)%100;
                Vector3i p(x+n%10,y+n/10,1);
                if (!is_standable(p)) continue;
                reserve.push_back(p);
                if (id==7 && stores.size()<5 && (stores.empty() || stores.back().x/10!=k%6 || stores.back().y/10!=k/6))
                    stores.push_back(p);
            }
        }
        set_meta("patrol_points", patrol_points(attackers));
        defenders.insert(defenders.end(),reserve.begin(),reserve.end());
        attackers.insert(attackers.end(),reserve.rbegin(),reserve.rend());
        if (defenders.empty()) return;
        _field.squad = stores.empty() ? std::vector<Vector3i>{defenders.front()} : stores;
        spawn_squads(defenders,attackers,std::clamp(int(get_meta("defenders",6)),1,256));
        if (has_meta("craft_stock")) issue_manifest(get_meta("craft_stock"));
        reveal_map();
        return;
    }
    if (map_name=="XBASESDEF" && _map_data.cols==30 && _map_data.rows==30) {
        const int defenders = std::clamp(int(get_meta("defenders", 6)), 1, 256);
        spawn_squads({{5,9,1},{4,7,1},{4,11,1},{13,8,1},{15,10,1},{9,16,1},
                      {4,13,1},{6,16,1},{12,16,1},{15,6,1},{15,12,1},{4,5,1}},
                     {{23,4,1},{25,14,1},{24,24,1},{14,25,1},{4,24,1},{22,22,1}},defenders);
        reveal_map();
        return;
    }
    if (_tftd_root.empty() || _map_data.tiles.empty()) return;

    const std::string map_file = map_name.utf8().get_data();
    try {
        auto rmp_nodes = tftd::load_rmp(_tftd_root + "/ROUTES/" + map_file + ".RMP", _map_data.levels);
        // Filter valid in-bounds RMP nodes with unique tile coordinates
        std::vector<Vector3i> valid_tiles;
        for (const auto &n : rmp_nodes) {
            if (n.x < 0 || n.x >= _map_data.cols ||
                n.y < 0 || n.y >= _map_data.rows ||
                n.z < 0 || n.z >= _map_data.levels) {
                continue;
            }
            const Vector3i pos(n.x, n.y, n.z);
            if (std::find(valid_tiles.begin(), valid_tiles.end(), pos) == valid_tiles.end()) {
                valid_tiles.push_back(pos);
            }
        }

        set_meta("patrol_points", patrol_points(valid_tiles));
        // Single map blocks have only 1 to 6 nodes: top up with free standable tiles, spread out.
        for (int i = 0; valid_tiles.size() < 30 && i < _map_data.cols * _map_data.rows; ++i) {
            const int n = (i * 37 + 11) % (_map_data.cols * _map_data.rows);
            const Vector3i pos(n % _map_data.cols, n / _map_data.cols, 0);
            if (is_standable(pos) && std::find(valid_tiles.begin(), valid_tiles.end(), pos) == valid_tiles.end()) {
                valid_tiles.push_back(pos);
            }
        }

        // X-COM starts at the north-west end, the aliens at the south-east end.
        std::stable_sort(valid_tiles.begin(), valid_tiles.end(), [](const Vector3i &a, const Vector3i &b) {
            return a.x + a.y < b.x + b.y;
        });
        const size_t half = std::min<size_t>(4, valid_tiles.size());
        const size_t rest = std::max(half, valid_tiles.size() - half);
        spawn_squads({valid_tiles.begin(), valid_tiles.begin() + half}, {valid_tiles.begin() + rest, valid_tiles.end()}, 4);
    } catch (const std::exception &e) {
        UtilityFunctions::push_error("Unit spawn failed: ", e.what());
    }
}

void TftdMapNode::spawn_battlefield_units(int count) {
    if (!has_meta("interior_blocks")) set_meta("patrol_points", patrol_points(_field.aliens));
    // Half of the aliens are in and around their sub, the others anywhere else.
    std::vector<Vector3i> aliens;
    const size_t inside = std::min<size_t>(_field.aliens_inside, _field.aliens.size());
    for (size_t i = 0; i < _field.aliens.size(); ++i) {
        if (i < inside) aliens.push_back(_field.aliens[i]);
        if (inside + i < _field.aliens.size()) aliens.push_back(_field.aliens[inside + i]);
    }
    // Reserve contiguous 2x2 bays in embarkation order, before issuing equipment.
    Array vehicles = get_meta("campaign_vehicles", Array());
    if (vehicles.is_empty() && has_meta("demo_platform")) vehicles.push_back(get_meta("demo_platform"));
    const Array hp = get_meta("vehicle_hp", Array());
    const Array rounds = get_meta("vehicle_ammo", Array());
    std::vector<TftdUnitNode *> platforms;
    for (int i = 0; i < vehicles.size(); ++i) {
        const String model = vehicles[i];
        if (!model.begins_with("TANK01")) continue;
        for (const auto anchor : std::vector<Vector3i>(_field.squad)) {
            auto bay = [&](const Vector3i &t) {
                return t.z == anchor.z && t.x >= anchor.x && t.x <= anchor.x+1 && t.y >= anchor.y && t.y <= anchor.y+1;
            };
            if (std::count_if(_field.squad.begin(), _field.squad.end(), bay) != 4) continue;
            auto *platform = create_unit(model, anchor, 2);
            Vector3i candidate = anchor;
            if (!platform) break;
            if (!find_room(platform, candidate) || candidate != anchor) {
                memdelete(platform);
                continue;
            }
            std::erase_if(_field.squad, bay);
            if (i < hp.size()) platform->_health = std::clamp(int(hp[i]), 1, platform->_max_health);
            if (i < rounds.size())
                platform->set_meta("sws_ammo", std::clamp(int(rounds[i]), 0, int(platform->get_meta("sws_capacity"))));
            platforms.push_back(platform);
            break;
        }
    }
    spawn_squads(_field.squad, aliens, count);
    if (has_meta("craft_stock") && !_field.squad.empty()) issue_manifest(get_meta("craft_stock"));
    for(int i=0;i<int(platforms.size());++i){
        auto *p=platforms[i];
        place_unit(p);
    }
    const Array carry=has_meta("stage_inventory")?Array():Array(get_meta("remaining_rounds",Array()));
    std::vector<bool> matched(_items.size());
    for(int i=0;i<carry.size();++i) {
        const Array entry=carry[i];
        for(size_t j=0;j<_items.size();++j) if(!matched[j] && _items[j].type==int(entry[0]) && _items[j].rounds>0) {
            _items[j].rounds=std::min(_items[j].rounds,int(entry[1]));
            matched[j]=true;
            break;
        }
    }
    if (has_meta("civilian_models")) {
        const Array models=get_meta("civilian_models");
        const int n=_map_data.rows*_map_data.cols*_map_data.levels;
        int placed=0;
        for(int k=0;k<n && placed<models.size();++k){
            const int i=(k*7919+137)%n;
            Vector3i p(i%_map_data.cols,(i/_map_data.cols)%_map_data.rows,i/(_map_data.cols*_map_data.rows));
            if(!is_standable(p) || unit_at(p) || is_craft_tile(p)) continue;
            auto *civilian=create_unit(models[placed],p,k%8);
            if(!civilian) continue;
            place_unit(civilian);
            ++placed;
        }
    }
    if (!platforms.empty() || has_meta("civilian_models")) update_visibility();
}

void TftdMapNode::spawn_squads(const std::vector<Vector3i> &xcom, const std::vector<Vector3i> &aliens, int count) {
    if (_level_roots.empty()) return;
    ++_squads;
    const Array roster = get_meta("alien_roster", Array());
    const Array crew = get_meta("campaign_crew", Array());
    int spawned[2] = {0, 0};
    tftd::OccupiedSet ashore; // where the squad can walk; aliens that walk stay within it
    for (int side = 0; side < 2; ++side) {
        const bool is_xcom = side == 0;
        const bool scripted = !is_xcom && !roster.is_empty();
        const auto &nodes = is_xcom ? xcom : aliens;
        const int limit = scripted ? int(roster.size()) : count;
        size_t inner = 0, outer = _field.aliens_inside;
        for (size_t attempt = 0; attempt < nodes.size() + (scripted || (is_xcom && !crew.is_empty()) ? 3 * limit : 0) && !nodes.empty(); ++attempt) {
            int &number = spawned[side];
            if (number >= limit) break;
            const Dictionary row = scripted ? Dictionary(roster[number]) : Dictionary();
            String key = is_xcom ? _xcom_armour : String(row.get("model", _alien_race));
            const Dictionary person = is_xcom && number < crew.size() ? Dictionary(crew[number]) : Dictionary();
            if (!person.is_empty()) {
                const String suit = person.get("armour", "Diving Suit");
                key = suit == "Plastic Aqua Armour" ? "TDXCOM_1" :
                      suit == "Ion Armour" || suit == "Magnetic Ion Armour" ? "TDXCOM_2" : "TDXCOM_0";
            }
            Vector3i tile = nodes[attempt % nodes.size()];
            if (scripted && !_field.aliens.empty()) {
                // Exhaust the preferred route nodes, then borrow from the other pool.
                const bool outside = bool(row.get("outside", false));
                if ((!outside || outer >= _field.aliens.size()) && inner < size_t(_field.aliens_inside))
                    tile = _field.aliens[inner++];
                else if (outer < _field.aliens.size())
                    tile = _field.aliens[outer++];
            }
            const bool aquanaut = key.begins_with("TDXCOM_");
            if (aquanaut && is_xcom) key = key.substr(0, 8) + (number % 2 ? "F" : "") + (_depth == 0 ? "L" : ""); // men and women by turns; above water without helmets
            TftdUnitNode *unit = create_unit(key, tile, is_xcom ? 4 : 7); // the squad faces south, as the game sets it down
            if (!unit) break;
            if (aquanaut && String(person.get("armour", "")) == "Magnetic Ion Armour") {
                unit->set_meta("magnetic_ion", true);
                unit->reset_armor(100);
            }
            if (aquanaut) unit->set_look(number / 2 + _squads * 2); // the next battle brings the other four faces
            Vector3i spot = tile;
            // A large unit may not fit, and some route nodes lie where nobody can stand.
            if (!find_room(unit, spot)) {
                memdelete(unit);
                continue;
            }
            if (is_xcom && ashore.empty() && !_field.squad.empty()) {
                for (const Vector3i &t : pathfinder_for(unit).get_reachable_tiles(spot, unit->get_facing(), 1 << 20, {})) ashore.insert(t);
                ashore.insert(spot);
            } else if (!is_xcom && !unit->is_flying() && !ashore.empty() && !ashore.count(spot)) {
                memdelete(unit);
                continue;
            }
            if (scripted) {
                unit->set_meta("alien_role", row["role"]);
                unit->set_meta("campaign_stats",row.get("mental",Dictionary()));
                unit->set_meta("alien_stats", row["stats"]);
                unit->set_meta("alien_kit", row["items"]);
                unit->apply_alien_difficulty(int(get_meta("alien_difficulty", 0)));
                unit->set_name(String(row["role"]).replace("_", " ").capitalize());
            }
            unit->set_grid_pos(spot);
            if (!person.is_empty()) {
                const Dictionary stats = person.get("stats", Dictionary());
                auto stat = [&](const char *name, int fallback) { return std::clamp(int(stats.get(name, fallback)), 1, 255); };
                unit->_tu = unit->_max_tu = stat("tu", unit->_max_tu);
                unit->_health = unit->_max_health = stat("health", unit->_max_health);
                unit->_health = std::clamp(int(person.get("current_health",unit->_health)),1,unit->_max_health);
                const PackedByteArray wounds=person.get("wounds",PackedByteArray());
                if (wounds.size()==6) for(int j=0;j<6;++j) unit->_wounds[j]=wounds[j];
                unit->_strength = stat("strength", unit->_strength);
                unit->_reactions = stat("reactions", unit->_reactions);
                unit->_firing_accuracy = stat("firing", unit->_firing_accuracy);
                unit->_melee_skill = stat("melee", unit->_melee_skill);
                unit->set_meta("soldier_id", person.get("id", -1));
                unit->set_meta("campaign_stats", stats);
                unit->set_meta("energy",person.get("energy",stats.get("stamina",60)));
                unit->set_meta("morale",person.get("morale",100));
                unit->set_meta("morale_restored",person.get("morale_restored",0));
                if (person.has("stun_points")) {
                    unit->set_meta("stun_points",person["stun_points"]);
                    unit->sync_stun();
                }
                unit->set_meta("career", person.get("career", Dictionary()));
                unit->set_name(String(person.get("name", "Aquanaut")).validate_node_name());
            } else {
                unit->set_name(unit->get_name() + String("_") + String::num_int64(number));
            }
            ++number;
            place_unit(unit);
            if (!is_xcom) unit->set_visible(false);
        }
    }
    update_visibility();
    if (!roster.is_empty() && spawned[1] != roster.size())
        UtilityFunctions::push_warning("Deployable alien positions: ", spawned[1], " of ", roster.size());
    UtilityFunctions::print("Spawned ", spawned[0], " Aquanauts, ", spawned[1], " ", _alien_race);
}

void TftdMapNode::set_visible_level(int max_level) {
    if (_level_roots.empty()) return;
    _visible_level = std::clamp(max_level, 0, static_cast<int>(_level_roots.size()) - 1);
    for (int z = 0; z < static_cast<int>(_level_roots.size()); ++z) {
        if (_level_roots[z]) {
            _level_roots[z]->set_visible(z <= _visible_level);
        }
    }
    show_ceiling_cuts(); // the models of the level on show end at its top
}

Vector3i TftdMapNode::pick_tile(const Vector3 &ray_origin, const Vector3 &ray_dir) const {
    if (_map_data.tiles.empty() || ray_dir.length_squared() < 1e-8f) {
        return Vector3i(-1, -1, -1);
    }

    // 1. Clip ray to the AABB of currently visible levels
    const Vector3 box_min(0.0f, 0.0f, 0.0f);
    const Vector3 box_max(
        static_cast<float>(_map_data.cols) * tftd::TILE_XY,
        static_cast<float>(_visible_level + 1) * tftd::TILE_Z,
        static_cast<float>(_map_data.rows) * tftd::TILE_XY
    );

    float t_min = 0.0f;
    float t_max = 1e30f;
    const float orig[3] = { ray_origin.x, ray_origin.y, ray_origin.z };
    const float dir[3]  = { ray_dir.x, ray_dir.y, ray_dir.z };
    const float bmin[3] = { box_min.x, box_min.y, box_min.z };
    const float bmax[3] = { box_max.x, box_max.y, box_max.z };

    for (int i = 0; i < 3; ++i) {
        if (std::abs(dir[i]) < 1e-7f) {
            if (orig[i] < bmin[i] || orig[i] > bmax[i]) return Vector3i(-1, -1, -1);
        } else {
            float t1 = (bmin[i] - orig[i]) / dir[i];
            float t2 = (bmax[i] - orig[i]) / dir[i];
            if (t1 > t2) std::swap(t1, t2);
            t_min = std::max(t_min, t1);
            t_max = std::min(t_max, t2);
            if (t_min > t_max) return Vector3i(-1, -1, -1);
        }
    }

    // 2. Convert entry point & direction into 16x16x24 voxel coordinates (X=world X, Y=world Z, Z=world Y)
    const float v_scale_xy = 16.0f / tftd::TILE_XY;
    const float v_scale_z  = 24.0f / tftd::TILE_Z;

    const Vector3 entry = ray_origin + ray_dir * (t_min + 1e-4f);
    const float fx = entry.x * v_scale_xy;
    const float fy = entry.z * v_scale_xy;
    const float fz = entry.y * v_scale_z;

    const float dx = ray_dir.x * v_scale_xy;
    const float dy = ray_dir.z * v_scale_xy;
    const float dz = ray_dir.y * v_scale_z;

    const int max_vx = _map_data.cols * 16;
    const int max_vy = _map_data.rows * 16;
    const int max_vz = (_visible_level + 1) * 24;

    int vx = std::clamp(static_cast<int>(std::floor(fx)), 0, max_vx - 1);
    int vy = std::clamp(static_cast<int>(std::floor(fy)), 0, max_vy - 1);
    int vz = std::clamp(static_cast<int>(std::floor(fz)), 0, max_vz - 1);

    const int step_x = (dx >= 0.0f) ? 1 : -1;
    const int step_y = (dy >= 0.0f) ? 1 : -1;
    const int step_z = (dz >= 0.0f) ? 1 : -1;

    constexpr float INF = 1e30f;
    const float t_delta_x = (std::abs(dx) > 1e-7f) ? std::abs(1.0f / dx) : INF;
    const float t_delta_y = (std::abs(dy) > 1e-7f) ? std::abs(1.0f / dy) : INF;
    const float t_delta_z = (std::abs(dz) > 1e-7f) ? std::abs(1.0f / dz) : INF;

    float t_max_x = (std::abs(dx) > 1e-7f)
        ? (((step_x > 0) ? (std::floor(fx) + 1.0f - fx) : (fx - std::floor(fx))) / std::abs(dx))
        : INF;
    float t_max_y = (std::abs(dy) > 1e-7f)
        ? (((step_y > 0) ? (std::floor(fy) + 1.0f - fy) : (fy - std::floor(fy))) / std::abs(dy))
        : INF;
    float t_max_z = (std::abs(dz) > 1e-7f)
        ? (((step_z > 0) ? (std::floor(fz) + 1.0f - fz) : (fz - std::floor(fz))) / std::abs(dz))
        : INF;

    const int max_steps = max_vx + max_vy + max_vz + 8;

    // A closed door drawn by its own model (drawn_door_front), on any level on show, met before the voxels: its near side.
    float t_door = 1e9f;
    Vector3i door_front(-1, -1, -1);
    for (int z = 0; z <= _visible_level && z < _map_data.levels; ++z) {
        const Vector3i f = drawn_door_front(ray_origin, ray_dir, z, t_door);
        if (f.x >= 0) door_front = f;
    }
    const float t_entry = t_min + 1e-4f;
    float t_here = 0.0f; // where along the ray (from the entry) the voxel walked into begins
    int px = vx, py = vy; // the voxel the ray was in before this one
    int fx_ = vx, fy_ = vy; // the last voxel of the tile the ray was in before this tile
    bool from_side = false; // the last step was across, not down: the ray meets the side of what it hits
    for (int step = 0; step < max_steps; ++step) {
        if (door_front.x >= 0 && t_entry + t_here > t_door) return door_front;
        if (vz < 0 && vx >= 0 && vx < max_vx && vy >= 0 && vy < max_vy) {
            return Vector3i(vx / 16, vy / 16, 0); // fell through a gap in the ground floor
        }
        if (vx < 0 || vx >= max_vx || vy < 0 || vy >= max_vy || vz < 0 || vz >= max_vz) {
            break;
        }

        const int tx = vx / 16;
        const int ty = vy / 16;
        const int tz = vz / 24;
        const int lx = vx % 16;
        const int ly = vy % 16;
        const int lz = vz % 24;

        // Unseen terrain is drawn black but in its shape, so a click lands on it as on anything else: the top of a
        // ledge nobody has looked down on must still be a place to climb to.
        {
            const tftd::MapTile &tile = _map_data.at(tx, ty, tz);
            const uint16_t parts[4] = { tile.floor, tile.west_wall, tile.north_wall, tile.object };

            for (int p = 0; p < 4; ++p) {
                const uint16_t mcd_idx = parts[p];
                if (mcd_idx == 0 || mcd_idx >= _tile_shapes.size()) continue;
                if (solid_for_pick(mcd_idx, p, lx, ly, lz / 2)) {
                    // A modelled door was already tested against its triangles. Its coarser
                    // collision voxels must not steal a ray grazing the jamb or a diagonal.
                    if (mcd_idx < _mcd_table.size() && (_mcd_table[mcd_idx].rec.door || _mcd_table[mcd_idx].rec.ufo_door)) {
                        const auto *door = door_model_instance(Vector3i(tx, ty, tz), p);
                        if (door && door->is_visible_in_tree() && door->get_mesh().is_valid()) continue;
                    }
                    // A wall or a door stands between two tiles: the one meant is on the eye's side of it, not the
                    // one behind it that it belongs to.
                    if (from_side && is_wall_like(mcd_idx, p)) {
                        if (p != 3) return Vector3i(px / 16, py / 16, tz);
                        // One that fills its tile as a wall (a big wall, a door set in the tile): the tile it was
                        // seen from.
                        return Vector3i(fx_ / 16, fy_ / 16, tz);
                    }
                    // The top of something as tall as the level (a rock, a crate) is stood on from the level above:
                    // that is the tile meant, even while the view shows only this level (as OpenXcom does).
                    const Vector3i hit(tx, ty, tz);
                    const Vector3i above(tx, ty, tz + 1);
                    if (tz + 1 <= _visible_level && !is_standable(hit) && is_standable(above)) return above;
                    return hit;
                }
            }
        }

        // As in the game, the cursor is on the level on show: a ray that passes that level's floor through open
        // water picks the cell there, in mid-water (where a flier can go), rather than the ground below.
        const bool crosses_floor = step_z < 0 && _visible_level > 0 && vz == _visible_level * 24 &&
            !(t_max_x < t_max_y ? t_max_x < t_max_z : t_max_y < t_max_z);
        if (crosses_floor) return Vector3i(tx, ty, _visible_level);
        px = vx;
        py = vy;
        const int was_x = vx / 16, was_y = vy / 16;
        t_here = std::min(t_max_x, std::min(t_max_y, t_max_z));
        if (t_max_x < t_max_y) {
            if (t_max_x < t_max_z) {
                vx += step_x;
                t_max_x += t_delta_x;
            } else {
                vz += step_z;
                t_max_z += t_delta_z;
            }
        } else {
            if (t_max_y < t_max_z) {
                vy += step_y;
                t_max_y += t_delta_y;
            } else {
                vz += step_z;
                t_max_z += t_delta_z;
            }
        }
        from_side = vx != px || vy != py;
        if (vx / 16 != was_x || vy / 16 != was_y) {
            fx_ = px;
            fy_ = py;
        }
    }

    return door_front; // a drawn door, or nothing
}

// A wall, a door, or an object that stands as a wall (a big wall): what the cursor does not land behind.
bool TftdMapNode::is_wall_like(uint16_t part, int slot) const {
    if (slot == 1 || slot == 2) return true; // west and north walls
    if (slot != 3 || part >= _mcd_table.size()) return false;
    const tftd::McdRecord &r = _mcd_table[part].rec;
    return r.big_wall || r.door || r.ufo_door;
}

// Is this voxel of a part solid, for the cursor? A craft drawn by its own model (not "blender") keeps no shapes for
// its parts: its walls and doors then stand where the game's collision layers put them.
bool TftdMapNode::solid_for_pick(uint16_t part, int slot, int lx, int ly, int lz) const {
    const tftd::TileShape &shape = _tile_shapes[part];
    if (!shape.voxels.empty() || !is_wall_like(part, slot) || part >= _mcd_table.size()) return shape.at(lx, ly, lz) != tftd::TileShape::EMPTY;
    const uint8_t loft = _mcd_table[part].rec.loft[lz];
    return loft != 0 && loft < _loftemps.size() && _loftemps[loft].is_solid(lx, ly);
}

// The game's own view: is a closed door of the level on show the first wall between the eye and that level's floor,
// under this point of the screen? Then the tile on the eye's side of it (the original's cursor lies on the floor plane alone,
// and so jumps behind walls and doors: see docs/original_movement.md, "The cursor"). (-1, -1, -1) when there is none.
// Where a ray first meets the triangles of a model (local space), or a negative number. The models' triangles are kept
// by mesh: a door of an alien sub is a few thousand of them.
static float ray_hits_model(const Ref<Mesh> &mesh, const Vector3 &o, const Vector3 &d) {
    static std::unordered_map<uint64_t, PackedVector3Array> faces_of;
    const AABB box = mesh->get_aabb().grow(0.01f);
    float lo = 0.0f, hi = 1e9f; // the ray's stretch inside the model's box
    for (int a = 0; a < 3; ++a) {
        if (std::abs(d[a]) < 1e-9f) {
            if (o[a] < box.position[a] || o[a] > box.position[a] + box.size[a]) return -1.0f;
            continue;
        }
        float ta = (box.position[a] - o[a]) / d[a], tb = (box.position[a] + box.size[a] - o[a]) / d[a];
        if (ta > tb) std::swap(ta, tb);
        lo = std::max(lo, ta);
        hi = std::min(hi, tb);
        if (lo > hi) return -1.0f;
    }
    auto it = faces_of.find(mesh->get_instance_id());
    if (it == faces_of.end()) it = faces_of.emplace(mesh->get_instance_id(), mesh->get_faces()).first;
    const PackedVector3Array &f = it->second;
    float best = -1.0f;
    for (int64_t i = 0; i + 2 < f.size(); i += 3) { // Moller-Trumbore, both faces
        const Vector3 e1 = f[i + 1] - f[i], e2 = f[i + 2] - f[i];
        const Vector3 pv = d.cross(e2);
        const float det = e1.dot(pv);
        if (std::abs(det) < 1e-12f) continue;
        const Vector3 tv = o - f[i];
        const float u = tv.dot(pv) / det;
        if (u < 0.0f || u > 1.0f) continue;
        const Vector3 qv = tv.cross(e1);
        const float v = d.dot(qv) / det;
        if (v < 0.0f || u + v > 1.0f) continue;
        const float t = e2.dot(qv) / det;
        if (t > 0.0f && (best < 0.0f || t < best)) best = t;
    }
    return best;
}

// A closed door drawn by its own model is where it is drawn, not only where its voxels are: an alien sub's hull door
// (UEXT2 01 and 07, the entrance) stands well before its voxels on the eye's side, and its top reaches over the level.
// Where the ray first meets the model shown for a closed door of this level: the tile on the eye's side of that door, and
// in t_door how far along the ray (left as it is, and (-1, -1, -1) returned, when it meets none).
Vector3i TftdMapNode::drawn_door_front(const Vector3 &ray_origin, const Vector3 &ray_dir, int level, float &t_door) const {
    Vector3i door_front(-1, -1, -1);
    if (_map_data.tiles.empty() || ray_dir.y > -1e-5f || level < 0 || level >= _map_data.levels) return door_front;
    const float top = (level + 1) * tftd::TILE_Z, bottom = level * tftd::TILE_Z;
    const float t_up = std::max(0.0f, (top + 0.5f * tftd::TILE_Z - ray_origin.y) / ray_dir.y); // a model's top over the level
    const float t1 = (bottom - ray_origin.y) / ray_dir.y;
    if (t1 <= 0.0f) return door_front;
    const Vector3 a = ray_origin + ray_dir * t_up, b = ray_origin + ray_dir * t1;
    const int x_lo = std::max(0, static_cast<int>(std::floor(std::min(a.x, b.x) / tftd::TILE_XY)) - 1);
    const int x_hi = std::min(_map_data.cols - 1, static_cast<int>(std::floor(std::max(a.x, b.x) / tftd::TILE_XY)) + 1);
    const int y_lo = std::max(0, static_cast<int>(std::floor(std::min(a.z, b.z) / tftd::TILE_XY)) - 1);
    const int y_hi = std::min(_map_data.rows - 1, static_cast<int>(std::floor(std::max(a.z, b.z) / tftd::TILE_XY)) + 1);
    for (int ty = y_lo; ty <= y_hi; ++ty) {
        for (int tx = x_lo; tx <= x_hi; ++tx) {
            const tftd::MapTile &tile = _map_data.at(tx, ty, level);
            const uint16_t parts[4] = { tile.floor, tile.west_wall, tile.north_wall, tile.object };
            for (int s = 1; s < 4; ++s) {
                const uint16_t part = parts[s];
                if (!part || part >= _mcd_table.size() || part >= _part_models.size() || _part_models[part].is_null()) continue;
                if (!(_mcd_table[part].rec.door || _mcd_table[part].rec.ufo_door)) continue; // an open door is another record
                MeshInstance3D *mi = door_model_instance(Vector3i(tx, ty, level), s);
                if (!mi || !mi->is_visible_in_tree() || mi->get_mesh().is_null()) continue;
                const Transform3D to_model = mi->get_global_transform().affine_inverse();
                const float t = ray_hits_model(mi->get_mesh(), to_model.xform(ray_origin), to_model.basis.xform(ray_dir));
                if (t < 0.0f || t >= t_door) continue;
                t_door = t;
                // The eye's side of the wall line: also where the ray meets the door's top, or a part of it that stands
                // out beyond the line.
                if (s == 1) door_front = Vector3i(ray_origin.x >= tx * tftd::TILE_XY ? tx : tx - 1, ty, level);
                else if (s == 2) door_front = Vector3i(tx, ray_origin.z >= ty * tftd::TILE_XY ? ty : ty - 1, level);
                else { // fills its tile: the tile the eye looks into it from
                    door_front = Vector3i(tx, ty, level);
                    for (float back = t; back > 0.0f && back > t - 3.0f; back -= 0.03f) {
                        const Vector3 q = ray_origin + ray_dir * back;
                        const int qx = static_cast<int>(std::floor(q.x / tftd::TILE_XY)), qy = static_cast<int>(std::floor(q.z / tftd::TILE_XY));
                        if (qx == tx && qy == ty) continue;
                        if (qx >= 0 && qy >= 0 && qx < _map_data.cols && qy < _map_data.rows) door_front = Vector3i(qx, qy, level);
                        break;
                    }
                }
                if (door_front.x < 0 || door_front.y < 0) door_front = Vector3i(tx, ty, level);
            }
        }
    }
    return door_front;
}

Vector3i TftdMapNode::pick_wall_front(const Vector3 &ray_origin, const Vector3 &ray_dir) const {
    const Vector3i none(-1, -1, -1);
    if (_map_data.tiles.empty() || ray_dir.y > -1e-5f) return none;
    const int level = _visible_level;
    const float top = (level + 1) * tftd::TILE_Z, bottom = level * tftd::TILE_Z;
    const float t0 = std::max(0.0f, (top - ray_origin.y) / ray_dir.y), t1 = (bottom - ray_origin.y) / ray_dir.y;
    if (t1 <= t0) return none;
    // A closed door drawn by its own model is where it is drawn, not only where its voxels are (drawn_door_front).
    float t_door = 1e9f;
    const Vector3i door_front = drawn_door_front(ray_origin, ray_dir, level, t_door);
    // Where the ray meets the model drawn for a part of a tile of this level: -2 when no model of it is shown (drawn from
    // its picture, or not seen), -1 when the ray misses it.
    auto model_hit = [&](const Vector3i &at, int s) -> float {
        MeshInstance3D *mi = door_model_instance(at, s);
        if (!mi || !mi->is_inside_tree() || !mi->is_visible() || mi->get_mesh().is_null()) return -2.0f;
        const Transform3D to_model = mi->get_global_transform().affine_inverse();
        return ray_hits_model(mi->get_mesh(), to_model.xform(ray_origin), to_model.basis.xform(ray_dir));
    };
    // Small steps through the level's slab: fine enough for the thinnest wall (a voxel is 1/8 of a unit across).
    const float step = 0.03f;
    int prev_x = -1, prev_y = -1, prev_z = -1; // the voxel before
    int from_x = -1, from_y = -1; // the last voxel of the tile before this one
    for (float t = t0; t <= t1 && t < t_door; t += step) {
        const Vector3 p = ray_origin + ray_dir * t;
        const int vx = static_cast<int>(std::floor(p.x * 16.0f / tftd::TILE_XY));
        const int vy = static_cast<int>(std::floor(p.z * 16.0f / tftd::TILE_XY));
        const int vz = std::clamp(static_cast<int>(std::floor((p.y - bottom) / tftd::VOXEL_Z)), 0, 11);
        if (vx < 0 || vy < 0 || vx >= _map_data.cols * 16 || vy >= _map_data.rows * 16) { prev_x = from_x = -1; continue; }
        if (prev_x >= 0 && (prev_x / 16 != vx / 16 || prev_y / 16 != vy / 16)) {
            from_x = prev_x;
            from_y = prev_y;
        }
        const tftd::MapTile &tile = _map_data.at(vx / 16, vy / 16, level);
        const uint16_t parts[4] = { tile.floor, tile.west_wall, tile.north_wall, tile.object };
        for (int s = 1; s < 4; ++s) {
            const uint16_t part = parts[s];
            if (!part || part >= _tile_shapes.size() || !is_wall_like(part, s)) continue;
            if (!solid_for_pick(part, s, vx % 16, vy % 16, vz)) continue;
            // Only a closed door holds the cursor. A wall (or a big wall) in front keeps the game's floor plane: the
            // floor behind a wall that faces the eye is hidden whole by it, and pointing at the wall is the only way
            // to reach that tile (a corridor along a room's wall would be out of reach). An open door is no longer
            // solid here, so the tile behind it is reached through the doorway.
            if (part >= _mcd_table.size() || !(_mcd_table[part].rec.door || _mcd_table[part].rec.ufo_door)) {
                // A wall drawn by its model stands where that is drawn: thinner than its voxels at a drawn door's end,
                // it does not hide the door the eye meets first; nor does a piece of a sub that is not drawn at all
                // (solid only by the game's collision layers).
                if (t_door < 1e9f) {
                    const float w = model_hit(Vector3i(vx / 16, vy / 16, level), s);
                    if (w == -1.0f || w > t_door) continue;
                    if (w == -2.0f && _tile_shapes[part].voxels.empty() && !is_craft_part(part)) continue;
                }
                return none;
            }
            // Use the exact hit from drawn_door_front, including a miss at the
            // edge of the model. Only sprite doors need the voxel fallback.
            const auto *door = door_model_instance(Vector3i(vx / 16, vy / 16, level), s);
            if (door && door->is_visible_in_tree() && door->get_mesh().is_valid()) continue;
            // Its top, seen from above: a wall's own tile; the top of a big wall keeps the floor rule, as objects do.
            if (prev_x < 0 || (prev_x == vx && prev_y == vy && prev_z != vz)) return s == 3 ? none : Vector3i(vx / 16, vy / 16, level);
            if (s == 3) { // fills its tile as a wall: the tile it was seen from
                return from_x < 0 ? Vector3i(vx / 16, vy / 16, level) : Vector3i(from_x / 16, from_y / 16, level);
            }
            return Vector3i(prev_x / 16, prev_y / 16, level);
        }
        prev_x = vx;
        prev_y = vy;
        prev_z = vz;
    }
    return door_front; // the drawn door, met before any wall; or none
}

Vector3 TftdMapNode::tile_to_world(const Vector3i &tile) const {
    return Vector3(
        (tile.x + 0.5f) * tftd::TILE_XY,
        tile.z * tftd::TILE_Z,
        (tile.y + 0.5f) * tftd::TILE_XY
    );
}

bool TftdMapNode::is_standable(const Vector3i &t) const {
    return tftd::Pathfinder(_map_data, _mcd_table).is_standable(t);
}

const tftd::ItemModel *TftdMapNode::item_model(const std::string &name) {
    const tftd::ItemDef *def = tftd::find_item_def(name);
    if (!def) return nullptr;
    if (_bigobs.empty()) {
        try {
            _bigobs = tftd::load_bigobs(_tftd_root + "/UNITS/BIGOBS.PCK", _tftd_root + "/UNITS/BIGOBS.TAB", _palette);
        } catch (const std::exception &e) {
            UtilityFunctions::push_error("Item pictures: ", e.what());
            return nullptr;
        }
    }
    return &tftd::get_cached_item_model(def->bigobs_index, _bigobs, def->two_handed, def->metres_per_pixel);
}

Ref<ArrayMesh> TftdMapNode::get_item_mesh(const String &name) {
    const auto *model = item_model(name.utf8().get_data());
    return model ? model->near_mesh : Ref<ArrayMesh>();
}

Ref<ShaderMaterial> TftdMapNode::get_item_material(const String &name) {
    const auto *model = item_model(name.utf8().get_data());
    return model ? model->material : Ref<ShaderMaterial>();
}

Vector3 TftdMapNode::unit_world_pos(const Vector3i &t) const {
    Vector3 pos = tile_to_world(t);
    const auto &tile = _map_data.at(t.x, t.y, t.z);
    // A part of the craft, or one drawn by its Blender model (sculpted to what the rules carry), stands one where the
    // rules do; its picture's shape is not what is drawn.
    auto by_rules = [&](uint16_t part) { return is_craft_part(part) || (part < _tile_shapes.size() && _tile_shapes[part].modelled); };
    // On what is drawn: the floor, or the rock and slopes set into it.
    float layers = 0.0f;
    for (const uint16_t part : {tile.floor, tile.object}) {
        if (part == tile.object && by_rules(part)) continue; // see below
        if (part && part < _tile_shapes.size() && (_tile_shapes[part].ground || _tile_shapes[part].firm)) layers = std::max(layers, _tile_shapes[part].middle_height());
    }
    pos.y += layers * tftd::VOXEL_Z;
    // A rock or weed the rules raise one onto but whose shape does not carry (drawn from a picture set higher, because
    // it stands on something: tile_shape.cpp): the rules' height, as the game draws the unit, not the seabed under it.
    if (tile.object && !by_rules(tile.object) && tile.object < _tile_shapes.size() && tile.object < _mcd_table.size() &&
            !_tile_shapes[tile.object].ground && !_tile_shapes[tile.object].firm && _mcd_table[tile.object].rec.t_level <= -4) {
        pos.y = std::max(pos.y, tile_to_world(t).y + static_cast<float>(-_mcd_table[tile.object].rec.t_level) * (tftd::TILE_Z / 24.0f));
    }
    // On the craft and on modelled parts the game's own number counts (the part's terrain level, in 24ths of a level),
    // as in the rules: the craft's wings and the slope of its bow carry units, whatever their pictures suggest.
    for (const uint16_t part : {tile.floor, tile.object}) {
        if (part && by_rules(part) && part < _mcd_table.size()) {
            pos.y = std::max(pos.y, tile_to_world(t).y + static_cast<float>(-_mcd_table[part].rec.t_level) * (tftd::TILE_Z / 24.0f));
        }
    }
    return pos;
}

// How far a plant that fills the tile would bury a body lying there.
float TftdMapNode::bush_height(const Vector3i &t) const {
    const uint8_t part = _map_data.at(t.x, t.y, t.z).object;
    if (part >= _tile_shapes.size() || !_tile_shapes[part].bushy) return 0.0f;
    const float top = tile_to_world(t).y + 0.8f * _tile_shapes[part].middle_height() * tftd::VOXEL_Z; // it gives a little
    return std::max(0.0f, top - static_cast<float>(unit_world_pos(t).y));
}

// Is this point inside something that is drawn?
bool TftdMapNode::drawn_solid(const Vector3 &at) const {
    const int vx = static_cast<int>(std::floor(at.x * 16.0f / tftd::TILE_XY)), vy = static_cast<int>(std::floor(at.z * 16.0f / tftd::TILE_XY));
    const int vz = static_cast<int>(std::floor(at.y / tftd::VOXEL_Z));
    if (vx < 0 || vy < 0 || vz < 0 || vx / 16 >= _map_data.cols || vy / 16 >= _map_data.rows || vz / 12 >= _map_data.levels) return false;
    const auto &tile = _map_data.at(vx / 16, vy / 16, vz / 12);
    for (const uint16_t part : {tile.floor, tile.object, tile.west_wall, tile.north_wall}) {
        if (part && part < _tile_shapes.size() && _tile_shapes[part].at(vx % 16, vy % 16, vz % 12) != tftd::TileShape::EMPTY) return true;
    }
    return false;
}

tftd::Pathfinder TftdMapNode::pathfinder_for(const TftdUnitNode *unit) const {
    return tftd::Pathfinder(_map_data, _mcd_table, unit->get_size(), unit->is_flying());
}

Vector3 TftdMapNode::world_pos_of(const TftdUnitNode *unit, const Vector3i &tile) const {
    Vector3 pos = unit_world_pos(tile);
    if (unit->get_size() == 1) return pos;
    for (int i = 1; i < 4; ++i) pos.y = std::max(pos.y, unit_world_pos(tile + Vector3i(i % 2, i / 2, 0)).y);
    return pos + Vector3(0.5f * tftd::TILE_XY, 0.0f, 0.5f * tftd::TILE_XY);
}

static tftd::OccupiedSet collect_occupied(const std::vector<TftdUnitNode *> &units, const TftdUnitNode *ignore) {
    tftd::OccupiedSet occ;
    for (const TftdUnitNode *u : units) {
        // A player order must not give away aliens nobody has spotted.
        // An unconscious unit is a body on the floor: it can be walked over and stood on, as in the game.
        if (u && u != ignore && u->is_conscious() && (ignore->get_faction() != 0 || u->is_visible())) {
            const int size = u->get_size();
            for (int i = 0; i < size * size; ++i) occ.insert(u->get_grid_pos() + Vector3i(i % size, i / size, 0));
        }
    }
    return occ;
}

bool TftdMapNode::select_unit_at(const Vector3i &tile) {
    for (TftdUnitNode *u : _units) {
        if (u && u->is_conscious() && u->get_faction() == _active_faction && u->covers(tile)) {
            _selected_unit = u;
            emit_signal("unit_selected", u);
            return true;
        }
    }
    return false;
}

Array TftdMapNode::get_reachable_tiles() const {
    return reachable_tiles_for(_selected_unit, _selected_unit ? _selected_unit->get_tu() : 0);
}

static int walk_budget(TftdUnitNode *u,int tu) {
    if(u->get_size()!=1) return tu;
    return std::min(tu,2*int(u->get_meta("energy",60)));
}

Array TftdMapNode::reachable_tiles_for(TftdUnitNode *unit, int max_tu) const {
    Array out;
    if (!unit || !unit->is_conscious() || _map_data.tiles.empty()) return out;
    const auto pf = pathfinder_for(unit);
    for (const auto &t : pf.get_reachable_tiles(
            unit->get_grid_pos(), unit->get_facing(), walk_budget(unit,max_tu), collect_occupied(_units, unit))) {
        out.push_back(t);
    }
    return out;
}

int TftdMapNode::path_cost_for(TftdUnitNode *unit, const Vector3i &dest) const {
    if (!unit || !unit->is_conscious() || _map_data.tiles.empty()) return -1;
    const auto pf = pathfinder_for(unit);
    const auto res = pf.find_path(
        unit->get_grid_pos(), unit->get_facing(), dest, -1, collect_occupied(_units, unit));
    return res.valid ? res.total_tu : -1;
}

Array TftdMapNode::get_units() const {
    Array out;
    for (TftdUnitNode *u : _units) {
        out.push_back(u);
    }
    return out;
}

Dictionary TftdMapNode::preview_path(const Vector3i &dest) const {
    Dictionary d;
    d["valid"] = false;
    d["cost"] = 0;
    d["tiles"] = Array();

    if (!_selected_unit || _map_data.tiles.empty()) return d;

    const auto pf = pathfinder_for(_selected_unit);
    auto occ = collect_occupied(_units, _selected_unit);
    auto res = pf.find_path(
        _selected_unit->get_grid_pos(),
        _selected_unit->get_facing(),
        dest,
        -1, // Show path even if over current TU so HUD can color it red
        occ
    );

    if (!res.valid) return d;
    Array arr, costs;
    for (const auto &t : res.tiles) {
        arr.push_back(t);
    }
    for (const int c : res.costs) costs.push_back(c);
    d["valid"] = true;
    d["cost"] = res.total_tu;
    d["tiles"] = arr;
    d["costs"] = costs; // TU of each step
    return d;
}

void TftdMapNode::debug_place_unit(TftdUnitNode *unit, const Vector3i &tile) {
    if (!unit || unit->is_moving() || tile.x < 0 || tile.y < 0 || tile.z < 0 || tile.x >= _map_data.cols ||
        tile.y >= _map_data.rows || tile.z >= _map_data.levels) return;
    unit->set_grid_pos(tile);
    show_place(unit);
    update_visibility();
}

bool TftdMapNode::order_move(const Vector3i &dest) {
    return unit_move(_selected_unit, dest);
}

bool TftdMapNode::unit_move(TftdUnitNode *unit, const Vector3i &dest) {
    if (!unit || !unit->is_conscious() || any_unit_moving() || _map_data.tiles.empty()) return false;
    if (unit->get_faction() != _active_faction) return false;

    const int rise = unit->is_kneeling() ? STAND_UP_TU : 0; // nobody walks on their knees
    if (unit->get_tu() < rise) return false;
    const auto pf = pathfinder_for(unit);
    auto res = pf.find_path(
        unit->get_grid_pos(), unit->get_facing(), dest, walk_budget(unit,unit->get_tu() - rise), collect_occupied(_units, unit));
    if (!res.valid || res.tiles.size() < 2) return false;
    return start_walk(unit, res, rise);
}

bool TftdMapNode::start_walk(TftdUnitNode *unit, const tftd::PathResult &res, int rise) {
    if (rise) {
        unit->spend_tu(rise);
        unit->set_kneeling(false);
    }

    std::vector<Vector3> world_pts;
    world_pts.reserve(res.tiles.size());
    for (const auto &t : res.tiles) {
        world_pts.push_back(world_pos_of(unit, t));
    }
    _mover_saw_enemy = sees_any_enemy(unit);
    if (res.tiles.size() > 1 && look_before_step(unit, res.tiles[1])) return true; // turning to set off shows an alien: no step at all
    unit->start_path(res.tiles, world_pts, res.costs);
    open_doors_ahead(unit);
    return true;
}

int TftdMapNode::order_move_toward(const Vector3i &dest, int keep_tu) {
    TftdUnitNode *unit = _selected_unit;
    if (!unit || !unit->is_conscious() || any_unit_moving() || _map_data.tiles.empty()) return 0;
    if (unit->get_faction() != _active_faction) return 0;
    const int rise = unit->is_kneeling() ? STAND_UP_TU : 0;
    const int budget = walk_budget(unit,unit->get_tu() - rise - std::max(0, keep_tu));
    if (budget <= 0) return 0;
    constexpr int ANY_TU = 1 << 20; // the way itself, whatever it costs
    const auto pf = pathfinder_for(unit);
    const auto occupied = collect_occupied(_units, unit);
    const Vector3i from = unit->get_grid_pos();
    auto res = pf.find_path(from, unit->get_facing(), dest, ANY_TU, occupied);
    int outcome = 1;
    if (!res.valid) { // no way at all: the nearest place one can get to, on the same level first
        float best = 1e30f;
        Vector3i goal(-1, -1, -1);
        for (const Vector3i &t : pf.get_reachable_tiles(from, unit->get_facing(), ANY_TU, occupied)) {
            const Vector3 d(t.x - dest.x, t.y - dest.y, (t.z - dest.z) * 1.5f);
            const float far = d.length_squared() + 0.01f * Vector3(t - from).length_squared(); // ties: the nearer to the unit
            if (far < best) {
                best = far;
                goal = t;
            }
        }
        if (goal.x < 0 || goal == from) return 0;
        res = pf.find_path(from, unit->get_facing(), goal, ANY_TU, occupied);
        if (!res.valid) return 0;
        outcome = 3;
    }
    // As far along it as the time units go.
    size_t keep = 1;
    int spent = 0;
    while (keep < res.tiles.size() && spent + res.costs[keep - 1] <= budget) spent += res.costs[keep++ - 1];
    if (keep < 2) return 0;
    if (keep < res.tiles.size()) {
        res.tiles.resize(keep);
        res.costs.resize(keep - 1);
        res.total_tu = spent;
        if (outcome == 1) outcome = 2;
    }
    return start_walk(unit, res, rise) ? outcome : 0;
}

bool TftdMapNode::order_kneel() {
    TftdUnitNode *u = _selected_unit;
    if (!u || !u->is_conscious() || !u->can_kneel() || any_unit_moving() || u->get_faction() != _active_faction) return false;
    const int cost = u->is_kneeling() ? STAND_BUTTON_TU : KNEEL_TU;
    if (u->get_tu() < cost) return false;
    u->spend_tu(cost);
    u->set_kneeling(!u->is_kneeling());
    update_visibility();
    return true;
}

bool TftdMapNode::order_spend_all() {
    TftdUnitNode *u = _selected_unit;
    if (!u || !u->is_conscious() || any_unit_moving() || u->get_faction() != _active_faction) return false;
    u->spend_tu(u->get_tu());
    return true;
}

bool TftdMapNode::is_craft_tile(const Vector3i &t) const {
    if (t.x < 0 || t.x >= _map_data.cols || t.y < 0 || t.y >= _map_data.rows || t.z < 0 || t.z >= _map_data.levels) return false;
    for (int z = t.z; z >= 0; --z) { // standing over its deck counts
        const auto &tile = _map_data.at(t.x, t.y, z);
        if(has_meta("interior_blocks") && tile.floor && tile.floor<_mcd_table.size() && _mcd_table[tile.floor].rec.special==1) return true;
        if (is_craft_part(tile.floor) || is_craft_part(tile.object)) return true;
        if (tile.floor) return false;
    }
    return false;
}

int TftdMapNode::objective_count(int special) const {
    int count=0;
    for(const auto &t:_map_data.tiles)
        for(auto id:{t.floor,t.object,t.west_wall,t.north_wall})
            if(id && id<_mcd_table.size() && _mcd_table[id].rec.special==special) ++count;
    return count;
}

// TFTD item 46 uses 50% of base TU. Unlike the Disruptor it needs no
// trained operator. A live spotter anywhere in the squad can guide it.
Dictionary TftdMapNode::use_sensor(TftdUnitNode *actor, int item) {
    Dictionary result;
    result["ok"] = false;
    if (!actor || unit_index(actor)<0 || !actor->is_conscious() || actor->get_faction()!=0 ||
        _active_faction!=0 || any_unit_moving() || has_meta("equipment_pool") ||
        item<0 || item>=int(_items.size())) return result;
    const auto &sensor = _items[item];
    if (sensor.type!=23 || sensor.owner!=actor || !tftd::is_hand(sensor.container)) return result;
    const int cost = actor->get_max_tu()/4;
    if (actor->get_tu()<cost) return result;
    actor->spend_tu(cost);
    Dictionary blips;
    for (auto *u : _units) {
        const int motion = int(u->get_meta("motion_points",0));
        if (!motion || !u->is_conscious()) continue;
        const auto delta = u->get_grid_pos()-actor->get_grid_pos();
        const int size = u->get_size();
        for (int j=0;j<size*size;++j) {
            const Vector2i offset(delta.x+j%size,delta.y+j/size);
            if (std::abs(offset.x)<=9 && std::abs(offset.y)<=9)
                blips[offset] = std::max(int(blips.get(offset,0)), 1+std::min(5,motion/5));
        }
    }
    result["ok"]=true;
    result["blips"]=blips;
    return result;
}

Dictionary TftdMapNode::use_mc_reader(TftdUnitNode *actor, TftdUnitNode *target, int item) {
    Dictionary result;
    result["ok"] = false;
    result["message"] = "Hold the M.C. Reader in either hand";
    if (!actor || unit_index(actor) < 0 || actor->get_faction() != 0 || _active_faction != 0 ||
        !actor->is_conscious() || any_unit_moving() || has_meta("equipment_pool") ||
        item < 0 || item >= int(_items.size())) return result;
    const auto &reader = _items[item];
    if (reader.owner != actor || reader.type != 46 || !tftd::is_hand(reader.container)) return result;
    result["message"] = "Select a unit in sight of your squad";
    if (!target || target->get_faction() == 0 || !target->is_conscious() || !target->is_visible()) return result;
    const int index = unit_index(target);
    if (index < 0) return result;
    const auto boxes = unit_boxes();
    if (!squad_sees(boxes, boxes[index])) return result;
    const int cost = actor->get_max_tu() / 2;
    result["message"] = "Not enough time units";
    if (actor->get_tu() < cost) return result;
    actor->spend_tu(cost);
    result["ok"] = true;
    result["message"] = "";
    result["tu"] = cost;
    result["strength"] = target->get_strength();
    result["melee"] = target->get_melee_skill();
    return result;
}

int TftdMapNode::molecular_attack(TftdUnitNode *actor,TftdUnitNode *target,bool panic) {
    if (!actor || !target || unit_index(actor)<0 || unit_index(target)<0 || !actor->is_conscious() || !target->is_conscious()
        || actor->get_tu()<25 || actor->get_faction()!=_active_faction || target->get_faction()!=1-_active_faction
        || target->get_size()!=1 || any_unit_moving() || !can_see(actor,target)) return -1;
    const Dictionary a=actor->get_meta("campaign_stats",Dictionary()), b=target->get_meta("campaign_stats",Dictionary());
    if(int(a.get("psi_skill",0))<=0) return -1;
    if(actor->get_faction()==0) {
        bool equipped=false;
        for(const auto &it:_items) if(it.owner==actor && it.type==25 && (it.container==2 || it.container==3)) equipped=true;
        if(!equipped) return -1;
    }
    actor->spend_tu(25);
    int power=int(a.get("psi_strength",0))*int(a.get("psi_skill",0))/50 + (panic?55:35);
    int defense=int(b.get("psi_strength",30))+int(b.get("psi_skill",0))/5+int((actor->get_grid_pos()-target->get_grid_pos()).length());
    if(power-defense<=tftd::roll(0,99)) return 0;
    if (panic) {
        const int loss = std::max(0,110-int(b.get("bravery",50)));
        target->set_meta("morale",std::max(0,int(target->get_meta("morale",100))-loss));
        target->emit_signal("condition_changed", "M.C. panic attack");
    } else {
        target->set_meta("original_side",target->_faction);
        target->_faction=_active_faction;
        target->reset_tu();
        target->set_visible(true);
        update_visibility();
        target->emit_signal("condition_changed", "Under molecular control");
    }
    return 1;
}

void TftdMapNode::end_turn() {
    if (any_unit_moving()) return;
    if (_active_faction != 2) grenades_at_turn_end(); // neutral movement never ticks fuses
    close_doors();
    for(auto *u:_units) if(u->has_meta("original_side")){
        u->_faction=int(u->get_meta("original_side"));
        u->remove_meta("original_side");
        if (u->_faction == 0) u->set_visible(true);
        if (u->is_conscious()) u->emit_signal("condition_changed", "Molecular control ended");
        if(u==_selected_unit) _selected_unit=nullptr;
    }
    // SavedBattleGame::endTurn skips the neutral phase without living civilians.
    if (_active_faction == 0) {
        _active_faction = 1;
    } else if (_active_faction == 1 && std::any_of(_units.begin(), _units.end(), [](auto *u) {
        return u && u->is_alive() && u->get_faction() == 2;
    })) {
        _active_faction = 2;
    } else {
        _active_faction = 0;
    }
    if (_active_faction == 0) {
        ++_turn_number;
        for (auto it = _smoke.begin(); it != _smoke.end();) {
            if (--it->second<=0) it = _smoke.erase(it);
            else ++it;
        }
        advance_fires();
    }
    for (TftdUnitNode *u : _units) {
        if (u && u->get_faction() == _active_faction) {
            u->set_meta("motion_points",0);
            if (const int bleeding = u->get_total_wounds(); bleeding > 0 && u->is_alive()) { // 1 health for every wound
                prepare_death(u);
                u->set_death_delay(0.0f);
                u->set_death_blow(Vector3(), 0);
                u->lose_health(bleeding);
                if (!u->is_alive() && u->get_faction() == 0)
                    u->emit_signal("condition_changed", "Died from a fatal wound");
                if (!u->is_alive() && u == _selected_unit) _selected_unit = nullptr;
            }
            u->reset_tu();
            if (u->has_meta("panic_action")) u->remove_meta("panic_action");
            const int stun = int(u->get_meta("stun_points", 0));
            if (stun > 0 && u->is_alive()) {
                u->set_meta("stun_points", stun - 1);
                u->sync_stun();
                make_room_on_waking(u);
                if (!u->is_conscious()) {
                    if (u == _selected_unit) _selected_unit = nullptr;
                    continue;
                }
            }
            const Dictionary stats=u->get_meta("campaign_stats",Dictionary());
            const int stamina=stats.get("stamina",60);
            u->set_meta("energy",std::min(stamina,int(u->get_meta("energy",stamina))+u->get_max_tu()/3));
            const int morale=u->get_meta("morale",100);
            if (u->is_alive() && morale<50 && u->has_meta("soldier_id")) {
                Dictionary career=u->get_meta("career",Dictionary());
                career["bravery"]=int(career.get("bravery",0))+1;
                u->set_meta("career",career);
            }
            if(u->is_conscious() && u->get_size()==1 && morale<50 && tftd::roll(0,99)<100-2*morale) {
                u->_tu = 0;
                u->set_meta("morale",std::min(100,morale+15));
                u->set_meta("panic_turn",_turn_number);
                const int roll = tftd::roll(0,99);
                u->set_meta("panic_action", roll < 33 ? "berserk" : roll < 67 ? "flee" : "freeze");
                if (roll >= 33 && roll < 67 && u->uses_items()) {
                    for (int i = 0; i < int(_items.size()); ++i) {
                        const auto &it = _items[i];
                        if (it.owner == u && it.type >= 0 && it.loaded_in < 0 && (it.container == 2 || it.container == 3))
                            set_item_place(i, nullptr, tftd::GROUND, 0, 0, u->get_grid_pos());
                    }
                    sync_unit_weapon(u);
                    refresh_ground_items();
                }
            }
            if (_active_faction == 1 && !u->has_meta("panic_action") && u->is_alive() && u->uses_items()) reload(u, true); // an empty weapon is loaded again
        }
    }
    update_visibility();
    emit_signal("turn_changed", _turn_number, _active_faction);
}

bool TftdMapNode::any_unit_dying() const {
    for (const TftdUnitNode *u : _units) {
        if (u && u->is_dying() && u->is_visible()) return true;
    }
    return false;
}

bool TftdMapNode::any_unit_moving() const {
    for (const TftdUnitNode *u : _units) {
        if (u && u->is_moving()) return true;
    }
    return false;
}

// Nearest living unit whose body box the ray hits, so clicking a head does not pick the tile behind; but only where
// nothing drawn on the levels on show is in front of it: a unit under a roof (the squad in the Triton's cabin while
// its roof is shown) or behind a wall is not what the pointer is on.
Vector3i TftdMapNode::pick_unit(const Vector3 &ray_origin, const Vector3 &ray_dir) const {
    Vector3i best(-1, -1, -1);
    float best_t = 1e9f;
    const float top = static_cast<float>(_visible_level + 1) * tftd::TILE_Z; // nothing above the level on show is drawn
    // Solid by the part's drawn shape or by the game's own collision layers (the craft's model overhangs its shapes a
    // little at the hull's edges, and a craft drawn by its own model keeps no shapes at all).
    auto solid = [&](const Vector3 &at) {
        const int vx = static_cast<int>(std::floor(at.x * 16.0f / tftd::TILE_XY)), vy = static_cast<int>(std::floor(at.z * 16.0f / tftd::TILE_XY));
        const int vz = static_cast<int>(std::floor(at.y / tftd::VOXEL_Z));
        if (vx < 0 || vy < 0 || vz < 0 || vx / 16 >= _map_data.cols || vy / 16 >= _map_data.rows || vz / 12 >= _map_data.levels) return false;
        const int lx = vx % 16, ly = vy % 16, lz = vz % 12;
        const tftd::MapTile &tile = _map_data.at(vx / 16, vy / 16, vz / 12);
        for (const uint16_t part : {tile.floor, tile.west_wall, tile.north_wall, tile.object}) {
            if (!part || part >= _tile_shapes.size()) continue;
            if (_tile_shapes[part].at(lx, ly, lz) != tftd::TileShape::EMPTY) return true;
            const uint8_t loft = part < _mcd_table.size() ? _mcd_table[part].rec.loft[lz] : 0;
            if (loft != 0 && loft < _loftemps.size() && _loftemps[loft].is_solid(lx, ly)) return true;
        }
        return false;
    };
    auto hidden_before = [&](float t_end) {
        float t = 0.0f;
        if (ray_origin.y > top && ray_dir.y < -1e-6f) t = (top - ray_origin.y) / ray_dir.y;
        for (t_end -= 0.02f; t < t_end; t += 0.04f) {
            const Vector3 at = ray_origin + ray_dir * t;
            if (at.y < top && solid(at)) return true;
        }
        return false;
    };
    for (const TftdUnitNode *u : _units) {
        if (!u || !u->is_alive() || !u->is_visible() || u->get_grid_pos().z > _visible_level) continue;
        const float half = u->get_size() > 1 ? 1.5f : 0.45f; // about the drawn body: arms, weapon and all
        const Vector3 lo = u->get_global_position() - Vector3(half, 0.0f, half);
        const Vector3 hi = lo + Vector3(half * 2.0f, 2.1f, half * 2.0f);
        float t0 = 0.0f, t1 = best_t;
        for (int a = 0; a < 3 && t0 <= t1; ++a) {
            if (std::abs(ray_dir[a]) < 1e-6f) {
                if (ray_origin[a] < lo[a] || ray_origin[a] > hi[a]) t1 = -1.0f;
                continue;
            }
            const float ta = (lo[a] - ray_origin[a]) / ray_dir[a];
            const float tb = (hi[a] - ray_origin[a]) / ray_dir[a];
            t0 = std::max(t0, std::min(ta, tb));
            t1 = std::min(t1, std::max(ta, tb));
        }
        if (t0 > t1 && u->get_size() == 1) { // the gun held out past the box: a rod from grip to muzzle
            const Vector3 g = u->get_weapon_grip(), w = u->get_weapon_tip() - g, r = ray_origin - g;
            const float ww = w.length_squared(), wd = w.dot(ray_dir), den = ww - wd * wd; // ray_dir is unit length
            if (ww > 1e-6f && den > 1e-9f) {
                const float s = std::clamp((w.dot(r) - wd * ray_dir.dot(r)) / den, 0.0f, 1.0f);
                const Vector3 on_rod = g + w * s;
                const float t = (on_rod - ray_origin).dot(ray_dir);
                if (t > 0.0f && t < best_t && (ray_origin + ray_dir * t).distance_to(on_rod) < 0.1f) t0 = t1 = t;
            }
        }
        if (t0 <= t1 && !hidden_before(t0)) {
            best_t = t0;
            best = u->get_grid_pos();
        }
    }
    return best;
}

// The original marks rising bubbles by a few flickering dots in one tile above the other. Here they are bubbles.
void TftdMapNode::add_bubble_columns() {
    auto is_column = [&](int x, int y, int z) {
        const uint8_t part = z >= 0 && z < _map_data.levels ? _map_data.at(x, y, z).object : 0;
        return part && part < _tile_shapes.size() && _tile_shapes[part].bubbles;
    };
    Ref<ShaderMaterial> material;
    Ref<SphereMesh> ball;
    for (int z = 0; z < _map_data.levels; ++z) {
        for (int y = 0; y < _map_data.rows; ++y) {
            for (int x = 0; x < _map_data.cols; ++x) {
                if (!is_column(x, y, z)) continue;
                if (material.is_null()) {
                    material.instantiate();
                    material->set_shader(ResourceLoader::get_singleton()->load("res://shaders/fx_bubble.gdshader"));
                    ball.instantiate();
                    ball->set_radius(0.04f);
                    ball->set_height(0.08f);
                    ball->set_radial_segments(10);
                    ball->set_rings(6);
                    ball->set_material(material);
                }
                auto *bubbles = memnew(CPUParticles3D);
                bubbles->set_amount(14);
                bubbles->set_lifetime(tftd::TILE_Z / 0.8f);
                bubbles->set_pre_process_time(tftd::TILE_Z / 0.8f);
                bubbles->set_randomness_ratio(0.6f);
                bubbles->set_mesh(ball);
                bubbles->set_emission_shape(CPUParticles3D::EMISSION_SHAPE_BOX);
                bubbles->set_emission_box_extents(Vector3(0.12f, 0.02f, 0.12f));
                bubbles->set_direction(Vector3(0, 1, 0));
                bubbles->set_spread(4.0f);
                bubbles->set_gravity(Vector3());
                bubbles->set_param_min(CPUParticles3D::PARAM_INITIAL_LINEAR_VELOCITY, 0.7f);
                bubbles->set_param_max(CPUParticles3D::PARAM_INITIAL_LINEAR_VELOCITY, 0.8f);
                bubbles->set_param_min(CPUParticles3D::PARAM_SCALE, 0.4f);
                bubbles->set_param_max(CPUParticles3D::PARAM_SCALE, 1.5f);
                bubbles->set_cast_shadows_setting(GeometryInstance3D::SHADOW_CASTING_SETTING_OFF);
                bubbles->set_position(tile_to_world(Vector3i(x, y, z)) + Vector3(0.0f, 0.1f, 0.0f));
                bubbles->set_visible(false);
                _level_roots[z]->add_child(bubbles);
                _bubble_columns.emplace_back(Vector3i(x, y, z), bubbles);
            }
        }
    }
}
