#pragma once

#include "loaders/tftd_formats.h"
#include "mesh/tile_shape.h"

#include <godot_cpp/variant/packed_color_array.hpp>
#include <godot_cpp/variant/packed_int32_array.hpp>
#include <godot_cpp/variant/packed_vector2_array.hpp>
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
    godot::PackedVector2Array uv;    // where the point lies in the craft's picture (build_craft_picture)
    godot::PackedVector2Array shown; // x: 1 where the game's view shows the face, so the picture is its surface
};

// The craft's tile pictures, enlarged (big: for each part CRAFT_ART times 32 x 40, RGBA, alpha 0 where nothing is
// painted) and put together as the game draws them, one level under the other. Colours run on a little into the
// unpainted part, which keeps alpha 0, so that the border does not darken.
constexpr int CRAFT_ART = 4, CRAFT_LEVELS = 2;
struct CraftPicture {
    int w = 0, h = 0;
    std::vector<uint8_t> rgba;
};
CraftPicture build_craft_picture(
    const MapData &map, const std::vector<std::vector<uint8_t>> &big, size_t first, size_t last, int tx0, int ty0, int cols, int rows
);

// shapes and art (the picture of each part) are indexed like mcd_table. Only the parts first..last are taken, in the
// tiles from (tx0, ty0), cols x rows of them. The result is for the given level, in the craft's own frame (from the first corner of its tiles).
SmoothMesh build_smooth_craft(
    const MapData &map,
    const std::vector<TileShape> &shapes,
    const std::vector<Sprite32x40> &art,
    size_t first, size_t last,
    int tx0, int ty0, int cols, int rows,
    int level,
    std::vector<int> *report = nullptr, // if given: for each level, the painted pixels of its picture and how many have a solid behind them
    // If given, the craft is generated from the rules alone and no picture is used: what each part is (CraftRole
    // bits, indexed like shapes). The colour of a point is then (material / 255, how open the place is, 0), with the
    // materials of shaders/craft.gdshader.
    const std::vector<uint8_t> *roles = nullptr
);
enum CraftRole : uint8_t { CRAFT_WINDOW = 1, CRAFT_DOOR = 2, CRAFT_FITTING = 4, CRAFT_DECK = 8 };

} // namespace tftd
