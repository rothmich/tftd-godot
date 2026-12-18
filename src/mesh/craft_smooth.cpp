#include "mesh/craft_smooth.h"
#include "mesh/voxel_mesh_builder.h"

#include <algorithm>
#include <cmath>
#include <cstdint>

using namespace godot;

namespace tftd {

namespace {

struct Dir {
    int n[3]; // outward, in the grid (x, y along the map, z up)
    int u[3], v[3]; // the face's corners are o, o + u, o + u + v, o + v, seen from outside as Godot wants them
};
// World: X = grid x, Y = grid z, Z = grid y; u x v = n there.
const Dir DIRS[6] = {
    {{0, 0, 1}, {0, 1, 0}, {1, 0, 0}},  // up
    {{0, 0, -1}, {1, 0, 0}, {0, 1, 0}}, // down
    {{1, 0, 0}, {0, 0, 1}, {0, 1, 0}},
    {{-1, 0, 0}, {0, 1, 0}, {0, 0, 1}},
    {{0, 1, 0}, {1, 0, 0}, {0, 0, 1}},
    {{0, -1, 0}, {0, 0, 1}, {1, 0, 0}},
};

struct Face {
    int corner[4];
    Color colour;
    uint8_t dir;
    uint8_t level = 0;
    bool shown = false;
    bool outside = false; // an upright face with nothing of the craft in front of it
    int16_t x = 0, y = 0, z = 0;
    bool mirrored = false; // its picture is that of the same place on the other side of the craft
};

} // namespace

SmoothMesh build_smooth_craft(
    const MapData &map, const std::vector<TileShape> &shapes, const std::vector<Sprite32x40> &art,
    size_t first, size_t last, int tx0, int ty0, int cols, int rows, int level, std::vector<int> *report,
    const std::vector<uint8_t> *roles
) {
    SmoothMesh out;
    const bool drawn = roles == nullptr; // from the pictures; otherwise from the rules alone
    cols = std::min(cols, static_cast<int>(map.cols) - tx0);
    rows = std::min(rows, static_cast<int>(map.rows) - ty0);
    if (cols <= 0 || rows <= 0 || map.levels == 0) return out;
    const int W = cols * 16, H = rows * 16, D = map.levels * 12;
    auto cell_at = [&](int x, int y, int z) { return (static_cast<size_t>(z) * H + y) * W + x; };
    const int CW = W + 1, CH = H + 1;
    auto corner_at = [&](int x, int y, int z) { return static_cast<int>((static_cast<size_t>(z) * CH + y) * CW + x); };

    // 1. The solids of all parts, as the map draws them.
    std::vector<uint16_t> grid(static_cast<size_t>(W) * H * D, 0);
    for (int tz = 0; tz < map.levels; ++tz) {
        for (int ty = 0; ty < rows; ++ty) {
            for (int tx = 0; tx < cols; ++tx) {
                const MapTile &tile = map.at(tx0 + tx, ty0 + ty, tz);
                const uint16_t parts[4] = {tile.floor, tile.west_wall, tile.north_wall, tile.object};
                for (int p = 0; p < 4; ++p) {
                    const uint16_t part = parts[p];
                    if (part < first || part > last || part >= shapes.size() || shapes[part].voxels.empty()) continue;
                    const bool replaces = p == 3 && shapes[part].ground;
                    for (int vz = 0; vz < 12; ++vz) {
                        for (int vy = 0; vy < 16; ++vy) {
                            for (int vx = 0; vx < 16; ++vx) {
                                if (shapes[part].at(vx, vy, vz) == TileShape::EMPTY) continue;
                                uint16_t &cell = grid[cell_at(tx * 16 + vx, ty * 16 + vy, tz * 12 + vz)];
                                if (cell == 0 || replaces) cell = part;
                            }
                        }
                    }
                }
            }
        }
    }
    // 1b. The pictures of each level, put together as the game draws them: tile after tile, each over the ones behind.
    // One tile's picture alone has ragged edges and says nothing about its neighbours; together they give the
    // craft's true outline and, for everything the game's view shows, its colour.
    const int IW = W + H + 34, IH = (W + H) / 2 + 44;
    struct Layer {
        std::vector<Color> colour;
        std::vector<uint8_t> painted;
        std::vector<int16_t> front; // of the solids behind a pixel, how near the nearest is
    };
    std::vector<Layer> pictures(map.levels);
    std::vector<Color> mean(shapes.size(), Color(0.25f, 0.33f, 0.40f));
    for (size_t part = first; part <= last && part < art.size(); ++part) {
        float r = 0, g = 0, b = 0, n = 0;
        for (const RGBA8 &p : art[part].pixels) {
            if (p.a > 127) { r += p.r; g += p.g; b += p.b; n += 255.0f; }
        }
        if (n > 0) mean[part] = Color(r / n, g / n, b / n);
    }
    for (int tz = 0; tz < map.levels; ++tz) {
        Layer &layer = pictures[tz];
        layer.colour.assign(static_cast<size_t>(IW) * IH, Color());
        layer.painted.assign(static_cast<size_t>(IW) * IH, 0);
        layer.front.assign(static_cast<size_t>(IW) * IH, INT16_MIN);
        for (int ty = 0; ty < rows; ++ty) {
            for (int tx = 0; tx < cols; ++tx) {
                const MapTile &tile = map.at(tx0 + tx, ty0 + ty, tz);
                for (const uint16_t part : {tile.floor, tile.west_wall, tile.north_wall, tile.object}) {
                    if (part < first || part > last || part >= art.size()) continue;
                    const int x0 = (tx - ty) * 16 + H, y0 = (tx + ty) * 8;
                    for (int v = 0; v < Sprite32x40::HEIGHT; ++v) {
                        for (int u = 0; u < Sprite32x40::WIDTH; ++u) {
                            const RGBA8 &p = art[part].pixels[v * Sprite32x40::WIDTH + u];
                            if (p.a <= 127) continue;
                            const size_t at = static_cast<size_t>(y0 + v) * IW + (x0 + u);
                            layer.colour[at] = Color(p.r / 255.0f, p.g / 255.0f, p.b / 255.0f);
                            layer.painted[at] = 1;
                        }
                    }
                }
            }
        }
    }
    // Where a point of the craft (in voxels; z within its level) lies in its level's picture.
    auto pixel_of = [&](float x, float y, float z) {
        const int u = std::clamp(static_cast<int>(16.0f + (x - y)) + H, 0, IW - 1);
        const int v = std::clamp(static_cast<int>(24.5f + 0.5f * (x + y) - 2.0f * z), 0, IH - 1);
        return static_cast<size_t>(v) * IW + u;
    };
    // The collision layers are coarse (a swept wing is a full square in them): only what lies behind paint stays.
    std::vector<uint8_t> cut(grid.size(), 0); // what the cutting took away
    // First by columns: the picture shows a thing's top, so a column whose top is not painted is not there. (Tested
    // voxel by voxel alone, the lower layers of a plate would stay wherever they lie behind the paint of its top.)
    for (int level = 0; drawn && level < map.levels; ++level) {
        const Layer &layer = pictures[level];
        for (int y = 0; y < H; ++y) {
            for (int x = 0; x < W; ++x) {
                int top = -1;
                for (int z = 11; z >= 0 && top < 0; --z) {
                    if (grid[cell_at(x, y, level * 12 + z)] != 0) top = z;
                }
                if (top < 0) continue;
                const size_t at = pixel_of(x + 0.5f, y + 0.5f, top + 1.0f);
                const int u = static_cast<int>(at % IW), v = static_cast<int>(at / IW);
                bool painted = false;
                for (int dv = -1; dv <= 1 && !painted; ++dv) {
                    for (int du = -1; du <= 1 && !painted; ++du) {
                        painted = u + du >= 0 && v + dv >= 0 && u + du < IW && v + dv < IH && layer.painted[static_cast<size_t>(v + dv) * IW + u + du];
                    }
                }
                if (painted) continue;
                for (int z = 0; z < 12; ++z) {
                    if (grid[cell_at(x, y, level * 12 + z)] != 0) cut[cell_at(x, y, level * 12 + z)] = 1;
                    grid[cell_at(x, y, level * 12 + z)] = 0;
                }
            }
        }
    }
    for (int z = 0; drawn && z < D; ++z) {
        const Layer &layer = pictures[z / 12];
        for (int y = 0; y < H; ++y) {
            for (int x = 0; x < W; ++x) {
                uint16_t &cell = grid[cell_at(x, y, z)];
                if (cell == 0) continue;
                const size_t at = pixel_of(x + 0.5f, y + 0.5f, (z % 12) + 0.5f);
                const int u = static_cast<int>(at % IW), v = static_cast<int>(at / IW);
                bool painted = false;
                for (int dv = -1; dv <= 1 && !painted; ++dv) {
                    for (int du = -1; du <= 1 && !painted; ++du) {
                        painted = u + du >= 0 && v + dv >= 0 && u + du < IW && v + dv < IH && layer.painted[static_cast<size_t>(v + dv) * IW + u + du];
                    }
                }
                if (!painted) {
                    cell = 0;
                    cut[cell_at(x, y, z)] = 1;
                }
            }
        }
    }
    for (int z = 0; z < D; ++z) {
        Layer &layer = pictures[z / 12];
        for (int y = 0; y < H; ++y) {
            for (int x = 0; x < W; ++x) {
                if (grid[cell_at(x, y, z)] == 0) continue;
                int16_t &front = layer.front[pixel_of(x + 0.5f, y + 0.5f, (z % 12) + 0.5f)];
                front = std::max(front, static_cast<int16_t>(x + y));
            }
        }
    }
    // The pictures' edges are ragged, pixel by pixel, and the cut follows them: it leaves single voxels standing in
    // a row like the teeth of a comb. Next to a cut, whatever has at most one neighbour beside it goes too.
    for (int pass = 0; drawn && pass < 2; ++pass) {
        std::vector<size_t> loose;
        for (int z = 0; z < D; ++z) {
            for (int y = 0; y < H; ++y) {
                for (int x = 0; x < W; ++x) {
                    if (grid[cell_at(x, y, z)] == 0) continue;
                    int beside = 0;
                    bool at_cut = false;
                    const int around[4][2] = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};
                    for (const auto &d : around) {
                        const int ax = x + d[0], ay = y + d[1];
                        if (ax < 0 || ay < 0 || ax >= W || ay >= H) continue;
                        beside += grid[cell_at(ax, ay, z)] != 0;
                        at_cut = at_cut || cut[cell_at(ax, ay, z)];
                    }
                    if (at_cut && beside <= 1) loose.push_back(cell_at(x, y, z));
                }
            }
        }
        for (const size_t c : loose) { grid[c] = 0; cut[c] = 1; }
    }
    // 1c. Undersides. Where the picture shows water under a thing's edge, the carving above has found its underside
    // there. Further in, the underside is hidden behind the thing itself and the solid still reaches the ground: a
    // plate becomes a wedge. So the undersides seen at the edges are carried inward (each hidden column takes the
    // mean of its neighbours until that settles), but not across a jump in height, where another thing begins, and
    // columns seen to stand on the ground stay there.
    for (int level = 0; drawn && level < map.levels; ++level) {
        const Layer &layer = pictures[level];
        const size_t N = static_cast<size_t>(W) * H;
        std::vector<int8_t> top(N, -1), low(N, -1);
        std::vector<uint8_t> known(N, 0);
        std::vector<float> under(N, 0.0f);
        for (int y = 0; y < H; ++y) {
            for (int x = 0; x < W; ++x) {
                const size_t c = static_cast<size_t>(y) * W + x;
                for (int z = 0; z < 12; ++z) {
                    if (grid[cell_at(x, y, level * 12 + z)] == 0) continue;
                    if (low[c] < 0) low[c] = static_cast<int8_t>(z);
                    top[c] = static_cast<int8_t>(z);
                }
                if (top[c] < 0) continue;
                under[c] = low[c];
                known[c] = low[c] > 0 || x + y >= layer.front[pixel_of(x + 0.5f, y + 0.5f, 0.5f)] - 2;
            }
        }
        std::vector<float> next = under;
        for (int round = 0; round < 400; ++round) {
            for (int y = 0; y < H; ++y) {
                for (int x = 0; x < W; ++x) {
                    const size_t c = static_cast<size_t>(y) * W + x;
                    if (top[c] < 0 || known[c]) continue;
                    float sum = 0.0f;
                    int n = 0;
                    const int around[4][2] = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};
                    for (const auto &d : around) {
                        const int ax = x + d[0], ay = y + d[1];
                        if (ax < 0 || ay < 0 || ax >= W || ay >= H) continue;
                        const size_t o = static_cast<size_t>(ay) * W + ax;
                        if (top[o] < 0 || std::abs(top[o] - top[c]) > 2) continue;
                        sum += under[o];
                        ++n;
                    }
                    if (n > 0) next[c] = sum / n;
                }
            }
            under.swap(next);
        }
        for (int y = 0; y < H; ++y) {
            for (int x = 0; x < W; ++x) {
                const size_t c = static_cast<size_t>(y) * W + x;
                if (top[c] < 0 || known[c]) continue;
                const int from = std::min(static_cast<int>(under[c] + 0.5f), top[c] - 1); // two layers at least stay
                for (int z = 0; z < from; ++z) grid[cell_at(x, y, level * 12 + z)] = 0;
            }
        }
    }
    // How well do the solids fill the picture? Counted per level: painted pixels with a solid behind them.
    if (report) {
        for (int level = 0; level < map.levels; ++level) {
            const Layer &layer = pictures[level];
            std::vector<uint8_t> behind(layer.painted.size(), 0);
            for (int z = 0; z < 12; ++z) {
                for (int y = 0; y < H; ++y) {
                    for (int x = 0; x < W; ++x) {
                        if (grid[cell_at(x, y, level * 12 + z)] == 0) continue;
                        for (const float dz : {0.0f, 0.5f, 1.0f}) behind[pixel_of(x + 0.5f, y + 0.5f, z + dz)] = 1;
                    }
                }
            }
            int painted = 0, filled = 0;
            for (int v = 1; v + 1 < IH; ++v) {
                for (int u = 1; u + 1 < IW; ++u) {
                    if (!layer.painted[static_cast<size_t>(v) * IW + u]) continue;
                    ++painted;
                    bool any = false;
                    for (int dv = -1; dv <= 1 && !any; ++dv) {
                        for (int du = -1; du <= 1 && !any; ++du) any = behind[static_cast<size_t>(v + dv) * IW + u + du];
                    }
                    filled += any;
                }
            }
            report->push_back(painted);
            report->push_back(filled);
        }
    }
    auto solid = [&](int x, int y, int z) {
        return x >= 0 && y >= 0 && z >= 0 && x < W && y < H && z < D && grid[cell_at(x, y, z)] != 0;
    };

    // 2. The faces between solid and water, each with its colour.
    std::vector<Face> faces;
    for (int z = 0; z < D; ++z) {
        for (int y = 0; y < H; ++y) {
            for (int x = 0; x < W; ++x) {
                const uint16_t part = grid[cell_at(x, y, z)];
                if (part == 0) continue;
                const TileShape &shape = shapes[part];
                const int vx = x % 16, vy = y % 16, vz = z % 12;
                for (int d = 0; d < 6; ++d) {
                    const Dir &dir = DIRS[d];
                    if (solid(x + dir.n[0], y + dir.n[1], z + dir.n[2])) continue;
                    if (d == 1 && z == 0) continue; // it lies on the sea bed
                    Face f;
                    f.dir = static_cast<uint8_t>(d);
                    int o[3] = {x + (dir.n[0] > 0), y + (dir.n[1] > 0), z + (dir.n[2] > 0)};
                    for (int k = 0; k < 4; ++k) {
                        const int a = (k == 1 || k == 2), b = (k == 2 || k == 3);
                        f.corner[k] = corner_at(o[0] + dir.u[0] * a + dir.v[0] * b, o[1] + dir.u[1] * a + dir.v[1] * b, o[2] + dir.u[2] * a + dir.v[2] * b);
                    }
                    if (!drawn) { // by what the part is and where the face lies
                        const uint8_t role = part < roles->size() ? (*roles)[part] : 0;
                        bool outside = dir.n[2] == 0;
                        for (int ax = x + dir.n[0], ay = y + dir.n[1]; outside && ax >= 0 && ay >= 0 && ax < W && ay < H; ax += dir.n[0], ay += dir.n[1]) {
                            outside = !solid(ax, ay, z);
                        }
                        bool sky = true;
                        for (int az = z + 1; sky && az < D; ++az) sky = !solid(x, y, az);
                        int m;
                        if (role & CRAFT_DOOR) m = 3;
                        else if ((role & CRAFT_WINDOW) && dir.n[2] == 0 && vz >= 4 && vz <= 8) m = 2;
                        else if (d == 0) m = (role & CRAFT_DECK) ? 5 : sky ? 0 : (role & CRAFT_FITTING) ? 10 : 1;
                        else if (d == 1) m = 4;
                        else if (outside) m = z < 2 ? 4 : z % 12 == 11 ? 3 : 0;
                        else if (role & CRAFT_FITTING) m = vz >= 5 && vz <= 7 ? 9 : 3;
                        else m = 1;
                        f.colour = Color(m / 255.0f, 0.0f, 0.0f);
                        f.level = static_cast<uint8_t>(z / 12);
                        faces.push_back(f);
                        continue;
                    }
                    // The middle of the face. If the game's view shows this voxel, it shows this colour; what it
                    // hides takes the part's own picture, or its average colour where that has nothing.
                    const float px = vx + 0.5f + 0.5f * dir.n[0], py = vy + 0.5f + 0.5f * dir.n[1], pz = vz + 0.5f + 0.5f * dir.n[2];
                    const Layer &layer = pictures[z / 12];
                    const bool shown = x + y >= layer.front[pixel_of(x + 0.5f, y + 0.5f, vz + 0.5f)] - 2;
                    const size_t at = pixel_of(x + 0.5f + 0.5f * dir.n[0], y + 0.5f + 0.5f * dir.n[1], pz);
                    f.level = static_cast<uint8_t>(z / 12);
                    const bool towards = dir.n[0] + dir.n[1] + dir.n[2] > 0; // the game looks from +x, +y and above
                    if (shown && towards && layer.painted[at]) {
                        f.shown = z / 12 < CRAFT_LEVELS;
                        f.colour = layer.colour[at];
                    } else {
                        const int u = static_cast<int>(16.0f + (px - py)), v = static_cast<int>(shape.art_row + 0.5f * (px + py) - 2.0f * pz);
                        const bool inside = u >= 0 && v >= 0 && u < Sprite32x40::WIDTH && v < Sprite32x40::HEIGHT;
                        const RGBA8 own = inside ? art[part].pixels[v * Sprite32x40::WIDTH + u] : RGBA8{0, 0, 0, 0};
                        f.colour = own.a > 127 ? Color(own.r / 255.0f, own.g / 255.0f, own.b / 255.0f) : mean[part];
                    }
                    f.x = static_cast<int16_t>(x);
                    f.y = static_cast<int16_t>(y);
                    f.z = static_cast<int16_t>(z);
                    if (dir.n[2] == 0) {
                        f.outside = true;
                        for (int ax = x + dir.n[0], ay = y + dir.n[1]; f.outside && ax >= 0 && ay >= 0 && ax < W && ay < H; ax += dir.n[0], ay += dir.n[1]) {
                            f.outside = !solid(ax, ay, z);
                        }
                    }
                    faces.push_back(f);
                }
            }
        }
    }
    if (faces.empty()) return out;

    float mirror_axis = 0.0f;
    // 2b. The sides the game never shows (the stern, the far side). Their parts' pictures show the inside of the
    // craft there, which is wrong for an outer skin. The hull the game does show says what the skin looks like at
    // each height: the hidden outer faces take that.
    if (drawn) {
        std::vector<Color> band(D, Color(0, 0, 0, 0));
        int axis = -1;
        for (const Face &f : faces) {
            if (!f.outside || !f.shown) continue;
            Color &b = band[f.z];
            b.r += f.colour.r; b.g += f.colour.g; b.b += f.colour.b; b.a += 1.0f;
        }
        // A craft is the same on both sides, mostly. Where it is, the far side of the hull, which the game never
        // shows, takes the picture of the near side: its windows and panel lines, not only its colour. Outer skin
        // only; nothing inside the craft is doubled.
        {
            std::vector<uint8_t> plan(static_cast<size_t>(W) * H, 0);
            int columns = 0;
            for (int y = 0; y < H; ++y) {
                for (int x = 0; x < W; ++x) {
                    for (int z = 0; z < D && !plan[static_cast<size_t>(y) * W + x]; ++z) plan[static_cast<size_t>(y) * W + x] = grid[cell_at(x, y, z)] != 0;
                    columns += plan[static_cast<size_t>(y) * W + x];
                }
            }
            int best = 0;
            for (int a = W / 2; a < W * 3 / 2; ++a) { // x and a - 1 - x are a pair
                int same = 0;
                for (int y = 0; y < H; ++y) {
                    for (int x = 0; x < W; ++x) {
                        const int other = a - 1 - x;
                        same += plan[static_cast<size_t>(y) * W + x] && other >= 0 && other < W && plan[static_cast<size_t>(y) * W + other];
                    }
                }
                if (same > best) { best = same; axis = a; }
            }
            if (best * 10 < columns * 7) axis = -1; // not a craft with two like sides
        }
        mirror_axis = static_cast<float>(axis);
        if (axis >= 0) {
            std::vector<uint8_t> seen(grid.size(), 0); // cells whose +x face is outer skin in the game's view
            // A face that looks up is outer skin if nothing of the craft is above it.
            auto open_above = [&](const Face &f) {
                for (int z = f.z + 1; z < D; ++z) {
                    if (grid[cell_at(f.x, f.y, z)] != 0) return false;
                }
                return true;
            };
            std::vector<uint8_t> seen_top(grid.size(), 0);
            for (const Face &f : faces) {
                if (f.dir == 2 && f.outside && f.shown) seen[cell_at(f.x, f.y, f.z)] = 1;
                if (f.dir == 0 && f.shown && open_above(f)) seen_top[cell_at(f.x, f.y, f.z)] = 1;
            }
            for (Face &f : faces) {
                if (f.dir != 0 || f.shown || f.z / 12 >= CRAFT_LEVELS || !open_above(f)) continue;
                const int other = axis - 1 - f.x;
                bool pair = false;
                for (int d = -2; d <= 2 && !pair; ++d) pair = other + d >= 0 && other + d < W && seen_top[cell_at(other + d, f.y, f.z)];
                if (!pair) continue;
                const Layer &layer = pictures[f.z / 12];
                const size_t at = pixel_of(other + 0.5f, f.y + 0.5f, (f.z % 12) + 1.0f);
                if (!layer.painted[at]) continue;
                f.colour = layer.colour[at];
                f.shown = f.mirrored = true;
            }
            for (Face &f : faces) {
                if (f.dir != 3 || !f.outside || f.shown || f.z / 12 >= CRAFT_LEVELS) continue;
                const int other = axis - 1 - f.x;
                bool pair = false;
                for (int d = -2; d <= 2 && !pair; ++d) pair = other + d >= 0 && other + d < W && seen[cell_at(other + d, f.y, f.z)];
                if (!pair) continue;
                const Layer &layer = pictures[f.z / 12];
                const size_t at = pixel_of(other + 1.0f, f.y + 0.5f, (f.z % 12) + 0.5f);
                if (!layer.painted[at]) continue;
                f.colour = layer.colour[at];
                f.shown = f.mirrored = true;
            }
        }
        for (Face &f : faces) {
            if (!f.outside || f.shown) continue;
            const int level_low = (f.z / 12) * 12;
            for (int away = 0; away < 12; ++away) { // the nearest height of its level that the view shows
                const int up = f.z + away, down = f.z - away;
                const int z = up < level_low + 12 && band[up].a >= 8.0f ? up : down >= level_low && band[down].a >= 8.0f ? down : -1;
                if (z < 0) continue;
                f.colour = Color(band[z].r / band[z].a, band[z].g / band[z].a, band[z].b / band[z].a);
                break;
            }
        }
    }

    // 3. Draw the steps out: every corner moves towards its neighbours along the surface, half a voxel at most.
    const size_t corners = static_cast<size_t>(CW) * CH * (D + 1);
    std::vector<Vector3> at(corners), sum(corners);
    std::vector<uint16_t> count(corners, 0);
    std::vector<uint8_t> used(corners, 0);
    for (const Face &f : faces) {
        for (int k = 0; k < 4; ++k) used[f.corner[k]] = 1;
    }
    auto home = [&](size_t i) {
        return Vector3(static_cast<float>(i % CW), static_cast<float>((i / CW) % CH), static_cast<float>(i / (static_cast<size_t>(CW) * CH)));
    };
    for (size_t i = 0; i < corners; ++i) {
        if (used[i]) at[i] = home(i);
    }
    const int rounds = drawn ? 5 : 9;
    const float reach = drawn ? 0.5f : 0.9f; // a generated craft has no picture to keep to: rounder
    for (int round = 0; round < rounds; ++round) {
        for (size_t i = 0; i < corners; ++i) {
            if (used[i]) { sum[i] = Vector3(); count[i] = 0; }
        }
        for (const Face &f : faces) {
            for (int k = 0; k < 4; ++k) {
                const int a = f.corner[k], b = f.corner[(k + 1) % 4];
                sum[a] += at[b]; ++count[a];
                sum[b] += at[a]; ++count[b];
            }
        }
        for (size_t i = 0; i < corners; ++i) {
            if (!used[i] || count[i] == 0) continue;
            const Vector3 h = home(i);
            Vector3 p = at[i].lerp(sum[i] / static_cast<float>(count[i]), 0.6f);
            p.x = std::clamp(p.x, h.x - reach, h.x + reach);
            p.y = std::clamp(p.y, h.y - reach, h.y + reach);
            p.z = h.z == 0.0f ? 0.0f : std::clamp(p.z, h.z - 0.5f, h.z + 0.5f);
            at[i] = p;
        }
    }

    // 4. To the world; normals and colours of the corners, blended over the faces that meet there.
    const Vector3 origin; // the mesh is in the craft's own frame, from the first corner of its tiles
    for (size_t i = 0; i < corners; ++i) {
        if (used[i]) at[i] = origin + Vector3(at[i].x * VOXEL_XY, at[i].z * VOXEL_Z, at[i].y * VOXEL_XY);
    }
    std::vector<Vector3> normal(corners);
    std::vector<Color> colour(corners, Color(0, 0, 0, 0)); // alpha counts the faces
    std::vector<Vector3> face_normal(faces.size());
    for (size_t i = 0; i < faces.size(); ++i) {
        const Face &f = faces[i];
        Vector3 n = (at[f.corner[1]] - at[f.corner[0]]).cross(at[f.corner[3]] - at[f.corner[0]]) +
                    (at[f.corner[3]] - at[f.corner[2]]).cross(at[f.corner[1]] - at[f.corner[2]]);
        const Dir &dir = DIRS[f.dir];
        const Vector3 axis(static_cast<float>(dir.n[0]), static_cast<float>(dir.n[2]), static_cast<float>(dir.n[1]));
        n = n.length_squared() > 1e-12f ? n.normalized() : axis;
        if (n.dot(axis) <= 0.0f) n = axis;
        face_normal[i] = n;
        for (int k = 0; k < 4; ++k) {
            normal[f.corner[k]] += n;
            Color &c = colour[f.corner[k]];
            c.r += f.colour.r; c.g += f.colour.g; c.b += f.colour.b; c.a += 1.0f;
        }
    }
    // How open a corner is: of the eight cells around it, four are solid on a flat face, more in a hollow.
    auto open_at = [&](int corner) {
        const int x = corner % CW, y = (corner / CW) % CH, z = corner / (CW * CH);
        int n = 0;
        for (int k = 0; k < 8; ++k) n += solid(x - (k & 1), y - ((k >> 1) & 1), z - ((k >> 2) & 1));
        return std::clamp(1.0f - 0.16f * static_cast<float>(n - 4), 0.45f, 1.0f);
    };

    // 5. The faces of this level.
    const int z_first = level * 12, z_last = z_first + 12;
    for (size_t i = 0; i < faces.size(); ++i) {
        const Face &f = faces[i];
        const int z_low = std::min(std::min(f.corner[0], f.corner[1]), std::min(f.corner[2], f.corner[3])) / (CW * CH);
        if (z_low < z_first || z_low >= z_last) {
            if (!(z_low == z_last && f.dir == 0 && level + 1 == map.levels)) continue; // the very top belongs to the last level
        }
        const int base = static_cast<int>(out.pos.size());
        for (int k = 0; k < 4; ++k) {
            const int c = f.corner[k];
            out.pos.push_back(at[c]);
            const Vector3 around = normal[c].length_squared() > 1e-12f ? normal[c].normalized() : face_normal[i];
            out.nrm.push_back(face_normal[i].dot(around) > 0.55f ? (face_normal[i] + around * 2.0f).normalized() : face_normal[i]);
            const Color mean(colour[c].r / colour[c].a, colour[c].g / colour[c].a, colour[c].b / colour[c].a);
            const float apart = std::abs(mean.r - f.colour.r) + std::abs(mean.g - f.colour.g) + std::abs(mean.b - f.colour.b);
            Color shown = f.colour.lerp(mean, apart < 0.30f ? 1.0f : 0.3f); // an edge in the painting stays an edge
            shown.a = open_at(c);
            if (!drawn) shown = Color(f.colour.r, open_at(c), 0.0f, 1.0f);
            out.col.push_back(shown);
            const float wx = at[c].x / VOXEL_XY, vx = f.mirrored ? mirror_axis - wx : wx, vy = at[c].z / VOXEL_XY, vz = at[c].y / VOXEL_Z - 12.0f * f.level;
            out.uv.push_back(Vector2((16.0f + (vx - vy) + H) / IW,
                (24.5f + 0.5f * (vx + vy) - 2.0f * vz + static_cast<float>(IH) * std::min<int>(f.level, CRAFT_LEVELS - 1)) / (IH * CRAFT_LEVELS)));
            out.shown.push_back(Vector2(f.shown ? 1.0f : 0.0f, 0.0f));
        }
        for (const int k : {0, 2, 1, 0, 3, 2}) out.idx.push_back(base + k);
    }
    return out;
}

CraftPicture build_craft_picture(
    const MapData &map, const std::vector<std::vector<uint8_t>> &big, size_t first, size_t last, int tx0, int ty0, int cols, int rows
) {
    const int S = CRAFT_ART, W = cols * 16, H = rows * 16, IW = W + H + 34, IH = (W + H) / 2 + 44;
    const int PW = Sprite32x40::WIDTH * S, PH = Sprite32x40::HEIGHT * S;
    CraftPicture out;
    out.w = IW * S;
    out.h = IH * S * CRAFT_LEVELS;
    out.rgba.assign(static_cast<size_t>(out.w) * out.h * 4, 0);
    for (int tz = 0; tz < std::min<int>(map.levels, CRAFT_LEVELS); ++tz) {
        for (int ty = 0; ty < rows; ++ty) {
            for (int tx = 0; tx < cols; ++tx) {
                const MapTile &tile = map.at(tx0 + tx, ty0 + ty, tz);
                for (const uint16_t part : {tile.floor, tile.west_wall, tile.north_wall, tile.object}) {
                    if (part < first || part > last || part >= big.size() || big[part].size() < static_cast<size_t>(PW) * PH * 4) continue;
                    const int x0 = ((tx - ty) * 16 + H) * S, y0 = ((tx + ty) * 8 + IH * tz) * S;
                    for (int v = 0; v < PH; ++v) {
                        const uint8_t *from = &big[part][static_cast<size_t>(v) * PW * 4];
                        uint8_t *to = &out.rgba[(static_cast<size_t>(y0 + v) * out.w + x0) * 4];
                        for (int u = 0; u < PW; ++u, from += 4, to += 4) {
                            if (from[3] == 0) continue;
                            to[0] = from[0]; to[1] = from[1]; to[2] = from[2]; to[3] = 255;
                        }
                    }
                }
            }
        }
    }
    // Colours run on into the unpainted part.
    std::vector<uint8_t> has(static_cast<size_t>(out.w) * out.h);
    for (size_t i = 0; i < has.size(); ++i) has[i] = out.rgba[i * 4 + 3] != 0;
    for (int pass = 0; pass < 3; ++pass) {
        std::vector<uint8_t> next = has;
        for (int y = 1; y + 1 < out.h; ++y) {
            for (int x = 1; x + 1 < out.w; ++x) {
                const size_t i = static_cast<size_t>(y) * out.w + x;
                if (has[i]) continue;
                int r = 0, g = 0, b = 0, n = 0;
                for (const int d : {-1, 1, -out.w, out.w}) {
                    if (!has[i + d]) continue;
                    r += out.rgba[(i + d) * 4]; g += out.rgba[(i + d) * 4 + 1]; b += out.rgba[(i + d) * 4 + 2]; ++n;
                }
                if (n == 0) continue;
                out.rgba[i * 4] = static_cast<uint8_t>(r / n); out.rgba[i * 4 + 1] = static_cast<uint8_t>(g / n); out.rgba[i * 4 + 2] = static_cast<uint8_t>(b / n);
                next[i] = 1;
            }
        }
        has.swap(next);
    }
    return out;
}

} // namespace tftd
