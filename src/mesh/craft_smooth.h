#pragma once

#include "loaders/tftd_formats.h"
#include "mesh/tile_shape.h"

#include <godot_cpp/variant/packed_color_array.hpp>
#include <godot_cpp/variant/packed_int32_array.hpp>
#include <godot_cpp/variant/packed_vector3_array.hpp>
#include <vector>

namespace tftd {

// The squad's craft as the player's game files have it, refined when the map is loaded: the solids of its tile parts
// are put together, their steps are drawn out into slopes and rounded edges, and each face takes the colour of its
// place in the part's picture, blended with its neighbours'. Nothing of this is stored.
struct SmoothMesh {
    godot::PackedVector3Array pos, nrm;
    godot::PackedColorArray col; // colour of the picture; alpha: how open the place is (ambient occlusion)
    godot::PackedInt32Array idx;
};

// shapes and art (the picture of each part) are indexed like mcd_table. Only the parts first..last are taken, in the
// tiles from (tx0, ty0), cols x rows of them. The result is for the given level, in the craft's own frame (from the first corner of its tiles).
SmoothMesh build_smooth_craft(
    const MapData &map,
    const std::vector<TileShape> &shapes,
    const std::vector<Sprite32x40> &art,
    size_t first, size_t last,
    int tx0, int ty0, int cols, int rows,
    int level,
    std::vector<int> *report = nullptr // if given: for each level, the painted pixels of its picture and how many have a solid behind them
);

} // namespace tftd
