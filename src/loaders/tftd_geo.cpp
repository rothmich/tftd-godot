#include "loaders/tftd_geo.h"

#include <cmath>
#include <fstream>
#include <iterator>
#include <stdexcept>

namespace tftd {

namespace {

std::vector<uint8_t> read_all(const std::string &path) {
    std::ifstream f(path, std::ios::binary);
    if (!f) throw std::runtime_error("cannot open " + path);
    return std::vector<uint8_t>(std::istreambuf_iterator<char>(f), {});
}

int16_t s16(const std::vector<uint8_t> &d, size_t at) {
    return static_cast<int16_t>(d[at] | (d[at + 1] << 8));
}

// A corner's longitude brought next to `ref`, so that a polygon crossing the seam is one shape.
float near_to(float lon, float ref) {
    while (lon - ref > 180.0f) lon -= 360.0f;
    while (ref - lon > 180.0f) lon += 360.0f;
    return lon;
}

} // namespace

std::vector<GeoPolygon> load_world_polygons(const std::string &path) {
    const std::vector<uint8_t> d = read_all(path);
    std::vector<GeoPolygon> out;
    out.reserve(d.size() / 20);
    for (size_t at = 0; at + 20 <= d.size(); at += 20) {
        GeoPolygon p;
        p.corners = s16(d, at + 12) == -1 ? 3 : 4;
        for (int i = 0; i < p.corners; ++i) {
            p.lon[i] = s16(d, at + i * 4) / 8.0f;
            p.lat[i] = -s16(d, at + i * 4 + 2) / 8.0f; // the game counts southward
        }
        p.texture = s16(d, at + 16);
        out.push_back(p);
    }
    return out;
}

std::vector<std::array<uint8_t, 1024>> load_geo_textures(const std::string &path) {
    const std::vector<uint8_t> d = read_all(path);
    std::vector<std::array<uint8_t, 1024>> out(d.size() / 1024);
    for (size_t i = 0; i < out.size(); ++i) std::copy(d.begin() + i * 1024, d.begin() + (i + 1) * 1024, out[i].begin());
    return out;
}

Palette load_geo_palette(const std::string &path, int index) {
    const std::vector<uint8_t> d = read_all(path);
    const size_t base = static_cast<size_t>(index) * 774;
    if (base + 768 > d.size()) throw std::runtime_error("no palette " + std::to_string(index) + " in " + path);
    Palette pal{};
    for (int i = 0; i < 256; ++i) {
        auto level = [&](int c) { return static_cast<uint8_t>(std::min(255, d[base + i * 3 + c] * 4)); };
        pal[i] = {level(0), level(1), level(2), 255};
    }
    return pal;
}

bool geo_polygon_contains(const GeoPolygon &p, float lon, float lat) {
    float xs[4];
    for (int i = 0; i < p.corners; ++i) xs[i] = near_to(p.lon[i], p.lon[0]);
    const float x = near_to(lon, p.lon[0]);
    bool inside = false;
    for (int i = 0, j = p.corners - 1; i < p.corners; j = i++) {
        if ((p.lat[i] > lat) != (p.lat[j] > lat) &&
            x < (xs[j] - xs[i]) * (lat - p.lat[i]) / (p.lat[j] - p.lat[i]) + xs[i]) {
            inside = !inside;
        }
    }
    return inside;
}

} // namespace tftd
