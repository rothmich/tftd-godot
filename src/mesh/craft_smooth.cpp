#include "mesh/craft_smooth.h"
#include "mesh/voxel_mesh_builder.h"

#include <algorithm>
#include <cmath>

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
};

// The colour of a place in a part's picture; where the picture is empty, the nearest painted pixel.
Color pick(const Sprite32x40 &art, float u, float v) {
    const int W = Sprite32x40::WIDTH, H = Sprite32x40::HEIGHT;
    const int cx = std::clamp(static_cast<int>(u), 0, W - 1), cy = std::clamp(static_cast<int>(v), 0, H - 1);
    for (int r = 0; r < 8; ++r) {
        for (int y = cy - r; y <= cy + r; ++y) {
            for (int x = cx - r; x <= cx + r; ++x) {
                if (x < 0 || y < 0 || x >= W || y >= H || std::max(std::abs(x - cx), std::abs(y - cy)) != r) continue;
                const RGBA8 &p = art.pixels[y * W + x];
                if (p.a > 127) return Color(p.r / 255.0f, p.g / 255.0f, p.b / 255.0f);
            }
        }
    }
    return Color(0.25f, 0.33f, 0.40f);
}

} // namespace

SmoothMesh build_smooth_craft(
    const MapData &map, const std::vector<TileShape> &shapes, const std::vector<Sprite32x40> &art,
    size_t first, size_t last, int tx0, int ty0, int cols, int rows, int level
) {
    SmoothMesh out;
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
                    const uint16_t texel = shape.at(vx, vy, vz);
                    if (texel < TileShape::PAINTED) {
                        f.colour = pick(art[part], texel % Sprite32x40::WIDTH + 0.5f, texel / Sprite32x40::WIDTH + 0.5f);
                    } else { // the middle of the face, in the picture
                        const float px = vx + 0.5f + 0.5f * dir.n[0], py = vy + 0.5f + 0.5f * dir.n[1], pz = vz + 0.5f + 0.5f * dir.n[2];
                        f.colour = pick(art[part], 16.0f + (px - py), shape.art_row + 0.5f * (px + py) - 2.0f * pz);
                    }
                    faces.push_back(f);
                }
            }
        }
    }
    if (faces.empty()) return out;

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
    for (int round = 0; round < 5; ++round) {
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
            p.x = std::clamp(p.x, h.x - 0.5f, h.x + 0.5f);
            p.y = std::clamp(p.y, h.y - 0.5f, h.y + 0.5f);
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
            out.col.push_back(shown);
        }
        for (const int k : {0, 2, 1, 0, 3, 2}) out.idx.push_back(base + k);
    }
    return out;
}

} // namespace tftd
