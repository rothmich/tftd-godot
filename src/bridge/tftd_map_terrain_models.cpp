// Terrain parts modelled in Blender (tools/blender/terrain: a script for each MCD record, SET_NN.py), written by
// Blender into cache/terrain/models/SET_NN.glb. A part that has one is drawn by it, placed on each tile that has
// the part, instead of from its picture; its shape from the picture stays for picking. Damage swaps a part for its
// broken record, which then shows its own model or its picture.
//
// As the game draws its tiles: nothing on a tile nobody has seen yet, the part as it is once somebody has.
// A flat part is lifted onto the floor's one layer (units stand on it there).
// Model space: one tile, its north-west bottom corner at the origin; x east 0..2, y up (a level is 2.4), z south
// 0..2 - the map's own units, so a model is placed by moving it to its tile.
#include "bridge/tftd_map_node.h"
#include "mesh/item_model_builder.h"
#include "mesh/voxel_mesh_builder.h"

#include <godot_cpp/classes/mesh_instance3d.hpp>
#include <godot_cpp/variant/utility_functions.hpp>

#include <godot_cpp/classes/project_settings.hpp>
#include <godot_cpp/classes/base_material3d.hpp>
#include <godot_cpp/classes/fast_noise_lite.hpp>
#include <godot_cpp/classes/noise_texture2d.hpp>

#include <algorithm>

using namespace godot;

namespace {
// The grain of worked metal, shared by every terrain model: a fine bump and a little uneven shine, laid on by
// position (triplanar), so the panels are not glass smooth. Blender's renders draw theirs with Cycles' own nodes,
// which do not go into the models.
Ref<NoiseTexture2D> grain(bool as_normal) {
    Ref<FastNoiseLite> noise;
    noise.instantiate();
    noise->set_noise_type(FastNoiseLite::TYPE_SIMPLEX_SMOOTH);
    noise->set_frequency(0.045f);
    noise->set_fractal_octaves(4);
    noise->set_seed(1995);
    Ref<NoiseTexture2D> tex;
    tex.instantiate();
    tex->set_width(256);
    tex->set_height(256);
    tex->set_seamless(true);
    tex->set_noise(noise);
    if (as_normal) {
        tex->set_as_normal_map(true);
        tex->set_bump_strength(6.0f);
    }
    return tex;
}
} // namespace

void TftdMapNode::load_terrain_models() {
    if (_grain_bumps.is_null()) {
        _grain_bumps = grain(true);
        _grain_shine = grain(false);
    }
    const Ref<Texture2D> &bumps = _grain_bumps, &shine = _grain_shine;
    _part_models.assign(_mcd_table.size(), Ref<ArrayMesh>());
    _part_lift.assign(_mcd_table.size(), 0.0f);
    const String dir = ProjectSettings::get_singleton()->globalize_path("res://../cache/terrain/models");
    int found = 0;
    for (size_t i = 1; i < _mcd_table.size() && i < _mcd_names.size(); ++i) {
        if (i >= _tile_shapes.size() || _tile_shapes[i].voxels.empty()) continue; // nothing drawn (or the craft's own)
        const Ref<ArrayMesh> mesh = tftd::load_glb_mesh(dir.path_join(String(_mcd_names[i].c_str()) + ".glb"), Transform3D());
        if (mesh.is_null()) continue;
        // Under water there is nothing bright for metal to mirror, so a metal surface goes black where the game's
        // painted tiles are bright and flat: the terrain takes its colour from the light instead, as the rest of the map.
        for (int s = 0; s < mesh->get_surface_count(); ++s) {
            Ref<BaseMaterial3D> m = mesh->surface_get_material(s);
            if (m.is_null()) continue;
            m = m->duplicate();
            m->set_metallic(std::min(m->get_metallic(), 0.12f));
            m->set_roughness(std::max(m->get_roughness(), 0.5f));
            if (m->get_emission_energy_multiplier() <= 0.0f || !m->get_feature(BaseMaterial3D::FEATURE_EMISSION)) {
                m->set_feature(BaseMaterial3D::FEATURE_NORMAL_MAPPING, true);
                m->set_texture(BaseMaterial3D::TEXTURE_NORMAL, bumps);
                m->set_normal_scale(0.35f);
                m->set_texture(BaseMaterial3D::TEXTURE_ROUGHNESS, shine);
                m->set_flag(BaseMaterial3D::FLAG_UV1_USE_TRIPLANAR, true);
                m->set_flag(BaseMaterial3D::FLAG_UV1_USE_WORLD_TRIPLANAR, true);
                m->set_uv1_scale(Vector3(1.6f, 1.6f, 1.6f)); // a few grains to a tile's width
                m->set_uv1_triplanar_blend_sharpness(4.0f);
            }
            mesh->surface_set_material(s, m);
        }
        _part_models[i] = mesh;
        _tile_shapes[i].modelled = true;
        // A flat part (a floor, a deck plate set in a wall's place) is one layer thick in the game, and units stand on
        // it; its model lies at the tile's bottom, so it goes up onto that layer - a hair over the seabed laid there.
        int top = -1;
        for (size_t v = 0; v < _tile_shapes[i].voxels.size(); ++v) {
            if (_tile_shapes[i].voxels[v] != tftd::TileShape::EMPTY) top = std::max(top, static_cast<int>(v / 256));
        }
        if (top == 0) _part_lift[i] = tftd::VOXEL_Z + 0.012f;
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
                mi->set_position(Vector3(tx * tftd::TILE_XY, level * tftd::TILE_Z + _part_lift[part], ty * tftd::TILE_XY));
                // A wall that stands a level high under a modelled roof reaches up to it (the roof lies on the floor
                // layer of the level above), so no gap shows between them.
                const float top = _part_models[part]->get_aabb().get_end().y;
                if (_part_lift[part] == 0.0f && top > 0.8f * tftd::TILE_Z && top < tftd::TILE_Z && level + 1 < _map_data.levels) {
                    float lift = 0.0f; // the roof above, or beside above: the hull stands at the roof's edge
                    for (int dy = -1; dy <= 1; ++dy) {
                        for (int dx = -1; dx <= 1; ++dx) {
                            const int ax = tx + dx, ay = ty + dy;
                            if (ax < 0 || ay < 0 || ax >= _map_data.cols || ay >= _map_data.rows) continue;
                            const tftd::MapTile &above = _map_data.at(ax, ay, level + 1);
                            for (const uint16_t a : {above.floor, above.west_wall, above.north_wall}) {
                                if (a != 0 && a < _part_lift.size() && _part_models[a].is_valid()) lift = std::max(lift, _part_lift[a]);
                            }
                        }
                    }
                    if (lift > 0.0f) mi->set_scale(Vector3(1.0f, (tftd::TILE_Z + lift - 0.01f) / top, 1.0f));
                }
                mi->set_meta("tile", Vector3i(tx, ty, level));
                mi->set_visible(get_tile_fog(Vector3i(tx, ty, level)) != 0);
                root->add_child(mi);
            }
        }
    }
}

void TftdMapNode::show_terrain_models() {
    for (Node3D *root : _chunk_models) {
        if (!root) continue;
        for (int i = 0; i < root->get_child_count(); ++i) {
            auto *mi = Object::cast_to<Node3D>(root->get_child(i));
            if (mi) mi->set_visible(get_tile_fog(mi->get_meta("tile")) != 0);
        }
    }
}
