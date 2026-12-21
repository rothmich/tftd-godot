#include "game/battlefield.h"

#include <algorithm>
#include <array>
#include <filesystem>
#include <random>
#include <stdexcept>

using namespace godot;

namespace tftd {

namespace {

constexpr int BLOCK = 10; // tiles
constexpr int BLANKS = 2; // every map file counts these two records of BLANKS.MCD first, then its own sets
// The sets every alien sub's map (UFO01..UFO08) counts after BLANKS, in this order (docs/interception.md).
const std::vector<std::string> ALIEN_SUB_SETS = {"UEXT2", "UEXT3", "UINT1", "UINT2", "UINT3"};

struct Place {
    std::string name;
    int x, y, w, h; // in blocks
    enum Kind { GROUND, TRITON, ALIEN_SUB } kind;
};

// std::shuffle and the distributions differ between compilers; a seed should not.
int pick(std::mt19937 &rng, int count) { return static_cast<int>(rng() % static_cast<uint32_t>(count)); }

template <class T> void shuffle(std::vector<T> &v, std::mt19937 &rng) {
    for (size_t i = v.size(); i > 1; --i) std::swap(v[i - 1], v[pick(rng, static_cast<int>(i))]);
}

class Builder {
public:
    Builder(const std::string &root, const std::string &terrain, const std::vector<std::string> &sets, uint32_t seed, int bx, int by, const std::string &craft,
            const std::string &alien_sub = "")
        : _root(root), _terrain(terrain), _craft(craft), _sub(alien_sub), _rng(seed), _bx(bx), _by(by), _taken(static_cast<size_t>(bx) * by, 0) {
        _out.sets = sets;
        for (int i = 0; i < 100 && !terrain.empty(); ++i) {
            const std::string name = terrain + (i < 10 ? "0" : "") + std::to_string(i);
            if (!std::filesystem::exists(root + "/MAPS/" + name + ".MAP")) continue;
            const MapData m = load_map(root + "/MAPS/" + name + ".MAP");
            if (m.cols == BLOCK && m.rows == BLOCK) _small.push_back(name);
            if (m.cols == 2 * BLOCK && m.rows == 2 * BLOCK) _large.push_back(name);
        }
        if (_small.empty() && !terrain.empty() && terrain != "ENTRY" && terrain != "LINERT" && terrain != "CARGO") throw std::runtime_error("no map blocks named " + terrain);
    }

    // A vessel alone, set down as on a battlefield (its tiles numbered after BLANKS, its first tile at the origin), with
    // no ground round it: the squad's craft (its own set; the craft's tiles and deck as the battle marks them), or an
    // alien sub (`sets`: the sets its map counts, as place_vessels gives them; no craft on it).
    Battlefield alone(const std::vector<std::string> &sets, bool craft) {
        const MapData own = load_map(_root + "/MAPS/" + _craft + ".MAP");
        _out.craft_cols = own.cols;
        _out.craft_rows = own.rows;
        _out.map.cols = own.cols;
        _out.map.rows = own.rows;
        _out.map.levels = own.levels;
        _out.map.tiles.assign(static_cast<size_t>(own.cols) * own.rows * own.levels, MapTile{0, 0, 0, 0});
        const uint16_t first = add_sets(sets);
        set_down(own, 0, 0, first);
        _out.plan = _craft + "@0,0";
        if (!craft) return std::move(_out);
        find_deck(own, 0, 0);
        _out.triton = Vector3i(0, 0, 0);
        _out.triton_first = first;
        _out.triton_last = static_cast<uint16_t>(first + load_mcd(_root + "/TERRAIN/" + _craft + ".MCD").size() - 1);
        return std::move(_out);
    }

    // OpenXcom SHIP_P1. The 10x20 transport spans two blocks at (1,0).
    // The H is on z=0. The empty levels over the pad are clearance, not floors.
    Battlefield ship_deck() {
        const bool liner = _terrain == "LINERT";
        auto &map = _out.map;
        map.cols = 30; map.rows = 70; map.levels = 4;
        map.tiles.resize(30 * 70 * 4);
        std::vector<Vector3i> posts, other;
        auto section = [&](const std::string &name, int row, int height) {
            const auto block = load_map(_root + "/MAPS/" + name + ".MAP");
            if (block.cols != 30 || block.rows != height || block.levels != 4) throw std::runtime_error("Unexpected ship block dimensions");
            copy(block, 0, row);
            add_nodes({name, 0, row / BLOCK, 3, height / BLOCK, Place::GROUND}, block, posts, other);
            _out.plan += name + " ";
        };
        if (liner) { section("LINERT01", 0, 50); section("LINERT00", 50, 20); }
        else section("CARGO00", 0, 70);
        const auto craft = load_map(_root + "/MAPS/" + _craft + ".MAP");
        if (craft.cols > 10 || craft.rows > 20 || craft.levels > 4) throw std::runtime_error("Transport exceeds the landing pad");
        const uint16_t first = add_sets({_craft});
        // Ignore out-of-bank scenery references before appending craft records.
        for (auto &tile : map.tiles) {
            for (auto part : {&tile.floor, &tile.west_wall, &tile.north_wall, &tile.object})
                if (*part >= first) *part = 0;
        }
        _out.triton = Vector3i(10, 0, 0);
        _out.triton_first = first;
        _out.triton_last = first + load_mcd(_root + "/TERRAIN/" + _craft + ".MCD").size() - 1;
        _out.craft_cols = craft.cols; _out.craft_rows = craft.rows;
        set_down(craft, 10, 0, first);
        find_deck(craft, 10, 0);
        _out.plan += _craft + "@10,0";
        shuffle(posts, _rng); shuffle(other, _rng);
        posts.insert(posts.end(), other.begin(), other.end());
        for (const auto &t : posts) {
            if (t.z < 2 && t.y < 16 && t.x >= 7 && t.x < 23) continue;
            if (std::find(_out.aliens.begin(), _out.aliens.end(), t) == _out.aliens.end()) _out.aliens.push_back(t);
        }
        return std::move(_out);
    }

    Battlefield build() {
        if (_terrain=="ENTRY") {
            // Fixed colony surface. Overlay the craft without replacing its footprint with sand.
            for(int i=0;i<9;i++) put({"ENTRY0"+std::to_string(i),2*(i%3),2*(i/3),2,2,Place::GROUND});
            const auto craft=load_map(_root+"/MAPS/"+_craft+".MAP");
            _out.craft_cols=craft.cols; _out.craft_rows=craft.rows;
            const int x = pick(_rng,2) ? 1 : 4;
            const int y = pick(_rng,2) ? 0 : 4;
            _places.push_back({_craft,x,y,0,0,Place::TRITON});
            stitch();
            return std::move(_out);
        }
        if (_terrain == "LINERT" || _terrain == "CARGO") return ship_deck();
        if (_terrain == "PORT" || _terrain == "ISLAND") {
            build_terror();
            stitch();
            return std::move(_out);
        }
        if (_terrain == "PLANE") {
            // PLANE04-12 are consecutive slices of one hull. Keep a clear
            // 5x5 footprint before choosing submarine positions.
            const int x = _bx - 5, y = pick(_rng, _by - 4);
            auto segment = [&](int column, int row, int first, int count, int size=1) {
                const int n = first + pick(_rng, count);
                put({std::string("PLANE") + (n < 10 ? "0" : "") + std::to_string(n),
                     column, row, size, size, Place::GROUND});
            };
            segment(x+2,y,13,2,2);
            segment(x+2,y+3,15,2,2);
            segment(x,y+2,12,1);
            segment(x+1,y+2,8,4);
            segment(x+2,y+2,8,4);
            segment(x+3,y+2,6,2);
            segment(x+4,y+2,4,2);
            place_vessels();
            for (int row=0; row<_by; ++row)
                for (int col=0; col<_bx; ++col)
                    if (!taken(col,row)) segment(col,row,1,3);
            stitch();
            return std::move(_out);
        }
        place_vessels();
        std::vector<std::string> large = _large;
        if (_terrain=="ALART") {
            place_somewhere("ALART09",2,2,Place::GROUND);
            std::erase(large,"ALART09");
        }
        shuffle(large, _rng);
        const size_t wanted = std::max(1, _bx * _by / 10);
        for (size_t i = 0; i < wanted && !large.empty(); ++i) place_somewhere(large[i % large.size()], 2, 2, Place::GROUND);
        // All small blocks once before one comes again; the first is bare ground and lies under the vessels already.
        std::vector<std::string> bag;
        for (int y = 0; y < _by; ++y) {
            for (int x = 0; x < _bx; ++x) {
                if (taken(x, y)) continue;
                if (bag.empty()) {
                    bag.assign(_small.begin() + (_small.size() > 1 ? 1 : 0), _small.end());
                    shuffle(bag, _rng);
                }
                put({bag.back(), x, y, 1, 1, Place::GROUND});
                bag.pop_back();
            }
        }
        stitch();
        return std::move(_out);
    }

    // A port or an island under attack, laid out as the game does (docs/original_missions.md): five blocks by five,
    // no alien sub, the squad's craft on one of the two landing blocks.
    void build_terror() {
        const MapData own = load_map(_root + "/MAPS/" + _craft + ".MAP");
        _out.craft_cols = own.cols;
        _out.craft_rows = own.rows;
        const int cw = std::max(1, own.cols / BLOCK), ch = std::max(1, own.rows / BLOCK);
        auto name = [&](int n) { return _terrain + (n < 10 ? "0" : "") + std::to_string(n); };
        auto from_to = [&](int lo, int hi) { return name(lo + pick(_rng, hi - lo + 1)); };
        auto free_at = [&](int x, int y, int w, int h) {
            if (x < 0 || y < 0 || x + w > _bx || y + h > _by) return false;
            for (int i = 0; i < w * h; ++i) {
                if (taken(x + i % w, y + i / w)) return false;
            }
            return true;
        };
        // The craft: anywhere but the port's last column (its waterfront); on the island in the first three rows.
        std::vector<Place> spots;
        const bool port = _terrain == "PORT";
        for (int y = 0; y + ch <= (port ? _by : std::min(_by, 3)); ++y) {
            for (int x = 0; x + cw <= (port ? _bx - 1 : _bx); ++x) spots.push_back({_craft, x, y, cw, ch, Place::TRITON});
        }
        if (!spots.empty()) put(spots[pick(_rng, static_cast<int>(spots.size()))]);
        if (port) {
            std::vector<int> front = {2, 3, 4, 5, 6, 7, 8, 9}; // the waterfront, no block twice
            shuffle(front, _rng);
            for (int y = 0; y < _by; ++y) {
                if (free_at(_bx - 1, y, 1, 1)) put({name(front[y % front.size()]), _bx - 1, y, 1, 1, Place::GROUND});
            }
            const int x20 = pick(_rng, 3);
            if (free_at(x20, 0, 2, 2)) put({name(20), x20, 0, 2, 2, Place::GROUND});
            for (int n = 0; n < 2; ++n) {
                for (int tries = 0; tries < 20; ++tries) {
                    const int x = pick(_rng, 3), y = pick(_rng, 4);
                    if (!free_at(x, y, 2, 2)) continue;
                    put({from_to(17, 19), x, y, 2, 2, Place::GROUND});
                    break;
                }
            }
            for (int y = 0; y < _by; ++y) {
                for (int x = 0; x < _bx; ++x) {
                    if (!taken(x, y)) put({from_to(10, 16), x, y, 1, 1, Place::GROUND});
                }
            }
            return;
        }
        const int first = pick(_rng, 2); // the two halves of the shore, either way round
        if (free_at(0, 3, 2, 2)) put({name(4 + first), 0, 3, 2, 2, Place::GROUND});
        if (free_at(3, 3, 2, 2)) put({name(5 - first), 3, 3, 2, 2, Place::GROUND});
        if (free_at(2, 3, 1, 1)) put({from_to(8, 14), 2, 3, 1, 1, Place::GROUND});
        if (free_at(2, 4, 1, 1)) put({name(7), 2, 4, 1, 1, Place::GROUND});
        for (int tries = 0; tries < 20; ++tries) {
            const int x = pick(_rng, 4);
            if (!free_at(x, 0, 2, 2)) continue;
            put({from_to(2, 3), x, 0, 2, 2, Place::GROUND});
            break;
        }
        for (int y = 0; y < _by; ++y) {
            for (int x = 0; x < _bx; ++x) {
                if (!taken(x, y)) put({from_to(8, 14), x, y, 1, 1, Place::GROUND});
            }
        }
    }

private:
    const std::string &_root, &_terrain;
    const std::string _craft;
    const std::string _sub; // a crash site's alien sub (its map), or ""
    std::mt19937 _rng;
    int _bx, _by;
    std::vector<uint8_t> _taken;
    std::vector<std::string> _small, _large;
    std::vector<Place> _places;
    Battlefield _out;

    uint8_t &taken(int x, int y) { return _taken[static_cast<size_t>(y) * _bx + x]; }

    void put(const Place &p) {
        for (int y = p.y; y < p.y + p.h; ++y) {
            for (int x = p.x; x < p.x + p.w; ++x) taken(x, y) = 1;
        }
        _places.push_back(p);
    }

    bool place_somewhere(const std::string &name, int w, int h, Place::Kind kind, const Place *away_from = nullptr) {
        std::vector<Place> free;
        int farthest = 0;
        for (int y = 0; y + h <= _by; ++y) {
            for (int x = 0; x + w <= _bx; ++x) {
                bool room = true;
                for (int i = 0; i < w * h && room; ++i) room = !taken(x + i % w, y + i / w);
                if (!room) continue;
                if (away_from) { // blocks between the two
                    const int dx = std::max({0, away_from->x - (x + w), x - (away_from->x + away_from->w)});
                    const int dy = std::max({0, away_from->y - (y + h), y - (away_from->y + away_from->h)});
                    const int gap = std::min(1, std::max(dx, dy)); // one will do
                    if (gap < farthest) continue;
                    if (gap > farthest) free.clear();
                    farthest = gap;
                }
                free.push_back({name, x, y, w, h, kind});
            }
        }
        if (free.empty()) return false;
        put(free[pick(_rng, static_cast<int>(free.size()))]);
        return true;
    }

    void place_vessels() {
        if (_bx * _by < 6 || _by < 2) return; // a single block or two: no room
        const MapData own = load_map(_root + "/MAPS/" + _craft + ".MAP");
        _out.craft_cols = own.cols;
        _out.craft_rows = own.rows;
        const int cw = std::max(1, own.cols / BLOCK), ch = std::max(1, own.rows / BLOCK);
        // A crash site: the sub that was shot down, set down first (the large ones need the room), the craft away from it.
        if (!_sub.empty() && std::filesystem::exists(_root + "/MAPS/" + _sub + ".MAP")) {
            const MapData sub = load_map(_root + "/MAPS/" + _sub + ".MAP");
            const int sw = std::max(1, (sub.cols + BLOCK - 1) / BLOCK), sh = std::max(1, (sub.rows + BLOCK - 1) / BLOCK);
            if (place_somewhere(_sub, sw, sh, Place::ALIEN_SUB)) {
                const Place sunk = _places.back();
                place_somewhere(_craft, cw, ch, Place::TRITON, &sunk);
                return;
            }
        }
        place_somewhere(_craft.c_str(), cw, ch, Place::TRITON);
        if (_sub == "NONE") return; // fixed installation, no random wreck
        const Place triton = _places.back();
        static const std::array<const char *, 4> subs = {"UFO01", "UFO02", "UFO03", "UFO04"}; // their sets: ALIEN_SUB_SETS
        const int n = pick(_rng, _bx >= 4 && _by >= 4 ? 4 : 2);
        const int size = n < 2 ? 1 : 2;
        if (!place_somewhere(subs[n], size, size, Place::ALIEN_SUB, &triton)) place_somewhere(subs[0], 1, 1, Place::ALIEN_SUB, &triton);
    }

    // Number of the first record of a vessel's own sets.
    uint16_t add_sets(const std::vector<std::string> &names) {
        size_t count = 0;
        for (const std::string &s : _out.sets) count += load_mcd(_root + "/TERRAIN/" + s + ".MCD").size();
        for (const std::string &n : names) _out.sets.push_back(n);
        return static_cast<uint16_t>(count);
    }

    void stitch() {
        std::vector<MapData> maps;
        MapData &map = _out.map;
        map.cols = static_cast<uint8_t>(_bx * BLOCK);
        map.rows = static_cast<uint8_t>(_by * BLOCK);
        map.levels = 1;
        for (const Place &p : _places) {
            maps.push_back(load_map(_root + "/MAPS/" + p.name + ".MAP"));
            map.levels = std::max(map.levels, maps.back().levels);
            _out.plan += p.name + "@" + std::to_string(p.x) + "," + std::to_string(p.y) + " ";
        }
        map.tiles.assign(static_cast<size_t>(map.cols) * map.rows * map.levels, MapTile{0, 0, 0, 0});

        const MapData bare = _terrain=="ENTRY" ? MapData{} : load_map(_root + "/MAPS/" + _small[0] + ".MAP");
        std::vector<Vector3i> outside;
        for (size_t i = 0; i < _places.size(); ++i) {
            const Place &p = _places[i];
            if (p.kind == Place::GROUND) {
                copy(maps[i], p.x * BLOCK, p.y * BLOCK);
                add_nodes(p, maps[i], outside, outside);
                continue;
            }
            for (int b = 0; b < p.w * p.h; ++b) { // the game's landing blocks: the first, or for some terrains the second too
                const bool two = _terrain == "PORT" || _terrain == "ISLAND" || _terrain == "SEABED" || _terrain == "ATLAN" || _terrain == "MSUNK";
                const std::string second = _terrain + "01";
                const bool other = two && pick(_rng, 2) == 1 && std::filesystem::exists(_root + "/MAPS/" + second + ".MAP");
                copy(other ? load_map(_root + "/MAPS/" + second + ".MAP") : bare, (p.x + b % p.w) * BLOCK, (p.y + b / p.w) * BLOCK);
            }
            const bool triton = p.kind == Place::TRITON;
            const uint16_t first = triton ? add_sets({_craft}) : add_sets(ALIEN_SUB_SETS);
            set_down(maps[i], p.x * BLOCK, p.y * BLOCK, first);
            if (triton) {
                find_deck(maps[i], p.x * BLOCK, p.y * BLOCK);
                _out.triton = Vector3i(p.x * BLOCK, p.y * BLOCK, 0);
                _out.triton_first = first;
                _out.triton_last = static_cast<uint16_t>(first + load_mcd(_root + "/TERRAIN/" + _craft + ".MCD").size() - 1);
            } else {
                add_nodes(p, maps[i], _out.aliens, outside);
                _out.uso = Vector3i(p.x * BLOCK, p.y * BLOCK, 0);
                _out.uso_map = p.name;
                _out.aliens_inside = static_cast<int>(_out.aliens.size());
            }
        }
        shuffle(_out.aliens, _rng);
        // Not in sight of the squad's door.
        if (!_out.squad.empty()) {
            const Vector3i door = _out.squad.front();
            outside.erase(std::remove_if(outside.begin(), outside.end(), [&](const Vector3i &n) {
                return std::max(std::abs(n.x - door.x), std::abs(n.y - door.y)) < 12;
            }), outside.end());
        }
        shuffle(outside, _rng);
        _out.aliens.insert(_out.aliens.end(), outside.begin(), outside.end());
    }

    void copy(const MapData &from, int x0, int y0) {
        for (int z = 0; z < from.levels && z < _out.map.levels; ++z) {
            for (int y = 0; y < from.rows; ++y) {
                for (int x = 0; x < from.cols; ++x) _out.map.at(x0 + x, y0 + y, z) = from.at(x, y, z);
            }
        }
    }

    // A vessel on the sea bed: the ground shows wherever it has no floor of its own.
    void set_down(const MapData &from, int x0, int y0, uint16_t first) {
        auto number = [&](uint16_t part) -> uint16_t { return part < BLANKS ? part : static_cast<uint16_t>(part - BLANKS + first); };
        for (int z = 0; z < from.levels; ++z) {
            for (int y = 0; y < from.rows; ++y) {
                for (int x = 0; x < from.cols; ++x) {
                    const MapTile &s = from.at(x, y, z);
                    MapTile &d = _out.map.at(x0 + x, y0 + y, z);
                    if (s.floor) d = {number(s.floor), 0, 0, 0}; // nothing grows inside
                    if (s.west_wall) d.west_wall = number(s.west_wall);
                    if (s.north_wall) d.north_wall = number(s.north_wall);
                    if (s.object) d.object = number(s.object);
                }
            }
        }
    }

    // Where the squad stands: clear deck on the lowest level, nearest the door first.
    void find_deck(const MapData &from, int x0, int y0) {
        const std::vector<McdRecord> own = load_mcd(_root + "/TERRAIN/" + _craft + ".MCD");
        auto rec = [&](uint16_t part) { return part >= BLANKS && part < BLANKS + own.size() ? &own[part - BLANKS] : nullptr; };
        Vector3i door(from.cols / 2, from.rows / 2, 0);
        for (int y = 0; y < from.rows; ++y) {
            for (int x = 0; x < from.cols; ++x) {
                const MapTile &t = from.at(x, y, 0);
                if (const McdRecord *w = rec(t.west_wall); w && w->ufo_door) door = Vector3i(x - 1, y, 0);
                const McdRecord *f = rec(t.floor);
                if (f && f->tu_walk != 255 && !t.object && !t.north_wall) _out.squad.push_back(Vector3i(x, y, 0));
            }
        }
        std::stable_sort(_out.squad.begin(), _out.squad.end(), [&](const Vector3i &a, const Vector3i &b) {
            return std::max(std::abs(a.x - door.x), std::abs(a.y - door.y)) < std::max(std::abs(b.x - door.x), std::abs(b.y - door.y));
        });
        // Where the game stands the squad in each of its craft, in this order, everybody facing south (the places as
        // OpenXcom's crafts.rul lists them); the other free tiles follow for whoever is left over.
        struct Spot { int x, y; };
        static const std::vector<Spot> TRITON = {{5, 7}, {4, 7}, {5, 6}, {4, 6}, {5, 5}, {4, 5}, {5, 4}, {4, 4}, {5, 3}, {4, 3},
            {5, 2}, {4, 2}, {3, 7}, {3, 6}};
        static const std::vector<Spot> HAMMER = {{5, 7}, {4, 7}, {3, 7}, {5, 6}, {4, 6}, {3, 6}, {5, 5}, {4, 5}, {3, 5}, {5, 4},
            {4, 4}, {3, 4}};
        static const std::vector<Spot> LEVIATH = {{5, 10}, {4, 10}, {5, 9}, {4, 9}, {5, 8}, {4, 8}, {5, 7}, {4, 7}, {5, 6}, {4, 6},
            {5, 5}, {4, 5}, {5, 4}, {4, 4}, {5, 3}, {4, 3}, {6, 8}, {3, 8}, {6, 7}, {3, 7}, {6, 6}, {3, 6}, {6, 5}, {3, 5}, {6, 4}, {3, 4}};
        const std::vector<Spot> *places = _craft == "TRITON" ? &TRITON : _craft == "HAMMER" ? &HAMMER : _craft == "LEVIATH" ? &LEVIATH : nullptr;
        if (places) {
            std::vector<Vector3i> ordered;
            for (const Spot &p : *places) {
                if (p.x < from.cols && p.y < from.rows) ordered.push_back(Vector3i(p.x, p.y, 0));
            }
            for (const Vector3i &s : _out.squad) {
                if (std::find(ordered.begin(), ordered.end(), s) == ordered.end()) ordered.push_back(s);
            }
            _out.squad = ordered;
        }
        for (Vector3i &s : _out.squad) s += Vector3i(x0, y0, 0);
    }

    // Nodes with a rank are posts of the crew, the others lie around the sub or in the open.
    void add_nodes(const Place &p, const MapData &from, std::vector<Vector3i> &posts, std::vector<Vector3i> &others) {
        const std::string path = _root + "/ROUTES/" + p.name + ".RMP";
        if (!std::filesystem::exists(path)) return;
        for (const RmpNode &n : load_rmp(path, from.levels)) {
            if (n.x < from.cols && n.y < from.rows && n.z >= 0 && n.z < from.levels) (n.rank > 0 ? posts : others).push_back(Vector3i(p.x * BLOCK + n.x, p.y * BLOCK + n.y, n.z));
        }
    }
};

} // namespace

Battlefield make_battlefield(
    const std::string &tftd_root,
    const std::string &terrain,
    const std::vector<std::string> &terrain_sets,
    uint32_t seed,
    int blocks_x,
    int blocks_y,
    const std::string &craft,
    const std::string &alien_sub
) {
    if (terrain == "PORT" || terrain == "ISLAND") blocks_x = blocks_y = 5; // as the game: five blocks by five
    if (terrain == "PLANE") {
        // A 30-tile wreck needs three spare rows and columns beside the wings.
        const int minimum = alien_sub=="UFO06" || alien_sub=="UFO07" || alien_sub=="UFO08" ? 6 : 5;
        blocks_x = std::max(blocks_x,minimum);
        blocks_y = std::max(blocks_y,minimum);
    }
    if (terrain == "ENTRY") blocks_x = blocks_y = 6;
    return Builder(tftd_root, terrain, terrain_sets, seed, std::clamp(blocks_x, 1, 10), std::clamp(blocks_y, 1, 10), craft, alien_sub).build();
}

Battlefield craft_alone(const std::string &tftd_root, const std::string &craft) {
    return Builder(tftd_root, "", {"BLANKS"}, 1, 1, 1, craft).alone({craft}, true);
}

Battlefield uso_alone(const std::string &tftd_root, const std::string &map_name) {
    return Builder(tftd_root, "", {"BLANKS"}, 1, 1, 1, map_name).alone(ALIEN_SUB_SETS, false);
}

} // namespace tftd
