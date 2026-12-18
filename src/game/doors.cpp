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

int DoorKeeper::crossing_cost(
    const MapData &map,
    const std::vector<ResolvedMcd> &mcd,
    const godot::Vector3i &from,
    const godot::Vector3i &to
) {
    if (!in_bounds(map, from.x, from.y, from.z) || !in_bounds(map, to.x, to.y, to.z)) {
        return 0;
    }
    WallRef wall;
    if (!orthogonal_wall_between(from, to, wall)) {
        return 0;
    }
    const uint16_t idx = wall_slot(map.at(wall.x, wall.y, wall.z), wall.north);
    if (!is_closed_door(mcd, idx)) {
        return 0;
    }
    return static_cast<int>(mcd[idx].rec.tu_walk);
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
    if (std::abs(dx) + std::abs(dy) != 1) {
        return changed;
    }

    const int size = std::max(1, unit_size);
    const bool north_wall = (dy != 0);

    auto try_open_line = [&](int wx, int wy, int wz) {
        if (!in_bounds(map, wx, wy, wz)) {
            return;
        }
        const uint16_t seed_idx = wall_slot(map.at(wx, wy, wz), north_wall);
        if (!is_closed_door(mcd, seed_idx)) {
            return;
        }

        const bool sliding = is_sliding_door(mcd, seed_idx);
        // west_wall runs along y; north_wall runs along x.
        const int step_x = north_wall ? 1 : 0;
        const int step_y = north_wall ? 0 : 1;

        int lo = 0;
        while (true) {
            const int nx = wx + (lo - 1) * step_x;
            const int ny = wy + (lo - 1) * step_y;
            if (!in_bounds(map, nx, ny, wz)) {
                break;
            }
            const uint16_t nidx = wall_slot(map.at(nx, ny, wz), north_wall);
            if (!is_closed_door(mcd, nidx) || is_sliding_door(mcd, nidx) != sliding) {
                break;
            }
            --lo;
        }

        int hi = 0;
        while (true) {
            const int nx = wx + (hi + 1) * step_x;
            const int ny = wy + (hi + 1) * step_y;
            if (!in_bounds(map, nx, ny, wz)) {
                break;
            }
            const uint16_t nidx = wall_slot(map.at(nx, ny, wz), north_wall);
            if (!is_closed_door(mcd, nidx) || is_sliding_door(mcd, nidx) != sliding) {
                break;
            }
            ++hi;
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
        // Only sliding doors auto-close; hinged doors stay open permanently.
        if (sliding && !group.leaves.empty()) {
            _open_doors.push_back(std::move(group));
        }
    };

    // Check every edge along the unit's leading face.
    if (dx == 1) {
        for (int j = 0; j < size; ++j) {
            try_open_line(from.x + size, from.y + j, from.z);
        }
    } else if (dx == -1) {
        for (int j = 0; j < size; ++j) {
            try_open_line(from.x, from.y + j, from.z);
        }
    } else if (dy == 1) {
        for (int i = 0; i < size; ++i) {
            try_open_line(from.x + i, from.y + size, from.z);
        }
    } else {
        for (int i = 0; i < size; ++i) {
            try_open_line(from.x + i, from.y, from.z);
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
            if (living_units.contains(side_a) || living_units.contains(side_b)) {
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
