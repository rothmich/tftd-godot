#pragma once

#include "loaders/tftd_formats.h"

#include <godot_cpp/variant/vector3i.hpp>
#include <vector>

namespace tftd {

struct BlastTile {
    godot::Vector3i tile;
    int power; // what is left of the blast here
};

// How an explosion spreads from `center`: it loses power with every tile, more from level to level, and in everything
// it has to pass. The strongest way to each tile counts. After OpenXcom's TileEngine::explode.
std::vector<BlastTile> spread_blast(
    const MapData &map, const std::vector<ResolvedMcd> &mcd_table, const godot::Vector3i &center, int power, int radius);

} // namespace tftd
