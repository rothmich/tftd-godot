#pragma once

#include "loaders/tftd_formats.h"

#include <array>
#include <cstdint>
#include <string>
#include <vector>

namespace tftd {

// The world map of the Geoscape as the game keeps it in GEODATA/WORLD.DAT: 20 bytes to a polygon, ten 16-bit numbers:
// four corners as (longitude, latitude) in eighths of a degree (longitude 0 to 2880 eastward from Greenwich,
// latitude -720 at the north pole to 720 at the south), a fourth longitude of -1 for a triangle, then the number of
// its texture in GEOGRAPH/TEXTURE.DAT and a word the game leaves 0. In Terror from the Deep the polygons are the seas
// only: wherever none lies, there is land.
struct GeoPolygon {
    float lon[4] = {}; // degrees east, 0 to 360
    float lat[4] = {}; // degrees north, -90 to 90
    int corners = 4;
    int texture = 0;
};

std::vector<GeoPolygon> load_world_polygons(const std::string &path);

// GEOGRAPH/TEXTURE.DAT: pictures of 32 x 32 colour numbers, 1024 bytes each, one after another (39 in this game:
// three sets of thirteen, for three distances of the camera).
std::vector<std::array<uint8_t, 1024>> load_geo_textures(const std::string &path);

// GEODATA/PALETTES.DAT: palettes of 256 colours of three 6-bit levels, each followed by six bytes; the first is the
// Geoscape's.
Palette load_geo_palette(const std::string &path, int index = 0);

// Whether a point lies in a polygon, both in degrees (the polygon's corners may run across the 360/0 seam).
bool geo_polygon_contains(const GeoPolygon &p, float lon, float lat);

} // namespace tftd
