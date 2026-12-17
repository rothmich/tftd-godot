#pragma once

#include "loaders/tftd_formats.h"
#include "mesh/tile_shape.h"

#include <godot_cpp/classes/array_mesh.hpp>
#include <godot_cpp/classes/image_texture.hpp>
#include <godot_cpp/variant/vector3.hpp>
#include <vector>

namespace tftd {

constexpr int CHUNK_TILES = 10;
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

struct MeshChunk {
    int cx = 0;
    int cy = 0;
    int level = 0;
    godot::Ref<godot::ArrayMesh> mesh;
};

struct BuiltMap {
    int chunks_x = 0;
    int chunks_y = 0;
    std::vector<MeshChunk> chunks;
    godot::Ref<godot::ImageTexture> atlas;
    std::vector<MapLight> lights;
};

// Builds a single 10x10-tile greedy-meshed chunk by rasterizing only its tiles + a 1-voxel border.
godot::Ref<godot::ArrayMesh> build_chunk_mesh(
    const MapData &map,
    const std::vector<ResolvedMcd> &mcd_table,
    const std::vector<TileShape> &shapes,
    int sprite_count,
    int cx,
    int cy,
    int level
);

// Builds the sprite atlas, collects lights, and builds all chunks via build_chunk_mesh().
BuiltMap build_voxel_map(
    const MapData &map,
    const std::vector<ResolvedMcd> &mcd_table,
    const std::vector<TileShape> &shapes,
    const std::vector<Sprite32x40> &sprites
);

} // namespace tftd
