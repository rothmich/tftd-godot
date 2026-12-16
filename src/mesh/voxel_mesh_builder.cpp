#include "mesh/voxel_mesh_builder.h"

#include <algorithm>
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

static Sprite32x40 bleed_opaque_edges(const Sprite32x40 &src, int passes = 2) {
    Sprite32x40 cur = src;
    constexpr int W = Sprite32x40::WIDTH;
    constexpr int H = Sprite32x40::HEIGHT;

    for (int pass = 0; pass < passes; ++pass) {
        Sprite32x40 next = cur;
        for (int y = 0; y < H; ++y) {
            for (int x = 0; x < W; ++x) {
                if (cur.pixels[y * W + x].a > 0) continue;

                // Sample 4-connected opaque neighbors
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

static void atlas_dims(size_t count, int &cols, int &rows) {
    cols = std::max(1, static_cast<int>(std::ceil(std::sqrt(static_cast<double>(count)))));
    rows = std::max(1, static_cast<int>((count + cols - 1) / cols));
}

static Ref<ImageTexture> build_sprite_atlas(
    const std::vector<Sprite32x40> &sprites,
    int &out_cols,
    int &out_rows
) {
    if (sprites.empty()) {
        out_cols = 1;
        out_rows = 1;
        return Ref<ImageTexture>();
    }

    atlas_dims(sprites.size(), out_cols, out_rows);

    const int atlas_w = out_cols * Sprite32x40::WIDTH;
    const int atlas_h = out_rows * Sprite32x40::HEIGHT;

    PackedByteArray bytes;
    bytes.resize(atlas_w * atlas_h * 4);
    uint8_t *dst = bytes.ptrw();
    std::fill(dst, dst + bytes.size(), 0);

    for (size_t i = 0; i < sprites.size(); ++i) {
        const int cell_x = static_cast<int>(i % out_cols) * Sprite32x40::WIDTH;
        const int cell_y = static_cast<int>(i / out_cols) * Sprite32x40::HEIGHT;
        const Sprite32x40 spr = bleed_opaque_edges(sprites[i], 2);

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

BuiltMap build_voxel_map(
    const MapData &map,
    const std::vector<ResolvedMcd> &mcd_table,
    const std::vector<LoftSlice> &loftemps,
    const std::vector<Sprite32x40> &sprites,
    int only_level
) {
    const int gx_size = map.cols * 16;
    const int gy_size = map.rows * 16;
    const int gz_size = map.levels * 12;

    std::vector<uint16_t> grid(static_cast<size_t>(gx_size) * gy_size * gz_size, EMPTY_VOXEL);

    auto grid_idx = [&](int x, int y, int z) -> size_t {
        return (static_cast<size_t>(z) * gy_size + y) * gx_size + x;
    };

    auto is_solid = [&](int x, int y, int z) -> bool {
        if (x < 0 || x >= gx_size || y < 0 || y >= gy_size || z < 0 || z >= gz_size) {
            return false;
        }
        return grid[grid_idx(x, y, z)] != EMPTY_VOXEL;
    };

    BuiltMap result;
    int atlas_cols = 1;
    int atlas_rows = 1;
    if (only_level < 0) {
        result.atlas = build_sprite_atlas(sprites, atlas_cols, atlas_rows);
    } else {
        atlas_dims(sprites.size(), atlas_cols, atlas_rows);
    }

    // 1. Rasterize tiles into 3D voxel grid
    for (int tz = 0; tz < map.levels; ++tz) {
        if (only_level >= 0 && std::abs(tz - only_level) > 1) continue; // neighbours matter for culling
        for (int ty = 0; ty < map.rows; ++ty) {
            for (int tx = 0; tx < map.cols; ++tx) {
                const MapTile &tile = map.at(tx, ty, tz);
                const uint8_t parts[4] = { tile.floor, tile.west_wall, tile.north_wall, tile.object };

                for (int p = 0; p < 4; ++p) {
                    const uint8_t mcd_idx = parts[p];
                    if (mcd_idx == 0 || mcd_idx >= mcd_table.size()) {
                        continue;
                    }
                    const ResolvedMcd &rmcd = mcd_table[mcd_idx];
                    const McdRecord &mcd = rmcd.rec;

                    if (only_level < 0 && mcd.light_source > 0) {
                        result.lights.push_back({
                            Vector3(
                                (tx + 0.5f) * TILE_XY,
                                (tz + 0.5f) * TILE_Z,
                                (ty + 0.5f) * TILE_XY
                            ),
                            1.5f + (mcd.light_source * 0.25f),
                            6.0f + (mcd.light_source * 0.8f),
                            tz
                        });
                    }

                    uint32_t global_sprite = rmcd.sprite_offset + mcd.frame[0];
                    if (global_sprite >= sprites.size()) {
                        global_sprite = 0;
                    }
                    const uint16_t sprite_id = static_cast<uint16_t>(global_sprite);

                    for (int vz = 0; vz < 12; ++vz) {
                        const uint8_t loft_idx = mcd.loft[vz];
                        if (loft_idx == 0 || loft_idx >= loftemps.size()) {
                            continue;
                        }
                        const LoftSlice &slice = loftemps[loft_idx];
                        const int gz = tz * 12 + vz;

                        for (int vy = 0; vy < 16; ++vy) {
                            if (slice.rows[vy] == 0) continue;
                            const int gy = ty * 16 + vy;
                            for (int vx = 0; vx < 16; ++vx) {
                                if (slice.is_solid(vx, vy)) {
                                    const size_t idx = grid_idx(tx * 16 + vx, gy, gz);
                                    // Preserve floor voxels when objects/walls share layer 0
                                    if (p > 0 && grid[idx] != EMPTY_VOXEL) {
                                        continue;
                                    }
                                    grid[idx] = sprite_id;
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    // Only a voxel of the same sprite hides a face: other sprites can have transparent
    // texels, and culling behind those leaves see-through holes (e.g. floor under rocks).
    auto hidden_by = [&](int x, int y, int z, uint16_t spr) -> bool {
        return is_solid(x, y, z) && grid[grid_idx(x, y, z)] == spr;
    };

    // 2. Emit one culled ArrayMesh per Z-level for instant elevation slicing
    const float atlas_w = static_cast<float>(atlas_cols * Sprite32x40::WIDTH);
    const float atlas_h = static_cast<float>(atlas_rows * Sprite32x40::HEIGHT);

    auto project_uv = [&](float vx, float vy, float vz, uint16_t sprite_id) -> Vector2 {
        float u_px = 16.0f + (vx - vy);
        float v_px = 26.0f + 0.5f * (vx + vy) - 2.0f * vz;

        u_px = std::clamp(u_px, 0.5f, static_cast<float>(Sprite32x40::WIDTH) - 0.5f);
        v_px = std::clamp(v_px, 0.5f, static_cast<float>(Sprite32x40::HEIGHT) - 0.5f);

        const float cell_x = static_cast<float>((sprite_id % atlas_cols) * Sprite32x40::WIDTH);
        const float cell_y = static_cast<float>((sprite_id / atlas_cols) * Sprite32x40::HEIGHT);

        return Vector2((cell_x + u_px) / atlas_w, (cell_y + v_px) / atlas_h);
    };

    result.level_meshes.resize(map.levels);

    for (int tz = 0; tz < map.levels; ++tz) {
        if (only_level >= 0 && tz != only_level) continue;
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

        const int gz_start = tz * 12;
        const int gz_end = gz_start + 12;

        for (int gz = gz_start; gz < gz_end; ++gz) {
            const float y0 = gz * VOXEL_Z;
            const float y1 = y0 + VOXEL_Z;
            const float lvz0 = static_cast<float>(gz - gz_start);
            const float lvz1 = lvz0 + 1.0f;

            for (int gy = 0; gy < gy_size; ++gy) {
                const float z0 = gy * VOXEL_XY;
                const float z1 = z0 + VOXEL_XY;
                const float lvy0 = static_cast<float>(gy % 16);
                const float lvy1 = lvy0 + 1.0f;

                for (int gx = 0; gx < gx_size; ++gx) {
                    const uint16_t spr = grid[grid_idx(gx, gy, gz)];
                    if (spr == EMPTY_VOXEL) continue;

                    const float x0 = gx * VOXEL_XY;
                    const float x1 = x0 + VOXEL_XY;
                    const float lvx0 = static_cast<float>(gx % 16);
                    const float lvx1 = lvx0 + 1.0f;

                    // +Y (Top): always emit at level boundary so sliced views stay capped
                    if (gz + 1 == gz_end || !hidden_by(gx, gy, gz + 1, spr)) {
                        emit_quad(
                            {x0, y1, z0}, {x0, y1, z1}, {x1, y1, z1}, {x1, y1, z0},
                            project_uv(lvx0, lvy0, lvz1, spr), project_uv(lvx0, lvy1, lvz1, spr),
                            project_uv(lvx1, lvy1, lvz1, spr), project_uv(lvx1, lvy0, lvz1, spr),
                            {0, 1, 0}
                        );
                    }
                    // -Y (Bottom)
                    if (!hidden_by(gx, gy, gz - 1, spr)) {
                        emit_quad(
                            {x0, y0, z0}, {x1, y0, z0}, {x1, y0, z1}, {x0, y0, z1},
                            project_uv(lvx0, lvy0, lvz0, spr), project_uv(lvx1, lvy0, lvz0, spr),
                            project_uv(lvx1, lvy1, lvz0, spr), project_uv(lvx0, lvy1, lvz0, spr),
                            {0, -1, 0}
                        );
                    }
                    // +X (East)
                    if (!hidden_by(gx + 1, gy, gz, spr)) {
                        emit_quad(
                            {x1, y0, z0}, {x1, y1, z0}, {x1, y1, z1}, {x1, y0, z1},
                            project_uv(lvx1, lvy0, lvz0, spr), project_uv(lvx1, lvy0, lvz1, spr),
                            project_uv(lvx1, lvy1, lvz1, spr), project_uv(lvx1, lvy1, lvz0, spr),
                            {1, 0, 0}
                        );
                    }
                    // -X (West)
                    if (!hidden_by(gx - 1, gy, gz, spr)) {
                        emit_quad(
                            {x0, y0, z1}, {x0, y1, z1}, {x0, y1, z0}, {x0, y0, z0},
                            project_uv(lvx0, lvy1, lvz0, spr), project_uv(lvx0, lvy1, lvz1, spr),
                            project_uv(lvx0, lvy0, lvz1, spr), project_uv(lvx0, lvy0, lvz0, spr),
                            {-1, 0, 0}
                        );
                    }
                    // +Z (South)
                    if (!hidden_by(gx, gy + 1, gz, spr)) {
                        emit_quad(
                            {x0, y0, z1}, {x1, y0, z1}, {x1, y1, z1}, {x0, y1, z1},
                            project_uv(lvx0, lvy1, lvz0, spr), project_uv(lvx1, lvy1, lvz0, spr),
                            project_uv(lvx1, lvy1, lvz1, spr), project_uv(lvx0, lvy1, lvz1, spr),
                            {0, 0, 1}
                        );
                    }
                    // -Z (North)
                    if (!hidden_by(gx, gy - 1, gz, spr)) {
                        emit_quad(
                            {x1, y0, z0}, {x0, y0, z0}, {x0, y1, z0}, {x1, y1, z0},
                            project_uv(lvx1, lvy0, lvz0, spr), project_uv(lvx0, lvy0, lvz0, spr),
                            project_uv(lvx0, lvy0, lvz1, spr), project_uv(lvx1, lvy0, lvz1, spr),
                            {0, 0, -1}
                        );
                    }
                }
            }
        }

        Ref<ArrayMesh> mesh;
        mesh.instantiate();
        if (!vertices.is_empty()) {
            Array arrays;
            arrays.resize(Mesh::ARRAY_MAX);
            arrays[Mesh::ARRAY_VERTEX] = vertices;
            arrays[Mesh::ARRAY_NORMAL] = normals;
            arrays[Mesh::ARRAY_TEX_UV] = uvs;
            arrays[Mesh::ARRAY_INDEX]  = indices;
            mesh->add_surface_from_arrays(Mesh::PRIMITIVE_TRIANGLES, arrays);
        }
        result.level_meshes[tz] = mesh;
    }

    return result;
}

} // namespace tftd
