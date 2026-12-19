#include "game/pathfinder.h"
#include "game/doors.h"

#include <algorithm>
#include <cmath>
#include <limits>
#include <queue>
#include <unordered_map>

using namespace godot;

namespace tftd {

static constexpr int DIR_DX[8] = { 0,  1, 1, 1, 0, -1, -1, -1 };
static constexpr int DIR_DY[8] = { -1, -1, 0, 1, 1,  1,  0, -1 };

int direction_from_delta(int dx, int dy) {
    for (int d = 0; d < 8; ++d) {
        if (DIR_DX[d] == dx && DIR_DY[d] == dy) {
            return d;
        }
    }
    return 0;
}

int turn_tu_cost(int from_dir, int to_dir) {
    const int diff = std::abs(((to_dir - from_dir) % 8 + 8) % 8);
    return std::min(diff, 8 - diff);
}

Pathfinder::Pathfinder(const MapData &map, const std::vector<ResolvedMcd> &mcd_table, int size, bool flies)
    : _map(map), _mcd(mcd_table), _size(size), _flies(flies) {}

const McdRecord *Pathfinder::get_mcd(uint16_t idx) const {
    if (idx == 0 || idx >= _mcd.size()) return nullptr;
    return &_mcd[idx].rec;
}

bool Pathfinder::in_bounds(int x, int y, int z) const {
    return x >= 0 && x < _map.cols &&
           y >= 0 && y < _map.rows &&
           z >= 0 && z < _map.levels;
}

int Pathfinder::tile_t_level(const Vector3i &pos) const {
    if (!in_bounds(pos.x, pos.y, pos.z)) return 0;
    const MapTile &t = _map.at(pos.x, pos.y, pos.z);
    int level = 0;
    if (const McdRecord *obj = get_mcd(t.object)) level = std::min(level, static_cast<int>(obj->t_level));
    if (const McdRecord *flr = get_mcd(t.floor)) level = std::min(level, static_cast<int>(flr->t_level));
    return level;
}

bool Pathfinder::is_tile_passable(int x, int y, int z) const {
    if (!in_bounds(x, y, z)) return false;
    const MapTile &t = _map.at(x, y, z);

    if (const McdRecord *flr = get_mcd(t.floor)) {
        if (flr->tu_walk == 255) return false;
    }
    if (const McdRecord *obj = get_mcd(t.object)) {
        if (obj->tu_walk == 255) return false; // big_wall only blocks diagonals, see step_tu_cost
    }
    return true;
}

bool Pathfinder::is_standable(const Vector3i &pos) const {
    int low = 0, high = -1000;
    for (int y = 0; y < _size; ++y) {
        for (int x = 0; x < _size; ++x) {
            const Vector3i t(pos.x + x, pos.y + y, pos.z);
            if (!is_tile_passable(t.x, t.y, t.z) || !(_flies || tile_has_support(t))) return false;
            low = std::min(low, tile_t_level(t));
            high = std::max(high, tile_t_level(t));
            // Nothing may stand between the tiles of a large unit.
            if (x > 0 && is_wall_blocked(t.x, t.y, t.z, -1, 0, true)) return false;
            if (y > 0 && is_wall_blocked(t.x, t.y, t.z, 0, -1, true)) return false;
            if (_size > 1) {
                const McdRecord *obj = get_mcd(_map.at(t.x, t.y, t.z).object);
                if (obj && obj->big_wall != 0) return false;
            }
        }
    }
    return _size == 1 || high - low <= 8; // a large unit needs fairly level ground
}

bool Pathfinder::has_support(const Vector3i &pos) const {
    if (_flies) return true;
    for (int y = 0; y < _size; ++y) {
        for (int x = 0; x < _size; ++x) {
            const Vector3i t(pos.x + x, pos.y + y, pos.z);
            if (in_bounds(t.x, t.y, t.z) && tile_has_support(t)) return true;
        }
    }
    return false;
}

bool Pathfinder::tile_has_support(const Vector3i &pos) const {
    const MapTile &t = _map.at(pos.x, pos.y, pos.z);
    const McdRecord *flr = get_mcd(t.floor);
    if (flr != nullptr && flr->no_floor == 0) return true;
    // No floor of its own: the top of a full-height object below also carries a unit.
    return pos.z > 0 && tile_t_level(Vector3i(pos.x, pos.y, pos.z - 1)) <= -24;
}

bool Pathfinder::can_strike(const Vector3i &from, const Vector3i &to, int target_size) const {
    for (int i = 0; i < _size * _size; ++i) {
        for (int j = 0; j < target_size * target_size; ++j) {
            if (strike_open(from + Vector3i(i % _size, i / _size, 0), to + Vector3i(j % target_size, j / target_size, 0))) return true;
        }
    }
    return false;
}

bool Pathfinder::strike_open(const Vector3i &from, const Vector3i &to) const {
    const int dx = to.x - from.x, dy = to.y - from.y, z = from.z;
    if (from.z != to.z || std::abs(dx) > 1 || std::abs(dy) > 1 || (dx == 0 && dy == 0)) return false;
    if (!in_bounds(from.x, from.y, z) || !in_bounds(to.x, to.y, z)) return false;
    if (dx == 0 || dy == 0) return !is_wall_blocked(from.x, from.y, z, dx, dy, true);
    return !is_wall_blocked(from.x, from.y, z, dx, 0, true) && !is_wall_blocked(from.x, from.y, z, 0, dy, true) &&
           !is_wall_blocked(to.x, from.y, z, 0, dy, true) && !is_wall_blocked(from.x, to.y, z, dx, 0, true);
}

bool Pathfinder::is_wall_blocked(int x, int y, int z, int dx, int dy, int doors_too) const {
    auto blocks = [&](uint16_t mcd_idx) -> bool {
        const McdRecord *m = get_mcd(mcd_idx);
        return m != nullptr && (m->tu_walk == 255 || (doors_too && (doors_too == 1 || m->ufo_door != 0) && DoorKeeper::is_closed_door(_mcd, mcd_idx)));
    };

    if (dx == -1 && dy == 0) {
        return blocks(_map.at(x, y, z).west_wall);
    }
    if (dx == 1 && dy == 0) {
        return !in_bounds(x + 1, y, z) || blocks(_map.at(x + 1, y, z).west_wall);
    }
    if (dx == 0 && dy == -1) {
        return blocks(_map.at(x, y, z).north_wall);
    }
    if (dx == 0 && dy == 1) {
        return !in_bounds(x, y + 1, z) || blocks(_map.at(x, y + 1, z).north_wall);
    }
    return false;
}

int Pathfinder::step_tu_cost(const Vector3i &from, const Vector3i &to, const OccupiedSet &occupied) const {
    if (!is_standable(to)) return -1;
    int total = 0, door = 0;
    for (int i = 0; i < _size * _size; ++i) {
        const Vector3i part(i % _size, i / _size, 0);
        if (occupied.find(to + part) != occupied.end()) return -1;
        const int cost = tile_step_cost(from + part, to + part);
        if (cost < 0) return -1;
        total += cost;
        door = std::max(door, DoorKeeper::crossing_cost(_map, _mcd, from + part, to + part));
    }
    return door + (total + _size * _size - 1) / (_size * _size); // the tiles of a large unit share the cost
}

int Pathfinder::tile_step_cost(const Vector3i &from, const Vector3i &to) const {
    if (!in_bounds(to.x, to.y, to.z) || !in_bounds(from.x, from.y, from.z)) return -1;
    const int dx = to.x - from.x;
    const int dy = to.y - from.y;
    const int dz = to.z - from.z;

    // Vertical grav-lift step
    if (dx == 0 && dy == 0 && std::abs(dz) == 1) {
        const McdRecord *f_from = get_mcd(_map.at(from.x, from.y, from.z).floor);
        const McdRecord *f_to   = get_mcd(_map.at(to.x, to.y, to.z).floor);
        if (f_from && f_to && f_from->grav_lift != 0 && f_to->grav_lift != 0) {
            return 8;
        }
        // Swimming up or down through an open ceiling.
        const McdRecord *between = dz > 0 ? f_to : f_from;
        if (_flies && (!between || between->no_floor != 0)) return 8;
        return -1;
    }

    if (std::abs(dx) > 1 || std::abs(dy) > 1 || std::abs(dz) > 1) return -1;

    // Level change via stairs/slopes (t_level)
    if (dz == 1) {
        if (tile_t_level(from) > -16) return -1;
    } else if (dz == -1) {
        if (tile_t_level(to) > -12) return -1;
    }

    // A unit can step up at most 8 voxels (a third of a level), as in OpenXcom.
    const int rise = (to.z * 24 - tile_t_level(to)) - (from.z * 24 - tile_t_level(from));
    if (rise > 8 && !_flies) return -1;
    // Changing level needs an open ceiling above the lower tile.
    if (dz != 0) {
        const Vector3i &low = (dz == 1) ? from : to;
        const McdRecord *ceiling = get_mcd(_map.at(low.x, low.y, low.z + 1).floor);
        if (ceiling && ceiling->no_floor == 0) return -1;
    }

    // Wall and diagonal corner-cutting checks on the movement plane
    const int check_z = std::max(from.z, to.z); // level changes happen on the upper level
    if (dx != 0 && dy != 0) {
        auto big_wall = [&](int x, int y) -> bool {
            const McdRecord *obj = get_mcd(_map.at(x, y, check_z).object);
            return obj != nullptr && obj->big_wall != 0;
        };
        if (big_wall(from.x + dx, from.y) || big_wall(from.x, from.y + dy)) {
            return -1;
        }
        // As in the game: a sliding door is a wall to a step on the slant (only a straight step opens one); a hinged
        // one is not, it costs its time and stays shut.
        const int doors = dz != 0 ? 1 : 2; // 2: sliding doors only
        if (is_wall_blocked(from.x, from.y, check_z, dx, 0, doors) ||
            is_wall_blocked(from.x, from.y, check_z, 0, dy, doors) ||
            is_wall_blocked(from.x + dx, from.y, check_z, 0, dy, doors) ||
            is_wall_blocked(from.x, from.y + dy, check_z, dx, 0, doors)) {
            return -1;
        }
    } else {
        if (is_wall_blocked(from.x, from.y, check_z, dx, dy, dz != 0)) { // doors open on the level only
            return -1;
        }
    }

    const MapTile &dest = _map.at(to.x, to.y, to.z);
    int base_cost = 4; // Fallback if floor MCD is 0
    if (const McdRecord *flr = get_mcd(dest.floor)) {
        base_cost = flr->tu_walk;
    }
    if (dz == 0) {
        if (const McdRecord *obj = get_mcd(dest.object)) base_cost += obj->tu_walk;
    } else if (dz == 1) {
        ++base_cost; // climbing a level costs one extra
    }
    if (base_cost <= 0) base_cost = 4;

    if (dx != 0 && dy != 0) {
        base_cost = (base_cost * 3) / 2; // Diagonals x1.5
    }
    return base_cost;
}

PathResult Pathfinder::find_path(
    const Vector3i &start,
    int start_facing,
    const Vector3i &goal,
    int max_tu,
    const OccupiedSet &occupied
) const {
    PathResult result;
    if (start == goal) {
        result.tiles.push_back(start);
        result.total_tu = 0;
        result.valid = true;
        return result;
    }
    if (occupied.find(goal) != occupied.end() || !is_standable(goal)) {
        return result;
    }

    struct OpenNode {
        int f;
        int g;
        Vector3i pos;
        int dir;
        bool operator>(const OpenNode &o) const { return f > o.f; }
    };

    auto heuristic = [&](const Vector3i &a, const Vector3i &b) -> int {
        const int dx = std::abs(a.x - b.x);
        const int dy = std::abs(a.y - b.y);
        const int dz = std::abs(a.z - b.z);
        return std::max({dx, dy, dz}); // some terrain costs as little as 1 TU
    };

    std::priority_queue<OpenNode, std::vector<OpenNode>, std::greater<OpenNode>> open;
    std::unordered_map<Vector3i, int, Vec3iHash> best_g;
    std::unordered_map<Vector3i, Vector3i, Vec3iHash> came_from;

    best_g[start] = 0;
    open.push({heuristic(start, goal), 0, start, start_facing});

    while (!open.empty()) {
        const OpenNode cur = open.top();
        open.pop();

        if (cur.pos == goal) {
            result.total_tu = cur.g;
            result.valid = true;
            Vector3i p = goal;
            while (p != start) {
                result.tiles.push_back(p);
                p = came_from[p];
            }
            result.tiles.push_back(start);
            std::reverse(result.tiles.begin(), result.tiles.end());
            for (size_t i = 1; i < result.tiles.size(); ++i) {
                result.costs.push_back(step_tu_cost(result.tiles[i - 1], result.tiles[i], occupied));
            }
            return result;
        }

        auto it = best_g.find(cur.pos);
        if (it != best_g.end() && cur.g > it->second) continue;

        auto try_neighbor = [&](const Vector3i &next, int next_dir) {
            const int move_cost = step_tu_cost(cur.pos, next, occupied);
            if (move_cost < 0) return;
            const int ng = cur.g + move_cost; // turning while walking is free in X-COM
            if (max_tu >= 0 && ng > max_tu) return;

            auto nit = best_g.find(next);
            if (nit == best_g.end() || ng < nit->second) {
                best_g[next] = ng;
                came_from[next] = cur.pos;
                open.push({ng + heuristic(next, goal), ng, next, next_dir});
            }
        };

        // 8 horizontal directions (+ optional +/-1 level via stairs/slopes)
        for (int d = 0; d < 8; ++d) {
            for (int dz = -1; dz <= 1; ++dz) {
                try_neighbor(Vector3i(cur.pos.x + DIR_DX[d], cur.pos.y + DIR_DY[d], cur.pos.z + dz), d);
            }
        }
        // Vertical grav lifts
        try_neighbor(Vector3i(cur.pos.x, cur.pos.y, cur.pos.z + 1), cur.dir);
        try_neighbor(Vector3i(cur.pos.x, cur.pos.y, cur.pos.z - 1), cur.dir);
    }

    return result;
}

std::vector<Vector3i> Pathfinder::get_reachable_tiles(
    const Vector3i &start,
    int start_facing,
    int max_tu,
    const OccupiedSet &occupied
) const {
    struct Node {
        int g;
        Vector3i pos;
        int dir;
        bool operator>(const Node &o) const { return g > o.g; }
    };

    std::priority_queue<Node, std::vector<Node>, std::greater<Node>> open;
    std::unordered_map<Vector3i, int, Vec3iHash> best_g;
    best_g[start] = 0;
    open.push({0, start, start_facing});

    while (!open.empty()) {
        const Node cur = open.top();
        open.pop();

        auto it = best_g.find(cur.pos);
        if (it != best_g.end() && cur.g > it->second) continue;

        auto try_neighbor = [&](const Vector3i &next, int next_dir) {
            const int move_cost = step_tu_cost(cur.pos, next, occupied);
            if (move_cost < 0) return;
            const int ng = cur.g + move_cost; // turning while walking is free in X-COM
            if (ng > max_tu) return;

            auto nit = best_g.find(next);
            if (nit == best_g.end() || ng < nit->second) {
                best_g[next] = ng;
                open.push({ng, next, next_dir});
            }
        };

        for (int d = 0; d < 8; ++d) {
            for (int dz = -1; dz <= 1; ++dz) {
                try_neighbor(Vector3i(cur.pos.x + DIR_DX[d], cur.pos.y + DIR_DY[d], cur.pos.z + dz), d);
            }
        }
        try_neighbor(Vector3i(cur.pos.x, cur.pos.y, cur.pos.z + 1), cur.dir);
        try_neighbor(Vector3i(cur.pos.x, cur.pos.y, cur.pos.z - 1), cur.dir);
    }

    std::vector<Vector3i> reachable;
    reachable.reserve(best_g.size());
    for (const auto &kv : best_g) {
        if (kv.first != start) {
            reachable.push_back(kv.first);
        }
    }
    return reachable;
}

} // namespace tftd
