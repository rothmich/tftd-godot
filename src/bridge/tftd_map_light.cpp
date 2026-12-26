// The battlescape's light, by the original game's rules (worked out from a decompile of the game, which is kept
// outside the project). Every tile has a shade, 0 the brightest to 16 dark, from two layers:
//  - the terrain's: the sun's shade on open water, 4 darker under a floor above; lit tiles (an MCD light source,
//    floors and objects only) and chemical flares lying on the ground light their surroundings;
//  - the units': every living X-COM unit lights its surroundings (aliens and civilians carry no light).
// A tile's shade is the brighter of the two. A light reaches 15 tiles, one shade darker for each tile away, and it
// lights the whole column, every level alike, walls or not, as in the game.
// The sun's shade comes from the local time when the craft lands: the game's geoscape writes a sun index, the
// half-hours from local midnight to the time (24 at noon, 0 at midnight; from the clock and the site's longitude
// only), and the battle takes the shade from a table by it: 0..9 dark, then 12, 8, 4, 2, and full light from 14 on.
// So: day from about 6:45 am to 5:15 pm, night from 7:15 pm to 4:45 am, and four half-hour steps of twilight between.
// We have no geoscape: the battle's local time stands in for it.
// Darkness hides: an X-COM unit does not see somebody more than about 9 tiles away on a tile darker than shade 9.
// The aliens see in the dark.
#include "bridge/tftd_map_node.h"

#include <algorithm>
#include <cmath>

using namespace godot;

namespace {

constexpr int DARK = 16;
constexpr int REACH = 15;
constexpr int FLARE = 27; // OBDATA's chemical flare

int sun_shade_for_index(int index) {
    static const int SUN[25] = {16, 16, 16, 16, 16, 16, 16, 16, 16, 16, 12, 8, 4, 2, 0,
                                0, 0, 0, 0, 0, 0, 0, 0, 0, 0};
    return SUN[std::clamp(index, 0, 24)];
}

// As the geoscape works it out: the sun's distance in eighths of a degree (2 a minute), 60 to an index step,
// a remainder over 30 rounding away from noon.
int sun_index_for_minutes(int minutes) {
    const int m = ((minutes % 1440) + 1440) % 1440;
    const int d = std::abs(m - 720) * 2; // 0..1440
    int sun = 24 - d / 60;
    if (d % 60 > 30) --sun;
    return std::clamp(sun, 0, 24);
}

} // namespace

void TftdMapNode::set_battle_time(int hour, int minute) {
    _battle_minutes = ((hour * 60 + minute) % 1440 + 1440) % 1440;
    update_light();
}

int TftdMapNode::get_sun_shade() const {
    if (has_meta("skirmish_shade")) return std::clamp(int(get_meta("skirmish_shade")), 0, 15);
    return sun_shade_for_index(sun_index_for_minutes(_battle_minutes));
}

void TftdMapNode::stamp_light(std::vector<uint8_t> &layer, int cx, int cy) const {
    const int cols = _map_data.cols, rows = _map_data.rows, levels = _map_data.levels;
    for (int y = std::max(0, cy - REACH); y <= std::min(rows - 1, cy + REACH); ++y) {
        for (int x = std::max(0, cx - REACH); x <= std::min(cols - 1, cx + REACH); ++x) {
            const int dx = x - cx, dy = y - cy;
            const int shade = std::min(DARK, static_cast<int>(std::lround(std::sqrt(static_cast<float>(dx * dx + dy * dy)))));
            if (shade >= DARK) continue;
            for (int z = 0; z < levels; ++z) {
                uint8_t &v = layer[(static_cast<size_t>(z) * rows + y) * cols + x];
                v = static_cast<uint8_t>(std::min<int>(v, shade));
            }
        }
    }
}

void TftdMapNode::update_light() {
    const int cols = _map_data.cols, rows = _map_data.rows, levels = _map_data.levels;
    const size_t n = static_cast<size_t>(cols) * rows * levels;
    if (n == 0) return;
    const int sun = get_sun_shade();
    const int roof = std::min(DARK, sun + 4);
    _terrain_light.assign(n, DARK);
    for (int y = 0; y < rows; ++y) {
        for (int x = 0; x < cols; ++x) {
            bool covered = false;
            for (int z = levels - 1; z >= 0; --z) {
                _terrain_light[(static_cast<size_t>(z) * rows + y) * cols + x] = static_cast<uint8_t>(covered ? roof : sun);
                if (_map_data.at(x, y, z).floor != 0) covered = true;
            }
        }
    }
    for (int z = 0; z < levels; ++z) {
        for (int y = 0; y < rows; ++y) {
            for (int x = 0; x < cols; ++x) {
                const tftd::MapTile &t = _map_data.at(x, y, z);
                for (const uint16_t part : {t.floor, t.object}) { // walls give no light
                    if (part != 0 && part < _mcd_table.size() && _mcd_table[part].rec.light_source > 0) {
                        stamp_light(_terrain_light, x, y);
                        break;
                    }
                }
            }
        }
    }
    for (const tftd::Item &it : _items) {
        if (it.type == FLARE && it.container == tftd::GROUND && it.owner == nullptr && it.tile.x >= 0) {
            stamp_light(_terrain_light, it.tile.x, it.tile.y);
        }
    }
    for (const auto &[tile, turns] : _fires) stamp_light(_terrain_light, tile.x, tile.y);
    _unit_light.assign(n, DARK);
    for (const TftdUnitNode *u : _units) {
        if (!u->is_alive() || u->get_faction() != 0) continue;
        const Vector3i p = u->get_grid_pos();
        stamp_light(_unit_light, p.x, p.y);
    }
}

int TftdMapNode::get_tile_shade(const Vector3i &tile) const {
    if (tile.x < 0 || tile.y < 0 || tile.z < 0 || tile.x >= _map_data.cols || tile.y >= _map_data.rows ||
            tile.z >= _map_data.levels || _terrain_light.empty()) {
        return DARK;
    }
    const size_t i = (static_cast<size_t>(tile.z) * _map_data.rows + tile.y) * _map_data.cols + tile.x;
    return std::min(_terrain_light[i], _unit_light[i]);
}

// The game's rule: past 18 half-tiles (the long way twice and the short way once, about 9 tiles) a target on a
// tile darker than shade 9 is not seen. Only X-COM is held back by it.
bool TftdMapNode::hidden_by_dark(const TftdUnitNode *viewer, const Vector3i &b) const {
    const Vector3i a = viewer->get_grid_pos();
    // Both sides lose sight as smoke consumes the 20-tile view budget.
    if (!_smoke.empty()) {
        const Vector3 delta = Vector3(b-a)*Vector3(16,16,24);
        const int steps = int(std::max({std::abs(delta.x),std::abs(delta.y),std::abs(delta.z)}));
        int distance=0;
        for (int i=0;i<steps;++i) {
            Vector3i tile = Vector3i((Vector3(a)+Vector3(b-a)*((i+.5f)/steps)).round());
            auto it=_smoke.find(tile);
            distance += 1 + (it==_smoke.end() ? 0 : it->second/3);
            if (distance>320) return true;
        }
    }
    if (viewer->get_faction() != 0 || _terrain_light.empty()) return false;
    const int dx = std::abs(a.x - b.x), dy = std::abs(a.y - b.y);
    const int half_tiles = std::max(dx, dy) * 2 + std::min(dx, dy);
    return half_tiles > 18 && get_tile_shade(b) > 9;
}

TypedArray<Vector3i> TftdMapNode::get_flare_tiles() const {
    TypedArray<Vector3i> out;
    for (const tftd::Item &it : _items) {
        if (it.type == FLARE && it.container == tftd::GROUND && it.owner == nullptr && it.tile.x >= 0) out.append(it.tile);
    }
    return out;
}
