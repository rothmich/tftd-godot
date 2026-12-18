// Terrain parts modelled in Blender (tools/blender/terrain: a script for each MCD record, SET_NN.py), written by
// Blender into cache/terrain/models/SET_NN.glb. A part that has one is drawn by it, placed on each tile that has
// the part, instead of from its picture; its shape from the picture stays for picking. Damage swaps a part for its
// broken record, which then shows its own model or its picture.
//
// Model space: one tile, its north-west bottom corner at the origin; x east 0..2, y up (a level is 2.4), z south
// 0..2 - the map's own units, so a model is placed by moving it to its tile.
#include "bridge/tftd_map_node.h"
#include "mesh/item_model_builder.h"
#include "mesh/voxel_mesh_builder.h"

#include <godot_cpp/classes/mesh_instance3d.hpp>
#include <godot_cpp/variant/utility_functions.hpp>

#include <godot_cpp/classes/project_settings.hpp>

using namespace godot;

void TftdMapNode::load_terrain_models() {
    _part_models.assign(_mcd_table.size(), Ref<ArrayMesh>());
    const String dir = ProjectSettings::get_singleton()->globalize_path("res://../cache/terrain/models");
    int found = 0;
    for (size_t i = 1; i < _mcd_table.size() && i < _mcd_names.size(); ++i) {
        if (i >= _tile_shapes.size() || _tile_shapes[i].voxels.empty()) continue; // nothing drawn (or the craft's own)
        const Ref<ArrayMesh> mesh = tftd::load_glb_mesh(dir.path_join(String(_mcd_names[i].c_str()) + ".glb"), Transform3D());
        if (mesh.is_null()) continue;
        _part_models[i] = mesh;
        _tile_shapes[i].modelled = true;
        ++found;
    }
    if (found > 0) UtilityFunctions::print("Terrain parts modelled in Blender: ", found);
}

void TftdMapNode::place_chunk_models(int cx, int cy, int level) {
    const size_t idx = (static_cast<size_t>(level) * _chunks_y + cy) * _chunks_x + cx;
    if (idx >= _chunk_models.size() || level >= static_cast<int>(_level_roots.size())) return;
    Node3D *&root = _chunk_models[idx];
    if (root) {
        root->queue_free();
        root = nullptr;
    }
    bool any = false;
    for (int ty = cy * tftd::CHUNK_TILES; ty < std::min<int>(_map_data.rows, (cy + 1) * tftd::CHUNK_TILES) && !any; ++ty) {
        for (int tx = cx * tftd::CHUNK_TILES; tx < std::min<int>(_map_data.cols, (cx + 1) * tftd::CHUNK_TILES) && !any; ++tx) {
            const tftd::MapTile &t = _map_data.at(tx, ty, level);
            for (const uint16_t part : {t.floor, t.west_wall, t.north_wall, t.object}) {
                if (part != 0 && part < _part_models.size() && _part_models[part].is_valid()) any = true;
            }
        }
    }
    if (!any) return;
    root = memnew(Node3D);
    root->set_name(String("Models_") + String::num_int64(cx) + "_" + String::num_int64(cy));
    _level_roots[level]->add_child(root);
    for (int ty = cy * tftd::CHUNK_TILES; ty < std::min<int>(_map_data.rows, (cy + 1) * tftd::CHUNK_TILES); ++ty) {
        for (int tx = cx * tftd::CHUNK_TILES; tx < std::min<int>(_map_data.cols, (cx + 1) * tftd::CHUNK_TILES); ++tx) {
            const tftd::MapTile &t = _map_data.at(tx, ty, level);
            for (const uint16_t part : {t.floor, t.west_wall, t.north_wall, t.object}) {
                if (part == 0 || part >= _part_models.size() || _part_models[part].is_null()) continue;
                auto *mi = memnew(MeshInstance3D);
                mi->set_mesh(_part_models[part]);
                mi->set_material_overlay(_model_fog);
                mi->set_position(Vector3(tx * tftd::TILE_XY, level * tftd::TILE_Z, ty * tftd::TILE_XY));
                root->add_child(mi);
            }
        }
    }
}
