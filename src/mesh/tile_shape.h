#pragma once

#include "loaders/tftd_formats.h"

#include <array>
#include <cstdint>
#include <vector>

namespace tftd {

// The solid that is drawn for one tile part (MCD record). The game's own collision layers only fit its artwork roughly:
// shelves are painted twice as high as they collide, plants are round hit boxes around a few twigs. So the shape is
// taken from the picture, and only its plan from the collision layers. Rules (sight, shots, movement) do not use this.
struct TileShape {
    static constexpr uint16_t EMPTY = 0xFFFF;   // no voxel
    static constexpr uint16_t PAINTED = 0xFFFE; // takes its colour from the picture projected onto it

    std::vector<uint16_t> voxels;   // 16 x 16 x 12; or the texel (row * 32 + column) that colours it. Empty: nothing to draw
    float art_row = 24.5f;          // picture row of the corner (0, 0, 0)
    bool ground = false;            // fills its tile: replaces the floor, and units stand on it
    bool flat_top = false; // ground of one height all over: a block, not a slope
    bool firm = false;              // a mound or boulder standing on the floor that units climb
    bool bushy = false;             // a plant that fills most of its tile: a body comes to lie on it
    bool bubbles = false;           // a rising column of bubbles, not a solid
    bool modelled = false;          // drawn by its Blender model instead: left out of the chunk meshes, kept for picking
    std::array<uint8_t, 256> top{}; // layers up to the surface, per column

    uint16_t at(int x, int y, int z) const { return voxels.empty() ? EMPTY : voxels[(z * 16 + y) * 16 + x]; }
    float middle_height() const { return (top[7 * 16 + 7] + top[7 * 16 + 8] + top[8 * 16 + 7] + top[8 * 16 + 8]) * 0.25f; }
};

std::vector<TileShape> build_tile_shapes(
    const std::vector<ResolvedMcd> &mcd_table,
    const std::vector<LoftSlice> &loftemps,
    const std::vector<Sprite32x40> &sprites
);

} // namespace tftd
