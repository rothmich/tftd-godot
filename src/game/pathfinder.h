#pragma once

#include "loaders/tftd_formats.h"

#include <godot_cpp/variant/vector3i.hpp>
#include <unordered_set>
#include <vector>

namespace tftd {

struct Vec3iHash {
    size_t operator()(const godot::Vector3i &v) const noexcept {
        return (static_cast<size_t>(v.x) * 73856093u) ^
               (static_cast<size_t>(v.y) * 19349663u) ^
               (static_cast<size_t>(v.z) * 83492791u);
    }
};

using OccupiedSet = std::unordered_set<godot::Vector3i, Vec3iHash>;

struct PathResult {
    std::vector<godot::Vector3i> tiles; // Includes start at [0] and goal at back()
    std::vector<int> costs;              // TU for each step, one fewer than tiles
    int total_tu = 0;
    bool valid = false;
};

int direction_from_delta(int dx, int dy);
int turn_tu_cost(int from_dir, int to_dir);

class Pathfinder {
public:
    // size 2: a unit on 2 x 2 tiles, addressed by the north-west one. flies: needs no floor.
    Pathfinder(const MapData &map, const std::vector<ResolvedMcd> &mcd_table, int size = 1, bool flies = false);

    bool is_standable(const godot::Vector3i &pos) const; // the whole unit fits here
    bool has_support(const godot::Vector3i &pos) const;  // floor, or a full-height object below (any of its tiles)
    int tile_t_level(const godot::Vector3i &pos) const;
    // Do the two units stand next to each other on one level with no wall between them?
    bool can_strike(const godot::Vector3i &from, const godot::Vector3i &to, int target_size = 1) const;

    PathResult find_path(
        const godot::Vector3i &start,
        int start_facing,
        const godot::Vector3i &goal,
        int max_tu,
        const OccupiedSet &occupied
    ) const;

    std::vector<godot::Vector3i> get_reachable_tiles(
        const godot::Vector3i &start,
        int start_facing,
        int max_tu,
        const OccupiedSet &occupied
    ) const;

private:
    const MapData &_map;
    const std::vector<ResolvedMcd> &_mcd;
    int _size;
    bool _flies;

    const McdRecord *get_mcd(uint16_t idx) const;
    bool in_bounds(int x, int y, int z) const;
    bool is_wall_blocked(int x, int y, int z, int dx, int dy, bool doors_too) const; // doors_too: closed doors count
    bool is_tile_passable(int x, int y, int z) const;
    bool tile_has_support(const godot::Vector3i &pos) const;
    bool strike_open(const godot::Vector3i &from, const godot::Vector3i &to) const;
    int tile_step_cost(const godot::Vector3i &from, const godot::Vector3i &to) const;
    int step_tu_cost(const godot::Vector3i &from, const godot::Vector3i &to, const OccupiedSet &occupied) const;
};

} // namespace tftd
