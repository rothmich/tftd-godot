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

// Steps the original refuses that we allow: an exception for climbing. Each names, in
// one MCD set, the part a unit stands on, the part it steps onto on the slant, and a big wall on a corner of that step
// that is then not in the way (nothing else of the step's test changes; its time is the destination's, as any step's).
//
// TRITON 34 -> 31 past 29: up the east wing onto the roof. In the game a unit on the roof steps down onto the east
// chamfer's rear end (31, 18 voxels up) and from there onto the wing root (34, 10 up) or back up to the roof, but not
// from the wing root onto 31: the hull's corner (29, a 255-TU big wall) stands beside that slanting step, and from 10
// voxels up the game has no second test one level up (TACTICAL.elf 0x3fbbd), so there the roof cannot be reached from
// the seabed at all. We let the wing root step onto the chamfer's end (6 TU on the slant, like the step back down), so
// the roof is reached from the seabed up the east wing. The model's
// chamfer between them is shaped for it (tools/blender/terrain/models/TRITON). docs/original_movement.md.
struct ExtraClimb { const char *set; uint16_t from, onto, past; };
static constexpr ExtraClimb EXTRA_CLIMBS[] = {
    { "TRITON", 34, 31, 29 },
};

void mark_extra_climbs(std::vector<ResolvedMcd> &table, const std::string &set, uint32_t first) {
    for (const ExtraClimb &c : EXTRA_CLIMBS) {
        if (set != c.set || first + std::max({c.from, c.onto, c.past}) >= table.size()) continue;
        table[first + c.onto].climb_from = static_cast<uint16_t>(first + c.from);
        table[first + c.onto].climb_past = static_cast<uint16_t>(first + c.past);
    }
}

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

// A step from a part onto another past a big wall on its corner that EXTRA_CLIMBS lets through.
bool Pathfinder::climbs_past(uint16_t from, uint16_t onto, uint16_t corner) const {
    if (onto == 0 || onto >= _mcd.size()) return false;
    const ResolvedMcd &m = _mcd[onto];
    return m.climb_past != 0 && m.climb_from == from && m.climb_past == corner;
}

bool Pathfinder::in_bounds(int x, int y, int z) const {
    return x >= 0 && x < _map.cols &&
           y >= 0 && y < _map.rows &&
           z >= 0 && z < _map.levels;
}

// The game takes a missing part for its blank record: no floor, height 0.
static bool floored(const McdRecord *m) { return m != nullptr && m->no_floor == 0; }
static int t_of(const McdRecord *m) { return m ? static_cast<int>(m->t_level) : 0; }

const McdRecord *Pathfinder::part_at(int x, int y, int z) const {
    const MapTile &t = _map.at(x, y, z);
    if (const McdRecord *obj = get_mcd(t.object)) return obj;
    return get_mcd(t.floor);
}

// How high a unit stands on the tile, as the game reckons it: the height of the object if there is one, else of the
// floor (not the higher of the two).
int Pathfinder::tile_t_level(const Vector3i &pos) const {
    if (!in_bounds(pos.x, pos.y, pos.z)) return 0;
    return t_of(part_at(pos.x, pos.y, pos.z));
}

// The game's walk, on arriving: a unit standing 16 voxels up or more goes onto the level above if that has a floor
// there, and one on top of a part as tall as the level (24) always does.
bool Pathfinder::lifts(const Vector3i &pos) const {
    if (!in_bounds(pos.x, pos.y, pos.z + 1)) return false;
    const McdRecord *p = part_at(pos.x, pos.y, pos.z);
    if (!floored(p) || p->t_level > -16) return false;
    const MapTile &above = _map.at(pos.x, pos.y, pos.z + 1);
    const McdRecord *up = (above.floor == 0 || above.object == 0) ? get_mcd(above.floor) : get_mcd(above.object);
    return p->t_level <= -24 || floored(up);
}

Vector3i Pathfinder::lifted(Vector3i pos) const {
    while (lifts(pos)) ++pos.z;
    return pos;
}

bool Pathfinder::is_tile_passable(int x, int y, int z) const {
    if (!in_bounds(x, y, z)) return false;
    const MapTile &t = _map.at(x, y, z);

    if (const McdRecord *flr = get_mcd(t.floor)) {
        if (flr->tu_walk == 255) return false;
    }
    if (const McdRecord *obj = get_mcd(t.object)) {
        if (obj->tu_walk == 255) return false; // big_wall only adds to a step on the slant, see tile_step
    }
    return true;
}

bool Pathfinder::is_standable(const Vector3i &pos) const {
    return fits_step(pos, false, false);
}

// A straight step opens the leaves across the leading edge before a 2x2
// unit straddles them. Spawn checks and diagonal moves still require clearance.
bool Pathfinder::fits_step(const Vector3i &pos, bool open_west, bool open_north) const {
    int low = 0, high = -1000;
    for (int y = 0; y < _size; ++y) {
        for (int x = 0; x < _size; ++x) {
            const Vector3i t(pos.x + x, pos.y + y, pos.z);
            if (!is_tile_passable(t.x, t.y, t.z) || !(_flies || tile_has_support(t))) return false;
            if (lifts(t)) return false; // nobody stays there: the unit is on the level above
            low = std::min(low, tile_t_level(t));
            high = std::max(high, tile_t_level(t));
            // Nothing may stand between the tiles of a large unit.
            if (x > 0 && is_wall_blocked(t.x, t.y, t.z, -1, 0, !open_west)) return false;
            if (y > 0 && is_wall_blocked(t.x, t.y, t.z, 0, -1, !open_north)) return false;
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

// Something that carries a unit: a part with a floor (an object counts), or the top of a part as tall as the level below.
bool Pathfinder::tile_has_support(const Vector3i &pos) const {
    if (floored(part_at(pos.x, pos.y, pos.z))) return true;
    if (pos.z == 0) return false;
    const McdRecord *below = part_at(pos.x, pos.y, pos.z - 1);
    return floored(below) && below->t_level <= -24;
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

// One tile of a unit stepping to the next tile on its level, by the game's step test, then where it ends up: one level
// up from an object at -16 or higher toward a tile with a floor above; down, as far as the first part with a floor,
// off anything without one; and up again on top of a part that lifts (see lifts).
int Pathfinder::tile_step(const Vector3i &from, int dx, int dy, Vector3i &land) const {
    const Vector3i to(from.x + dx, from.y + dy, from.z);
    if (!in_bounds(to.x, to.y, to.z) || !in_bounds(from.x, from.y, from.z)) return -1;
    const MapTile &src = _map.at(from.x, from.y, from.z);
    const int start_t = tile_t_level(from);
    const McdRecord *dest = part_at(to.x, to.y, to.z);

    land = to;
    // Resolve the floor we actually enter before testing its walls or TU cost.
    const bool up = start_t <= -16 && in_bounds(to.x, to.y, to.z + 1) &&
        floored(get_mcd(_map.at(to.x, to.y, to.z + 1).floor));
    if (up) {
        ++land.z;
    } else if (!_flies && (!tile_has_support(to) || t_of(dest) >= 16)) {
        do {
            if (--land.z < 0) return -1;
        } while (!tile_has_support(land));
    }
    const bool down_stair = land.z == from.z - 1 && tile_t_level(land) <= -12;
    const Vector3i entered = (up || down_stair) ? land : to;
    const MapTile &dst = _map.at(entered.x, entered.y, entered.z);
    land = lifted(land);
    const int dz = land.z - from.z;

    const bool diagonal = dx != 0 && dy != 0;
    auto walls_block = [&](int z, int &corner_tu) -> bool {
        corner_tu = 0;
        if (diagonal) {
            // A diagonal around a hinge pivot can cross both the frame and
            // the swung leaf. Approach that corner in two separate steps.
            const auto &corner = _map.at(std::max(from.x,to.x),std::max(from.y,to.y),z);
            if (DoorKeeper::swung(_mcd,corner.west_wall,false) ||
                DoorKeeper::swung(_mcd,corner.north_wall,true)) return true;
            const int doors = dz != 0 ? 1 : 2; // 2: sliding doors only
            const int zw = z;
            if (is_wall_blocked(from.x, from.y, z, dx, 0, doors) || is_wall_blocked(from.x, from.y, z, 0, dy, doors) ||
                is_wall_blocked(from.x + dx, from.y, zw, 0, dy, doors) || is_wall_blocked(from.x, from.y + dy, z, dx, 0, doors)) return true;
            for (const Vector3i side : {Vector3i(to.x, from.y, zw), Vector3i(from.x, to.y, z)}) {
                const uint16_t corner = _map.at(side.x, side.y, side.z).object;
                const McdRecord *obj = get_mcd(corner);
                if (obj == nullptr || obj->big_wall == 0) continue;
                // The marked Triton wing connection works in both directions.
                // Keep all four wall tests and the other corner intact.
                if (_size == 1 && dz == 0 && (climbs_past(src.object, dst.object, corner) ||
                        climbs_past(dst.object, src.object, corner))) continue;
                // A thin wall parallel to a single diver's step leaves the near corner clear.
                // TFTD LOFTEMPS 35 follows x=y and 36 follows x+y=15. Require the
                // same shape throughout so solid bases and mixed obstacles still block.
                if (_size == 1 && dz == 0 && side.z == from.z && !obj->door && !obj->ufo_door && obj->tu_walk == 255) {
                    const uint8_t parallel = dx == dy ? 35 : 36;
                    if (std::all_of(std::begin(obj->loft), std::end(obj->loft),
                                    [parallel](uint8_t layer) { return layer == parallel; })) continue;
                }
                if (obj->tu_walk == 255) return true;
                corner_tu += obj->tu_walk;
            }
            return false;
        }
        return is_wall_blocked(from.x, from.y, z, dx, dy, dz != 0); // doors open on the level only
    };
    int corner_tu = 0;
    if (walls_block(up ? entered.z : from.z, corner_tu)) return -1;
    const McdRecord *flr = get_mcd(dst.floor);
    int cost = flr ? flr->tu_walk : 4;
    if (cost == 255) return -1;
    if (const McdRecord *obj = get_mcd(dst.object)) {
        if (obj->tu_walk == 255) return -1;
        if (!up && !down_stair) cost += obj->tu_walk;
    }
    if (up) {
        if (tile_t_level(Vector3i(from.x, from.y, entered.z)) - tile_t_level(entered) > 8) return -1;
        // The marked Triton chamfer is a hull step, not an ordinary
        // staircase. Use the DOS floor cost before the diagonal multiplier.
        const bool hull_step = _size == 1 && diagonal && src.object < _mcd.size() &&
            _mcd[src.object].climb_from != 0;
        if (!hull_step) ++cost;
    } else if (!down_stair && floored(flr) && start_t - t_of(dest) > 8) return -1;
    cost += corner_tu;
    if (cost <= 0) cost = 4;
    return diagonal ? cost + cost / 2 : cost;
}

// Straight up or down: by grav lift (both floors are one), or swimming, through no floor up, and down only from where
// there is no floor onto nothing higher than 2 voxels.
int Pathfinder::vertical_cost(const Vector3i &from, int dz) const {
    const Vector3i to(from.x, from.y, from.z + dz);
    if (!in_bounds(to.x, to.y, to.z) || !in_bounds(from.x, from.y, from.z)) return -1;
    const McdRecord *f_from = get_mcd(_map.at(from.x, from.y, from.z).floor);
    const McdRecord *f_to = get_mcd(_map.at(to.x, to.y, to.z).floor);
    if (f_from && f_to && f_from->grav_lift != 0 && f_to->grav_lift != 0) return 8;
    if (!_flies) return -1;
    if (dz > 0) return floored(f_to) ? -1 : 8;
    if (floored(f_from) || tile_t_level(to) < -2) return -1;
    return 8;
}

int Pathfinder::unit_step(const Vector3i &from, int dir, const OccupiedSet &occupied, Vector3i &to) const {
    const int n = _size * _size;
    int total = 0, door = 0;
    if (dir >= 8) {
        const int dz = dir == 8 ? 1 : -1;
        to = from + Vector3i(0, 0, dz);
        for (int i = 0; i < n; ++i) {
            const int cost = vertical_cost(from + Vector3i(i % _size, i / _size, 0), dz);
            if (cost < 0) return -1;
            total += cost;
        }
    } else {
        // Every tile of a large unit takes the step; the unit goes as high as the highest of them gets.
        Vector3i land;
        int top = -1;
        for (int i = 0; i < n; ++i) {
            const int cost = tile_step(from + Vector3i(i % _size, i / _size, 0), DIR_DX[dir], DIR_DY[dir], land);
            if (cost < 0) return -1;
            total += cost;
            top = std::max(top, land.z);
        }
        to = Vector3i(from.x + DIR_DX[dir], from.y + DIR_DY[dir], top);
        if (top == from.z) {
            for (int i = 0; i < n; ++i) {
                const Vector3i part(i % _size, i / _size, 0);
                door = std::max(door, DoorKeeper::crossing_cost(_map, _mcd, from + part, to + part));
            }
        }
    }
    const bool straight = n == 4 && from.z == to.z && std::abs(to.x-from.x)+std::abs(to.y-from.y) == 1;
    if (!fits_step(to, straight && from.x != to.x, straight && from.y != to.y)) return -1;
    for (int i = 0; i < n; ++i) {
        for (int z = from.z - 1; z > to.z; --z) {
            const Vector3i fall(to.x + i % _size, to.y + i / _size, z);
            if (occupied.find(fall) != occupied.end() || !is_tile_passable(fall.x, fall.y, z)) return -1;
        }
        if (occupied.find(to + Vector3i(i % _size, i / _size, 0)) != occupied.end()) return -1;
    }
    return door + (total + n - 1) / n; // the tiles of a large unit share the cost
}

PathResult Pathfinder::find_path(
    const Vector3i &start,
    int start_facing,
    const Vector3i &goal_tile,
    int max_tu,
    const OccupiedSet &occupied
) const {
    PathResult result;
    _unit_z = start.z;
    if (!in_bounds(start.x, start.y, start.z) || !in_bounds(goal_tile.x, goal_tile.y, goal_tile.z)) return result;
    Vector3i goal = goal_tile;
    // A click just beyond an aligned stair run means its upper landing.
    if (!_flies && start.z == goal.z && goal.z + 1 < _map.levels) {
        for (const Vector3i axis : {Vector3i(1, 0, 0), Vector3i(0, 1, 0)}) {
            const Vector3i offset = start - goal;
            if (offset != axis && offset != axis * 2 && offset != axis * 3) continue;
            const int top = tile_t_level(goal + axis), foot = tile_t_level(goal + axis * 2);
            const Vector3i upper = goal + Vector3i(0, 0, 1);
            if (((top == -16 && foot == -8) || (top == -18 && foot == -12)) && is_standable(upper)) {
                goal = upper;
                break;
            }
        }
    }
    if (!_flies) {
        while (goal.z > 0 && !tile_has_support(goal)) --goal.z;
    }
    if (!is_standable(goal)) goal = lifted(goal);
    if (start == goal) {
        result.tiles.push_back(start);
        result.total_tu = 0;
        result.valid = true;
        return result;
    }
    if (occupied.find(goal) != occupied.end() || !is_standable(goal)) {
        return result;
    }

    // An explicit up/down order in a continuous lift shaft must not detour
    // through a cheaper drop over the edge of the adjacent deck.
    if (start.x == goal.x && start.y == goal.y && start.z != goal.z) {
        const int dir = goal.z > start.z ? 8 : 9;
        Vector3i here = start;
        PathResult shaft;
        shaft.tiles.push_back(start);
        shaft.total_tu = 0;
        while (here.z != goal.z) {
            const auto *floor = get_mcd(_map.at(here.x, here.y, here.z).floor);
            if (!floor || !floor->grav_lift) break;
            Vector3i next;
            const int cost = unit_step(here, dir, occupied, next);
            if (cost < 0) break;
            shaft.costs.push_back(cost);
            shaft.total_tu += cost;
            shaft.tiles.push_back(next);
            here = next;
        }
        if (here == goal) {
            if (max_tu >= 0 && shaft.total_tu > max_tu) return result;
            shaft.valid = true;
            return shaft;
        }
    }

    struct OpenNode {
        int f;
        int g;
        Vector3i pos;
        int dir;
        bool operator>(const OpenNode &o) const { return f > o.f; }
    };

    // Every step costs at least 1 TU and moves at most one tile across (a fall goes down any number of levels).
    auto heuristic = [&](const Vector3i &a, const Vector3i &b) -> int {
        return std::max(std::abs(a.x - b.x), std::abs(a.y - b.y));
    };

    std::priority_queue<OpenNode, std::vector<OpenNode>, std::greater<OpenNode>> open;
    std::unordered_map<Vector3i, int, Vec3iHash> best_g;
    std::unordered_map<Vector3i, std::pair<Vector3i, int>, Vec3iHash> came_from; // and the step's TU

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
                const auto &prev = came_from[p];
                result.tiles.push_back(p);
                result.costs.push_back(prev.second);
                p = prev.first;
            }
            result.tiles.push_back(start);
            std::reverse(result.tiles.begin(), result.tiles.end());
            std::reverse(result.costs.begin(), result.costs.end());
            return result;
        }

        auto it = best_g.find(cur.pos);
        if (it != best_g.end() && cur.g > it->second) continue;

        // The game's ten ways on: the eight directions on the level (up or down as the ground takes the unit), straight
        // up and straight down.
        for (int d = 0; d < 10; ++d) {
            Vector3i next;
            const int move_cost = unit_step(cur.pos, d, occupied, next);
            if (move_cost < 0) continue;
            const int ng = cur.g + move_cost; // turning while walking is free in X-COM
            if (max_tu >= 0 && ng > max_tu) continue;

            auto nit = best_g.find(next);
            if (nit == best_g.end() || ng < nit->second) {
                best_g[next] = ng;
                came_from[next] = {cur.pos, move_cost};
                open.push({ng + heuristic(next, goal), ng, next, d < 8 ? d : cur.dir});
            }
        }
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

    _unit_z = start.z;
    std::priority_queue<Node, std::vector<Node>, std::greater<Node>> open;
    std::unordered_map<Vector3i, int, Vec3iHash> best_g;
    best_g[start] = 0;
    open.push({0, start, start_facing});

    while (!open.empty()) {
        const Node cur = open.top();
        open.pop();

        auto it = best_g.find(cur.pos);
        if (it != best_g.end() && cur.g > it->second) continue;

        for (int d = 0; d < 10; ++d) {
            Vector3i next;
            const int move_cost = unit_step(cur.pos, d, occupied, next);
            if (move_cost < 0) continue;
            const int ng = cur.g + move_cost; // turning while walking is free in X-COM
            if (ng > max_tu) continue;

            auto nit = best_g.find(next);
            if (nit == best_g.end() || ng < nit->second) {
                best_g[next] = ng;
                open.push({ng, next, d < 8 ? d : cur.dir});
            }
        }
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
