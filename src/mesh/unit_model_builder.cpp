#include "mesh/unit_model_builder.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <queue>
#include <unordered_map>

#include <godot_cpp/variant/array.hpp>
#include <godot_cpp/variant/basis.hpp>
#include <godot_cpp/variant/color.hpp>
#include <godot_cpp/variant/packed_color_array.hpp>
#include <godot_cpp/variant/packed_int32_array.hpp>
#include <godot_cpp/variant/packed_vector3_array.hpp>

using namespace godot;

namespace tftd {

namespace {

constexpr int NS = 40; // s in [-10, 10), step 0.5
constexpr int NF = 40; // f in [-10, 10), step 0.5
constexpr int NZ = 68; // z in [-2, 32), step 0.5
constexpr float CELL_STEP = 0.5f;
constexpr float S_MIN = -10.0f;
constexpr float F_MIN = -10.0f;
constexpr float Z_MIN = -2.0f;

constexpr float SCALE_SF = 0.125f;
constexpr float SCALE_Z  = 0.1f;

constexpr int SPR_W = Sprite32x40::WIDTH;
constexpr int SPR_H = Sprite32x40::HEIGHT;
constexpr int SPR_PIX = SPR_W * SPR_H;

constexpr double PI_D = 3.14159265358979323846;

inline int grid_index(int is, int iff, int iz) {
    return (iz * NF + iff) * NS + is;
}

inline bool rgba_equal(const RGBA8 &a, const RGBA8 &b) {
    return a.r == b.r && a.g == b.g && a.b == b.b && a.a == b.a;
}

struct ViewData {
    int dir = 0;
    float cos_a = 1.0f;
    float sin_a = 0.0f;
    Vector3 cam_dir; // Direction toward camera in (s, f, z) body space
    const Sprite32x40 *sprite = nullptr;
    std::array<uint8_t, SPR_PIX> opaque{};
    std::array<uint8_t, SPR_PIX> dilated{};
    int opaque_count = 0;
    float du = 0.0f;
    float dv = 0.0f;
};

struct CandidateCell {
    uint8_t is, iff, iz;
    int flat_idx;
    float u0[8];
    float v0[8];
    float depth[8];
};

static ViewData make_view(int dir, const Sprite32x40 *spr) {
    ViewData v;
    v.dir = dir;
    const double a = static_cast<double>(dir) * (PI_D / 4.0);
    v.cos_a = static_cast<float>(std::cos(a));
    v.sin_a = static_cast<float>(std::sin(a));
    // Larger x + y + z is closer: x + y = s*(cos+sin) + f*(sin-cos)
    v.cam_dir = Vector3(v.cos_a + v.sin_a, v.sin_a - v.cos_a, 1.0f).normalized();
    v.sprite = spr;

    for (int i = 0; i < SPR_PIX; ++i) {
        if (spr->pixels[i].a > 0) {
            v.opaque[i] = 1;
            ++v.opaque_count;
        }
    }

    // 2-pixel dilation for fast candidate pruning (covers du, dv in [-2, 2])
    for (int y = 0; y < SPR_H; ++y) {
        for (int x = 0; x < SPR_W; ++x) {
            if (!v.opaque[y * SPR_W + x]) continue;
            for (int dy = -2; dy <= 2; ++dy) {
                const int ny = y + dy;
                if (ny < 0 || ny >= SPR_H) continue;
                for (int dx = -2; dx <= 2; ++dx) {
                    const int nx = x + dx;
                    if (nx < 0 || nx >= SPR_W) continue;
                    v.dilated[ny * SPR_W + nx] = 1;
                }
            }
        }
    }
    return v;
}

static inline bool sample_view(const ViewData &v, float u, float vv) {
    const int iu = static_cast<int>(std::floor(u));
    const int iv = static_cast<int>(std::floor(vv));
    if (iu < 0 || iu >= SPR_W || iv < 0 || iv >= SPR_H) return false;
    return v.opaque[iv * SPR_W + iu] != 0;
}

struct CarvedPart {
    std::vector<uint8_t> solid; // Size NS*NF*NZ
    std::vector<RGBA8> colors;  // Size NS*NF*NZ (a == 0 means uncolored)
    Vector3 shift;              // (s, f, z) correction that the view offsets agree on
};

// `sprites` holds one picture per direction. A view that shows much less of the part than the best
// one is partly hidden by the body: there a cell may also lie behind `cover` (the body's pictures).
static CarvedPart carve_part(const std::vector<Sprite32x40> &sprites, const std::vector<Sprite32x40> *cover = nullptr) {
    CarvedPart part;
    part.solid.assign(NS * NF * NZ, 0);
    part.colors.assign(NS * NF * NZ, {0, 0, 0, 0});

    // 1. Sort the views into fully drawn ones (>= 70% of max pixel count) and partly hidden ones
    std::vector<ViewData> all_views;
    int max_px = 0;
    for (int d = 0; d < static_cast<int>(sprites.size()); ++d) {
        all_views.push_back(make_view(d, &sprites[d]));
        max_px = std::max(max_px, all_views.back().opaque_count);
    }
    if (max_px == 0) return part;

    std::vector<ViewData> views, hidden_views;
    const int min_px = static_cast<int>(std::ceil(max_px * 0.70));
    for (auto &vd : all_views) {
        if (vd.opaque_count >= min_px) {
            views.push_back(std::move(vd));
        } else if (cover) {
            // One pixel of slack, because these views cannot be aligned. Seen straight from the
            // front or the back (3 and 7) a limb hangs beside the body, so nothing hides it.
            const auto seen = vd.opaque;
            const bool beside = vd.dir == 3 || vd.dir == 7;
            for (int i = 0; i < SPR_PIX; ++i) {
                if (!seen[i] && (beside || (*cover)[vd.dir].pixels[i].a == 0)) continue;
                const int x = i % SPR_W, y = i / SPR_W;
                for (int ny = std::max(0, y - 1); ny <= std::min(SPR_H - 1, y + 1); ++ny)
                    for (int nx = std::max(0, x - 1); nx <= std::min(SPR_W - 1, x + 1); ++nx)
                        vd.opaque[ny * SPR_W + nx] = 1;
            }
            hidden_views.push_back(std::move(vd));
        }
    }
    if (views.empty()) return part;
    const int nv = static_cast<int>(views.size());

    // 2. Pre-filter candidates using dilated masks and precompute projections
    std::vector<CandidateCell> cands;
    cands.reserve(8192);

    for (int iz = 0; iz < NZ; ++iz) {
        const float z = Z_MIN + (iz + 0.5f) * CELL_STEP;
        for (int iff = 0; iff < NF; ++iff) {
            const float f = F_MIN + (iff + 0.5f) * CELL_STEP;
            for (int is = 0; is < NS; ++is) {
                const float s = S_MIN + (is + 0.5f) * CELL_STEP;

                CandidateCell c{};
                bool possible = true;
                for (int k = 0; k < nv; ++k) {
                    const float x = s * views[k].cos_a + f * views[k].sin_a;
                    const float y = s * views[k].sin_a - f * views[k].cos_a;
                    const float u = 16.0f + x - y;
                    const float vv = 32.0f + 0.5f * (x + y) - z;
                    const int iu = static_cast<int>(std::floor(u));
                    const int iv = static_cast<int>(std::floor(vv));
                    if (iu < 0 || iu >= SPR_W || iv < 0 || iv >= SPR_H || !views[k].dilated[iv * SPR_W + iu]) {
                        possible = false;
                        break;
                    }
                    c.u0[k] = u;
                    c.v0[k] = vv;
                    c.depth[k] = x + y + z;
                }
                for (const ViewData &h : hidden_views) {
                    if (!possible) break;
                    const float x = s * h.cos_a + f * h.sin_a;
                    const float y = s * h.sin_a - f * h.cos_a;
                    possible = sample_view(h, 16.0f + x - y, 32.0f + 0.5f * (x + y) - z);
                }
                if (possible) {
                    c.is = static_cast<uint8_t>(is);
                    c.iff = static_cast<uint8_t>(iff);
                    c.iz = static_cast<uint8_t>(iz);
                    c.flat_idx = grid_index(is, iff, iz);
                    cands.push_back(c);
                }
            }
        }
    }

    if (cands.empty()) return part;

    // 3. Coordinate ascent over per-view (du, dv) in [-2, 2] step 0.5 to maximise reprojection IoU
    std::vector<uint8_t> other_ok(cands.size(), 0);
    std::array<uint8_t, SPR_PIX> reproj{};

    auto eval_iou = [&](int active_k, float test_du, float test_dv) -> float {
        // Compute kept cells and their reprojection IoU across all usable views
        int total_inter = 0;
        int total_union = 0;

        // First collect indices of kept cells
        static thread_local std::vector<int> kept;
        kept.clear();
        for (int i = 0; i < static_cast<int>(cands.size()); ++i) {
            if (!other_ok[i]) continue;
            if (sample_view(views[active_k], cands[i].u0[active_k] + test_du, cands[i].v0[active_k] + test_dv)) {
                kept.push_back(i);
            }
        }
        if (kept.empty()) return 0.0f;

        for (int k = 0; k < nv; ++k) {
            reproj.fill(0);
            const float du = (k == active_k) ? test_du : views[k].du;
            const float dv = (k == active_k) ? test_dv : views[k].dv;
            const auto &opq = views[k].opaque;

            int inter = 0;
            int reproj_only = 0;
            for (int ci : kept) {
                const int iu = static_cast<int>(std::floor(cands[ci].u0[k] + du));
                const int iv = static_cast<int>(std::floor(cands[ci].v0[k] + dv));
                if (iu < 0 || iu >= SPR_W || iv < 0 || iv >= SPR_H) continue;
                const int p = iv * SPR_W + iu;
                if (!reproj[p]) {
                    reproj[p] = 1;
                    if (opq[p]) ++inter;
                    else ++reproj_only;
                }
            }
            total_inter += inter;
            total_union += views[k].opaque_count + reproj_only;
        }
        return (total_union > 0) ? (static_cast<float>(total_inter) / static_cast<float>(total_union)) : 0.0f;
    };

    if (nv > 1) {
        constexpr int MAX_PASSES = 3;
        for (int pass = 0; pass < MAX_PASSES; ++pass) {
            bool improved = false;
            for (int k = 0; k < nv; ++k) {
                // Precompute which candidates pass all views EXCEPT k
                for (size_t i = 0; i < cands.size(); ++i) {
                    uint8_t ok = 1;
                    for (int j = 0; j < nv; ++j) {
                        if (j == k) continue;
                        if (!sample_view(views[j], cands[i].u0[j] + views[j].du, cands[i].v0[j] + views[j].dv)) {
                            ok = 0;
                            break;
                        }
                    }
                    other_ok[i] = ok;
                }

                float best_iou = eval_iou(k, views[k].du, views[k].dv);
                float best_du = views[k].du;
                float best_dv = views[k].dv;

                for (int iu = -4; iu <= 4; ++iu) {
                    const float du = iu * 0.5f;
                    for (int iv = -4; iv <= 4; ++iv) {
                        const float dv = iv * 0.5f;
                        if (du == views[k].du && dv == views[k].dv) continue;
                        const float iou = eval_iou(k, du, dv);
                        if (iou > best_iou + 1e-5f) {
                            best_iou = iou;
                            best_du = du;
                            best_dv = dv;
                        }
                    }
                }

                if (best_du != views[k].du || best_dv != views[k].dv) {
                    views[k].du = best_du;
                    views[k].dv = best_dv;
                    improved = true;
                }
            }
            if (!improved) break;
        }
    }

    // The offsets also contain a common movement of the whole part. Find it (least squares over
    // u = s(c - n) + f(c + n), v = s(c + n)/2 + f(n - c)/2 - z) so that parts fit together.
    {
        Basis m(0.01f, 0, 0, 0, 0.01f, 0, 0, 0, 0.01f);
        Vector3 rhs;
        for (const ViewData &v : views) {
            const Vector3 ru(v.cos_a - v.sin_a, v.cos_a + v.sin_a, 0.0f);
            const Vector3 rv(0.5f * (v.cos_a + v.sin_a), 0.5f * (v.sin_a - v.cos_a), -1.0f);
            for (int i = 0; i < 3; ++i) m.rows[i] += ru * ru[i] + rv * rv[i];
            rhs += ru * v.du + rv * v.dv;
        }
        part.shift = m.inverse().xform(rhs);
    }

    // 4. Final carve + per-view z-buffer for coloring
    std::vector<int> kept_cands;
    kept_cands.reserve(cands.size());
    std::vector<std::array<float, SPR_PIX>> zbuf(nv);
    for (int k = 0; k < nv; ++k) {
        zbuf[k].fill(-1e30f);
    }

    for (int i = 0; i < static_cast<int>(cands.size()); ++i) {
        bool ok = true;
        for (int k = 0; k < nv; ++k) {
            if (!sample_view(views[k], cands[i].u0[k] + views[k].du, cands[i].v0[k] + views[k].dv)) {
                ok = false;
                break;
            }
        }
        if (!ok) continue;

        part.solid[cands[i].flat_idx] = 1;
        kept_cands.push_back(i);

        for (int k = 0; k < nv; ++k) {
            const int iu = static_cast<int>(std::floor(cands[i].u0[k] + views[k].du));
            const int iv = static_cast<int>(std::floor(cands[i].v0[k] + views[k].dv));
            if (iu >= 0 && iu < SPR_W && iv >= 0 && iv < SPR_H) {
                const int p = iv * SPR_W + iu;
                if (cands[i].depth[k] > zbuf[k][p]) {
                    zbuf[k][p] = cands[i].depth[k];
                }
            }
        }
    }

    // 5. Color exposed cells from closest-depth views, preferring the view facing the exposed normal
    auto is_solid_at = [&](int is, int iff, int iz) -> bool {
        if (is < 0 || is >= NS || iff < 0 || iff >= NF || iz < 0 || iz >= NZ) return false;
        return part.solid[grid_index(is, iff, iz)] != 0;
    };

    static constexpr int DN[6][3] = {{1,0,0},{-1,0,0},{0,1,0},{0,-1,0},{0,0,1},{0,0,-1}};
    std::queue<int> bfs;
    for (int ci : kept_cands) {
        const auto &c = cands[ci];
        bool exposed = false;
        for (const auto &d : DN) {
            exposed = exposed || !is_solid_at(c.is + d[0], c.iff + d[1], c.iz + d[2]);
        }
        if (!exposed) continue;
        // Smooth surface direction, so that neighbouring cells take their colour from the same view.
        Vector3 n(0, 0, 0);
        for (int dz = -3; dz <= 3; ++dz)
            for (int df = -3; df <= 3; ++df)
                for (int ds = -3; ds <= 3; ++ds)
                    if (is_solid_at(c.is + ds, c.iff + df, c.iz + dz)) n -= Vector3(ds, df, dz);
        n = n.normalized();

        int best_k = -1;
        float best_dot = -2.0f;
        RGBA8 best_col{0, 0, 0, 0};

        for (int k = 0; k < nv; ++k) {
            const int iu = static_cast<int>(std::floor(c.u0[k] + views[k].du));
            const int iv = static_cast<int>(std::floor(c.v0[k] + views[k].dv));
            if (iu < 0 || iu >= SPR_W || iv < 0 || iv >= SPR_H) continue;
            const int p = iv * SPR_W + iu;
            if (c.depth[k] >= zbuf[k][p] - 0.75f) {
                const float d = n.dot(views[k].cam_dir);
                if (d > best_dot) {
                    best_dot = d;
                    best_k = k;
                    best_col = views[k].sprite->pixels[p];
                }
            }
        }

        if (best_k >= 0 && best_col.a > 0) {
            part.colors[c.flat_idx] = best_col;
            bfs.push(c.flat_idx);
        }
    }

    // Fallback: flood-fill nearest colored neighbor to any uncolored exposed cells
    while (!bfs.empty()) {
        const int cur = bfs.front();
        bfs.pop();
        const int is = cur % NS;
        const int iff = (cur / NS) % NF;
        const int iz = cur / (NS * NF);
        const RGBA8 col = part.colors[cur];

        for (int d = 0; d < 6; ++d) {
            const int ns = is + DN[d][0];
            const int nf = iff + DN[d][1];
            const int nz = iz + DN[d][2];
            if (!is_solid_at(ns, nf, nz)) continue;
            const int ni = grid_index(ns, nf, nz);
            if (part.colors[ni].a == 0) {
                part.colors[ni] = col;
                bfs.push(ni);
            }
        }
    }

    return part;
}

// Drops everything but the largest connected piece.
static void keep_largest_piece(CarvedPart &part) {
    std::vector<int> label(part.solid.size(), 0);
    std::vector<int> stack;
    int labels = 0, best_label = 0;
    size_t best_size = 0;
    for (size_t start = 0; start < part.solid.size(); ++start) {
        if (!part.solid[start] || label[start]) continue;
        label[start] = ++labels;
        stack.assign(1, static_cast<int>(start));
        size_t size = 0;
        while (!stack.empty()) {
            const int cur = stack.back();
            stack.pop_back();
            ++size;
            const int is = cur % NS, iff = (cur / NS) % NF, iz = cur / (NS * NF);
            for (int dz = -1; dz <= 1; ++dz)
                for (int df = -1; df <= 1; ++df)
                    for (int ds = -1; ds <= 1; ++ds) {
                        const int a = is + ds, b = iff + df, c = iz + dz;
                        if (a < 0 || a >= NS || b < 0 || b >= NF || c < 0 || c >= NZ) continue;
                        const int n = grid_index(a, b, c);
                        if (part.solid[n] && !label[n]) {
                            label[n] = labels;
                            stack.push_back(n);
                        }
                    }
        }
        if (size > best_size) {
            best_size = size;
            best_label = labels;
        }
    }
    for (size_t i = 0; i < part.solid.size(); ++i) {
        if (label[i] != best_label) part.solid[i] = 0;
    }
}

static CarvedPart mirror_part_s(const CarvedPart &src) {
    CarvedPart dst;
    dst.solid.assign(NS * NF * NZ, 0);
    dst.colors.assign(NS * NF * NZ, {0, 0, 0, 0});
    dst.shift = Vector3(-src.shift.x, src.shift.y, src.shift.z);
    for (int iz = 0; iz < NZ; ++iz) {
        for (int iff = 0; iff < NF; ++iff) {
            for (int is = 0; is < NS; ++is) {
                const int si = grid_index(is, iff, iz);
                if (!src.solid[si]) continue;
                const int mi = grid_index(NS - 1 - is, iff, iz);
                dst.solid[mi] = 1;
                dst.colors[mi] = src.colors[si];
            }
        }
    }
    return dst;
}

// Converts carved (is, iff, iz) into Godot local space (X=s*0.125, Y=z*0.1, Z=-f*0.125),
// greedy-merges equal-color faces, and shifts vertices relative to `pivot`.
static UnitPartMesh mesh_carved_part(
    const CarvedPart &part,
    int s_lo,
    int s_hi,
    int z_lo,
    int z_hi,
    bool pivot_at_top,
    float top_z_inset = 0.0f
) {
    UnitPartMesh out;
    out.mesh.instantiate();

    // Compute bounds for pivot
    double sum_s = 0.0, sum_f = 0.0;
    int count = 0;
    int min_iz = NZ, max_iz = -1;

    for (int iz = z_lo; iz < z_hi; ++iz) {
        for (int iff = 0; iff < NF; ++iff) {
            for (int is = s_lo; is < s_hi; ++is) {
                if (!part.solid[grid_index(is, iff, iz)]) continue;
                sum_s += S_MIN + (is + 0.5) * CELL_STEP;
                sum_f += F_MIN + (iff + 0.5) * CELL_STEP;
                min_iz = std::min(min_iz, iz);
                max_iz = std::max(max_iz, iz);
                ++count;
            }
        }
    }
    if (count == 0) return out;

    const float piv_s = static_cast<float>(sum_s / count);
    const float piv_f = static_cast<float>(sum_f / count);
    const float piv_z = pivot_at_top
        ? (Z_MIN + (max_iz + 1) * CELL_STEP - top_z_inset)
        : (Z_MIN + min_iz * CELL_STEP);
    out.pivot = Vector3(piv_s * SCALE_SF, piv_z * SCALE_Z, -piv_f * SCALE_SF);

    // Map into right-handed (gx = is, gy = iz, gz = NF - 1 - iff) so x0<x1, y0<y1, z0<z1
    auto cell_col = [&](int gx, int gy, int gz) -> RGBA8 {
        if (gx < s_lo || gx >= s_hi || gy < z_lo || gy >= z_hi || gz < 0 || gz >= NF) {
            return {0, 0, 0, 0};
        }
        const int iff = (NF - 1) - gz;
        const int idx = grid_index(gx, iff, gy);
        if (!part.solid[idx]) return {0, 0, 0, 0};
        RGBA8 c = part.colors[idx];
        if (c.a == 0) c = {140, 140, 140, 255};
        return c;
    };

    const float dx_step = CELL_STEP * SCALE_SF;
    const float dy_step = CELL_STEP * SCALE_Z;
    const float dz_step = CELL_STEP * SCALE_SF;

    const float x_orig = S_MIN * SCALE_SF - out.pivot.x;
    const float y_orig = Z_MIN * SCALE_Z - out.pivot.y;
    const float z_orig = (-F_MIN - NF * CELL_STEP) * SCALE_SF - out.pivot.z;

    PackedVector3Array vertices, normals;
    PackedColorArray colors;
    PackedInt32Array indices;

    auto emit_quad = [&](const Vector3 &v0, const Vector3 &v1, const Vector3 &v2, const Vector3 &v3,
                         const Vector3 &n, const RGBA8 &c) {
        const int32_t base = static_cast<int32_t>(vertices.size());
        vertices.push_back(v0); vertices.push_back(v1); vertices.push_back(v2); vertices.push_back(v3);
        const Color gc(c.r / 255.0f, c.g / 255.0f, c.b / 255.0f, 1.0f);
        for (int i = 0; i < 4; ++i) {
            normals.push_back(n);
            colors.push_back(gc);
        }
        // Clockwise winding for Godot front faces
        indices.push_back(base + 0); indices.push_back(base + 2); indices.push_back(base + 1);
        indices.push_back(base + 0); indices.push_back(base + 3); indices.push_back(base + 2);
    };

    auto greedy_2d = [&](std::vector<RGBA8> &mask, int W, int H, auto &&emit_rect) {
        for (int b = 0; b < H; ++b) {
            for (int a = 0; a < W; ++a) {
                const RGBA8 c = mask[b * W + a];
                if (c.a == 0) continue;
                int w = 1, h = 1;
                while (a + w < W && rgba_equal(mask[b * W + a + w], c)) ++w;
                bool grow = true;
                while (b + h < H && grow) {
                    for (int k = 0; k < w; ++k) {
                        if (!rgba_equal(mask[(b + h) * W + a + k], c)) { grow = false; break; }
                    }
                    if (grow) ++h;
                }
                emit_rect(a, b, a + w, b + h, c);
                for (int y = b; y < b + h; ++y)
                    for (int x = a; x < a + w; ++x)
                        mask[y * W + x].a = 0;
            }
        }
    };

    std::vector<RGBA8> mask;

    // +Y and -Y (W = NS, H = NF)
    mask.resize(NS * NF);
    for (int gy = 0; gy < NZ; ++gy) {
        // +Y
        std::fill(mask.begin(), mask.end(), RGBA8{0,0,0,0});
        for (int gz = 0; gz < NF; ++gz)
            for (int gx = s_lo; gx < s_hi; ++gx) {
                const RGBA8 c = cell_col(gx, gy, gz);
                if (c.a && cell_col(gx, gy + 1, gz).a == 0) mask[gz * NS + gx] = c;
            }
        greedy_2d(mask, NS, NF, [&](int a0, int b0, int a1, int b1, const RGBA8 &c) {
            const float x0 = x_orig + a0 * dx_step, x1 = x_orig + a1 * dx_step;
            const float z0 = z_orig + b0 * dz_step, z1 = z_orig + b1 * dz_step;
            const float y  = y_orig + (gy + 1) * dy_step;
            emit_quad({x0,y,z0}, {x0,y,z1}, {x1,y,z1}, {x1,y,z0}, {0,1,0}, c);
        });

        // -Y
        std::fill(mask.begin(), mask.end(), RGBA8{0,0,0,0});
        for (int gz = 0; gz < NF; ++gz)
            for (int gx = s_lo; gx < s_hi; ++gx) {
                const RGBA8 c = cell_col(gx, gy, gz);
                if (c.a && cell_col(gx, gy - 1, gz).a == 0) mask[gz * NS + gx] = c;
            }
        greedy_2d(mask, NS, NF, [&](int a0, int b0, int a1, int b1, const RGBA8 &c) {
            const float x0 = x_orig + a0 * dx_step, x1 = x_orig + a1 * dx_step;
            const float z0 = z_orig + b0 * dz_step, z1 = z_orig + b1 * dz_step;
            const float y  = y_orig + gy * dy_step;
            emit_quad({x0,y,z0}, {x1,y,z0}, {x1,y,z1}, {x0,y,z1}, {0,-1,0}, c);
        });
    }

    // +X and -X (W = NF, H = NZ)
    mask.resize(NF * NZ);
    for (int gx = s_lo; gx < s_hi; ++gx) {
        // +X
        std::fill(mask.begin(), mask.end(), RGBA8{0,0,0,0});
        for (int gy = 0; gy < NZ; ++gy)
            for (int gz = 0; gz < NF; ++gz) {
                const RGBA8 c = cell_col(gx, gy, gz);
                if (c.a && cell_col(gx + 1, gy, gz).a == 0) mask[gy * NF + gz] = c;
            }
        greedy_2d(mask, NF, NZ, [&](int a0, int b0, int a1, int b1, const RGBA8 &c) {
            const float x  = x_orig + (gx + 1) * dx_step;
            const float z0 = z_orig + a0 * dz_step, z1 = z_orig + a1 * dz_step;
            const float y0 = y_orig + b0 * dy_step, y1 = y_orig + b1 * dy_step;
            emit_quad({x,y0,z0}, {x,y1,z0}, {x,y1,z1}, {x,y0,z1}, {1,0,0}, c);
        });

        // -X
        std::fill(mask.begin(), mask.end(), RGBA8{0,0,0,0});
        for (int gy = 0; gy < NZ; ++gy)
            for (int gz = 0; gz < NF; ++gz) {
                const RGBA8 c = cell_col(gx, gy, gz);
                if (c.a && cell_col(gx - 1, gy, gz).a == 0) mask[gy * NF + gz] = c;
            }
        greedy_2d(mask, NF, NZ, [&](int a0, int b0, int a1, int b1, const RGBA8 &c) {
            const float x  = x_orig + gx * dx_step;
            const float z0 = z_orig + a0 * dz_step, z1 = z_orig + a1 * dz_step;
            const float y0 = y_orig + b0 * dy_step, y1 = y_orig + b1 * dy_step;
            emit_quad({x,y0,z1}, {x,y1,z1}, {x,y1,z0}, {x,y0,z0}, {-1,0,0}, c);
        });
    }

    // +Z and -Z (W = NS, H = NZ)
    mask.resize(NS * NZ);
    for (int gz = 0; gz < NF; ++gz) {
        // +Z
        std::fill(mask.begin(), mask.end(), RGBA8{0,0,0,0});
        for (int gy = 0; gy < NZ; ++gy)
            for (int gx = s_lo; gx < s_hi; ++gx) {
                const RGBA8 c = cell_col(gx, gy, gz);
                if (c.a && cell_col(gx, gy, gz + 1).a == 0) mask[gy * NS + gx] = c;
            }
        greedy_2d(mask, NS, NZ, [&](int a0, int b0, int a1, int b1, const RGBA8 &c) {
            const float z  = z_orig + (gz + 1) * dz_step;
            const float x0 = x_orig + a0 * dx_step, x1 = x_orig + a1 * dx_step;
            const float y0 = y_orig + b0 * dy_step, y1 = y_orig + b1 * dy_step;
            emit_quad({x0,y0,z}, {x1,y0,z}, {x1,y1,z}, {x0,y1,z}, {0,0,1}, c);
        });

        // -Z
        std::fill(mask.begin(), mask.end(), RGBA8{0,0,0,0});
        for (int gy = 0; gy < NZ; ++gy)
            for (int gx = s_lo; gx < s_hi; ++gx) {
                const RGBA8 c = cell_col(gx, gy, gz);
                if (c.a && cell_col(gx, gy, gz - 1).a == 0) mask[gy * NS + gx] = c;
            }
        greedy_2d(mask, NS, NZ, [&](int a0, int b0, int a1, int b1, const RGBA8 &c) {
            const float z  = z_orig + gz * dz_step;
            const float x0 = x_orig + a0 * dx_step, x1 = x_orig + a1 * dx_step;
            const float y0 = y_orig + b0 * dy_step, y1 = y_orig + b1 * dy_step;
            emit_quad({x1,y0,z}, {x0,y0,z}, {x0,y1,z}, {x1,y1,z}, {0,0,-1}, c);
        });
    }

    if (!vertices.is_empty()) {
        Array arrays;
        arrays.resize(Mesh::ARRAY_MAX);
        arrays[Mesh::ARRAY_VERTEX] = vertices;
        arrays[Mesh::ARRAY_NORMAL] = normals;
        arrays[Mesh::ARRAY_COLOR]  = colors;
        arrays[Mesh::ARRAY_INDEX]  = indices;
        out.mesh->add_surface_from_arrays(Mesh::PRIMITIVE_TRIANGLES, arrays);
    }
    out.pivot += Vector3(part.shift.x * SCALE_SF, part.shift.z * SCALE_Z, -part.shift.y * SCALE_SF);
    return out;
}

} // namespace

UnitModel build_unit_model(const std::vector<Sprite32x40> &sprites, bool mirror_arms) {
    UnitModel model;
    if (sprites.size() < 40) return model;

    auto pictures = [&](int base) {
        return std::vector<Sprite32x40>(sprites.begin() + base, sprites.begin() + base + 8);
    };

    // Carve torso and legs as one body: cut apart, both would taper to a point at the waist.
    std::vector<Sprite32x40> body_pics = pictures(16);
    const std::vector<Sprite32x40> torso_pics = pictures(32);
    std::array<int, 8> waist_rows{};
    for (int d = 0; d < 8; ++d) {
        for (int i = 0; i < SPR_PIX; ++i) {
            if (torso_pics[d].pixels[i].a == 0) continue;
            body_pics[d].pixels[i] = torso_pics[d].pixels[i];
            waist_rows[d] = i / SPR_W;
        }
    }
    std::sort(waist_rows.begin(), waist_rows.end());
    const float waist_z = 32.0f - (waist_rows[4] + 1);
    const int waist = std::clamp(static_cast<int>((waist_z - Z_MIN) / CELL_STEP), 1, NZ - 1);
    const CarvedPart body_p = carve_part(body_pics);

    CarvedPart r_arm_p = carve_part(pictures(8), mirror_arms ? &body_pics : nullptr);
    if (mirror_arms) {
        // Behind the body the arm is only known to be hidden: leave out what is inside the body.
        for (size_t i = 0; i < r_arm_p.solid.size(); ++i) {
            if (body_p.solid[i]) r_arm_p.solid[i] = 0;
        }
        keep_largest_piece(r_arm_p);
    }
    const CarvedPart l_arm_p = mirror_arms ? mirror_part_s(r_arm_p) : carve_part(pictures(0));

    model.torso     = mesh_carved_part(body_p, 0, NS, waist, NZ, false);
    model.left_leg  = mesh_carved_part(body_p, 0, NS / 2, 0, waist, true, 0.5f);
    model.right_leg = mesh_carved_part(body_p, NS / 2, NS, 0, waist, true, 0.5f);
    model.left_arm  = mesh_carved_part(l_arm_p, 0, NS, 0, NZ, true, 1.0f);
    model.right_arm = mesh_carved_part(r_arm_p, 0, NS, 0, NZ, true, 1.0f);

    // Stand the feet on the floor, and measure the body for the fall-over animation.
    int lowest = NZ, highest = -1, back = NF;
    for (int i = 0; i < NS * NF * NZ; ++i) {
        if (!body_p.solid[i]) continue;
        lowest = std::min(lowest, i / (NS * NF));
        highest = std::max(highest, i / (NS * NF));
        back = std::min(back, (i / NS) % NF);
    }
    if (highest < 0) return model;
    const float feet = (Z_MIN + lowest * CELL_STEP + body_p.shift.z) * SCALE_Z;
    for (UnitPartMesh *p : {&model.torso, &model.left_arm, &model.right_arm, &model.left_leg, &model.right_leg}) {
        p->pivot.y -= feet;
    }
    model.height = (highest + 1 - lowest) * CELL_STEP * SCALE_Z;
    model.back_depth = -(F_MIN + back * CELL_STEP) * SCALE_SF;
    model.valid = true;
    return model;
}

static std::unordered_map<std::string, UnitModel> &model_cache() {
    static std::unordered_map<std::string, UnitModel> cache;
    return cache;
}

void clear_unit_model_cache() {
    model_cache().clear();
}

const UnitModel &get_cached_unit_model(
    const std::string &cache_key,
    const std::vector<Sprite32x40> &sprites,
    bool mirror_arms
) {
    auto &cache = model_cache();
    auto it = cache.find(cache_key);
    if (it != cache.end()) {
        return it->second;
    }
    auto [ins, _] = cache.emplace(cache_key, build_unit_model(sprites, mirror_arms));
    return ins->second;
}

} // namespace tftd
