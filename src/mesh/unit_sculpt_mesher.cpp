#include "mesh/unit_sculpt_mesher.h"

#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstdint>
#include <thread>
#include <vector>

#include <godot_cpp/variant/array.hpp>
#include <godot_cpp/variant/color.hpp>
#include <godot_cpp/variant/packed_byte_array.hpp>
#include <godot_cpp/variant/packed_color_array.hpp>
#include <godot_cpp/variant/packed_int32_array.hpp>
#include <godot_cpp/variant/dictionary.hpp>
#include <godot_cpp/variant/packed_vector3_array.hpp>
#include <godot_cpp/variant/typed_array.hpp>

using namespace godot;

namespace tftd {

namespace {

struct RawMeshData {
    std::vector<Vector3> vertices;
    std::vector<Vector3> normals;
    std::vector<float> ao;
    std::vector<uint8_t> mat, mat2;
    std::vector<float> share; // of `mat` against `mat2`, 0.5 exactly on the border
    std::vector<int32_t> indices;
};

// Runs fn(0..n-1) on all cores.
template <class F>
static void parallel_for(int n, F fn) {
    std::atomic<int> next{0};
    auto work = [&]() {
        for (int i = next++; i < n; i = next++) fn(i);
    };
    std::vector<std::thread> threads;
    const int count = std::min<int>(n, std::max(1u, std::thread::hardware_concurrency()));
    for (int i = 1; i < count; ++i) threads.emplace_back(work);
    work();
    for (auto &t : threads) t.join();
}

static Vector3 sdf_gradient(UnitKind kind, UnitPart part, const Vector3 &p, float eps) {
    const float gx = sculpt(kind, part, {p.x + eps, p.y, p.z}).dist - sculpt(kind, part, {p.x - eps, p.y, p.z}).dist;
    const float gy = sculpt(kind, part, {p.x, p.y + eps, p.z}).dist - sculpt(kind, part, {p.x, p.y - eps, p.z}).dist;
    const float gz = sculpt(kind, part, {p.x, p.y, p.z + eps}).dist - sculpt(kind, part, {p.x, p.y, p.z - eps}).dist;
    Vector3 g(gx, gy, gz);
    const float len = g.length();
    return (len > 1e-7f) ? (g / len) : Vector3(0.0f, 1.0f, 0.0f);
}

// Distance averaged over a small neighbourhood, and its direction. Creases come out slightly rounded,
// so edges stay clean where they run between grid points.
static float filtered_distance(UnitKind kind, UnitPart part, const Vector3 &p, float r, Vector3 &normal) {
    float sum = 0.0f;
    Vector3 g;
    for (int axis = 0; axis < 3; ++axis) {
        Vector3 a = p, b = p;
        a[axis] += r;
        b[axis] -= r;
        const float da = sculpt(kind, part, a).dist, db = sculpt(kind, part, b).dist;
        sum += da + db;
        g[axis] = da - db;
    }
    const float len = g.length();
    normal = len > 1e-7f ? g / len : Vector3(0.0f, 1.0f, 0.0f);
    return sum / 6.0f;
}

static float compute_ao(UnitKind kind, UnitPart part, const Vector3 &p, const Vector3 &n) {
    float occ = 0.0f;
    float weight = 0.5f;
    static constexpr float STEPS[5] = {0.012f, 0.028f, 0.055f, 0.10f, 0.17f};
    for (int i = 0; i < 5; ++i) {
        const float h = STEPS[i];
        const float d = sculpt(kind, part, p + n * h).dist;
        occ += std::max(0.0f, h - d) * weight / h;
        weight *= 0.65f;
    }
    return std::clamp(1.0f - occ * 0.75f, 0.12f, 1.0f);
}

// Removes the triangles of small pieces that float free of the body.
static void drop_loose_pieces(RawMeshData &mesh) {
    std::vector<int32_t> root(mesh.vertices.size());
    for (size_t i = 0; i < root.size(); ++i) root[i] = static_cast<int32_t>(i);
    auto find = [&](int32_t v) {
        while (root[v] != v) v = root[v] = root[root[v]];
        return v;
    };
    for (size_t i = 0; i + 2 < mesh.indices.size(); i += 3) {
        root[find(mesh.indices[i + 1])] = find(mesh.indices[i]);
        root[find(mesh.indices[i + 2])] = find(mesh.indices[i]);
    }
    std::vector<size_t> size(root.size(), 0);
    for (const int32_t v : mesh.indices) ++size[find(v)];
    const size_t smallest = mesh.indices.size() / 100;
    size_t kept = 0;
    for (size_t i = 0; i + 2 < mesh.indices.size(); i += 3) {
        if (size[find(mesh.indices[i])] < smallest) continue;
        for (int k = 0; k < 3; ++k) mesh.indices[kept++] = mesh.indices[i + k];
    }
    mesh.indices.resize(kept);
}

static RawMeshData build_raw_sculpt_mesh(UnitKind kind, UnitPart part, float cell) {
    RawMeshData out;
    const bool filtered = kind != UnitKind::Aquanaut && kind != UnitKind::GaussRifle && kind != UnitKind::SonicBlasta;
    AABB box = sculpt_bounds(kind, part);
    if (filtered) box = box.grow(0.08f); // the stated bounds are often a little tight
    const Vector3 pivot = sculpt_pivot(kind, part);
    const Vector3 bmin = box.position - Vector3(cell * 2.0f, cell * 2.0f, cell * 2.0f);
    const Vector3 bmax = box.position + box.size + Vector3(cell * 2.0f, cell * 2.0f, cell * 2.0f);

    const int nx = static_cast<int>(std::ceil((bmax.x - bmin.x) / cell)) + 1;
    const int ny = static_cast<int>(std::ceil((bmax.y - bmin.y) / cell)) + 1;
    const int nz = static_cast<int>(std::ceil((bmax.z - bmin.z) / cell)) + 1;

    constexpr int BLK = 8;
    const int bx_n = (nx + BLK - 1) / BLK;
    const int by_n = (ny + BLK - 1) / BLK;
    const int bz_n = (nz + BLK - 1) / BLK;

    // 1. Coarse block culling: skip blocks far from the surface
    const float block_half_diag = 0.5f * std::sqrt(3.0f) * (BLK * cell);
    const float cull_thresh = 1.6f * block_half_diag + cell * 2.5f; // ellipsoid distances are only estimates

    std::vector<float> dist_grid(static_cast<size_t>(nx) * ny * nz, 1.0f);
    std::vector<uint8_t> active_block(static_cast<size_t>(bx_n) * by_n * bz_n, 0);

    auto g_idx = [&](int x, int y, int z) -> size_t {
        return (static_cast<size_t>(z) * ny + y) * nx + x;
    };
    auto b_idx = [&](int bx, int by, int bz) -> size_t {
        return (static_cast<size_t>(bz) * by_n + by) * bx_n + bx;
    };

    parallel_for(bz_n, [&](int bz) {
        for (int by = 0; by < by_n; ++by) {
            for (int bx = 0; bx < bx_n; ++bx) {
                const Vector3 c(
                    bmin.x + (bx * BLK + BLK * 0.5f) * cell,
                    bmin.y + (by * BLK + BLK * 0.5f) * cell,
                    bmin.z + (bz * BLK + BLK * 0.5f) * cell
                );
                const float cd = sculpt(kind, part, c).dist;
                if (std::abs(cd) > cull_thresh) {
                    // Fill sign conservatively so boundary checks remain consistent
                    if (cd < 0.0f) {
                        const int z1 = std::min(nz, (bz + 1) * BLK);
                        const int y1 = std::min(ny, (by + 1) * BLK);
                        const int x1 = std::min(nx, (bx + 1) * BLK);
                        for (int z = bz * BLK; z < z1; ++z)
                            for (int y = by * BLK; y < y1; ++y)
                                for (int x = bx * BLK; x < x1; ++x)
                                    dist_grid[g_idx(x, y, z)] = -1.0f;
                    }
                    continue;
                }

                active_block[b_idx(bx, by, bz)] = 1;
                const int z1 = std::min(nz, (bz + 1) * BLK);
                const int y1 = std::min(ny, (by + 1) * BLK);
                const int x1 = std::min(nx, (bx + 1) * BLK);
                for (int z = bz * BLK; z < z1; ++z) {
                    const float pz = bmin.z + z * cell;
                    for (int y = by * BLK; y < y1; ++y) {
                        const float py = bmin.y + y * cell;
                        for (int x = bx * BLK; x < x1; ++x) {
                            dist_grid[g_idx(x, y, z)] = sculpt(kind, part, {bmin.x + x * cell, py, pz}).dist;
                        }
                    }
                }
            }
        }
    });

    // 2. Surface Nets vertex placement + 2 Newton projection steps + sharp gradient normals + AO
    const int cx_n = nx - 1, cy_n = ny - 1, cz_n = nz - 1;
    std::vector<int32_t> cell_vert(static_cast<size_t>(cx_n) * cy_n * cz_n, -1);
    auto c_idx = [&](int x, int y, int z) -> size_t {
        return (static_cast<size_t>(z) * cy_n + y) * cx_n + x;
    };

    constexpr int EDGE_CORNERS[12][2] = {
        {0,1},{2,3},{4,5},{6,7},
        {0,2},{1,3},{4,6},{5,7},
        {0,4},{1,5},{2,6},{3,7}
    };
    const float grad_eps = std::min(0.002f, cell * 0.25f);

    for (int bz = 0; bz < bz_n; ++bz) {
        for (int by = 0; by < by_n; ++by) {
            for (int bx = 0; bx < bx_n; ++bx) {
                if (!active_block[b_idx(bx, by, bz)]) continue;

                const int z0 = std::max(0, bz * BLK - 1);
                const int y0 = std::max(0, by * BLK - 1);
                const int x0 = std::max(0, bx * BLK - 1);
                const int z1 = std::min(cz_n, (bz + 1) * BLK);
                const int y1 = std::min(cy_n, (by + 1) * BLK);
                const int x1 = std::min(cx_n, (bx + 1) * BLK);

                for (int z = z0; z < z1; ++z) {
                    for (int y = y0; y < y1; ++y) {
                        for (int x = x0; x < x1; ++x) {
                            if (cell_vert[c_idx(x, y, z)] >= 0) continue;

                            float val[8];
                            int mask = 0;
                            for (int c = 0; c < 8; ++c) {
                                val[c] = dist_grid[g_idx(x + (c & 1), y + ((c >> 1) & 1), z + ((c >> 2) & 1))];
                                if (val[c] <= 0.0f) mask |= (1 << c);
                            }
                            if (mask == 0 || mask == 255) continue;

                            Vector3 avg(0, 0, 0);
                            int ecount = 0;
                            for (int e = 0; e < 12; ++e) {
                                const int c0 = EDGE_CORNERS[e][0], c1 = EDGE_CORNERS[e][1];
                                if (((mask >> c0) & 1) == ((mask >> c1) & 1)) continue;
                                const float denom = val[c1] - val[c0];
                                const float t = (std::abs(denom) > 1e-6f) ? std::clamp(-val[c0] / denom, 0.0f, 1.0f) : 0.5f;
                                const Vector3 p0(float(c0 & 1), float((c0 >> 1) & 1), float((c0 >> 2) & 1));
                                const Vector3 p1(float(c1 & 1), float((c1 >> 1) & 1), float((c1 >> 2) & 1));
                                avg += p0.lerp(p1, t);
                                ++ecount;
                            }
                            avg /= static_cast<float>(ecount);

                            Vector3 wp(
                                bmin.x + (x + avg.x) * cell,
                                bmin.y + (y + avg.y) * cell,
                                bmin.z + (z + avg.z) * cell
                            );

                            cell_vert[c_idx(x, y, z)] = static_cast<int32_t>(out.vertices.size());
                            out.vertices.push_back(wp);
                        }
                    }
                }
            }
        }
    }

    // 3. Emit clockwise quads for every sign-changing edge
    auto emit_quad = [&](int32_t a, int32_t b, int32_t c, int32_t d, bool flip) {
        if (a < 0 || b < 0 || c < 0 || d < 0) return;
        if (!flip) {
            out.indices.push_back(a); out.indices.push_back(b); out.indices.push_back(c);
            out.indices.push_back(a); out.indices.push_back(c); out.indices.push_back(d);
        } else {
            out.indices.push_back(a); out.indices.push_back(d); out.indices.push_back(c);
            out.indices.push_back(a); out.indices.push_back(c); out.indices.push_back(b);
        }
    };

    for (int z = 1; z < cz_n; ++z) {
        for (int y = 1; y < cy_n; ++y) {
            for (int x = 1; x < cx_n; ++x) {
                const bool s0 = dist_grid[g_idx(x, y, z)] <= 0.0f;

                if (x + 1 < nx) {
                    const bool sx = dist_grid[g_idx(x + 1, y, z)] <= 0.0f;
                    if (s0 != sx) {
                        emit_quad(
                            cell_vert[c_idx(x, y - 1, z - 1)],
                            cell_vert[c_idx(x, y - 1, z    )],
                            cell_vert[c_idx(x, y,     z    )],
                            cell_vert[c_idx(x, y,     z - 1)],
                            !s0
                        );
                    }
                }
                if (y + 1 < ny) {
                    const bool sy = dist_grid[g_idx(x, y + 1, z)] <= 0.0f;
                    if (s0 != sy) {
                        emit_quad(
                            cell_vert[c_idx(x - 1, y, z - 1)],
                            cell_vert[c_idx(x,     y, z - 1)],
                            cell_vert[c_idx(x,     y, z    )],
                            cell_vert[c_idx(x - 1, y, z    )],
                            !s0
                        );
                    }
                }
                if (z + 1 < nz) {
                    const bool sz = dist_grid[g_idx(x, y, z + 1)] <= 0.0f;
                    if (s0 != sz) {
                        emit_quad(
                            cell_vert[c_idx(x - 1, y - 1, z)],
                            cell_vert[c_idx(x - 1, y,     z)],
                            cell_vert[c_idx(x,     y,     z)],
                            cell_vert[c_idx(x,     y - 1, z)],
                            !s0
                        );
                    }
                }
            }
        }
    }

    // 4. Pull every vertex onto the true surface, then read its normal, shading and material.
    const int nv = static_cast<int>(out.vertices.size());
    out.normals.resize(nv);
    out.ao.resize(nv);
    out.mat.resize(nv);
    out.mat2.resize(nv);
    out.share.resize(nv);
    constexpr int CHUNK = 512;
    const float radius = cell * 0.5f;
    auto settle = [&](Vector3 wp) {
        for (int step = 0; step < 2; ++step) {
            Vector3 n;
            const float d = filtered_distance(kind, part, wp, radius, n);
            wp -= n * std::clamp(d, -cell, cell);
        }
        return wp;
    };
    if (filtered) {
        drop_loose_pieces(out);
        // Slide the vertices toward their neighbours along the surface for evenly sized triangles.
        std::vector<Vector3> next(nv);
        for (int pass = 0; pass < 3; ++pass) {
            std::vector<Vector3> sum(nv);
            std::vector<int> count(nv, 0);
            for (size_t i = 0; i + 2 < out.indices.size(); i += 3) {
                for (int k = 0; k < 3; ++k) {
                    const int32_t v = out.indices[i + k], w = out.indices[i + (k + 1) % 3];
                    sum[v] += out.vertices[w];
                    sum[w] += out.vertices[v];
                    ++count[v];
                    ++count[w];
                }
            }
            parallel_for((nv + CHUNK - 1) / CHUNK, [&](int chunk) {
                for (int i = chunk * CHUNK; i < std::min(nv, (chunk + 1) * CHUNK); ++i) {
                    const Vector3 p = out.vertices[i];
                    next[i] = settle(count[i] ? p.lerp(sum[i] / static_cast<float>(count[i]), 0.5f) : p);
                }
            });
            out.vertices.swap(next);
        }
    }
    parallel_for((nv + CHUNK - 1) / CHUNK, [&](int chunk) {
        for (int i = chunk * CHUNK; i < std::min(nv, (chunk + 1) * CHUNK); ++i) {
            Vector3 wp = out.vertices[i];
            for (int step = 0; step < 2 && !filtered; ++step) {
                const float d = sculpt(kind, part, wp).dist;
                wp -= sdf_gradient(kind, part, wp, grad_eps) * std::clamp(d, -cell, cell);
            }
            const SculptSample s = sculpt(kind, part, wp);
            Vector3 n;
            if (filtered) filtered_distance(kind, part, wp, radius, n);
            else n = sdf_gradient(kind, part, wp, grad_eps);
            out.vertices[i] = wp - pivot;
            out.normals[i] = n;
            out.ao[i] = compute_ao(kind, part, wp, n);
            out.mat[i] = s.mat;
            out.mat2[i] = s.mat2;
            out.share[i] = std::min(1.0f, 0.5f + s.gap / (4.0f * cell));
        }
    });

    return out;
}

static Ref<ArrayMesh> raw_to_array_mesh(const RawMeshData &raw) {
    Ref<ArrayMesh> mesh;
    mesh.instantiate();
    if (raw.vertices.empty() || raw.indices.empty()) return mesh;

    const int64_t nv = static_cast<int64_t>(raw.vertices.size());
    const int64_t ni = static_cast<int64_t>(raw.indices.size());

    PackedVector3Array verts;   verts.resize(nv);
    PackedVector3Array norms;   norms.resize(nv);
    PackedColorArray cols;      cols.resize(nv);
    PackedByteArray custom0;    custom0.resize(nv * 4);
    PackedByteArray custom1;    custom1.resize(nv * 4);
    PackedInt32Array inds;      inds.resize(ni);

    uint8_t *c0 = custom0.ptrw();
    uint8_t *c1 = custom1.ptrw();

    for (int64_t i = 0; i < nv; ++i) {
        // Sculpted with z forward; Godot looks along -z. The mirroring also turns the triangles over.
        const Vector3 &v = raw.vertices[i], &n = raw.normals[i];
        verts.set(i, Vector3(v.x, v.y, -v.z));
        norms.set(i, Vector3(n.x, n.y, -n.z));
        cols.set(i, Color(1.0f, 1.0f, 1.0f, raw.ao[i]));

        // CLAW (8) is whatever is left to 1 over both customs.
        for (int k = 0; k < 8; ++k) {
            float w = 0.0f;
            if (raw.mat[i] == k) w += raw.share[i];
            if (raw.mat2[i] == k) w += 1.0f - raw.share[i];
            (k < 4 ? c0 : c1)[i * 4 + k % 4] = static_cast<uint8_t>(std::lround(std::min(w, 1.0f) * 255.0f));
        }
    }
    for (int64_t i = 0; i < ni; i += 3) {
        inds.set(i, raw.indices[i]);
        inds.set(i + 1, raw.indices[i + 2]);
        inds.set(i + 2, raw.indices[i + 1]);
    }

    Array arrays;
    arrays.resize(Mesh::ARRAY_MAX);
    arrays[Mesh::ARRAY_VERTEX]  = verts;
    arrays[Mesh::ARRAY_NORMAL]  = norms;
    arrays[Mesh::ARRAY_COLOR]   = cols;
    arrays[Mesh::ARRAY_CUSTOM0] = custom0;
    arrays[Mesh::ARRAY_CUSTOM1] = custom1;
    arrays[Mesh::ARRAY_INDEX]   = inds;

    const uint64_t flags =
        (static_cast<uint64_t>(Mesh::ARRAY_CUSTOM_RGBA8_UNORM) << Mesh::ARRAY_FORMAT_CUSTOM0_SHIFT) |
        (static_cast<uint64_t>(Mesh::ARRAY_CUSTOM_RGBA8_UNORM) << Mesh::ARRAY_FORMAT_CUSTOM1_SHIFT);
    mesh->add_surface_from_arrays(Mesh::PRIMITIVE_TRIANGLES, arrays, TypedArray<Array>(), Dictionary(), flags);
    return mesh;
}

} // namespace

Ref<ArrayMesh> build_sculpt_mesh(UnitKind kind, UnitPart part, float cell) {
    if (sculpt_bounds(kind, part).size.length() < 0.05f) return Ref<ArrayMesh>(); // this unit has no such part
    return raw_to_array_mesh(build_raw_sculpt_mesh(kind, part, cell));
}

std::array<Ref<ArrayMesh>, 7> build_all_sculpt_meshes(UnitKind kind, float cell) {
    std::array<Ref<ArrayMesh>, 7> out;
    for (int i = 0; i < 7; ++i) {
        out[i] = build_sculpt_mesh(kind, static_cast<UnitPart>(i), cell);
    }
    return out;
}

} // namespace tftd
