#include "bridge/tftd_geo_world.h"
#include "bridge/tftd_music_bank.h"
#include "bridge/tftd_sound_bank.h"

#include <godot_cpp/core/class_db.hpp>
#include <godot_cpp/variant/utility_functions.hpp>

#include <algorithm>
#include <cmath>

void TftdGeoWorld::_bind_methods() {
    ClassDB::bind_method(D_METHOD("load", "tftd_root"), &TftdGeoWorld::load);
    ClassDB::bind_method(D_METHOD("get_polygon_count"), &TftdGeoWorld::get_polygon_count);
    ClassDB::bind_method(D_METHOD("get_texture_count"), &TftdGeoWorld::get_texture_count);
    ClassDB::bind_method(D_METHOD("render_map", "width", "detail"), &TftdGeoWorld::render_map, DEFVAL(0));
    ClassDB::bind_method(D_METHOD("get_texture_at", "lat", "lon"), &TftdGeoWorld::get_texture_at);
    ClassDB::bind_method(D_METHOD("get_polygon", "index"), &TftdGeoWorld::get_polygon);
    ClassDB::bind_method(D_METHOD("get_music", "tune"), &TftdGeoWorld::get_music);
    ClassDB::bind_static_method("TftdGeoWorld", D_METHOD("get_sound", "tftd_root", "entry", "enhanced"),
                                &TftdGeoWorld::get_sound, DEFVAL(true));
}

bool TftdGeoWorld::load(const String &tftd_root) {
    const std::string root = tftd_root.utf8().get_data();
    _root = root;
    try {
        _polygons = tftd::load_world_polygons(root + "/GEODATA/WORLD.DAT");
        _textures = tftd::load_geo_textures(root + "/GEOGRAPH/TEXTURE.DAT");
        _palette = tftd::load_geo_palette(root + "/GEODATA/PALETTES.DAT", 0);
    } catch (const std::exception &e) {
        UtilityFunctions::push_error("Geoscape world: ", e.what());
        _polygons.clear();
        return false;
    }
    return !_polygons.empty() && !_textures.empty();
}

Ref<Image> TftdGeoWorld::render_map(int width, int detail) const {
    width = std::clamp(width, 64, 8192);
    const int height = width / 2;
    // Land: the game paints no texture on it; a dull, dark olive stands for it until the land art is worked out.
    PackedByteArray px;
    px.resize(static_cast<int64_t>(width) * height * 4);
    uint8_t *out = px.ptrw();
    for (int64_t i = 0; i < static_cast<int64_t>(width) * height; ++i) {
        out[i * 4 + 0] = 58;
        out[i * 4 + 1] = 66;
        out[i * 4 + 2] = 44;
        out[i * 4 + 3] = 0; // alpha 0: land (the globe's shader may treat it apart)
    }
    const int sets = std::max<int>(1, static_cast<int>(_textures.size()) / 13);
    const int set = std::clamp(detail, 0, sets - 1);
    const float deg_per_px = 360.0f / width;
    for (const tftd::GeoPolygon &p : _polygons) {
        // Corners next to the first one, so one crossing the seam is one shape; drawn again a turn round if it spills.
        float lo = 1e9f, hi = -1e9f, top = -90.0f, bottom = 90.0f;
        float lons[4];
        for (int i = 0; i < p.corners; ++i) {
            float l = p.lon[i];
            while (l - p.lon[0] > 180.0f) l -= 360.0f;
            while (p.lon[0] - l > 180.0f) l += 360.0f;
            lons[i] = l;
            lo = std::min(lo, l);
            hi = std::max(hi, l);
            top = std::max(top, p.lat[i]);
            bottom = std::min(bottom, p.lat[i]);
        }
        const int tex = std::clamp(set * 13 + p.texture, 0, static_cast<int>(_textures.size()) - 1);
        const auto &t = _textures[tex];
        const int y0 = std::max(0, static_cast<int>(std::floor((90.0f - top) / deg_per_px)));
        const int y1 = std::min(height - 1, static_cast<int>(std::ceil((90.0f - bottom) / deg_per_px)));
        const int x0 = static_cast<int>(std::floor(lo / deg_per_px)), x1 = static_cast<int>(std::ceil(hi / deg_per_px));
        tftd::GeoPolygon q = p;
        for (int i = 0; i < p.corners; ++i) q.lon[i] = lons[i];
        for (int y = y0; y <= y1; ++y) {
            const float lat = 90.0f - (y + 0.5f) * deg_per_px;
            for (int x = x0; x <= x1; ++x) {
                const float lon = (x + 0.5f) * deg_per_px;
                if (!tftd::geo_polygon_contains(q, lon, lat)) continue;
                const int wx = ((x % width) + width) % width;
                // A texture picture every eight degrees, a texel a quarter of a degree, as the game's flat map shows.
                const int u = static_cast<int>(std::floor(lon * 4.0f)) & 31, v = static_cast<int>(std::floor(lat * -4.0f)) & 31;
                const tftd::RGBA8 c = _palette[t[v * 32 + u]];
                uint8_t *o = out + (static_cast<int64_t>(y) * width + wx) * 4;
                o[0] = c.r;
                o[1] = c.g;
                o[2] = c.b;
                o[3] = 255;
            }
        }
    }
    return Image::create_from_data(width, height, false, Image::FORMAT_RGBA8, px);
}

int TftdGeoWorld::get_texture_at(float lat, float lon) const {
    lon = std::fmod(std::fmod(lon, 360.0f) + 360.0f, 360.0f);
    for (const tftd::GeoPolygon &p : _polygons) {
        if (tftd::geo_polygon_contains(p, lon, lat)) return p.texture;
    }
    return -1;
}

PackedVector2Array TftdGeoWorld::get_polygon(int i) const {
    PackedVector2Array out;
    if (i < 0 || i >= static_cast<int>(_polygons.size())) return out;
    for (int c = 0; c < _polygons[i].corners; ++c) out.push_back(Vector2(_polygons[i].lon[c], _polygons[i].lat[c]));
    return out;
}

Ref<AudioStreamWAV> TftdGeoWorld::get_sound(const String &tftd_root, int entry, bool enhanced) {
    if (tftd_root.is_empty()) return {};
    return tftd::get_battle_sound(tftd_root.utf8().get_data(), entry, enhanced);
}

Ref<AudioStreamWAV> TftdGeoWorld::get_music(int tune) const {
    if (_root.empty()) return {};
    return tftd::get_music(_root, tune);
}
