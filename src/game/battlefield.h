#pragma once

#include "loaders/tftd_formats.h"

#include <cstdint>
#include <godot_cpp/variant/vector3i.hpp>
#include <string>
#include <vector>

namespace tftd {

struct Battlefield {
    MapData map;
    std::vector<std::string> sets; // MCD files, in the order the tile numbers count them
    std::vector<godot::Vector3i> squad; // tiles on the deck of the Triton
    std::vector<godot::Vector3i> aliens; // route nodes, those inside the alien sub first
    int aliens_inside = 0;
    godot::Vector3i triton{-1, -1, -1}; // first tile of the Triton's blocks
    uint16_t triton_first = 0, triton_last = 0; // its records in the combined table
    int craft_cols = 10, craft_rows = 20; // tiles of its map
    std::string plan; // what lies where, for the log
    godot::Vector3i uso{-1, -1, -1}; // first tile of the alien sub's map on the battlefield; -1: none
    std::string uso_map; // its map (UFO01..UFO08)
};

// Puts a battlefield of blocks_x by blocks_y map blocks of 10 x 10 tiles together as the original does: the Triton and an
// alien sub first, flat ground under them, one or more blocks of 20 x 20, and small ones in what is left.
// `terrain`: the name the map files share, as in CORAL00.MAP. The same seed gives the same battlefield.
Battlefield make_battlefield(
    const std::string &tftd_root,
    const std::string &terrain,
    const std::vector<std::string> &terrain_sets,
    uint32_t seed,
    int blocks_x,
    int blocks_y,
    const std::string &craft = "TRITON", // the squad's craft: the name its map and terrain files share
    const std::string &alien_sub = "" // the alien sub's map (UFO01..UFO08: a crash site's); "" one of the first four
);

// The squad's craft alone, as a battlefield sets it down: BLANKS and its own set, its map at the origin.
Battlefield craft_alone(const std::string &tftd_root, const std::string &craft);

// An alien sub alone, as a battlefield sets it down: BLANKS and the alien subs' sets, its map (MAPS/<map_name>.MAP,
// UFO01..UFO08) at the origin, nothing marked as the squad's craft.
Battlefield uso_alone(const std::string &tftd_root, const std::string &map_name);

} // namespace tftd
