#pragma once

#include "loaders/tftd_formats.h"

#include <godot_cpp/classes/array_mesh.hpp>
#include <godot_cpp/classes/image_texture.hpp>
#include <godot_cpp/variant/vector3.hpp>
#include <vector>

namespace tftd {

constexpr float TILE_XY = 2.0f;
constexpr float TILE_Z  = 2.4f;
constexpr float VOXEL_XY = TILE_XY / 16.0f;
constexpr float VOXEL_Z  = TILE_Z / 12.0f;

struct MapLight {
    godot::Vector3 position;
    float energy;
    float range;
    int level;
};

struct BuiltMap {
    std::vector<godot::Ref<godot::ArrayMesh>> level_meshes;
    godot::Ref<godot::ImageTexture> atlas;
    std::vector<MapLight> lights;
};

BuiltMap build_voxel_map(
    const MapData &map,
    const std::vector<ResolvedMcd> &mcd_table,
    const std::vector<LoftSlice> &loftemps,
    const std::vector<Sprite32x40> &sprites,
    int only_level = -1 // >= 0: rebuild just this level's mesh, without atlas and lights
);

} // namespace tftd
