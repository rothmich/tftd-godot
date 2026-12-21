#include "game/doors.h"

#include <algorithm>
#include <cstdlib>
#include <limits>

namespace tftd {

namespace {

struct WallRef {
    int x = 0;
    int y = 0;
    int z = 0;
    bool north = false;
};

bool in_bounds(const MapData &map, int x, int y, int z) {
    return x >= 0 && x < static_cast<int>(map.cols) &&
           y >= 0 && y < static_cast<int>(map.rows) &&
           z >= 0 && z < static_cast<int>(map.levels);
}

uint16_t &wall_slot(MapTile &tile, bool north) {
    return north ? tile.north_wall : tile.west_wall;
}

uint16_t wall_slot(const MapTile &tile, bool north) {
    return north ? tile.north_wall : tile.west_wall;
}

bool valid_alt_index(const std::vector<ResolvedMcd> &mcd, uint16_t index, uint16_t &out_alt) {
    if (index == 0 || index >= mcd.size()) {
        return false;
    }
    const uint8_t local_alt = mcd[index].rec.alt_mcd;
    // Local alt_mcd == 0 means no alternate state in TFTD MCD packs.
    if (local_alt == 0) {
        return false;
    }
    const uint64_t global_alt = static_cast<uint64_t>(mcd[index].mcd_offset) + local_alt;
    if (global_alt == index ||
        global_alt >= mcd.size() ||
        global_alt > std::numeric_limits<uint16_t>::max()) {
        return false;
    }
    out_alt = static_cast<uint16_t>(global_alt);
    return true;
}

bool is_sliding_door(const std::vector<ResolvedMcd> &mcd, uint16_t index) {
    return mcd[index].rec.ufo_door != 0;
}

void push_unique(std::vector<godot::Vector3i> &out, const godot::Vector3i &tile) {
    if (std::find(out.begin(), out.end(), tile) == out.end()) {
        out.push_back(tile);
    }
}

bool orthogonal_wall_between(const godot::Vector3i &from, const godot::Vector3i &to, WallRef &out) {
    if (from.z != to.z) {
        return false;
    }
    const int dx = to.x - from.x;
    const int dy = to.y - from.y;
    if (std::abs(dx) + std::abs(dy) != 1) {
        return false;
    }
    // west_wall sits on the west edge of its tile; north_wall on the north edge.
    if (dx == 1) {
        out = {to.x, to.y, from.z, false};
    } else if (dx == -1) {
        out = {from.x, from.y, from.z, false};
    } else if (dy == 1) {
        out = {to.x, to.y, from.z, true};
    } else {
        out = {from.x, from.y, from.z, true};
    }
    return true;
}

} // namespace

bool DoorKeeper::is_closed_door(const std::vector<ResolvedMcd> &mcd, uint16_t index) {
    if (index == 0 || index >= mcd.size()) {
        return false;
    }
    const McdRecord &rec = mcd[index].rec;
    if (rec.ufo_door == 0 && rec.door == 0) {
        return false;
    }
    uint16_t alt = 0;
    return valid_alt_index(mcd, index, alt);
}

bool DoorKeeper::swung(const std::vector<ResolvedMcd> &mcd, uint16_t index, bool north_frame) {
    uint16_t shut = 0, reverse = 0;
    if (!valid_alt_index(mcd, index, shut) || !valid_alt_index(mcd, shut, reverse) || reverse != index) return false;
    const auto &leaf = mcd[index].rec;
    const auto &frame = mcd[shut].rec;
    return frame.door && !frame.ufo_door && !leaf.ufo_door &&
           frame.tile_type == (north_frame ? 2 : 1) && leaf.tile_type == (north_frame ? 1 : 2);
}

std::vector<godot::Vector3i> DoorKeeper::close_for_step(
    MapData &map, const std::vector<ResolvedMcd> &mcd,
    const godot::Vector3i &from, const godot::Vector3i &to, int unit_size
) {
    std::vector<godot::Vector3i> changed;
    if (from.z != to.z) return changed;
    const int size = std::max(1,unit_size);
    // Only the leading edge crosses a new boundary. A west frame swings
    // north, and a north frame swings west. No transient door list is needed.
    for (int axis = 0; axis < 2; ++axis) {
        if (from[axis] == to[axis]) continue;
        const int cross = 1-axis;
        const bool north_frame = axis == 0;
        godot::Vector3i wall = from;
        wall[axis] = to[axis] > from[axis] ? from[axis]+size : from[axis];
        for (int i=0; i<size; ++i) {
            wall[cross] = (to[axis] > from[axis] ? to[cross] : from[cross]) + i;
            if (!in_bounds(map, wall.x, wall.y, wall.z)) continue;
            uint16_t &slot = wall_slot(map.at(wall.x,wall.y,wall.z),north_frame);
            if (!swung(mcd,slot,north_frame)) continue;
            uint16_t shut = 0;
            if (!valid_alt_index(mcd,slot,shut)) continue;
            slot = shut;
            push_unique(changed,wall);
        }
    }
    return changed;
}

int DoorKeeper::crossing_cost(
    const MapData &map,
    const std::vector<ResolvedMcd> &mcd,
    const godot::Vector3i &from,
    const godot::Vector3i &to
) {
    if (from.z != to.z || !in_bounds(map, from.x, from.y, from.z) || !in_bounds(map, to.x, to.y, to.z)) {
        return 0;
    }
    const int dx = to.x - from.x;
    const int dy = to.y - from.y;
    if (std::abs(dx) > 1 || std::abs(dy) > 1 || (dx == 0 && dy == 0)) {
        return 0;
    }
    auto door_tu = [&](int x, int y, bool north) -> int {
        if (!in_bounds(map, x, y, from.z)) return 0;
        const uint16_t idx = wall_slot(map.at(x, y, from.z), north);
        return !swung(mcd, idx, north) && is_closed_door(mcd, idx) ? static_cast<int>(mcd[idx].rec.tu_walk) : 0;
    };
    if (dx == 0 || dy == 0) {
        return dy != 0 ? door_tu(from.x, std::max(from.y, to.y), true) : door_tu(std::max(from.x, to.x), from.y, false);
    }
    // On the slant no door opens, as in the game: a sliding door there is a wall (the pathfinder's business), a
    // hinged one only costs its time and stays shut.
    return door_tu(from.x, std::max(from.y, to.y), true) + door_tu(to.x, std::max(from.y, to.y), true) +
           door_tu(std::max(from.x, to.x), from.y, false) + door_tu(std::max(from.x, to.x), to.y, false);
}

std::vector<godot::Vector3i> DoorKeeper::open_for_step(
    MapData &map,
    const std::vector<ResolvedMcd> &mcd,
    const godot::Vector3i &from,
    const godot::Vector3i &to,
    int unit_size
) {
    std::vector<godot::Vector3i> changed;
    if (from.z != to.z || !in_bounds(map, from.x, from.y, from.z) || !in_bounds(map, to.x, to.y, to.z)) {
        return changed;
    }
    const int dx = to.x - from.x;
    const int dy = to.y - from.y;
    if (std::abs(dx) + std::abs(dy) != 1) { // only a straight step opens a door
        return changed;
    }

    const int size = std::max(1, unit_size);

    auto try_open_line = [&](int wx, int wy, int wz, bool north_wall) {
        if (!in_bounds(map, wx, wy, wz)) {
            return;
        }
        const uint16_t seed_idx = wall_slot(map.at(wx, wy, wz), north_wall);
        if (swung(mcd, seed_idx, north_wall) || !is_closed_door(mcd, seed_idx)) {
            return;
        }

        const bool sliding = is_sliding_door(mcd, seed_idx);
        // west_wall runs along y; north_wall runs along x.
        const int step_x = north_wall ? 1 : 0;
        const int step_y = north_wall ? 0 : 1;

        // As the game: the leaf crossed, the next one along the wall (or else the one before), and a third beyond
        // either: three at most. A hinged door moves alone.
        auto sliding_at = [&](int k) {
            const int nx = wx + k * step_x, ny = wy + k * step_y;
            if (!sliding || !in_bounds(map, nx, ny, wz)) return false;
            const uint16_t nidx = wall_slot(map.at(nx, ny, wz), north_wall);
            return is_closed_door(mcd, nidx) && is_sliding_door(mcd, nidx);
        };
        int lo = 0, hi = 0;
        if (sliding_at(1)) {
            hi = 1;
            if (sliding_at(2)) hi = 2;
            else if (sliding_at(-1)) lo = -1;
        } else if (sliding_at(-1)) {
            lo = -1;
            if (sliding_at(-2)) lo = -2;
        }

        OpenDoor group;
        for (int k = lo; k <= hi; ++k) {
            const int lx = wx + k * step_x;
            const int ly = wy + k * step_y;
            uint16_t &slot = wall_slot(map.at(lx, ly, wz), north_wall);
            uint16_t open_idx = 0;
            if (!valid_alt_index(mcd, slot, open_idx)) {
                continue;
            }
            const uint16_t closed_idx = slot;
            slot = open_idx;
            push_unique(changed, godot::Vector3i(lx, ly, wz));
            opened_sliding = sliding;
            if (sliding) {
                group.leaves.push_back({lx, ly, wz, north_wall, closed_idx, open_idx});
            }
        }
        // Only sliders close at turn end. A hinge closes when its swung edge is crossed.
        if (sliding && !group.leaves.empty()) {
            _open_doors.push_back(std::move(group));
        }
    };

    // Every wall edge the step crosses, for each tile of the unit: a step on the slant crosses four.
    for (int i = 0; i < size * size; ++i) {
        const int fx = from.x + i % size, fy = from.y + i / size;
        if (dx != 0) {
            try_open_line(std::max(fx, fx + dx), fy, from.z, false);
            if (dy != 0) try_open_line(std::max(fx, fx + dx), fy + dy, from.z, false);
        }
        if (dy != 0) {
            try_open_line(fx, std::max(fy, fy + dy), from.z, true);
            if (dx != 0) try_open_line(fx + dx, std::max(fy, fy + dy), from.z, true);
        }
    }

    return changed;
}

std::vector<godot::Vector3i> DoorKeeper::close_all(
    MapData &map,
    const std::vector<ResolvedMcd> &mcd,
    const OccupiedSet &living_units
) {
    (void)mcd;
    std::vector<godot::Vector3i> changed;
    std::vector<OpenDoor> remaining;
    remaining.reserve(_open_doors.size());

    for (auto &door : _open_doors) {
        bool any_intact = false;
        bool blocked = false;

        for (const OpenLeaf &leaf : door.leaves) {
            if (!in_bounds(map, leaf.x, leaf.y, leaf.z)) {
                continue;
            }
            if (wall_slot(map.at(leaf.x, leaf.y, leaf.z), leaf.north) == leaf.open_index) {
                any_intact = true;
            }
            const godot::Vector3i side_a(leaf.x, leaf.y, leaf.z);
            const godot::Vector3i side_b = leaf.north
                ? godot::Vector3i(leaf.x, leaf.y - 1, leaf.z)
                : godot::Vector3i(leaf.x - 1, leaf.y, leaf.z);
            if (living_units.contains(side_a) && living_units.contains(side_b)) { // a large unit across it; nobody else holds it
                blocked = true;
            }
        }

        if (!any_intact) {
            continue;
        }
        if (blocked) {
            remaining.push_back(std::move(door));
            continue;
        }

        for (const OpenLeaf &leaf : door.leaves) {
            if (!in_bounds(map, leaf.x, leaf.y, leaf.z)) {
                continue;
            }
            uint16_t &slot = wall_slot(map.at(leaf.x, leaf.y, leaf.z), leaf.north);
            // Skip leaves destroyed or altered while open so they never respawn.
            if (slot == leaf.open_index) {
                slot = leaf.closed_index;
                push_unique(changed, godot::Vector3i(leaf.x, leaf.y, leaf.z));
            }
        }
    }

    _open_doors = std::move(remaining);
    return changed;
}

void DoorKeeper::clear() {
    _open_doors.clear();
}

} // namespace tftd
