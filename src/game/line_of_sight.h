#pragma once

#include "loaders/tftd_formats.h"

#include <godot_cpp/variant/vector3.hpp>
#include <godot_cpp/variant/vector3i.hpp>
#include <vector>

namespace tftd {

enum class VoxelHitType {
    NONE = 0,
    TERRAIN,
    UNIT
};

struct UnitVoxelBox {
    int unit_index = -1;
    godot::Vector3i tile;
    int base_z_offset = 0; // Terrain t_level offset in voxels
    uint8_t loft_id = 3;   // 3 = aquanaut, 2 = aquatoid; a large unit has one outline per tile instead
    int height = 22;       // Standing unit height in voxels (out of 24)
    bool alive = true;
    int size = 1; // 2: covers 2 x 2 tiles, `tile` is the north-west one
};

struct VoxelHit {
    VoxelHitType type = VoxelHitType::NONE;
    godot::Vector3i tile = godot::Vector3i(-1, -1, -1);
    godot::Vector3i voxel = godot::Vector3i(-1, -1, -1);
    int part = -1;       // 0=floor, 1=west_wall, 2=north_wall, 3=object
    int unit_index = -1; // Index into UnitVoxelBox list
};

godot::Vector3i unit_eye_voxel(const UnitVoxelBox &unit);
// The middle of the unit, `height` voxels above its feet.
godot::Vector3i unit_middle_voxel(const UnitVoxelBox &unit, int height);
godot::Vector3 voxel_to_world(const godot::Vector3i &voxel);

// 3D DDA voxel ray trace over 16x16x24 voxels per tile (12 loft layers x 2 voxels)
VoxelHit trace_voxel_ray(
    const MapData &map,
    const std::vector<ResolvedMcd> &mcd_table,
    const std::vector<LoftSlice> &loftemps,
    const std::vector<UnitVoxelBox> &units,
    const godot::Vector3i &origin_voxel,
    const godot::Vector3 &direction,
    int max_voxels,
    int ignore_unit_index = -1,
    const godot::Vector3i &own_tile = godot::Vector3i(-1, -1, -1), // floor and object here are ignored
    int own_size = 1
);

// Both need the target within 20 tiles and inside the 90 degree facing cone.
bool tile_visible(
    const MapData &map,
    const std::vector<ResolvedMcd> &mcd_table,
    const std::vector<LoftSlice> &loftemps,
    const godot::Vector3i &from_tile,
    const godot::Vector3i &eye_voxel,
    int facing,
    const godot::Vector3i &tile
);

bool unit_sees_unit(
    const MapData &map,
    const std::vector<ResolvedMcd> &mcd_table,
    const std::vector<LoftSlice> &loftemps,
    const UnitVoxelBox &viewer,
    int facing,
    const UnitVoxelBox &target
);

} // namespace tftd
