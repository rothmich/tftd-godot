#include "mesh/voxel_mesh_builder.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <godot_cpp/classes/image.hpp>
#include <godot_cpp/variant/array.hpp>
#include <godot_cpp/variant/packed_byte_array.hpp>
#include <godot_cpp/variant/packed_int32_array.hpp>
#include <godot_cpp/variant/packed_vector2_array.hpp>
#include <godot_cpp/variant/packed_vector3_array.hpp>

using namespace godot;

namespace tftd {

constexpr uint16_t EMPTY_VOXEL = 0xFFFF;

// Fills the transparent part with the nearest colours, so that no face of a solid has holes.
static Sprite32x40 bleed_opaque_edges(const Sprite32x40 &src, int passes) {
    Sprite32x40 cur = src;
    constexpr int W = Sprite32x40::WIDTH;
    constexpr int H = Sprite32x40::HEIGHT;

    for (int pass = 0; pass < passes; ++pass) {
        Sprite32x40 next = cur;
        for (int y = 0; y < H; ++y) {
            for (int x = 0; x < W; ++x) {
                if (cur.pixels[y * W + x].a > 0) continue;

                static constexpr int dx[4] = {-1, 1, 0, 0};
                static constexpr int dy[4] = {0, 0, -1, 1};
                int r = 0, g = 0, b = 0, count = 0;
                for (int d = 0; d < 4; ++d) {
                    const int nx = x + dx[d];
                    const int ny = y + dy[d];
                    if (nx < 0 || nx >= W || ny < 0 || ny >= H) continue;
                    const RGBA8 &nb = cur.pixels[ny * W + nx];
                    if (nb.a > 0) {
                        r += nb.r;
                        g += nb.g;
                        b += nb.b;
                        ++count;
                    }
                }
                if (count > 0) {
                    next.pixels[y * W + x] = {
                        static_cast<uint8_t>(r / count),
                        static_cast<uint8_t>(g / count),
                        static_cast<uint8_t>(b / count),
                        255
                    };
                }
            }
        }
        cur = next;
    }
    return cur;
}

static Ref<ImageTexture> build_sprite_atlas(const std::vector<Sprite32x40> &sprites) {
    if (sprites.empty()) {
        return Ref<ImageTexture>();
    }

    const int out_cols = static_cast<int>(std::ceil(std::sqrt(static_cast<double>(sprites.size()))));
    const int out_rows = static_cast<int>((sprites.size() + out_cols - 1) / out_cols);
    const int atlas_w = out_cols * Sprite32x40::WIDTH;
    const int atlas_h = out_rows * Sprite32x40::HEIGHT;

    PackedByteArray bytes;
    bytes.resize(atlas_w * atlas_h * 4);
    uint8_t *dst = bytes.ptrw();
    std::fill(dst, dst + bytes.size(), 0);

    for (size_t i = 0; i < sprites.size(); ++i) {
        const int cell_x = static_cast<int>(i % out_cols) * Sprite32x40::WIDTH;
        const int cell_y = static_cast<int>(i / out_cols) * Sprite32x40::HEIGHT;
        const Sprite32x40 spr = bleed_opaque_edges(sprites[i], Sprite32x40::WIDTH + Sprite32x40::HEIGHT);

        for (int y = 0; y < Sprite32x40::HEIGHT; ++y) {
            for (int x = 0; x < Sprite32x40::WIDTH; ++x) {
                const RGBA8 &c = spr.pixels[y * Sprite32x40::WIDTH + x];
                const size_t out_idx = (static_cast<size_t>(cell_y + y) * atlas_w + (cell_x + x)) * 4;
                dst[out_idx + 0] = c.r;
                dst[out_idx + 1] = c.g;
                dst[out_idx + 2] = c.b;
                dst[out_idx + 3] = c.a;
            }
        }
    }

    Ref<Image> img = Image::create_from_data(atlas_w, atlas_h, false, Image::FORMAT_RGBA8, bytes);
    return ImageTexture::create_from_image(img);
}

static inline bool uv_in_linear_range(const TileShape &shape, float vx, float vy, float vz) {
    const float u = 16.0f + (vx - vy);
    const float v = shape.art_row + 0.5f * (vx + vy) - 2.0f * vz;
    return (u >= 0.5f && u <= 31.5f && v >= 0.5f && v <= 39.5f);
}

Ref<ArrayMesh> build_chunk_mesh(
    const MapData &map,
    const std::vector<ResolvedMcd> &mcd_table,
    const std::vector<TileShape> &shapes,
    int sprite_count,
    int cx,
    int cy,
    int level
) {
    Ref<ArrayMesh> mesh;
    mesh.instantiate();

    if (level < 0 || level >= map.levels || sprite_count <= 0) {
        return mesh;
    }

    const int tx0 = cx * CHUNK_TILES;
    const int ty0 = cy * CHUNK_TILES;
    const int tx1 = std::min(static_cast<int>(map.cols), tx0 + CHUNK_TILES);
    const int ty1 = std::min(static_cast<int>(map.rows), ty0 + CHUNK_TILES);
    if (tx0 >= tx1 || ty0 >= ty1) {
        return mesh;
    }

    // Padded local voxel grid: chunk voxels + 1-voxel border on all 6 sides
    const int cw = (tx1 - tx0) * 16;
    const int ch = (ty1 - ty0) * 16;
    const int cd = 12;
    const int px_size = cw + 2;
    const int py_size = ch + 2;
    const int pz_size = cd + 2;

    const int gx_origin = tx0 * 16 - 1;
    const int gy_origin = ty0 * 16 - 1;
    const int gz_origin = level * 12 - 1;

    std::vector<uint16_t> grid(static_cast<size_t>(px_size) * py_size * pz_size, EMPTY_VOXEL);

    auto pad_idx = [&](int lx, int ly, int lz) -> size_t {
        return (static_cast<size_t>(lz) * py_size + ly) * px_size + lx;
    };

    // 1. Rasterize chunk tiles plus only the 1-voxel border of neighboring tiles
    const int r_tx0 = std::max(0, tx0 - 1);
    const int r_tx1 = std::min(static_cast<int>(map.cols) - 1, tx1);
    const int r_ty0 = std::max(0, ty0 - 1);
    const int r_ty1 = std::min(static_cast<int>(map.rows) - 1, ty1);
    const int r_tz0 = std::max(0, level - 1);
    const int r_tz1 = std::min(static_cast<int>(map.levels) - 1, level + 1);

    for (int tz = r_tz0; tz <= r_tz1; ++tz) {
        const int vz_min = std::max(0, gz_origin - tz * 12);
        const int vz_max = std::min(11, (gz_origin + pz_size - 1) - tz * 12);
        if (vz_min > vz_max) continue;

        for (int ty = r_ty0; ty <= r_ty1; ++ty) {
            const int vy_min = std::max(0, gy_origin - ty * 16);
            const int vy_max = std::min(15, (gy_origin + py_size - 1) - ty * 16);
            if (vy_min > vy_max) continue;

            for (int tx = r_tx0; tx <= r_tx1; ++tx) {
                const int vx_min = std::max(0, gx_origin - tx * 16);
                const int vx_max = std::min(15, (gx_origin + px_size - 1) - tx * 16);
                if (vx_min > vx_max) continue;

                const MapTile &tile = map.at(tx, ty, tz);
                const uint8_t parts[4] = { tile.floor, tile.west_wall, tile.north_wall, tile.object };

                for (int p = 0; p < 4; ++p) {
                    const uint8_t mcd_idx = parts[p];
                    if (mcd_idx == 0 || mcd_idx >= mcd_table.size()) continue;
                    const TileShape &shape = shapes[mcd_idx];
                    if (shape.voxels.empty()) continue;
                    // Rock and slopes take the place of the floor they are set into; everything else stands on it.
                    const bool replaces = p == 3 && shape.ground;
                    for (int vz = vz_min; vz <= vz_max; ++vz) {
                        const int lz = (tz * 12 + vz) - gz_origin;
                        for (int vy = vy_min; vy <= vy_max; ++vy) {
                            const int ly = (ty * 16 + vy) - gy_origin;
                            for (int vx = vx_min; vx <= vx_max; ++vx) {
                                if (shape.at(vx, vy, vz) == TileShape::EMPTY) continue;
                                uint16_t &cell = grid[pad_idx((tx * 16 + vx) - gx_origin, ly, lz)];
                                if (cell == EMPTY_VOXEL || replaces) cell = mcd_idx;
                            }
                        }
                    }
                }
            }
        }
    }

    // 2. Greedy mesh per tile, per face direction, per tile part. The atlas has no transparent texels where a solid
    // is drawn, so any solid neighbour hides a face.
    const int atlas_cols = static_cast<int>(std::ceil(std::sqrt(static_cast<double>(sprite_count))));
    const int atlas_rows = (sprite_count + atlas_cols - 1) / atlas_cols;
    const float atlas_w = static_cast<float>(atlas_cols * Sprite32x40::WIDTH);
    const float atlas_h = static_cast<float>(atlas_rows * Sprite32x40::HEIGHT);

    auto atlas_uv = [&](uint16_t part, float u_px, float v_px) -> Vector2 {
        uint32_t spr = mcd_table[part].sprite_offset + mcd_table[part].rec.frame[0];
        if (spr >= static_cast<uint32_t>(sprite_count)) spr = 0;
        const float cell_x = static_cast<float>((spr % atlas_cols) * Sprite32x40::WIDTH);
        const float cell_y = static_cast<float>((spr / atlas_cols) * Sprite32x40::HEIGHT);
        return Vector2((cell_x + u_px) / atlas_w, (cell_y + v_px) / atlas_h);
    };
    uint16_t texel = TileShape::PAINTED; // of the rectangle being emitted
    auto project_uv = [&](float vx, float vy, float vz, uint16_t part) -> Vector2 {
        if (texel < TileShape::PAINTED) {
            return atlas_uv(part, texel % Sprite32x40::WIDTH + 0.5f, texel / Sprite32x40::WIDTH + 0.5f);
        }
        return atlas_uv(part, std::clamp(16.0f + (vx - vy), 0.5f, 31.5f),
            std::clamp(shapes[part].art_row + 0.5f * (vx + vy) - 2.0f * vz, 0.5f, 39.5f));
    };

    PackedVector3Array vertices;
    PackedVector3Array normals;
    PackedVector2Array uvs;
    PackedInt32Array indices;

    auto emit_quad = [&](const Vector3 &v0, const Vector3 &v1, const Vector3 &v2, const Vector3 &v3,
                         const Vector2 &uv0, const Vector2 &uv1, const Vector2 &uv2, const Vector2 &uv3,
                         const Vector3 &normal) {
        const int32_t base = static_cast<int32_t>(vertices.size());
        vertices.push_back(v0);
        vertices.push_back(v1);
        vertices.push_back(v2);
        vertices.push_back(v3);

        uvs.push_back(uv0);
        uvs.push_back(uv1);
        uvs.push_back(uv2);
        uvs.push_back(uv3);

        for (int i = 0; i < 4; ++i) {
            normals.push_back(normal);
        }

        // Clockwise winding for Godot front faces
        indices.push_back(base + 0);
        indices.push_back(base + 2);
        indices.push_back(base + 1);
        indices.push_back(base + 0);
        indices.push_back(base + 3);
        indices.push_back(base + 2);
    };

    struct MaskCell {
        uint16_t spr = EMPTY_VOXEL;
        bool mergeable = false;
        uint16_t tex = TileShape::PAINTED;
    };

    // Generic 2D greedy sweep over a W x H mask (max 16x16)
    auto greedy_sweep = [&](std::array<MaskCell, 256> &mask, int W, int H, auto &&emit_rect) {
        for (int b = 0; b < H; ++b) {
            for (int a = 0; a < W; ++a) {
                const MaskCell cell = mask[b * W + a];
                if (cell.spr == EMPTY_VOXEL) continue;

                int w = 1;
                int h = 1;

                if (cell.mergeable) {
                    while (a + w < W) {
                        const MaskCell &nb = mask[b * W + (a + w)];
                        if (nb.spr == cell.spr && nb.mergeable) {
                            ++w;
                        } else {
                            break;
                        }
                    }

                    bool can_grow = true;
                    while (b + h < H && can_grow) {
                        for (int k = 0; k < w; ++k) {
                            const MaskCell &nb = mask[(b + h) * W + (a + k)];
                            if (nb.spr != cell.spr || !nb.mergeable) {
                                can_grow = false;
                                break;
                            }
                        }
                        if (can_grow) ++h;
                    }
                }

                texel = cell.tex;
                emit_rect(a, b, a + w, b + h, cell.spr);

                for (int y = b; y < b + h; ++y) {
                    for (int x = a; x < a + w; ++x) {
                        mask[y * W + x].spr = EMPTY_VOXEL;
                    }
                }
            }
        }
    };

    std::array<MaskCell, 256> mask{};

    for (int ty = ty0; ty < ty1; ++ty) {
        const float tile_z_world = static_cast<float>(ty) * TILE_XY;
        const int py_base = (ty - ty0) * 16 + 1;

        for (int tx = tx0; tx < tx1; ++tx) {
            const float tile_x_world = static_cast<float>(tx) * TILE_XY;
            const int px_base = (tx - tx0) * 16 + 1;
            const float level_y_world = static_cast<float>(level) * TILE_Z;

            // --- +Y (Top) & -Y (Bottom): 12 slices of 16x16 (a = lvx, b = lvy) ---
            for (int lvz = 0; lvz < 12; ++lvz) {
                const int pz = lvz + 1;

                // +Y (Top) — always emit at level boundary (lvz == 11)
                for (int lvy = 0; lvy < 16; ++lvy) {
                    for (int lvx = 0; lvx < 16; ++lvx) {
                        const uint16_t spr = grid[pad_idx(px_base + lvx, py_base + lvy, pz)];
                        if (spr == EMPTY_VOXEL) {
                            mask[lvy * 16 + lvx] = {};
                            continue;
                        }
                        const bool emit = (lvz == 11) || (grid[pad_idx(px_base + lvx, py_base + lvy, pz + 1)] == EMPTY_VOXEL);
                        if (!emit) {
                            mask[lvy * 16 + lvx] = {};
                            continue;
                        }
                        const float fz = static_cast<float>(lvz + 1);
                        const uint16_t tex = shapes[spr].at(lvx, lvy, lvz);
                        const bool ok = tex == TileShape::PAINTED && uv_in_linear_range(shapes[spr], lvx, lvy, fz) &&
                                        uv_in_linear_range(shapes[spr], lvx + 1, lvy, fz) &&
                                        uv_in_linear_range(shapes[spr], lvx, lvy + 1, fz) &&
                                        uv_in_linear_range(shapes[spr], lvx + 1, lvy + 1, fz);
                        mask[lvy * 16 + lvx] = {spr, ok, tex};
                    }
                }
                greedy_sweep(mask, 16, 16, [&](int a0, int b0, int a1, int b1, uint16_t spr) {
                    const float x0 = tile_x_world + a0 * VOXEL_XY;
                    const float x1 = tile_x_world + a1 * VOXEL_XY;
                    const float z0 = tile_z_world + b0 * VOXEL_XY;
                    const float z1 = tile_z_world + b1 * VOXEL_XY;
                    const float y  = level_y_world + (lvz + 1) * VOXEL_Z;
                    // Half a step up: the last row of a top must not catch the painted side below it.
                    const float fz = static_cast<float>(lvz + 1) + (shapes[spr].ground ? 0.5f : 0.0f);
                    emit_quad(
                        {x0, y, z0}, {x0, y, z1}, {x1, y, z1}, {x1, y, z0},
                        project_uv(a0, b0, fz, spr), project_uv(a0, b1, fz, spr),
                        project_uv(a1, b1, fz, spr), project_uv(a1, b0, fz, spr),
                        {0, 1, 0}
                    );
                });

                // -Y (Bottom)
                for (int lvy = 0; lvy < 16; ++lvy) {
                    for (int lvx = 0; lvx < 16; ++lvx) {
                        const uint16_t spr = grid[pad_idx(px_base + lvx, py_base + lvy, pz)];
                        if (spr == EMPTY_VOXEL || grid[pad_idx(px_base + lvx, py_base + lvy, pz - 1)] != EMPTY_VOXEL) {
                            mask[lvy * 16 + lvx] = {};
                            continue;
                        }
                        const float fz = static_cast<float>(lvz);
                        const uint16_t tex = shapes[spr].at(lvx, lvy, lvz);
                        const bool ok = tex == TileShape::PAINTED && uv_in_linear_range(shapes[spr], lvx, lvy, fz) &&
                                        uv_in_linear_range(shapes[spr], lvx + 1, lvy, fz) &&
                                        uv_in_linear_range(shapes[spr], lvx, lvy + 1, fz) &&
                                        uv_in_linear_range(shapes[spr], lvx + 1, lvy + 1, fz);
                        mask[lvy * 16 + lvx] = {spr, ok, tex};
                    }
                }
                greedy_sweep(mask, 16, 16, [&](int a0, int b0, int a1, int b1, uint16_t spr) {
                    const float x0 = tile_x_world + a0 * VOXEL_XY;
                    const float x1 = tile_x_world + a1 * VOXEL_XY;
                    const float z0 = tile_z_world + b0 * VOXEL_XY;
                    const float z1 = tile_z_world + b1 * VOXEL_XY;
                    const float y  = level_y_world + lvz * VOXEL_Z;
                    const float fz = static_cast<float>(lvz);
                    emit_quad(
                        {x0, y, z0}, {x1, y, z0}, {x1, y, z1}, {x0, y, z1},
                        project_uv(a0, b0, fz, spr), project_uv(a1, b0, fz, spr),
                        project_uv(a1, b1, fz, spr), project_uv(a0, b1, fz, spr),
                        {0, -1, 0}
                    );
                });
            }

            // --- +X (East) & -X (West): 16 slices of 16x12 (a = lvy, b = lvz) ---
            for (int lvx = 0; lvx < 16; ++lvx) {
                const int px = px_base + lvx;

                // +X (East)
                for (int lvz = 0; lvz < 12; ++lvz) {
                    for (int lvy = 0; lvy < 16; ++lvy) {
                        const uint16_t spr = grid[pad_idx(px, py_base + lvy, lvz + 1)];
                        if (spr == EMPTY_VOXEL || grid[pad_idx(px + 1, py_base + lvy, lvz + 1)] != EMPTY_VOXEL) {
                            mask[lvz * 16 + lvy] = {};
                            continue;
                        }
                        const float fx = static_cast<float>(lvx + 1);
                        const uint16_t tex = shapes[spr].at(lvx, lvy, lvz);
                        const bool ok = tex == TileShape::PAINTED && uv_in_linear_range(shapes[spr], fx, lvy, lvz) &&
                                        uv_in_linear_range(shapes[spr], fx, lvy + 1, lvz) &&
                                        uv_in_linear_range(shapes[spr], fx, lvy, lvz + 1) &&
                                        uv_in_linear_range(shapes[spr], fx, lvy + 1, lvz + 1);
                        mask[lvz * 16 + lvy] = {spr, ok, tex};
                    }
                }
                greedy_sweep(mask, 16, 12, [&](int a0, int b0, int a1, int b1, uint16_t spr) {
                    const float x  = tile_x_world + (lvx + 1) * VOXEL_XY;
                    const float z0 = tile_z_world + a0 * VOXEL_XY;
                    const float z1 = tile_z_world + a1 * VOXEL_XY;
                    const float y0 = level_y_world + b0 * VOXEL_Z;
                    const float y1 = level_y_world + b1 * VOXEL_Z;
                    const float fx = static_cast<float>(lvx + 1);
                    emit_quad(
                        {x, y0, z0}, {x, y1, z0}, {x, y1, z1}, {x, y0, z1},
                        project_uv(fx, a0, b0, spr), project_uv(fx, a0, b1, spr),
                        project_uv(fx, a1, b1, spr), project_uv(fx, a1, b0, spr),
                        {1, 0, 0}
                    );
                });

                // -X (West)
                for (int lvz = 0; lvz < 12; ++lvz) {
                    for (int lvy = 0; lvy < 16; ++lvy) {
                        const uint16_t spr = grid[pad_idx(px, py_base + lvy, lvz + 1)];
                        if (spr == EMPTY_VOXEL || grid[pad_idx(px - 1, py_base + lvy, lvz + 1)] != EMPTY_VOXEL) {
                            mask[lvz * 16 + lvy] = {};
                            continue;
                        }
                        const float fx = shapes[spr].flat_top ? 16.0f : static_cast<float>(lvx); // never painted: borrow the east side
                        const uint16_t tex = shapes[spr].at(lvx, lvy, lvz);
                        const bool ok = tex == TileShape::PAINTED && uv_in_linear_range(shapes[spr], fx, lvy, lvz) &&
                                        uv_in_linear_range(shapes[spr], fx, lvy + 1, lvz) &&
                                        uv_in_linear_range(shapes[spr], fx, lvy, lvz + 1) &&
                                        uv_in_linear_range(shapes[spr], fx, lvy + 1, lvz + 1);
                        mask[lvz * 16 + lvy] = {spr, ok, tex};
                    }
                }
                greedy_sweep(mask, 16, 12, [&](int a0, int b0, int a1, int b1, uint16_t spr) {
                    const float x  = tile_x_world + lvx * VOXEL_XY;
                    const float z0 = tile_z_world + a0 * VOXEL_XY;
                    const float z1 = tile_z_world + a1 * VOXEL_XY;
                    const float y0 = level_y_world + b0 * VOXEL_Z;
                    const float y1 = level_y_world + b1 * VOXEL_Z;
                    const float fx = shapes[spr].flat_top ? 16.0f : static_cast<float>(lvx); // never painted: borrow the east side
                    emit_quad(
                        {x, y0, z1}, {x, y1, z1}, {x, y1, z0}, {x, y0, z0},
                        project_uv(fx, a1, b0, spr), project_uv(fx, a1, b1, spr),
                        project_uv(fx, a0, b1, spr), project_uv(fx, a0, b0, spr),
                        {-1, 0, 0}
                    );
                });
            }

            // --- +Z (South) & -Z (North): 16 slices of 16x12 (a = lvx, b = lvz) ---
            for (int lvy = 0; lvy < 16; ++lvy) {
                const int py = py_base + lvy;

                // +Z (South)
                for (int lvz = 0; lvz < 12; ++lvz) {
                    for (int lvx = 0; lvx < 16; ++lvx) {
                        const uint16_t spr = grid[pad_idx(px_base + lvx, py, lvz + 1)];
                        if (spr == EMPTY_VOXEL || grid[pad_idx(px_base + lvx, py + 1, lvz + 1)] != EMPTY_VOXEL) {
                            mask[lvz * 16 + lvx] = {};
                            continue;
                        }
                        const float fy = static_cast<float>(lvy + 1);
                        const uint16_t tex = shapes[spr].at(lvx, lvy, lvz);
                        const bool ok = tex == TileShape::PAINTED && uv_in_linear_range(shapes[spr], lvx, fy, lvz) &&
                                        uv_in_linear_range(shapes[spr], lvx + 1, fy, lvz) &&
                                        uv_in_linear_range(shapes[spr], lvx, fy, lvz + 1) &&
                                        uv_in_linear_range(shapes[spr], lvx + 1, fy, lvz + 1);
                        mask[lvz * 16 + lvx] = {spr, ok, tex};
                    }
                }
                greedy_sweep(mask, 16, 12, [&](int a0, int b0, int a1, int b1, uint16_t spr) {
                    const float z  = tile_z_world + (lvy + 1) * VOXEL_XY;
                    const float x0 = tile_x_world + a0 * VOXEL_XY;
                    const float x1 = tile_x_world + a1 * VOXEL_XY;
                    const float y0 = level_y_world + b0 * VOXEL_Z;
                    const float y1 = level_y_world + b1 * VOXEL_Z;
                    const float fy = static_cast<float>(lvy + 1);
                    emit_quad(
                        {x0, y0, z}, {x1, y0, z}, {x1, y1, z}, {x0, y1, z},
                        project_uv(a0, fy, b0, spr), project_uv(a1, fy, b0, spr),
                        project_uv(a1, fy, b1, spr), project_uv(a0, fy, b1, spr),
                        {0, 0, 1}
                    );
                });

                // -Z (North)
                for (int lvz = 0; lvz < 12; ++lvz) {
                    for (int lvx = 0; lvx < 16; ++lvx) {
                        const uint16_t spr = grid[pad_idx(px_base + lvx, py, lvz + 1)];
                        if (spr == EMPTY_VOXEL || grid[pad_idx(px_base + lvx, py - 1, lvz + 1)] != EMPTY_VOXEL) {
                            mask[lvz * 16 + lvx] = {};
                            continue;
                        }
                        const float fy = shapes[spr].flat_top ? 16.0f : static_cast<float>(lvy); // borrow the south side
                        const uint16_t tex = shapes[spr].at(lvx, lvy, lvz);
                        const bool ok = tex == TileShape::PAINTED && uv_in_linear_range(shapes[spr], lvx, fy, lvz) &&
                                        uv_in_linear_range(shapes[spr], lvx + 1, fy, lvz) &&
                                        uv_in_linear_range(shapes[spr], lvx, fy, lvz + 1) &&
                                        uv_in_linear_range(shapes[spr], lvx + 1, fy, lvz + 1);
                        mask[lvz * 16 + lvx] = {spr, ok, tex};
                    }
                }
                greedy_sweep(mask, 16, 12, [&](int a0, int b0, int a1, int b1, uint16_t spr) {
                    const float z  = tile_z_world + lvy * VOXEL_XY;
                    const float x0 = tile_x_world + a0 * VOXEL_XY;
                    const float x1 = tile_x_world + a1 * VOXEL_XY;
                    const float y0 = level_y_world + b0 * VOXEL_Z;
                    const float y1 = level_y_world + b1 * VOXEL_Z;
                    const float fy = shapes[spr].flat_top ? 16.0f : static_cast<float>(lvy); // borrow the south side
                    emit_quad(
                        {x1, y0, z}, {x0, y0, z}, {x0, y1, z}, {x1, y1, z},
                        project_uv(a1, fy, b0, spr), project_uv(a0, fy, b0, spr),
                        project_uv(a0, fy, b1, spr), project_uv(a1, fy, b1, spr),
                        {0, 0, -1}
                    );
                });
            }
        }
    }

    if (!vertices.is_empty()) {
        Array arrays;
        arrays.resize(Mesh::ARRAY_MAX);
        arrays[Mesh::ARRAY_VERTEX] = vertices;
        arrays[Mesh::ARRAY_NORMAL] = normals;
        arrays[Mesh::ARRAY_TEX_UV] = uvs;
        arrays[Mesh::ARRAY_INDEX]  = indices;
        mesh->add_surface_from_arrays(Mesh::PRIMITIVE_TRIANGLES, arrays);
    }

    return mesh;
}

BuiltMap build_voxel_map(
    const MapData &map,
    const std::vector<ResolvedMcd> &mcd_table,
    const std::vector<TileShape> &shapes,
    const std::vector<Sprite32x40> &sprites
) {
    BuiltMap result;
    result.atlas = build_sprite_atlas(sprites);
    result.chunks_x = (map.cols + CHUNK_TILES - 1) / CHUNK_TILES;
    result.chunks_y = (map.rows + CHUNK_TILES - 1) / CHUNK_TILES;

    // Collect MCD light sources
    for (int tz = 0; tz < map.levels; ++tz) {
        for (int ty = 0; ty < map.rows; ++ty) {
            for (int tx = 0; tx < map.cols; ++tx) {
                const MapTile &tile = map.at(tx, ty, tz);
                const uint8_t parts[4] = { tile.floor, tile.west_wall, tile.north_wall, tile.object };
                for (int p = 0; p < 4; ++p) {
                    const uint8_t mcd_idx = parts[p];
                    if (mcd_idx == 0 || mcd_idx >= mcd_table.size()) continue;
                    const McdRecord &mcd = mcd_table[mcd_idx].rec;
                    if (mcd.light_source > 0) {
                        result.lights.push_back({
                            Vector3((tx + 0.5f) * TILE_XY, (tz + 0.5f) * TILE_Z, (ty + 0.5f) * TILE_XY),
                            1.5f + (mcd.light_source * 0.25f),
                            6.0f + (mcd.light_source * 0.8f),
                            tz
                        });
                    }
                }
            }
        }
    }

    const int sprite_count = static_cast<int>(sprites.size());
    result.chunks.reserve(static_cast<size_t>(map.levels) * result.chunks_y * result.chunks_x);

    for (int z = 0; z < map.levels; ++z) {
        for (int cy = 0; cy < result.chunks_y; ++cy) {
            for (int cx = 0; cx < result.chunks_x; ++cx) {
                result.chunks.push_back({
                    cx, cy, z,
                    build_chunk_mesh(map, mcd_table, shapes, sprite_count, cx, cy, z)
                });
            }
        }
    }

    return result;
}

} // namespace tftd
