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

// ---- The original's look round over the tiles (TACTICAL 0004c9c0, 0004d190, 0004d2e0, 00030000) ----

namespace {

// The eighths of the round (table 0004c8c0): the straight step and the slanting one that bound each.
constexpr int8_t STRAIGHT[8][2] = {{0, -1}, {0, -1}, {1, 0}, {1, 0}, {0, 1}, {0, 1}, {-1, 0}, {-1, 0}};
constexpr int8_t SLANT[8][2] = {{-1, -1}, {1, -1}, {1, -1}, {1, 1}, {1, 1}, {-1, 1}, {-1, 1}, {-1, -1}};

// One step along a line of an eighth (00030000): `err` starts at range, `dist` at 0; a straight step adds 2 to dist, a
// slanting one 3.
inline void line_step(int octant, int slope, int range, int &x, int &y, int &err, int &dist) {
    err -= slope;
    if (err > 0) {
        x += STRAIGHT[octant][0];
        y += STRAIGHT[octant][1];
        dist += 2;
    } else {
        err += range * 2;
        x += SLANT[octant][0];
        y += SLANT[octant][1];
        dist += 3;
    }
}

struct SightMap {
    const MapData &map;
    const std::vector<ResolvedMcd> &mcd;
    std::vector<uint8_t> &seen;

    const McdRecord *rec(uint16_t part) const { return part != 0 && part < mcd.size() ? &mcd[part].rec : nullptr; }
    // Nothing (0) is the game's blank: no floor, and sight goes through.
    bool stops(uint16_t part) const { const McdRecord *r = rec(part); return r && r->stop_los; }
    bool big_stop(uint16_t part) const { const McdRecord *r = rec(part); return r && r->big_wall && r->stop_los; }
    bool no_floor(uint16_t part) const { const McdRecord *r = rec(part); return !r || r->no_floor; }
    const MapTile &at(int x, int y, int z) const { return map.at(x, y, z); }
    uint8_t &bits(int x, int y, int z) const { return seen[(static_cast<size_t>(z) * map.rows + y) * map.cols + x]; }

    // One step of a line from (fx, fy) to the next tile (x, y), on level z (0004d2e0). A wall faced across is seen
    // even if it stops the line; the tile is seen if the line gets into it, and an object there that stops sight
    // ends the line after it. On the slant the line gets through by either way round the corner. `mark` false: only
    // whether it gets through.
    bool step(int x, int y, int z, int fx, int fy, bool mark) const {
        const int dx = x - fx, dy = y - fy;
        const MapTile &t = at(x, y, z), &f = at(fx, fy, z);
        uint8_t &s = bits(x, y, z);
        bool open;
        if (dx == 0 && dy == -1) { // north
            open = !stops(f.north_wall);
        } else if (dx == 1 && dy == -1) { // north-east: by the tile north, or by the tile east
            const MapTile &n = at(fx, fy - 1, z), &e = at(fx + 1, fy, z);
            bool a = !stops(f.north_wall) && !big_stop(n.object);
            const bool b = !stops(e.west_wall) && !stops(e.north_wall) && !big_stop(e.object);
            if (mark && a) s |= SEEN_WEST;
            if (stops(t.west_wall)) a = false;
            open = a || b;
        } else if (dx == 1 && dy == 0) { // east
            if (mark) s |= SEEN_WEST;
            open = !stops(t.west_wall);
        } else if (dx == 1 && dy == 1) { // south-east: by the tile east, or by the tile south
            const MapTile &e = at(fx + 1, fy, z), &so = at(fx, fy + 1, z);
            bool a = !stops(e.west_wall) && !big_stop(e.object);
            bool b = !stops(so.north_wall) && !big_stop(so.object);
            if (mark && a) s |= SEEN_NORTH;
            if (mark && b) s |= SEEN_WEST;
            if (stops(t.north_wall)) a = false;
            if (stops(t.west_wall)) b = false;
            open = a || b;
        } else if (dx == 0 && dy == 1) { // south
            if (mark) s |= SEEN_NORTH;
            open = !stops(t.north_wall);
        } else if (dx == -1 && dy == 1) { // south-west: by the tile west, or by the tile south
            const MapTile &w = at(fx - 1, fy, z), &so = at(fx, fy + 1, z);
            bool a = !stops(f.west_wall) && !big_stop(w.object);
            const bool b = !stops(so.north_wall) && !stops(so.west_wall) && !big_stop(so.object);
            if (mark && a) s |= SEEN_NORTH;
            if (stops(t.north_wall)) a = false;
            open = a || b;
        } else if (dx == -1 && dy == 0) { // west
            open = !stops(f.west_wall);
        } else { // north-west: by the tile north, or by the tile west
            const MapTile &n = at(fx, fy - 1, z), &w = at(fx - 1, fy, z);
            const bool a = !stops(f.north_wall) && !stops(n.west_wall) && !big_stop(n.object);
            const bool b = !stops(f.west_wall) && !stops(w.north_wall) && !big_stop(w.object);
            open = a || b;
        }
        if (mark && open) {
            s |= SEEN_ALL;
            if (stops(t.object)) open = false;
        }
        return open;
    }

    // Lines across one eighth of the round (0004d190): from straight along `octant`'s side (0 north-north-west, 1
    // north-north-east, 2 east-north-east, ... clockwise) to its diagonal, 21 of them, each a step of 2 straight or 3
    // on the slant until 2 * range + 1 is reached (00030000).
    // The floor between levels z and nz (one apart) lets sight through.
    bool floor_gap(int x, int y, int z, int nz) const {
        return no_floor(at(x, y, std::max(z, nz)).floor);
    }

    void fan(int x0, int y0, int z, int octant, int range) const {
        const int o = ((octant % 8) + 8) % 8;
        const int whole = range * 2;
        for (int slope = 0; slope < whole + 1; slope += 2) {
            int x = x0, y = y0, err = range, dist = 0;
            bool open = true;
            while (dist < whole + 1 && open) {
                const int px = x, py = y;
                line_step(o, slope, range, x, y, err, dist);
                if (x < 0 || y < 0 || x >= map.cols || y >= map.rows) break;
                open = step(x, y, z, px, py, true);
            }
        }
    }
};

} // namespace

void look_round(
    const MapData &map,
    const std::vector<ResolvedMcd> &mcd_table,
    const Vector3i &from,
    int facing,
    int range,
    std::vector<uint8_t> &seen
) {
    if (from.x < 0 || from.y < 0 || from.z < 0 || from.x >= map.cols || from.y >= map.rows || from.z >= map.levels) return;
    if (seen.size() != map.tiles.size()) seen.assign(map.tiles.size(), 0);
    const SightMap sm{map, mcd_table, seen};
    const int f = ((facing % 8) + 8) % 8;
    sm.bits(from.x, from.y, from.z) |= SEEN_ALL;
    sm.fan(from.x, from.y, from.z, f, range);
    sm.fan(from.x, from.y, from.z, f + 1, range);

    // Up and down: one tile on in the facing a level, to where a gap in the floor lets it through, then round there.
    static constexpr int8_t DIR[8][2] = {{0, -1}, {1, -1}, {1, 0}, {1, 1}, {0, 1}, {-1, 1}, {-1, 0}, {-1, -1}};
    const int dx = DIR[f][0], dy = DIR[f][1];
    // Up: the level moves on with every tile, through a floor or not; the floor looked through is the one above.
    int x = from.x, y = from.y, z = from.z;
    for (int n = from.z + 1; n < map.levels; ++n) {
        x += dx;
        y += dy;
        if (x < 0 || y < 0 || x >= map.cols || y >= map.rows) continue;
        if (!sm.step(x, y, z, x - dx, y - dy, false)) break;
        ++z;
        if (!sm.no_floor(map.at(x, y, z).floor)) continue;
        sm.bits(x, y, z) |= SEEN_ALL;
        sm.fan(x, y, z, f, range);
        sm.fan(x, y, z, f + 1, range);
    }
    // Down: the level moves on only through a gap in the floor of the tile reached (as the game has it).
    x = from.x;
    y = from.y;
    z = from.z;
    for (int n = from.z - 1; n >= 0; --n) {
        x += dx;
        y += dy;
        if (x < 0 || y < 0 || x >= map.cols || y >= map.rows) continue;
        if (!sm.step(x, y, z, x - dx, y - dy, false)) break;
        if (!sm.no_floor(map.at(x, y, z).floor)) continue;
        --z;
        sm.bits(x, y, z) |= SEEN_ALL;
        sm.fan(x, y, z, f, range);
        sm.fan(x, y, z, f + 1, range);
    }
}

void look_vertically(
    const MapData &map,
    const std::vector<ResolvedMcd> &mcd_table,
    const Vector3i &from,
    int facing,
    int up,
    int range,
    std::vector<uint8_t> &seen
) {
    if (from.x < 0 || from.y < 0 || from.z < 0 || from.x >= map.cols || from.y >= map.rows || from.z >= map.levels) return;
    if (up == 0) return;
    up = up > 0 ? 1 : -1;
    if (seen.size() != map.tiles.size()) seen.assign(map.tiles.size(), 0);
    const SightMap sm{map, mcd_table, seen};
    const int o = ((facing % 8) + 8) % 8;
    const int whole = range * 2;
    auto inside = [&](int x, int y) { return x >= 0 && y >= 0 && x < map.cols && y < map.rows; };
    // Steep: a level every step, and a step across every 10 / rise levels (rise 0: straight up or down).
    for (int rise = 0; rise < 11; rise += 2) {
        for (int slope = 0; slope < whole + 1; slope += 2) {
            int x = from.x, y = from.y, z = from.z, err = range, dist = 0, zerr = 5;
            bool open = true;
            while (dist < whole + 1 && open) {
                zerr -= rise;
                const bool across = zerr <= 0;
                if (across) zerr += 10;
                const int nz = z + up;
                if (nz < 0 || nz >= map.levels || !sm.floor_gap(x, y, z, nz)) break;
                z = nz;
                if (!across) {
                    sm.bits(x, y, z) |= SEEN_ALL;
                    continue;
                }
                const int px = x, py = y;
                line_step(o, slope, range, x, y, err, dist);
                if (!inside(x, y)) break;
                open = sm.step(x, y, z, px, py, true);
            }
        }
    }
    // Shallow: a step across every time, and a level every run / 10 steps (run 12 to 60).
    for (int run = 12; run < 61; run += 2) {
        for (int slope = 0; slope < whole + 1; slope += 2) {
            int x = from.x, y = from.y, z = from.z, err = range, dist = 0, zerr = run / 2;
            bool open = true;
            while (dist < whole + 1 && open) {
                zerr -= 10;
                if (zerr <= 0) {
                    zerr += run;
                    const int nz = z + up;
                    if (nz < 0 || nz >= map.levels || !sm.floor_gap(x, y, z, nz)) break;
                    z = nz;
                }
                const int px = x, py = y;
                line_step(o, slope, range, x, y, err, dist);
                if (!inside(x, y)) break;
                open = sm.step(x, y, z, px, py, true);
            }
        }
    }
}

} // namespace tftd
