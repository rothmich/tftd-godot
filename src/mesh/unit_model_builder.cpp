#include "mesh/unit_model_builder.h"
#include "mesh/creature_model.h"
#include "mesh/human_body.h"
#include "mesh/unit_sculpt_mesher.h"
#include "mesh/unit_sculpt_more.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <queue>
#include <unordered_map>

#include <godot_cpp/classes/resource_loader.hpp>
#include <godot_cpp/classes/shader.hpp>
#include <godot_cpp/variant/array.hpp>
#include <godot_cpp/variant/basis.hpp>
#include <godot_cpp/variant/color.hpp>
#include <godot_cpp/variant/dictionary.hpp>
#include <godot_cpp/variant/packed_byte_array.hpp>
#include <godot_cpp/variant/packed_color_array.hpp>
#include <godot_cpp/variant/packed_int32_array.hpp>
#include <godot_cpp/variant/packed_vector3_array.hpp>
#include <godot_cpp/variant/typed_array.hpp>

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

enum MatClass : uint8_t {
    MAT_SUIT = 0,   // A: Blue ramp (diving suit)
    MAT_TRIM = 1,   // B: Teal-green ramp (aquanaut trim / aquatoid skin)
    MAT_CLAW = 2,   // C: Pale ramp (claws, teeth, spine fin); on the aquanaut the helmet glass
    MAT_ORANGE = 3  // D: Orange (glowing visor / eyes)
};

static inline float srgb_to_linear(float c) {
    return (c <= 0.04045f) ? (c / 12.92f) : std::pow((c + 0.055f) / 1.055f, 2.4f);
}

static inline float linear_to_srgb(float c) {
    c = std::clamp(c, 0.0f, 1.0f);
    return (c <= 0.0031308f) ? (c * 12.92f) : (1.055f * std::pow(c, 1.0f / 2.4f) - 0.055f);
}

static MatClass classify_material(const RGBA8 &c) {
    const float r = c.r / 255.0f;
    const float g = c.g / 255.0f;
    const float b = c.b / 255.0f;
    const float mx = std::max({r, g, b});
    const float mn = std::min({r, g, b});
    const float d = mx - mn;
    const float sat = (mx > 1e-4f) ? (d / mx) : 0.0f;

    float hue = 0.0f;
    if (d > 1e-4f) {
        if (mx == r)      hue = 60.0f * std::fmod(((g - b) / d), 6.0f);
        else if (mx == g) hue = 60.0f * (((b - r) / d) + 2.0f);
        else              hue = 60.0f * (((r - g) / d) + 4.0f);
        if (hue < 0.0f) hue += 360.0f;
    }

    // D: Orange (visor / eyes) — e.g. (207,131,0), (247,91,0)
    if (sat > 0.45f && mx > 0.35f && (hue <= 48.0f || hue >= 345.0f)) {
        return MAT_ORANGE;
    }
    // C: Pale ramp (claws, teeth, spine fin) — e.g. (255,255,199), (171,195,179)
    if (mx > 0.55f && sat < 0.30f) {
        return MAT_CLAW;
    }
    // B: Teal-green ramp (trim / aquatoid skin): unlike the suit ramp it always has some red
    if (c.r > 2) return MAT_TRIM;
    // A: Blue ramp (diving suit) — e.g. (0,170,197), (1,116,156), (1,86,149)
    return MAT_SUIT;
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

    // 1. Sort the views into fully drawn ones (>= 70% of max pixel count) and partly hidden ones.
    // Straight from the front or the back (3 and 7) a limb hangs beside the body: nothing hides it.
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
        const bool beside = vd.dir == 3 || vd.dir == 7;
        if (vd.opaque_count >= min_px || (cover && beside && vd.opaque_count > 0)) {
            views.push_back(std::move(vd));
        } else if (cover) {
            // One pixel of slack, because these views cannot be aligned.
            const auto seen = vd.opaque;
            for (int i = 0; i < SPR_PIX; ++i) {
                if (!seen[i] && (*cover)[vd.dir].pixels[i].a == 0) continue;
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
        float best_plain_dot = -2.0f;
        RGBA8 best_plain{0, 0, 0, 0};
        bool front_sees = false, front_orange = false;
        RGBA8 front_col{0, 0, 0, 0};

        for (int k = 0; k < nv; ++k) {
            const int iu = static_cast<int>(std::floor(c.u0[k] + views[k].du));
            const int iv = static_cast<int>(std::floor(c.v0[k] + views[k].dv));
            if (iu < 0 || iu >= SPR_W || iv < 0 || iv >= SPR_H) continue;
            const int p = iv * SPR_W + iu;
            if (c.depth[k] >= zbuf[k][p] - 0.75f) {
                // Lean toward the straight front and back pictures: fewer seams across faces and chests.
                const float d = n.dot(views[k].cam_dir) + ((views[k].dir == 3 || views[k].dir == 7) ? 0.12f : 0.0f);
                if (d > best_dot) {
                    best_dot = d;
                    best_k = k;
                    best_col = views[k].sprite->pixels[p];
                }
                const RGBA8 &seen = views[k].sprite->pixels[p];
                const bool orange = seen.a > 0 && classify_material(seen) == MAT_ORANGE;
                if (views[k].dir == 3 && d > 0.3f) {
                    front_sees = true;
                    front_orange = orange;
                    front_col = seen;
                }
                if (!orange && seen.a > 0 && d > best_plain_dot) {
                    best_plain_dot = d;
                    best_plain = seen;
                }
            }
        }

        // The views are only aligned to about a pixel, so an eye can land in two places. Where the
        // front picture sees the spot, it alone decides what glows.
        if (front_sees && front_orange) {
            best_col = front_col;
        } else if (front_sees && best_plain.a > 0 && best_col.a > 0 && classify_material(best_col) == MAT_ORANGE) {
            best_col = best_plain;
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

struct SmoothField {
    std::vector<float> density; // NS * NF * NZ
    std::vector<float> smooth;     // rounder copy, for surface directions
    std::vector<float> wide;       // very blurred copy: how buried a place is
    float iso = 0.5f;
    std::vector<uint8_t> mat;      // MatClass per cell, NO_MATERIAL where there is no colour
    std::vector<Vector3> linear;   // colour per cell in linear light
    float class_luma[4] = {0.25f, 0.25f, 0.25f, 0.25f};
};

constexpr uint8_t NO_MATERIAL = 255;

static std::vector<float> gaussian_blur(const std::vector<float> &src, float sigma) {
    const int radius = static_cast<int>(std::ceil(sigma * 2.5f));
    std::vector<float> k(radius + 1);
    float sum = 0.0f;
    for (int i = 0; i <= radius; ++i) {
        k[i] = std::exp(-0.5f * i * i / (sigma * sigma));
        sum += i ? 2.0f * k[i] : k[i];
    }
    for (float &w : k) w /= sum;

    std::vector<float> in = src, out(src.size());
    const int dims[3] = {NS, NF, NZ};
    const int strides[3] = {1, NS, NS * NF};
    for (int axis = 0; axis < 3; ++axis) {
        for (int i = 0; i < static_cast<int>(in.size()); ++i) {
            const int at = (i / strides[axis]) % dims[axis];
            float acc = in[i] * k[0];
            for (int d = 1; d <= radius; ++d) {
                if (at - d >= 0) acc += in[i - d * strides[axis]] * k[d];
                if (at + d < dims[axis]) acc += in[i + d * strides[axis]] * k[d];
            }
            out[i] = acc;
        }
        std::swap(in, out);
    }
    return in;
}

// A straight round bar between two points, in cells (s, f, z).
struct Rod {
    Vector3 from, to;
    float radius;
};

static void add_rod(std::vector<float> &density, const Rod &r) {
    const Vector3 axis = r.to - r.from;
    const float len2 = std::max(axis.length_squared(), 1e-6f);
    for (int i = 0; i < NS * NF * NZ; ++i) {
        const Vector3 p(i % NS, (i / NS) % NF, i / (NS * NF));
        const float t = std::clamp((p - r.from).dot(axis) / len2, 0.0f, 1.0f);
        const float inside = r.radius - p.distance_to(r.from + axis * t);
        if (inside > -2.0f) density[i] = std::max(density[i], std::clamp(0.5f + 0.3f * inside, 0.0f, 1.0f));
    }
}

// The bar from inside the chest to the top of an arm: the arm pictures hold the shoulders, so the
// carved torso has none.
static Rod shoulder_rod(const CarvedPart &arm, const CarvedPart &body) {
    int hi = -1;
    for (int i = 0; i < NS * NF * NZ; ++i) if (arm.solid[i]) hi = i / (NS * NF);
    Vector3 sum;
    float n = 0.0f, ss = 0.0f;
    for (int i = std::max(0, (hi - 5) * NS * NF); i < NS * NF * NZ; ++i) {
        if (!arm.solid[i]) continue;
        sum += Vector3(i % NS, (i / NS) % NF, i / (NS * NF));
        ss += float((i % NS) * (i % NS));
        n += 1.0f;
    }
    // A little thinner than the arm, so that the joint stays inside it.
    const float spread = n > 0.0f ? std::sqrt(std::max(0.0f, ss / n - (sum.x / n) * (sum.x / n))) : 0.0f;
    const float radius = std::clamp(1.6f * spread, 1.2f, 2.2f);
    const Vector3 end = (n > 0.0f ? sum / n : Vector3(NS / 2, NF / 2, 0)) + (arm.shift - body.shift) / CELL_STEP;
    const float mid = (NS - 1) * 0.5f;
    return {Vector3(mid + (end.x - mid) * 0.35f, end.y, end.z + 1.5f), Vector3(mid + (end.x - mid) * 0.92f, end.y, end.z), radius};
}

// An antenna is one pixel wide, too thin to carve: read it from the front (3) and side (1) pictures.
static bool find_antenna(const std::vector<Sprite32x40> &body_pics, const Vector3 &shift, Rod &out) {
    auto top_run = [&](int dir, int row, int &x0) {
        int n = 0;
        for (int x = 0; x < SPR_W; ++x) {
            if (body_pics[dir].pixels[row * SPR_W + x].a == 0) {
                if (n) break;
                continue;
            }
            if (!n++) x0 = x;
        }
        return n;
    };
    int front_row = 0, side_row = 0, fx = 0, sx = 0;
    while (front_row < SPR_H - 4 && top_run(3, front_row, fx) == 0) ++front_row;
    while (side_row < SPR_H - 4 && top_run(1, side_row, sx) == 0) ++side_row;
    const Sprite32x40 &front = body_pics[3];
    int rows = 0;
    // How far down is it a single column with nothing beside it on the outer side?
    const int outer = fx >= 16 ? 1 : -1;
    while (front_row + rows < SPR_H && fx + outer >= 0 && fx + outer < SPR_W &&
           front.pixels[(front_row + rows) * SPR_W + fx].a > 0 &&
           front.pixels[(front_row + rows) * SPR_W + fx + outer].a == 0) ++rows;
    if (top_run(3, front_row, fx) != 1 || rows < 4 || std::abs(fx - 16) < 3) return false;
    // Front: u = 16 - sqrt(2) s, v = 32 + f / sqrt(2) - z. Side: u = 16 + sqrt(2) f.
    const float s = -(fx + 0.5f - 16.0f) / 1.41421f, f = (sx + 0.5f - 16.0f) / 1.41421f;
    const float z_top = 32.0f + f / 1.41421f - front_row;
    auto cell = [&](float z) {
        return Vector3((s - shift.x - S_MIN) / CELL_STEP - 0.5f, (f - shift.y - F_MIN) / CELL_STEP - 0.5f,
                       (z - shift.z - Z_MIN) / CELL_STEP - 0.5f);
    };
    out = {cell(z_top - rows), cell(z_top), 0.75f};
    return true;
}

// Carving leaves thin limbs frayed. This lays a smooth tube along the limb instead: an ellipse at
// every height with the centre and spread of the carved cells there, evened out along the limb.
// Only cells with s_lo <= s < s_hi and z < z_hi count. A foot keeps its flat sole and its length.
static void add_limb_tube(std::vector<float> &density, const CarvedPart &part, int s_lo, int s_hi, int z_hi, bool foot) {
    struct Slice { float n = 0, s = 0, f = 0, ss = 0, ff = 0; };
    std::vector<Slice> raw(NZ), even(NZ);
    int lo = NZ, hi = -1;
    for (int iz = 0; iz < z_hi; ++iz) {
        for (int iff = 0; iff < NF; ++iff) {
            for (int is = s_lo; is < s_hi; ++is) {
                if (!part.solid[grid_index(is, iff, iz)]) continue;
                Slice &r = raw[iz];
                r.n += 1; r.s += is; r.f += iff; r.ss += float(is * is); r.ff += float(iff * iff);
                lo = std::min(lo, iz);
                hi = iz;
            }
        }
    }
    if (hi < 0) return;
    for (int iz = lo; iz <= hi; ++iz) {
        for (int d = -5; d <= 5; ++d) {
            const int z = iz + d;
            if (z < lo || z > hi || raw[z].n == 0) continue;
            // Every height counts the same, however many cells it has.
            const float sigma = (foot && iz < lo + 6) ? 0.7f : 1.6f;
            const float w = std::exp(-0.5f * d * d / (sigma * sigma)) / raw[z].n;
            Slice &e = even[iz];
            e.n += w * raw[z].n; e.s += w * raw[z].s; e.f += w * raw[z].f;
            e.ss += w * raw[z].ss; e.ff += w * raw[z].ff;
        }
    }
    for (int iz = lo; iz <= hi; ++iz) {
        const Slice &e = even[iz];
        if (e.n <= 0) continue;
        const float cs = e.s / e.n, cf = e.f / e.n;
        // A filled ellipse spreads by half its radius.
        float a = std::clamp(2.0f * std::sqrt(std::max(0.0f, e.ss / e.n - cs * cs)), 1.5f, 7.0f);
        float b = std::clamp(2.0f * std::sqrt(std::max(0.0f, e.ff / e.n - cf * cf)), 1.5f, 7.0f);
        const float end = std::min(1.0f, (std::min(foot ? hi : iz - lo, hi - iz) + 1.0f) / 3.0f); // round tips
        const float tip = std::sqrt(1.0f - (1.0f - end) * (1.0f - end));
        a *= tip;
        b *= tip;
        for (int iff = 0; iff < NF; ++iff) {
            for (int is = s_lo; is < s_hi; ++is) {
                const float x = (is - cs) / a, y = (iff - cf) / b;
                const float inside = (1.0f - std::sqrt(x * x + y * y)) * std::min(a, b); // in cells
                float &d = density[grid_index(is, iff, iz)];
                d = std::max(d, std::clamp(0.5f + 0.3f * inside, 0.0f, 1.0f));
            }
        }
    }
}

// `skin`: the unit wears no suit, so its blue shades are dark skin.
// `head_z`: cells from here up are the head (NZ for an arm). `waist`: below are the legs (0 for an arm).
static SmoothField build_blurred_field(const CarvedPart &part, bool skin, int head_z, int waist, const std::vector<Rod> &rods = {}) {
    constexpr int TOTAL = NS * NF * NZ;
    std::vector<float> src(TOTAL, 0.0f);
    SmoothField sf;
    sf.mat.assign(TOTAL, NO_MATERIAL);
    sf.linear.assign(TOTAL, Vector3());
    for (int i = 0; i < TOTAL; ++i) src[i] = part.solid[i] ? 1.0f : 0.0f;

    // Brightness is averaged over the whole body, so that torso and legs match where they meet.
    double luma_sum[4] = {0, 0, 0, 0};
    int luma_count[4] = {0, 0, 0, 0};
    for (int i = 0; i < TOTAL; ++i) {
        const RGBA8 &c = part.colors[i];
        if (!part.solid[i] || c.a == 0) continue;
        MatClass mc = classify_material(c);
        if (skin && mc == MAT_SUIT) mc = MAT_TRIM;
        if (!skin && mc == MAT_SUIT && i / (NS * NF) >= head_z) mc = MAT_CLAW; // the helmet's window
        const Vector3 l(srgb_to_linear(c.r / 255.0f), srgb_to_linear(c.g / 255.0f), srgb_to_linear(c.b / 255.0f));
        sf.mat[i] = mc;
        sf.linear[i] = l;
        luma_sum[mc] += 0.2126 * l.x + 0.7152 * l.y + 0.0722 * l.z;
        ++luma_count[mc];
    }
    for (int c = 0; c < 4; ++c) {
        if (luma_count[c]) sf.class_luma[c] = static_cast<float>(luma_sum[c] / luma_count[c]);
    }

    // Surfaces can lie a little outside the carved cells: let the colours reach there.
    std::vector<int> edge, next;
    for (int i = 0; i < TOTAL; ++i) if (sf.mat[i] != NO_MATERIAL) edge.push_back(i);
    for (int layer = 0; layer < 8; ++layer) {
        next.clear();
        for (int cur : edge) {
            const int at[3] = {cur % NS, (cur / NS) % NF, cur / (NS * NF)};
            const int dims[3] = {NS, NF, NZ}, strides[3] = {1, NS, NS * NF};
            for (int axis = 0; axis < 3; ++axis) {
                for (int step : {-1, 1}) {
                    if (at[axis] + step < 0 || at[axis] + step >= dims[axis]) continue;
                    const int n = cur + step * strides[axis];
                    if (sf.mat[n] != NO_MATERIAL) continue;
                    // Glowing spots and glass do not spread.
                    sf.mat[n] = (sf.mat[cur] == MAT_ORANGE || sf.mat[cur] == MAT_CLAW) ? uint8_t(MAT_TRIM) : sf.mat[cur];
                    sf.linear[n] = sf.mat[cur] == sf.mat[n] ? sf.linear[cur] : Vector3(0.05f, 0.35f, 0.32f);
                    next.push_back(n);
                }
            }
        }
        std::swap(edge, next);
    }

    // The head is blurred more, or it keeps the pointed top that carving from eight sides leaves.
    const std::vector<float> fine = gaussian_blur(src, 1.1f);
    const std::vector<float> round = gaussian_blur(src, 1.8f);
    sf.density.resize(TOTAL);
    for (int i = 0; i < TOTAL; ++i) {
        const float head = std::clamp((i / (NS * NF) - head_z + 2) / 4.0f, 0.0f, 1.0f);
        sf.density[i] = fine[i] + (round[i] - fine[i]) * head;
    }
    if (waist > 0) {
        add_limb_tube(sf.density, part, 0, NS / 2, waist, true);
        add_limb_tube(sf.density, part, NS / 2, NS, waist, true);
        for (const Rod &r : rods) add_rod(sf.density, r);
    } else {
        add_limb_tube(sf.density, part, 0, NS, NZ, false);
    }
    sf.smooth = gaussian_blur(sf.density, 0.8f);
    sf.density = gaussian_blur(sf.density, 0.5f);
    sf.wide = gaussian_blur(src, 4.0f);
    return sf;
}

// Replaces mesh_carved_part(): extracts a smooth Naive Surface Nets mesh from a pre-blurred
// SmoothField clipped to [s_lo, s_hi) x [0, NF) x [z_lo, z_hi), closing any cut planes.
static UnitPartMesh mesh_smooth_part(
    const CarvedPart &part,
    const SmoothField &field,
    int s_lo,
    int s_hi,
    int z_lo,
    int z_hi,
    int pivot_z_hi, // cells from here up overlap the next part and do not move the joint
    bool pivot_at_top,
    float top_z_inset = 0.0f
) {
    UnitPartMesh out;
    out.mesh.instantiate();

    // 1. Joint position and bounds
    double sum_s = 0.0, sum_f = 0.0;
    int count = 0;
    int min_is = s_hi, max_is = s_lo - 1;
    int min_if = NF,   max_if = -1;
    int min_iz = z_hi, max_iz = z_lo - 1;
    int pivot_max_iz = z_lo - 1;

    for (int iz = z_lo; iz < z_hi; ++iz) {
        for (int iff = 0; iff < NF; ++iff) {
            for (int is = s_lo; is < s_hi; ++is) {
                const int idx = grid_index(is, iff, iz);
                if (!part.solid[idx]) continue;

                if (iz < pivot_z_hi) {
                    sum_s += S_MIN + (is + 0.5) * CELL_STEP;
                    sum_f += F_MIN + (iff + 0.5) * CELL_STEP;
                    pivot_max_iz = iz;
                    ++count;
                }
                min_is = std::min(min_is, is); max_is = std::max(max_is, is);
                min_if = std::min(min_if, iff); max_if = std::max(max_if, iff);
                min_iz = std::min(min_iz, iz); max_iz = std::max(max_iz, iz);
            }
        }
    }
    if (count == 0) return out;

    const float piv_s = static_cast<float>(sum_s / count);
    const float piv_f = static_cast<float>(sum_f / count);
    const float piv_z = pivot_at_top
        ? (Z_MIN + (pivot_max_iz + 1) * CELL_STEP - top_z_inset)
        : (Z_MIN + min_iz * CELL_STEP);
    out.pivot = Vector3(piv_s * SCALE_SF, piv_z * SCALE_Z, -piv_f * SCALE_SF);

    // 2. Trilinear density sampler clipped to [s_lo, s_hi) and [z_lo, z_hi) to close cuts
    // (normals use the uncut, rounder body, or cuts and cell steps would show as creases).
    auto raw_density = [&](int is, int iff, int iz, bool cut) -> float {
        if (is < 0 || is >= NS || iff < 0 || iff >= NF || iz < 0 || iz >= NZ) return 0.0f;
        if (cut && (is < s_lo || is >= s_hi || iz < z_lo || iz >= z_hi)) return 0.0f;
        return (cut ? field.density : field.smooth)[grid_index(is, iff, iz)];
    };

    auto sample_density = [&](float fs, float ff, float fz, bool cut = false) -> float {
        // Cell centers sit at (i + 0.5)
        const float cs = fs - 0.5f;
        const float cf = ff - 0.5f;
        const float cz = fz - 0.5f;
        const int s0 = static_cast<int>(std::floor(cs));
        const int f0 = static_cast<int>(std::floor(cf));
        const int z0 = static_cast<int>(std::floor(cz));
        const float ts = cs - s0, tf = cf - f0, tz = cz - z0;

        float acc = 0.0f;
        for (int dz = 0; dz <= 1; ++dz) {
            const float wz = dz ? tz : (1.0f - tz);
            for (int df = 0; df <= 1; ++df) {
                const float wf = df ? tf : (1.0f - tf);
                for (int ds = 0; ds <= 1; ++ds) {
                    const float ws = ds ? ts : (1.0f - ts);
                    acc += raw_density(s0 + ds, f0 + df, z0 + dz, cut) * (ws * wf * wz);
                }
            }
        }
        return acc;
    };

    // 3. Build 2x fine lattice in right-handed (gx -> s, gy -> z, gz -> -f) over tight bounding box
    const int bx0 = std::max(0, (min_is - 2) * 2);
    const int bx1 = std::min(NS * 2, (max_is + 3) * 2);
    const int by0 = std::max(0, (min_iz - 2) * 2);
    const int by1 = std::min(NZ * 2, (max_iz + 3) * 2);
    const int bz0 = std::max(0, ((NF - 1 - max_if) - 2) * 2);
    const int bz1 = std::min(NF * 2, ((NF - 1 - min_if) + 3) * 2);

    const int nx = bx1 - bx0 + 1;
    const int ny = by1 - by0 + 1;
    const int nz = bz1 - bz0 + 1;

    std::vector<float> lat(static_cast<size_t>(nx) * ny * nz, 0.0f);
    auto lat_idx = [&](int x, int y, int z) -> size_t {
        return (static_cast<size_t>(z) * ny + y) * nx + x;
    };

    for (int z = 0; z < nz; ++z) {
        const float ff = static_cast<float>(NF) - 0.5f * static_cast<float>(bz0 + z);
        for (int y = 0; y < ny; ++y) {
            const float fz = 0.5f * static_cast<float>(by0 + y);
            for (int x = 0; x < nx; ++x) {
                const float fs = 0.5f * static_cast<float>(bx0 + x);
                lat[lat_idx(x, y, z)] = sample_density(fs, ff, fz, true);
            }
        }
    }

    // 4. Naive Surface Nets: place one shared vertex per sign-changing dual cell
    const int cx_n = nx - 1, cy_n = ny - 1, cz_n = nz - 1;
    std::vector<int32_t> cell_vert(static_cast<size_t>(cx_n) * cy_n * cz_n, -1);
    auto cell_idx = [&](int x, int y, int z) -> size_t {
        return (static_cast<size_t>(z) * cy_n + y) * cx_n + x;
    };

    PackedVector3Array vertices;
    PackedVector3Array normals;
    PackedColorArray colors;
    PackedByteArray custom0; // RGBA8 unorm material class weights
    PackedInt32Array indices;

    constexpr int EDGE_CORNERS[12][2] = {
        {0,1},{2,3},{4,5},{6,7},
        {0,2},{1,3},{4,6},{5,7},
        {0,4},{1,5},{2,6},{3,7}
    };

    const float iso = field.iso;
    const float inv_scale_sf = 1.0f / (CELL_STEP * SCALE_SF);
    const float inv_scale_z  = 1.0f / (CELL_STEP * SCALE_Z);

    for (int z = 0; z < cz_n; ++z) {
        for (int y = 0; y < cy_n; ++y) {
            for (int x = 0; x < cx_n; ++x) {
                float val[8];
                int mask = 0;
                for (int c = 0; c < 8; ++c) {
                    const int dx = c & 1, dy = (c >> 1) & 1, dz = (c >> 2) & 1;
                    val[c] = lat[lat_idx(x + dx, y + dy, z + dz)];
                    if (val[c] >= iso) mask |= (1 << c);
                }
                if (mask == 0 || mask == 255) continue;

                Vector3 avg(0, 0, 0);
                int ecount = 0;
                for (int e = 0; e < 12; ++e) {
                    const int c0 = EDGE_CORNERS[e][0], c1 = EDGE_CORNERS[e][1];
                    if (((mask >> c0) & 1) == ((mask >> c1) & 1)) continue;
                    const float denom = val[c1] - val[c0];
                    const float t = (std::abs(denom) > 1e-6f) ? std::clamp((iso - val[c0]) / denom, 0.0f, 1.0f) : 0.5f;
                    const Vector3 p0(static_cast<float>(c0 & 1), static_cast<float>((c0 >> 1) & 1), static_cast<float>((c0 >> 2) & 1));
                    const Vector3 p1(static_cast<float>(c1 & 1), static_cast<float>((c1 >> 1) & 1), static_cast<float>((c1 >> 2) & 1));
                    avg += p0.lerp(p1, t);
                    ++ecount;
                }
                avg /= static_cast<float>(ecount);

                // Fractional cell coordinates in (s, f, z)
                const float fs = 0.5f * (static_cast<float>(bx0 + x) + avg.x);
                const float fz = 0.5f * (static_cast<float>(by0 + y) + avg.y);
                const float ff = static_cast<float>(NF) - 0.5f * (static_cast<float>(bz0 + z) + avg.z);

                // Local position relative to part pivot
                const Vector3 vpos(
                    (S_MIN + fs * CELL_STEP) * SCALE_SF - out.pivot.x,
                    (Z_MIN + fz * CELL_STEP) * SCALE_Z  - out.pivot.y,
                    -(F_MIN + ff * CELL_STEP) * SCALE_SF - out.pivot.z
                );

                // Smooth outward normal from density gradient, corrected for unequal scale
                constexpr float EPS = 0.75f;
                const float ds = (sample_density(fs + EPS, ff, fz) - sample_density(fs - EPS, ff, fz)) * inv_scale_sf;
                const float dz = (sample_density(fs, ff, fz + EPS) - sample_density(fs, ff, fz - EPS)) * inv_scale_z;
                const float df = (sample_density(fs, ff + EPS, fz) - sample_density(fs, ff - EPS, fz)) * inv_scale_sf;
                Vector3 n(-ds, -dz, df); // Z = -f, so -d(rho)/dZ = +d(rho)/df
                if (n.length_squared() > 1e-10f) n = n.normalized();
                else n = Vector3(0, 1, 0);

                // Material class weights & de-shaded linear color from nearby exposed cells
                float class_w[4] = {0, 0, 0, 0};
                Vector3 class_rgb[4] = {Vector3(), Vector3(), Vector3(), Vector3()};

                const int cs0 = std::max(0, static_cast<int>(std::floor(fs)) - 2);
                const int cs1 = std::min(NS - 1, static_cast<int>(std::floor(fs)) + 2);
                const int cf0 = std::max(0, static_cast<int>(std::floor(ff)) - 2);
                const int cf1 = std::min(NF - 1, static_cast<int>(std::floor(ff)) + 2);
                const int cz0 = std::max(0, static_cast<int>(std::floor(fz)) - 2);
                const int cz1 = std::min(NZ - 1, static_cast<int>(std::floor(fz)) + 2);

                for (int kz = cz0; kz <= cz1; ++kz) {
                    const float dzc = (kz + 0.5f) - fz;
                    for (int kf = cf0; kf <= cf1; ++kf) {
                        const float dfc = (kf + 0.5f) - ff;
                        for (int ks = cs0; ks <= cs1; ++ks) {
                            const int idx = grid_index(ks, kf, kz);
                            const uint8_t mc = field.mat[idx];
                            if (mc == NO_MATERIAL) continue;
                            const float dsc = (ks + 0.5f) - fs;
                            const float w = std::exp(-1.0f * (dsc * dsc + dfc * dfc + dzc * dzc));
                            class_w[mc] += w;
                            class_rgb[mc] += field.linear[idx] * w;
                        }
                    }
                }

                // Small bright details would drown in the average.
                class_w[MAT_ORANGE] *= 1.5f;
                class_rgb[MAT_ORANGE] *= 1.5f;
                class_w[MAT_CLAW] *= 2.4f;
                class_rgb[MAT_CLAW] *= 2.4f;

                // Average within a material, then mix materials over a short border.
                Vector3 lin_col;
                float total_w = 0.0f;
                for (int c = 0; c < 4; ++c) {
                    if (class_w[c] <= 1e-6f) continue;
                    Vector3 col = class_rgb[c] / class_w[c];
                    // Pull brightness toward the material's average so real lighting does the shading
                    const float luma = 0.2126f * col.x + 0.7152f * col.y + 0.0722f * col.z;
                    if (luma > 1e-4f) col *= (luma + 0.2f * (field.class_luma[c] - luma)) / luma;
                    class_w[c] = std::pow(class_w[c], 4.0f);
                    lin_col += col * class_w[c];
                    total_w += class_w[c];
                }
                lin_col = total_w > 0.0f ? lin_col / total_w : Vector3(0.1f, 0.2f, 0.25f);

                // How open the surroundings are: folds, armpits and the crotch get less ambient light.
                const int oi = grid_index(
                    std::clamp(static_cast<int>(fs), 0, NS - 1),
                    std::clamp(static_cast<int>(ff), 0, NF - 1),
                    std::clamp(static_cast<int>(fz), 0, NZ - 1));
                const float open = std::clamp(1.25f - 1.1f * field.wide[oi], 0.25f, 1.0f);

                const int32_t vid = static_cast<int32_t>(vertices.size());
                cell_vert[cell_idx(x, y, z)] = vid;
                vertices.push_back(vpos);
                normals.push_back(n);
                colors.push_back(Color(
                    linear_to_srgb(lin_col.x),
                    linear_to_srgb(lin_col.y),
                    linear_to_srgb(lin_col.z),
                    open
                ));

                const float inv_tw = (total_w > 1e-6f) ? (255.0f / total_w) : 0.0f;
                for (int c = 0; c < 4; ++c) {
                    const uint8_t b = (total_w > 1e-6f)
                        ? static_cast<uint8_t>(std::clamp(std::lround(class_w[c] * inv_tw), 0L, 255L))
                        : static_cast<uint8_t>(c == 0 ? 255 : 0);
                    custom0.push_back(b);
                }
            }
        }
    }

    // 5. Emit clockwise quads for every interior sign-changing lattice edge
    auto emit_quad = [&](int32_t a, int32_t b, int32_t c, int32_t d, bool flip) {
        if (a < 0 || b < 0 || c < 0 || d < 0) return;
        if (!flip) {
            indices.push_back(a); indices.push_back(b); indices.push_back(c);
            indices.push_back(a); indices.push_back(c); indices.push_back(d);
        } else {
            indices.push_back(a); indices.push_back(d); indices.push_back(c);
            indices.push_back(a); indices.push_back(c); indices.push_back(b);
        }
    };

    for (int z = 1; z < cz_n; ++z) {
        for (int y = 1; y < cy_n; ++y) {
            for (int x = 1; x < cx_n; ++x) {
                const bool s0 = lat[lat_idx(x, y, z)] >= iso;

                // +X edge
                if (x + 1 < nx) {
                    const bool sx = lat[lat_idx(x + 1, y, z)] >= iso;
                    if (s0 != sx) {
                        emit_quad(
                            cell_vert[cell_idx(x, y - 1, z - 1)],
                            cell_vert[cell_idx(x, y - 1, z    )],
                            cell_vert[cell_idx(x, y,     z    )],
                            cell_vert[cell_idx(x, y,     z - 1)],
                            !s0 // s0 inside -> normal +X (CW: c0,c3,c2,c1)
                        );
                    }
                }
                // +Y edge
                if (y + 1 < ny) {
                    const bool sy = lat[lat_idx(x, y + 1, z)] >= iso;
                    if (s0 != sy) {
                        emit_quad(
                            cell_vert[cell_idx(x - 1, y, z - 1)],
                            cell_vert[cell_idx(x,     y, z - 1)],
                            cell_vert[cell_idx(x,     y, z    )],
                            cell_vert[cell_idx(x - 1, y, z    )],
                            !s0 // s0 inside -> normal +Y (CW: c0,c1,c2,c3)
                        );
                    }
                }
                // +Z edge
                if (z + 1 < nz) {
                    const bool sz = lat[lat_idx(x, y, z + 1)] >= iso;
                    if (s0 != sz) {
                        emit_quad(
                            cell_vert[cell_idx(x - 1, y - 1, z)],
                            cell_vert[cell_idx(x - 1, y,     z)],
                            cell_vert[cell_idx(x,     y,     z)],
                            cell_vert[cell_idx(x,     y - 1, z)],
                            !s0 // s0 inside -> normal +Z (CW: c0,c3,c2,c1)
                        );
                    }
                }
            }
        }
    }

    if (!vertices.is_empty()) {
        Array arrays;
        arrays.resize(Mesh::ARRAY_MAX);
        arrays[Mesh::ARRAY_VERTEX]  = vertices;
        arrays[Mesh::ARRAY_NORMAL]  = normals;
        arrays[Mesh::ARRAY_COLOR]   = colors;
        arrays[Mesh::ARRAY_CUSTOM0] = custom0;
        arrays[Mesh::ARRAY_INDEX]   = indices;
        const uint64_t flags = static_cast<uint64_t>(Mesh::ARRAY_CUSTOM_RGBA8_UNORM)
                               << Mesh::ARRAY_FORMAT_CUSTOM0_SHIFT;
        out.mesh->add_surface_from_arrays(Mesh::PRIMITIVE_TRIANGLES, arrays, TypedArray<Array>(), Dictionary(), flags);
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
    CarvedPart body_p = carve_part(body_pics);
    if (mirror_arms) {
        // This body is the same on both sides; carving only ever takes away too much.
        const CarvedPart other = mirror_part_s(body_p);
        for (size_t i = 0; i < body_p.solid.size(); ++i) {
            if (body_p.solid[i] || !other.solid[i]) continue;
            body_p.solid[i] = 1;
            body_p.colors[i] = other.colors[i];
        }
        int eye[2] = {0, 0};
        for (int i = 0; i < NS * NF * NZ; ++i) {
            if (body_p.colors[i].a > 0 && classify_material(body_p.colors[i]) == MAT_ORANGE) ++eye[i % NS >= NS / 2];
        }
        const bool from_right = eye[1] >= eye[0];
        for (int i = 0; i < NS * NF * NZ; ++i) {
            const int is = i % NS;
            if ((is >= NS / 2) != from_right) body_p.colors[i] = body_p.colors[i - is + NS - 1 - is];
        }
    }
    int body_lo = NZ, body_hi = 0;
    for (int i = 0; i < NS * NF * NZ; ++i) {
        if (!body_p.solid[i]) continue;
        body_lo = std::min(body_lo, i / (NS * NF));
        body_hi = std::max(body_hi, i / (NS * NF) + 1);
    }
    const int head_z = body_lo + static_cast<int>((body_hi - body_lo) * 0.72f);

    CarvedPart r_arm_p = carve_part(pictures(8), mirror_arms ? &body_pics : nullptr);
    if (mirror_arms) {
        // Behind the body the arm is only known to be hidden: leave out what is inside the body.
        for (size_t i = 0; i < r_arm_p.solid.size(); ++i) {
            if (body_p.solid[i]) r_arm_p.solid[i] = 0;
        }
        keep_largest_piece(r_arm_p);
    }
    const CarvedPart l_arm_p = mirror_arms ? mirror_part_s(r_arm_p) : carve_part(pictures(0));

    std::vector<Rod> rods = {shoulder_rod(l_arm_p, body_p), shoulder_rod(r_arm_p, body_p)};
    Rod antenna;
    if (find_antenna(body_pics, body_p.shift, antenna)) rods.push_back(antenna);
    const SmoothField body_f = build_blurred_field(body_p, mirror_arms, head_z, waist, rods);
    const SmoothField l_arm_f = build_blurred_field(l_arm_p, mirror_arms, NZ, 0);
    const SmoothField r_arm_f = build_blurred_field(r_arm_p, mirror_arms, NZ, 0);
    const int leg_top = std::min(NZ, waist + 2); // reach into the torso, so that no gap opens in a stride

    model.torso     = mesh_smooth_part(body_p, body_f, 0, NS, waist, NZ, NZ, false);
    model.left_leg  = mesh_smooth_part(body_p, body_f, 0, NS / 2 + 1, 0, leg_top, waist, true, 0.5f);
    model.right_leg = mesh_smooth_part(body_p, body_f, NS / 2 - 1, NS, 0, leg_top, waist, true, 0.5f);
    model.left_arm  = mesh_smooth_part(l_arm_p, l_arm_f, 0, NS, 0, NZ, NZ, true, 1.0f);
    model.right_arm = mesh_smooth_part(r_arm_p, r_arm_f, 0, NS, 0, NZ, NZ, true, 1.0f);

    model.material.instantiate();
    model.material->set_shader(ResourceLoader::get_singleton()->load("res://shaders/unit.gdshader"));
    model.material->set_shader_parameter("is_aquatoid", mirror_arms);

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

// Hand-measured sculptures replace the carved shapes for the units that have one.
static UnitModel build_sculpted_model(UnitKind kind) {
    UnitModel model;
    // Units on 2 x 2 tiles are seen from further away.
    const bool large = kind == UnitKind::Hallucinoid || kind == UnitKind::Triscene || kind == UnitKind::Xarquid || kind == UnitKind::Coelacanth;
    const bool shell = kind == UnitKind::BioDrone || kind == UnitKind::Hallucinoid;
    auto near = build_all_sculpt_meshes(kind, large ? 0.018f : 0.010f);
    auto far = build_all_sculpt_meshes(kind, large ? 0.050f : 0.030f);
    UnitPartMesh *parts[7] = {&model.torso, &model.left_arm, &model.right_arm, &model.left_leg, &model.right_leg,
        shell ? &model.shell : &model.left_forearm, &model.right_forearm};
    for (int i = 0; i < 7; ++i) {
        const Vector3 p = sculpt_pivot(kind, static_cast<UnitPart>(i));
        *parts[i] = {near[i], far[i], Vector3(p.x, p.y, -p.z)};
    }
    const bool person = kind == UnitKind::Civilian || kind == UnitKind::Sailor || kind == UnitKind::Zombie || kind == UnitKind::Passenger
        || kind == UnitKind::Tourist || kind == UnitKind::Scientist || kind == UnitKind::ScientistF;
    const bool scientist = kind == UnitKind::Scientist || kind == UnitKind::ScientistF;
    if (person) {
        // A sculpted human never looked right: these are a ready-made body, skinned to the parts.
        const HumanStyle style = kind == UnitKind::Sailor ? HumanStyle::Sailor
            : kind == UnitKind::Zombie ? HumanStyle::Zombie
            : kind == UnitKind::Passenger ? HumanStyle::Passenger
            : kind == UnitKind::Tourist ? HumanStyle::Tourist
            : kind == UnitKind::Scientist ? HumanStyle::Scientist
            : kind == UnitKind::ScientistF ? HumanStyle::ScientistF : HumanStyle::Civilian;
        Vector3 far_joints[3];
        model.skinned = build_human_body(true, style, model.skin_joint);
        model.skinned_far = build_human_body(false, style, far_joints);
        model.skin = human_body_skin({model.torso.pivot, model.left_arm.pivot, model.right_arm.pivot,
            model.left_forearm.pivot, model.right_forearm.pivot, model.left_leg.pivot, model.right_leg.pivot,
            model.skin_joint[0], model.skin_joint[1], model.skin_joint[2]});
    }
    model.right_palm = Vector3(0.655f, 1.09f, -0.13f); // the aquanaut's
    model.hold = Vector3(0.28f, 1.53f, -0.36f);
    const AABB body = sculpt_bounds(kind, UnitPart::Torso);
    model.height = 2.75f;
    model.back_depth = -body.position.z - 0.05f;
    if (model.skinned.is_valid()) model.back_depth = model.skinned->get_aabb().get_end().z - 0.05f; // the parts are empty
    model.material.instantiate();
    model.material->set_shader(ResourceLoader::get_singleton()->load("res://shaders/unit_sculpt.gdshader"));
    if (const UnitShape *sh = shape_of(kind)) {
        model.right_palm = Vector3(sh->palm.x, sh->palm.y, -sh->palm.z);
        model.hold = Vector3(sh->hold.x, sh->hold.y, -sh->hold.z);
        model.height = sh->height;
        const std::pair<const char *, Vector3> colours[] = {
            {"col_cloth", sh->cloth}, {"col_hard", sh->hard}, {"col_rubber", sh->rubber}, {"col_metal", sh->metal},
            {"col_glass", sh->glass}, {"col_lamp", sh->lamp}, {"col_skin", sh->skin}, {"col_skin_dark", sh->skin_dark},
            {"col_darkskin", sh->darkskin}, {"col_claw", sh->claw}};
        for (const auto &[name, colour] : colours) model.material->set_shader_parameter(name, colour);
        model.material->set_shader_parameter("skin_scales", sh->skin_scales);
        model.material->set_shader_parameter("metal_wear", 0.0f);
        if (person) {
            const bool zombie = kind == UnitKind::Zombie;
            model.material->set_shader_parameter("people_style", zombie ? 2 : 1);
            model.material->set_shader_parameter("skinned_body", true);
            model.material->set_shader_parameter("sailor_collar", kind == UnitKind::Sailor);
            model.material->set_shader_parameter("swimwear", kind == UnitKind::Passenger);
            model.material->set_shader_parameter("beach_shorts", kind == UnitKind::Tourist);
            model.material->set_shader_parameter("wetness", zombie ? 0.28f : 0.2f); // dry people, a damp corpse
            model.material->set_shader_parameter("rim_strength", 0.10f);
            if (scientist) {
                model.material->set_shader_parameter("lab_coat", true);
                model.material->set_shader_parameter("coat_tie", kind == UnitKind::Scientist);
                model.material->set_shader_parameter("coat_cuff", LAB_COAT_CUFF / human_rest_scale(kind == UnitKind::ScientistF)); // in rest space
                model.material->set_shader_parameter("has_glasses", true);
                model.material->set_shader_parameter("wetness", 0.12f);
                const float *neck = kind == UnitKind::ScientistF ? COAT_NECK_F : COAT_NECK_M;
                model.material->set_shader_parameter("coat_neck", Vector4(neck[0], neck[1], neck[2], neck[3]));
                model.material->set_shader_parameter("coat_neck_top", neck[4]);
                model.material->set_shader_parameter("coat_rest_scale", human_rest_scale(kind == UnitKind::ScientistF));
            }
        }
        if (kind == UnitKind::Aquatoid) model.material->set_shader_parameter("wetness", 0.35f); // damp, not plastic
        if (shell) {
            model.shell_material.instantiate();
            model.shell_material->set_shader(ResourceLoader::get_singleton()->load("res://shaders/unit_shell.gdshader"));
            model.shell_material->set_shader_parameter("tint", sh->glass);
        }
        if (kind == UnitKind::Triscene) model.back_depth = body.size.x * 0.5f; // it falls on its side
    }
    const bool two_legs = !large && kind != UnitKind::Tentaculat && kind != UnitKind::BioDrone;
    Tail tail; // measured on the sculptures, Godot axes
    if (kind == UnitKind::Tasoth) {
        tail.root = Vector3(0.0f, 1.08f, 0.20f);
        tail.dir = (Vector3(0.0f, 0.06f, 1.00f) - tail.root).normalized();
        tail.length = 1.32f;
        tail.radius = 0.36f;
    } else if (kind == UnitKind::Triscene) {
        tail.root = Vector3(0.0f, 1.26f, 0.86f);
        tail.dir = (Vector3(0.62f, 0.16f, 1.66f) - tail.root).normalized();
        tail.length = 1.85f;
        tail.radius = 1.0f;
    }
    // The Lobsterman's claws grow from his shell, above anything that looks like a neck.
    build_rig(model, two_legs, tail, kind != UnitKind::Lobsterman, kind == UnitKind::DeepOne ? 0.36f : 1e9f);
    model.rig.slim = model.skinned.is_valid();
    model.valid = true;
    return model;
}

static const std::unordered_map<std::string, UnitKind> SCULPTED = {
    {"TDXCOM_0", UnitKind::Aquanaut}, {"TDXCOM_1", UnitKind::AquaPlastic}, {"TDXCOM_2", UnitKind::IonArmour},
    {"TDXCOM_0F", UnitKind::Aquanaut}, {"TDXCOM_1F", UnitKind::AquaPlastic}, {"TDXCOM_2F", UnitKind::IonArmour},
    {"AQUA", UnitKind::Aquatoid}, {"GILLMAN", UnitKind::Gillman}, {"LOBSTER", UnitKind::Lobsterman},
    {"TASOTHS", UnitKind::Tasoth}, {"CALCIN", UnitKind::Calcinite}, {"DEEPONE", UnitKind::DeepOne},
    {"TENTAC", UnitKind::Tentaculat}, {"BIODRON", UnitKind::BioDrone}, {"HALLUCIN", UnitKind::Hallucinoid},
    {"TRISCEN", UnitKind::Triscene}, {"XARQUID", UnitKind::Xarquid}, {"TANK01", UnitKind::Coelacanth}, {"TANK01J", UnitKind::Coelacanth},
    {"TANK01S", UnitKind::Coelacanth}, {"TANK01P", UnitKind::Coelacanth}, // their own sculpture is a file
    {"CIVIL_1", UnitKind::Civilian}, {"CIVIL_2", UnitKind::Sailor}, {"CIVIL_2F", UnitKind::Passenger}, {"CIVIL_1T", UnitKind::Tourist}, {"ZOMBIE", UnitKind::Zombie},
    {"SCIENTIST", UnitKind::Scientist}, {"SCIENTISTF", UnitKind::ScientistF},
};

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
    const auto kind = SCULPTED.find(cache_key);
    UnitModel model = load_creature(String(cache_key.c_str()).to_lower().utf8().get_data());
    if (!model.valid) model = kind != SCULPTED.end() ? build_sculpted_model(kind->second) : build_unit_model(sprites, mirror_arms);
    auto [ins, _] = cache.emplace(cache_key, model);
    return ins->second;
}

} // namespace tftd
