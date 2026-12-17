#include "game/blast.h"

#include <algorithm>
#include <cmath>

using namespace godot;

namespace tftd {

static constexpr int LOSS_PER_TILE = 10;
static constexpr int LOSS_PER_LEVEL = 30;

// big_wall of an object: 0 none, 1 a whole block, 2 and 3 diagonals, then single sides.
enum BigWall { BLOCK = 1, NESW, NWSE, WEST, NORTH, EAST, SOUTH, EAST_AND_SOUTH, WEST_AND_NORTH };

namespace {

class Walls {
public:
    Walls(const MapData &map, const std::vector<ResolvedMcd> &mcd) : _map(map), _mcd(mcd) {}

    bool inside(const Vector3i &p) const {
        return p.x >= 0 && p.y >= 0 && p.z >= 0 && p.x < _map.cols && p.y < _map.rows && p.z < _map.levels;
    }

    // From a tile to one of its neighbours. open: what stands in the first tile does not count.
    int between(const Vector3i &from, const Vector3i &to, bool open) const {
        return from.z == to.z ? level(from, to, open) : upright(from, to, open);
    }

    // A blast goes off beside a plain object, not inside it.
    bool starts_free(const Vector3i &center) const {
        const McdRecord *r = rec(center, &MapTile::object);
        return !r || r->big_wall == 0;
    }

private:
    const MapData &_map;
    const std::vector<ResolvedMcd> &_mcd;

    const McdRecord *rec(const Vector3i &p, uint16_t MapTile::*part) const {
        if (!inside(p)) return nullptr;
        const uint16_t i = _map.at(p.x, p.y, p.z).*part;
        return i && i < _mcd.size() ? &_mcd[i].rec : nullptr;
    }
    int wall(const Vector3i &p, uint16_t MapTile::*part) const {
        const McdRecord *r = rec(p, part);
        return r ? r->he_block : 0;
    }
    int floor(const Vector3i &p) const {
        const McdRecord *r = rec(p, &MapTile::floor);
        return !r ? 0 : r->he_block ? r->he_block : r->armor;
    }

    // The object of a tile against a blast going in direction (dx, dy); dx = dy = 0: up or down. entering: seen from outside.
    int object(const Vector3i &p, int dx, int dy, bool entering = false) const {
        const McdRecord *r = rec(p, &MapTile::object);
        if (!r) return 0;
        const int w = r->big_wall;
        if (w == 0 || w == BLOCK) return r->he_block;
        if (dx == 0 && dy == 0) return 0;
        if (w == NESW || w == NWSE) return entering ? 0 : r->he_block;
        // A single side stops only what crosses it.
        const bool n = w == NORTH || w == WEST_AND_NORTH, west = w == WEST || w == WEST_AND_NORTH;
        const bool s = w == SOUTH || w == EAST_AND_SOUTH, e = w == EAST || w == EAST_AND_SOUTH;
        return (n && dy < 0) || (s && dy > 0) || (west && dx < 0) || (e && dx > 0) ? r->he_block : 0;
    }

    int level(const Vector3i &a, const Vector3i &b, bool open) const {
        const int dx = b.x - a.x, dy = b.y - a.y;
        if (dx == 0 && dy == 0) return 0;
        auto north_side = [&](const Vector3i &p) { return wall(p, &MapTile::north_wall); };
        auto west_side = [&](const Vector3i &p) { return wall(p, &MapTile::west_wall); };
        int block = 0;
        if (dx == 0) {
            block = north_side(dy < 0 ? a : b);
        } else if (dy == 0) {
            block = west_side(dx < 0 ? a : b);
        } else { // half of each of the two ways round the corner
            const Vector3i side(a.x + dx, a.y, a.z), ahead(a.x, a.y + dy, a.z);
            block = (west_side(dx < 0 ? a : side) + north_side(dy < 0 ? side : b)) / 2 +
                    (north_side(dy < 0 ? a : ahead) + west_side(dx < 0 ? ahead : b)) / 2 +
                    (object(ahead, 0, -dy) + object(side, -dx, 0)) / 2;
        }
        if (!open) block += object(a, dx, dy);
        const McdRecord *target = rec(b, &MapTile::object);
        if (target && target->big_wall) block += object(b, -dx, -dy, true);
        return block;
    }

    int upright(const Vector3i &a, const Vector3i &b, bool open) const {
        const int z = std::max(a.z, b.z); // the floor between the two belongs to the upper level
        int block = floor(Vector3i(a.x, a.y, z)) + (open ? 0 : object(Vector3i(a.x, a.y, z), 0, 0));
        if (a.x != b.x || a.y != b.y) {
            const Vector3i over(b.x, b.y, z);
            block += level(Vector3i(a.x, a.y, z), over, open) + floor(over) + (open ? 0 : object(over, 0, 0));
        }
        return block;
    }
};

} // namespace

std::vector<BlastTile> spread_blast(
    const MapData &map, const std::vector<ResolvedMcd> &mcd_table, const Vector3i &center, int power, int radius
) {
    const Walls walls(map, mcd_table);
    std::vector<BlastTile> out;
    if (!walls.inside(center) || power <= 0) return out;
    std::vector<int> best(static_cast<size_t>(map.cols) * map.rows * map.levels, 0);
    auto reach = [&](const Vector3i &p, int left) {
        int &b = best[(static_cast<size_t>(p.z) * map.rows + p.y) * map.cols + p.x];
        b = std::max(b, left);
    };
    reach(center, power);

    const bool free = walls.starts_free(center);
    constexpr double DEG = 3.14159265358979323846 / 180.0;
    const double cx = center.x + 0.5, cy = center.y + 0.5, cz = center.z + 0.5;
    for (int up = -90; up <= 90; up += 5) {
        for (int round = 0; round < 360; round += 3) {
            const double sx = std::sin(round * DEG) * std::cos(up * DEG), sy = std::cos(round * DEG) * std::cos(up * DEG);
            const double sz = std::sin(up * DEG);
            Vector3i here = center;
            int left = power;
            for (int l = 1; l <= radius; ++l) {
                const Vector3i next(static_cast<int>(std::floor(cx + l * sx)), static_cast<int>(std::floor(cy + l * sy)),
                    static_cast<int>(std::floor(cz + l * sz)));
                if (!walls.inside(next)) break;
                left -= LOSS_PER_TILE + (next.z != here.z ? LOSS_PER_LEVEL : 0) + 2 * walls.between(here, next, l == 1 && free);
                if (left <= 0) break;
                reach(next, left);
                here = next;
            }
        }
    }
    for (int z = 0; z < map.levels; ++z) {
        for (int y = 0; y < map.rows; ++y) {
            for (int x = 0; x < map.cols; ++x) {
                const int left = best[(static_cast<size_t>(z) * map.rows + y) * map.cols + x];
                if (left > 0) out.push_back({Vector3i(x, y, z), left});
            }
        }
    }
    return out;
}

} // namespace tftd
