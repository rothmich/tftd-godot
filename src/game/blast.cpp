#include "game/blast.h"

#include <algorithm>

using namespace godot;

namespace tftd {

namespace {

// The original's eight sweeps: each goes straight one way and steps aside diagonally (x, y; y - 1 is north).
constexpr int SWEEPS[8][4] = {
    {0, -1, -1, -1}, {0, -1, 1, -1}, {1, 0, 1, -1}, {1, 0, 1, 1}, {0, 1, 1, 1}, {0, 1, -1, 1}, {-1, 0, -1, 1}, {-1, 0, -1, -1},
};
constexpr int LOSS = 10; // for every two steps of distance: a tile straight on, two thirds of a tile diagonally

class Walls {
public:
    Walls(const MapData &map, const std::vector<ResolvedMcd> &mcd) : _map(map), _mcd(mcd) {}

    bool inside(int x, int y) const { return x >= 0 && y >= 0 && x < _map.cols && y < _map.rows; }

    // From one tile to the next on the same level: the blast is what is left after the walls (and, round a corner,
    // half of it each way past the big-wall objects there). Returns what goes on after the object of `to`.
    int cross(const Vector3i &from, const Vector3i &to, int power, int &here) const {
        if (power <= 0) return 0;
        const int dx = to.x - from.x, dy = to.y - from.y;
        const int z = from.z;
        auto north = [&](int x, int y) { return block(_map.at(x, y, z).north_wall); };
        auto west = [&](int x, int y) { return block(_map.at(x, y, z).west_wall); };
        auto big = [&](int x, int y) {
            const uint16_t o = _map.at(x, y, z).object;
            return o && o < _mcd.size() && _mcd[o].rec.big_wall ? block(o) : 0;
        };
        auto less = [](int p, int b) { return std::max(0, p - b); };
        if (dx == 0) {
            power = less(power, dy < 0 ? north(from.x, from.y) : north(to.x, to.y));
        } else if (dy == 0) {
            power = less(power, dx > 0 ? west(to.x, to.y) : west(from.x, from.y));
        } else {
            // Half each way, first along y (ahead) or first along x (side); the odd one goes along x when going north.
            const int half = power / 2, rest = power - half;
            int ahead = dy < 0 ? half : rest, side = dy < 0 ? rest : half;
            ahead = less(ahead, dy < 0 ? north(from.x, from.y) : north(from.x, to.y));
            ahead = less(ahead, big(from.x, to.y));
            ahead = less(ahead, dx > 0 ? west(to.x, to.y) : west(from.x, to.y));
            side = less(side, dx > 0 ? west(to.x, from.y) : west(from.x, from.y));
            side = less(side, big(to.x, from.y));
            side = less(side, dy < 0 ? north(to.x, from.y) : north(to.x, to.y));
            power = ahead + side;
        }
        here = std::max(here, power);
        return less(power, block(_map.at(to.x, to.y, z).object)); // what stands there shields only what lies beyond
    }

private:
    const MapData &_map;
    const std::vector<ResolvedMcd> &_mcd;

    int block(uint16_t part) const { return part && part < _mcd.size() ? 2 * _mcd[part].rec.he_block : 0; }
};

} // namespace

std::vector<BlastTile> spread_blast(
    const MapData &map, const std::vector<ResolvedMcd> &mcd_table, const Vector3i &center, int power, int radius
) {
    const Walls walls(map, mcd_table);
    std::vector<BlastTile> out;
    power = std::min(power, 255); // the game keeps it in a byte
    if (!walls.inside(center.x, center.y) || center.z < 0 || center.z >= map.levels || power <= 0) return out;
    radius = std::max(radius, 0);
    std::vector<int> best(static_cast<size_t>(map.cols) * map.rows, 0);
    auto at = [&](int x, int y) -> int & { return best[static_cast<size_t>(y) * map.cols + x]; };
    at(center.x, center.y) = power;

    for (const auto &s : SWEEPS) {
        for (int slope = 0; slope <= 2 * radius; slope += 2) {
            int left = power, x = center.x, y = center.y, err = radius, dist = 0, owed = 0;
            while (dist < 2 * radius + 1) {
                const Vector3i from(x, y, center.z);
                err -= slope;
                int next;
                if (err < 1) {
                    err += 2 * radius;
                    x += s[2], y += s[3], next = dist + 3;
                } else {
                    x += s[0], y += s[1], next = dist + 2;
                }
                if (!walls.inside(x, y)) break;
                for (owed += next - dist; owed >= 2; owed -= 2) left = std::max(0, left - LOSS);
                dist = next;
                left = walls.cross(from, Vector3i(x, y, center.z), left, at(x, y));
                if (left <= 0) break;
            }
        }
    }
    for (int y = 0; y < map.rows; ++y) {
        for (int x = 0; x < map.cols; ++x) {
            if (at(x, y) > 0) out.push_back({Vector3i(x, y, center.z), at(x, y)});
        }
    }
    return out;
}

} // namespace tftd
