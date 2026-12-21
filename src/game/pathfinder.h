#pragma once

#include "loaders/tftd_formats.h"

#include <godot_cpp/variant/vector3i.hpp>
#include <string>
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

// Our departures from the original's step rules, as data (EXTRA_CLIMBS in pathfinder.cpp): marks the parts of the MCD
// set `set`, whose first record is `first` in the combined table, that a step it names may now reach.
void mark_extra_climbs(std::vector<ResolvedMcd> &table, const std::string &set, uint32_t first);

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
    bool fits_step(const godot::Vector3i &pos, bool open_west, bool open_north) const;
    const MapData &_map;
    const std::vector<ResolvedMcd> &_mcd;
    int _size;
    bool _flies;
    // The level the walking unit stands on when the way is planned (-1: the step's own). The game tests one corner of a
    // step to the north-west on it, not on the level of the step (TACTICAL.elf 0x3f750).
    mutable int _unit_z = -1;

    const McdRecord *get_mcd(uint16_t idx) const;
    bool in_bounds(int x, int y, int z) const;
    bool climbs_past(uint16_t from, uint16_t onto, uint16_t corner) const; // see EXTRA_CLIMBS in pathfinder.cpp
    bool is_wall_blocked(int x, int y, int z, int dx, int dy, int doors_too) const; // doors_too: closed doors count
    bool is_tile_passable(int x, int y, int z) const;
    bool tile_has_support(const godot::Vector3i &pos) const;
    bool strike_open(const godot::Vector3i &from, const godot::Vector3i &to) const;
    // The part a unit stands on, as the game picks it: the object if there is one, else the floor (null: none, which
    // the game takes for its blank record: no floor, height 0, 4 TU).
    const McdRecord *part_at(int x, int y, int z) const;
    bool lifts(const godot::Vector3i &pos) const; // standing here, the game puts the unit on the level above
    godot::Vector3i lifted(godot::Vector3i pos) const;
    // One tile of a unit taking a step in a direction: where it ends up (up a level, or fallen) and the TU, -1: no.
    int tile_step(const godot::Vector3i &from, int dx, int dy, godot::Vector3i &land) const;
    int vertical_cost(const godot::Vector3i &from, int dz) const; // grav lifts, and swimming up or down
    // The whole unit taking a step in a direction (dir 0..7) or straight up (8) or down (9): -1 if it cannot.
    int unit_step(const godot::Vector3i &from, int dir, const OccupiedSet &occupied, godot::Vector3i &to) const;
};

} // namespace tftd
