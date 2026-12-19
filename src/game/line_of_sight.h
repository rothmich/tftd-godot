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

// What the original marks seen of a tile, one byte a tile (its SEEMAP): the west wall, the north wall, and the floor
// with the object and all that lies there. Once set, never cleared.
enum : uint8_t { SEEN_WEST = 1, SEEN_NORTH = 2, SEEN_GROUND = 4, SEEN_ALL = 7 };

// One unit's look round over the tiles, as the original takes it (TACTICAL 0004c9c0, see docs/original_sight.md): lines
// from its tile across the two eighths either side of its facing, along each until a wall or object that stops sight;
// up and down only through gaps in the floors. Sets bits in `seen` (one byte a tile, (z * rows + y) * cols + x). The
// light plays no part. `range` 20 (the game's): 21 tiles straight on, 14 on the slant.
void look_round(
    const MapData &map,
    const std::vector<ResolvedMcd> &mcd_table,
    const godot::Vector3i &from,
    int facing,
    int range,
    std::vector<uint8_t> &seen
);

// A look up or down (`up` +1 or -1), which the original takes when the player moves the view a level up or down with
// an aquanaut selected (TACTICAL 00029bb0, 0004e3e0): lines across the one eighth of the round clockwise of the
// facing's left edge (as `fan` 0 for north: north to north-west), from straight up or down to shallow, through gaps in
// the floors.
void look_vertically(
    const MapData &map,
    const std::vector<ResolvedMcd> &mcd_table,
    const godot::Vector3i &from,
    int facing,
    int up,
    int range,
    std::vector<uint8_t> &seen
);

} // namespace tftd
