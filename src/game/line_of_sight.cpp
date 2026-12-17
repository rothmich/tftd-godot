#include "game/line_of_sight.h"
#include "mesh/voxel_mesh_builder.h"

#include <algorithm>
#include <cmath>
#include <limits>

using namespace godot;

namespace tftd {

static constexpr float DIR_VX[8] = {  0.0f,  0.7071f, 1.0f,  0.7071f, 0.0f, -0.7071f, -1.0f, -0.7071f };
static constexpr float DIR_VY[8] = { -1.0f, -0.7071f, 0.0f,  0.7071f, 1.0f,  0.7071f,  0.0f, -0.7071f };

// Outlines of the four tiles of a large unit: north-west, north-east, south-west, south-east.
static constexpr uint8_t LARGE_LOFTS[4] = {92, 89, 90, 91};

Vector3i unit_middle_voxel(const UnitVoxelBox &u, int height) {
    return Vector3i(u.tile.x * 16 + u.size * 8, u.tile.y * 16 + u.size * 8, u.tile.z * 24 + u.base_z_offset + height);
}

Vector3i unit_eye_voxel(const UnitVoxelBox &u) {
    return unit_middle_voxel(u, 18);
}

Vector3 voxel_to_world(const Vector3i &voxel) {
    return Vector3(
        (voxel.x + 0.5f) * (TILE_XY / 16.0f),
        (voxel.z + 0.5f) * (TILE_Z / 24.0f),
        (voxel.y + 0.5f) * (TILE_XY / 16.0f)
    );
}

static bool check_voxel(
    const MapData &map,
    const std::vector<ResolvedMcd> &mcd_table,
    const std::vector<LoftSlice> &loftemps,
    const std::vector<UnitVoxelBox> &units,
    const Vector3i &v,
    int ignore_unit_index,
    const Vector3i &own_tile,
    int own_size,
    VoxelHit &out_hit
) {
    const int tx = v.x / 16;
    const int ty = v.y / 16;
    const int tz = v.z / 24;

    if (tx < 0 || tx >= map.cols || ty < 0 || ty >= map.rows || tz < 0 || tz >= map.levels) {
        return false;
    }

    const int lx = v.x % 16;
    const int ly = v.y % 16;
    const int lz = v.z % 24;
    const int loft_layer = lz / 2; // 12 loft layers, 2 voxels each

    // 1. Check units in this tile
    for (const auto &u : units) {
        if (!u.alive || u.unit_index == ignore_unit_index) continue;
        const int qx = tx - u.tile.x, qy = ty - u.tile.y;
        if (qx < 0 || qx >= u.size || qy < 0 || qy >= u.size) continue;

        // On raised ground a unit reaches into the level above, so compare absolute heights.
        const int local_z = v.z - (u.tile.z * 24 + u.base_z_offset);
        if (local_z < 0 || local_z >= u.height) continue;

        const uint8_t loft_id = u.size > 1 ? LARGE_LOFTS[qy * 2 + qx] : u.loft_id;
        if (loft_id < loftemps.size() && loftemps[loft_id].is_solid(lx, ly)) {
            out_hit.type = VoxelHitType::UNIT;
            out_hit.tile = u.tile;
            out_hit.voxel = v;
            out_hit.unit_index = u.unit_index;
            return true;
        }
    }

    // 2. Check terrain parts (floor, west_wall, north_wall, object)
    const MapTile &tile = map.at(tx, ty, tz);
    const uint16_t parts[4] = { tile.floor, tile.west_wall, tile.north_wall, tile.object };

    const bool own = tz == own_tile.z && tx >= own_tile.x && tx < own_tile.x + own_size && ty >= own_tile.y && ty < own_tile.y + own_size;
    for (int p = 0; p < 4; ++p) {
        const uint16_t mcd_idx = parts[p];
        if (mcd_idx == 0 || mcd_idx >= mcd_table.size()) continue;
        if (own && (p == 0 || p == 3)) continue;

        const uint8_t loft_idx = mcd_table[mcd_idx].rec.loft[loft_layer];
        if (loft_idx == 0 || loft_idx >= loftemps.size()) continue;

        if (loftemps[loft_idx].is_solid(lx, ly)) {
            out_hit.type = VoxelHitType::TERRAIN;
            out_hit.tile = Vector3i(tx, ty, tz);
            out_hit.voxel = v;
            out_hit.part = p;
            return true;
        }
    }

    return false;
}

VoxelHit trace_voxel_ray(
    const MapData &map,
    const std::vector<ResolvedMcd> &mcd_table,
    const std::vector<LoftSlice> &loftemps,
    const std::vector<UnitVoxelBox> &units,
    const Vector3i &origin_voxel,
    const Vector3 &direction,
    int max_voxels,
    int ignore_unit_index,
    const Vector3i &own_tile,
    int own_size
) {
    VoxelHit hit;
    const float len = direction.length();
    if (len < 1e-6f) return hit;

    const Vector3 d = direction / len;
    int vx = origin_voxel.x;
    int vy = origin_voxel.y;
    int vz = origin_voxel.z;

    const int max_x = map.cols * 16;
    const int max_y = map.rows * 16;
    const int max_z = map.levels * 24;

    const int step_x = (d.x >= 0.0f) ? 1 : -1;
    const int step_y = (d.y >= 0.0f) ? 1 : -1;
    const int step_z = (d.z >= 0.0f) ? 1 : -1;

    constexpr float INF = std::numeric_limits<float>::infinity();
    const float t_delta_x = (std::abs(d.x) > 1e-6f) ? std::abs(1.0f / d.x) : INF;
    const float t_delta_y = (std::abs(d.y) > 1e-6f) ? std::abs(1.0f / d.y) : INF;
    const float t_delta_z = (std::abs(d.z) > 1e-6f) ? std::abs(1.0f / d.z) : INF;

    float t_max_x = (std::abs(d.x) > 1e-6f) ? (0.5f / std::abs(d.x)) : INF;
    float t_max_y = (std::abs(d.y) > 1e-6f) ? (0.5f / std::abs(d.y)) : INF;
    float t_max_z = (std::abs(d.z) > 1e-6f) ? (0.5f / std::abs(d.z)) : INF;

    for (int step = 0; step < max_voxels; ++step) {
        if (vx < 0 || vx >= max_x || vy < 0 || vy >= max_y || vz < 0 || vz >= max_z) {
            break;
        }

        if (step > 0 && check_voxel(map, mcd_table, loftemps, units, Vector3i(vx, vy, vz), ignore_unit_index, own_tile, own_size, hit)) {
            return hit;
        }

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
    }

    hit.voxel = Vector3i(vx, vy, vz);
    return hit;
}

static bool in_view_cone(const Vector3i &from, int facing, const Vector3i &to) {
    const float dx = static_cast<float>(to.x - from.x);
    const float dy = static_cast<float>(to.y - from.y);
    const float dist_sq = dx * dx + dy * dy;
    if (dist_sq > 400.0f) return false; // 20 tiles
    if (dist_sq < 0.01f) return true;
    const int f = ((facing % 8) + 8) % 8;
    return (dx * DIR_VX[f] + dy * DIR_VY[f]) / std::sqrt(dist_sq) >= 0.7070f; // +/- 45 degrees
}

bool tile_visible(
    const MapData &map,
    const std::vector<ResolvedMcd> &mcd_table,
    const std::vector<LoftSlice> &loftemps,
    const Vector3i &from_tile,
    const Vector3i &eye_voxel,
    int facing,
    const Vector3i &tile
) {
    if (tile == from_tile) return true;
    if (!in_view_cone(from_tile, facing, tile)) return false;

    static const std::vector<UnitVoxelBox> no_units; // units do not hide the ground behind them
    for (const int h : {12, 3, 22}) {
        const Vector3i target(tile.x * 16 + 8, tile.y * 16 + 8, tile.z * 24 + h);
        const Vector3 diff(target - eye_voxel);
        const int steps = std::abs(target.x - eye_voxel.x) + std::abs(target.y - eye_voxel.y) +
            std::abs(target.z - eye_voxel.z) + 1; // the walk moves along one axis at a time
        const VoxelHit hit = trace_voxel_ray(map, mcd_table, loftemps, no_units, eye_voxel, diff, steps, -1, from_tile);
        if (hit.type == VoxelHitType::NONE || hit.tile == tile) return true;
    }
    return false;
}

bool unit_sees_unit(
    const MapData &map,
    const std::vector<ResolvedMcd> &mcd_table,
    const std::vector<LoftSlice> &loftemps,
    const UnitVoxelBox &viewer,
    int facing,
    const UnitVoxelBox &target
) {
    if (!in_view_cone(viewer.tile, facing, target.tile)) return false;
    const std::vector<UnitVoxelBox> only_target{target};
    const Vector3i eye = unit_eye_voxel(viewer);
    for (const int h : {19, 12, 4}) {
        const Vector3i aim = unit_middle_voxel(target, h);
        const VoxelHit hit = trace_voxel_ray(
            map, mcd_table, loftemps, only_target, eye, Vector3(aim - eye), 1000, viewer.unit_index, viewer.tile, viewer.size);
        if (hit.type == VoxelHitType::UNIT) return true;
    }
    return false;
}

} // namespace tftd
