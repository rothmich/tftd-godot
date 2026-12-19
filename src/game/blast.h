#pragma once

#include "loaders/tftd_formats.h"

#include <godot_cpp/variant/vector3i.hpp>
#include <vector>

namespace tftd {

struct BlastTile {
    godot::Vector3i tile;
    int power; // what is left of the blast here
};

// How an explosion spreads from `center`, by the original's rules (docs/original_terrain_damage.md): eight sweeps of
// lines on the level of the blast only; 10 power lost for every tile straight on (15 diagonally) and twice the HE
// block of every wall it passes and of every object it has gone through. `radius` is the game's: a line ends after
// radius + 1 tiles straight on. The strongest way to each tile counts.
std::vector<BlastTile> spread_blast(
    const MapData &map, const std::vector<ResolvedMcd> &mcd_table, const godot::Vector3i &center, int power, int radius);

} // namespace tftd
