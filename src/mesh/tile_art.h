#pragma once

#include "loaders/tftd_formats.h"

#include <cstdint>
#include <string>
#include <vector>

namespace tftd {

// The tile pictures, made larger in memory from the player's own files: the dithering is smoothed out, the edges of the
// drawing are followed instead of its pixels.
constexpr int ART_SCALE = 8;
constexpr int ART_W = Sprite32x40::WIDTH * ART_SCALE, ART_H = Sprite32x40::HEIGHT * ART_SCALE;

// Fills the transparent part with the nearest colours, so that no face of a solid has holes.
Sprite32x40 bleed_opaque_edges(const Sprite32x40 &src, int passes);

// ART_W x ART_H RGBA. Alpha is not opacity: 0 = an empty picture, otherwise 55 + 200 * brightness, the painted relief.
std::vector<uint8_t> upscale_tile(const Sprite32x40 &sprite);

// How the surfaces of a terrain set look close up.
struct Surface {
    float grain;     // strength of the fine roughness: 0 smooth .. 1 rock
    float roughness; // for the light
    float relief;    // how deep the painted light and shade is cut in
    bool seamless;   // natural ground: neighbouring tiles run into one another
};
Surface surface_of(const std::string &terrain_set);

constexpr int GRAIN_SIZE = 512;
// GRAIN_SIZE x GRAIN_SIZE RGBA that repeats without a seam: slope along x and y (128 = level), height, 255.
std::vector<uint8_t> make_grain();

} // namespace tftd
