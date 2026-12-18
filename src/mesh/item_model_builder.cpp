#include "mesh/item_model_builder.h"
#include "mesh/unit_sculpt_mesher.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <limits>
#include <unordered_map>

#include <godot_cpp/classes/file_access.hpp>
#include <godot_cpp/classes/project_settings.hpp>
#include <godot_cpp/classes/gltf_document.hpp>
#include <godot_cpp/classes/gltf_state.hpp>
#include <godot_cpp/classes/mesh_instance3d.hpp>
#include <godot_cpp/classes/surface_tool.hpp>
#include <godot_cpp/classes/resource_loader.hpp>
#include <godot_cpp/classes/shader.hpp>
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

constexpr int SRC_W = BigPicture::WIDTH;   // 32
constexpr int SRC_H = BigPicture::HEIGHT;  // 48
constexpr int UP_SCALE = 8;
constexpr int UP_W = SRC_W * UP_SCALE;     // 256
constexpr int UP_H = SRC_H * UP_SCALE;     // 384

inline float clampf(float v, float lo, float hi) {
    return (v < lo) ? lo : ((v > hi) ? hi : v);
}

inline float luma(const RGBA8 &c) {
    return (0.2126f * c.r + 0.7152f * c.g + 0.0722f * c.b) / 255.0f;
}

// Perceptual YUV-weighted colour distance for xBR edge detection
inline float color_dist(const RGBA8 &a, const RGBA8 &b) {
    if (a.a == 0 && b.a == 0) return 0.0f;
    if (a.a == 0 || b.a == 0) return 1000.0f; // Crisp silhouette boundary
    const float dr = float(a.r) - float(b.r);
    const float dg = float(a.g) - float(b.g);
    const float db = float(a.b) - float(b.b);
    const float dy = std::abs(0.299f * dr + 0.587f * dg + 0.114f * db);
    const float du = std::abs(-0.169f * dr - 0.331f * dg + 0.500f * db);
    const float dv = std::abs(0.500f * dr - 0.419f * dg - 0.081f * db);
    return 4.0f * dy + 1.0f * du + 1.5f * dv;
}

inline RGBA8 lerp_rgba(const RGBA8 &a, const RGBA8 &b, float t) {
    if (a.a == 0 && b.a == 0) return {0, 0, 0, 0};
    if (a.a == 0) return (t >= 0.5f) ? b : RGBA8{0, 0, 0, 0};
    if (b.a == 0) return (t < 0.5f) ? a : RGBA8{0, 0, 0, 0};
    return {
        static_cast<uint8_t>(std::lround(a.r + (b.r - a.r) * t)),
        static_cast<uint8_t>(std::lround(a.g + (b.g - a.g) * t)),
        static_cast<uint8_t>(std::lround(a.b + (b.b - a.b) * t)),
        255
    };
}

// Single 2x xBR-style edge-following upscale pass (called 3 times for 8x)
static std::vector<RGBA8> upscale_xbr_2x(const std::vector<RGBA8> &src, int w, int h) {
    const int dw = w * 2;
    const int dh = h * 2;
    std::vector<RGBA8> dst(static_cast<size_t>(dw) * dh, {0, 0, 0, 0});

    auto at = [&](int x, int y) -> RGBA8 {
        if (x < 0 || x >= w || y < 0 || y >= h) return {0, 0, 0, 0};
        return src[static_cast<size_t>(y) * w + x];
    };

    // 5x5 neighborhood around E = (x, y)
    //     A1 B1 C1
    //  A0  A  B  C C4
    //  D0  D  E  F F4
    //  G0  G  H  I I4
    //     G5 H5 I5
    auto corner_blend = [&](const RGBA8 &E, const RGBA8 &B, const RGBA8 &D, const RGBA8 &F, const RGBA8 &H,
                            const RGBA8 &C, const RGBA8 &G, const RGBA8 &I, const RGBA8 &A,
                            const RGBA8 &F4, const RGBA8 &H5, const RGBA8 &I4, const RGBA8 &I5) -> RGBA8 {
        // Test bottom-right subpixel (between F and H)
        if (color_dist(E, F) < 12.0f || color_dist(E, H) < 12.0f) return E;

        const float e_weight = color_dist(E, C) + color_dist(E, G) + color_dist(I, H5) + color_dist(I, F4) + 4.0f * color_dist(H, F);
        const float i_weight = color_dist(H, D) + color_dist(H, I5) + color_dist(F, I4) + color_dist(F, B) + 4.0f * color_dist(E, I);

        if (e_weight < i_weight) {
            // Diagonal edge separates E from F/H -> blend toward closer of F or H
            const RGBA8 px = (color_dist(E, F) <= color_dist(E, H)) ? F : H;
            // Steep vs shallow slope check
            const float fg = color_dist(F, G);
            const float hc = color_dist(H, C);
            const float blend = (fg * 2.0f <= hc || hc * 2.0f <= fg) ? 0.75f : 0.5f;
            return lerp_rgba(E, px, blend);
        }
        (void)A;
        return E;
    };

    for (int y = 0; y < h; ++y) {
        for (int x = 0; x < w; ++x) {
            const RGBA8 E  = at(x, y);
            const RGBA8 A  = at(x - 1, y - 1), B = at(x, y - 1), C = at(x + 1, y - 1);
            const RGBA8 D  = at(x - 1, y),                        F = at(x + 1, y);
            const RGBA8 G  = at(x - 1, y + 1), H = at(x, y + 1), I = at(x + 1, y + 1);

            const RGBA8 B1 = at(x, y - 2), D0 = at(x - 2, y), F4 = at(x + 2, y), H5 = at(x, y + 2);
            const RGBA8 A0 = at(x - 2, y - 1), A1 = at(x - 1, y - 2);
            const RGBA8 C1 = at(x + 1, y - 2), C4 = at(x + 2, y - 1);
            const RGBA8 G0 = at(x - 2, y + 1), G5 = at(x - 1, y + 2);
            const RGBA8 I4 = at(x + 2, y + 1), I5 = at(x + 1, y + 2);

            // Bottom-Right (2x+1, 2y+1)
            dst[(y * 2 + 1) * dw + (x * 2 + 1)] = corner_blend(E, B, D, F, H, C, G, I, A, F4, H5, I4, I5);
            // Bottom-Left (2x, 2y+1) — rotated 90 deg
            dst[(y * 2 + 1) * dw + (x * 2 + 0)] = corner_blend(E, F, B, H, D, I, A, G, C, H5, D0, G5, G0);
            // Top-Left (2x, 2y) — rotated 180 deg
            dst[(y * 2 + 0) * dw + (x * 2 + 0)] = corner_blend(E, H, F, D, B, G, C, A, I, D0, B1, A0, A1);
            // Top-Right (2x+1, 2y) — rotated 270 deg
            dst[(y * 2 + 0) * dw + (x * 2 + 1)] = corner_blend(E, D, H, B, F, A, I, C, G, B1, F4, C1, C4);
        }
    }
    return dst;
}

// Exact 1D squared Euclidean distance transform (Felzenszwalb & Huttenlocher)
static void edt_1d(const float *f, float *d, int n) {
    static thread_local std::vector<int> v;
    static thread_local std::vector<float> z;
    v.resize(n);
    z.resize(n + 1);

    int k = 0;
    v[0] = 0;
    z[0] = -1e20f;
    z[1] =  1e20f;

    for (int q = 1; q < n; ++q) {
        float s = ((f[q] + float(q * q)) - (f[v[k]] + float(v[k] * v[k]))) / (2.0f * float(q - v[k]));
        while (s <= z[k]) {
            --k;
            s = ((f[q] + float(q * q)) - (f[v[k]] + float(v[k] * v[k]))) / (2.0f * float(q - v[k]));
        }
        ++k;
        v[k] = q;
        z[k] = s;
        z[k + 1] = 1e20f;
    }

    k = 0;
    for (int q = 0; q < n; ++q) {
        while (z[k + 1] < float(q)) ++k;
        const float dq = float(q - v[k]);
        d[q] = dq * dq + f[v[k]];
    }
}

// Exact 2D Euclidean distance to the transparent outline (in upscaled pixels)
static std::vector<float> compute_outline_edt(const std::vector<RGBA8> &img, int w, int h) {
    constexpr float INF = 1e12f;
    std::vector<float> tmp(static_cast<size_t>(w) * h, INF);
    std::vector<float> out(static_cast<size_t>(w) * h, 0.0f);

    std::vector<float> f(std::max(w, h));
    std::vector<float> d(std::max(w, h));

    // Columns
    for (int x = 0; x < w; ++x) {
        for (int y = 0; y < h; ++y) {
            f[y] = (img[static_cast<size_t>(y) * w + x].a == 0) ? 0.0f : INF;
        }
        edt_1d(f.data(), d.data(), h);
        for (int y = 0; y < h; ++y) {
            tmp[static_cast<size_t>(y) * w + x] = d[y];
        }
    }
    // Rows
    for (int y = 0; y < h; ++y) {
        for (int x = 0; x < w; ++x) {
            f[x] = tmp[static_cast<size_t>(y) * w + x];
        }
        edt_1d(f.data(), d.data(), w);
        for (int x = 0; x < w; ++x) {
            out[static_cast<size_t>(y) * w + x] = std::sqrt(d[x]);
        }
    }
    return out;
}

static uint8_t classify_item_material(const RGBA8 &c) {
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

    // Black and dark -> RUBBER
    if (mx < 0.24f) {
        return RUBBER;
    }
    // Bright red, orange, or green bands -> LAMP
    if (sat > 0.50f && mx > 0.45f) {
        if (hue <= 42.0f || hue >= 335.0f || (hue >= 85.0f && hue <= 150.0f)) {
            return LAMP;
        }
    }
    // Round cyan domes on alien weapons -> GLASS
    if (sat > 0.40f && mx > 0.40f && hue >= 165.0f && hue <= 205.0f) {
        return GLASS;
    }
    // Yellow -> painted HARD
    if (sat > 0.38f && hue >= 42.0f && hue < 85.0f) {
        return HARD;
    }
    // Grey and blue-grey -> METAL
    return METAL;
}

// Meshes the two mirrored height fields at a given grid stride, keeping hard edges > 40 deg.
static Ref<ArrayMesh> mesh_height_field(
    const std::vector<RGBA8> &up_img,
    const std::vector<float> &height_m,
    const std::vector<uint8_t> &mat_grid,
    int w,
    int h,
    int stride,
    float px_m,
    float grip_px,
    float grip_py,
    float avg_luma
) {
    const int gw = (w + stride - 1) / stride;
    const int gh = (h + stride - 1) / stride;

    auto sample_idx = [&](int gx, int gy) -> int {
        const int ix = std::min(w - 1, gx * stride);
        const int iy = std::min(h - 1, gy * stride);
        return iy * w + ix;
    };

    // Coordinate mapping:
    //   X = +-height (thickness)
    //   Y = (grip_px - ix) * px_m  (grip sticks out to +px -> -Y; top of gun is +Y)
    //   Z = (iy - grip_py) * px_m  (muzzle is at smaller iy -> -Z forward in Godot)
    std::vector<Vector3> pos_p(static_cast<size_t>(gw) * gh);
    std::vector<Vector3> pos_n(static_cast<size_t>(gw) * gh);
    std::vector<uint8_t> solid(static_cast<size_t>(gw) * gh, 0);
    std::vector<uint8_t> on_outline(static_cast<size_t>(gw) * gh, 0);

    for (int gy = 0; gy < gh; ++gy) {
        const int iy = std::min(h - 1, gy * stride);
        const float wz = (static_cast<float>(iy) - grip_py) * px_m;
        for (int gx = 0; gx < gw; ++gx) {
            const int ix = std::min(w - 1, gx * stride);
            const float wy = (grip_px - static_cast<float>(ix)) * px_m;
            const int si = iy * w + ix;
            const int gi = gy * gw + gx;
            if (up_img[si].a > 0) {
                solid[gi] = 1;
                const float hm = height_m[si];
                pos_p[gi] = Vector3( hm, wy, wz);
                pos_n[gi] = Vector3(-hm, wy, wz);
            }
        }
    }

    // Mark outline vertices so the +X and -X shells stitch cleanly at h = 0
    for (int gy = 0; gy < gh; ++gy) {
        for (int gx = 0; gx < gw; ++gx) {
            const int gi = gy * gw + gx;
            if (!solid[gi]) continue;
            if (gx == 0 || gx + 1 == gw || gy == 0 || gy + 1 == gh ||
                !solid[gi - 1] || !solid[gi + 1] || !solid[gi - gw] || !solid[gi + gw]) {
                on_outline[gi] = 1;
                pos_p[gi].x = 0.0f;
                pos_n[gi].x = 0.0f;
            }
        }
    }

    // Build triangles for +X side (side=0) and -X side (side=1)
    struct Tri {
        int v[3]; // Encoded as (side * gw * gh + gi), with outline vertices sharing side=0
        Vector3 n;
    };
    std::vector<Tri> tris;
    tris.reserve(static_cast<size_t>(gw) * gh * 2);

    const int side_off = gw * gh;
    auto vid_of = [&](int side, int gi) -> int {
        return on_outline[gi] ? gi : (side * side_off + gi);
    };
    auto pos_of = [&](int vid) -> const Vector3 & {
        return (vid < side_off) ? pos_p[vid] : pos_n[vid - side_off];
    };

    auto push_tri = [&](int a, int b, int c) {
        const Vector3 &pa = pos_of(a);
        const Vector3 &pb = pos_of(b);
        const Vector3 &pc = pos_of(c);
        // Godot CW front face -> outward normal is (pc - pa) x (pb - pa)
        Vector3 n = (pc - pa).cross(pb - pa);
        const float len = n.length();
        if (len < 1e-9f) return;
        tris.push_back({{a, b, c}, n / len});
    };

    for (int gy = 0; gy + 1 < gh; ++gy) {
        for (int gx = 0; gx + 1 < gw; ++gx) {
            const int i00 = gy * gw + gx;
            const int i10 = i00 + 1;
            const int i01 = i00 + gw;
            const int i11 = i01 + 1;
            const int cnt = solid[i00] + solid[i10] + solid[i01] + solid[i11];
            if (cnt < 3) continue;

            if (cnt == 4) {
                // +X side (CW looking from +X: i00 -> i10 -> i11, i00 -> i11 -> i01)
                push_tri(vid_of(0, i00), vid_of(0, i10), vid_of(0, i11));
                push_tri(vid_of(0, i00), vid_of(0, i11), vid_of(0, i01));
                // -X side (reversed winding)
                push_tri(vid_of(1, i00), vid_of(1, i11), vid_of(1, i10));
                push_tri(vid_of(1, i00), vid_of(1, i01), vid_of(1, i11));
            } else {
                // 3-corner silhouette triangle
                int c[3], k = 0;
                if (solid[i00]) c[k++] = i00;
                if (solid[i10]) c[k++] = i10;
                if (solid[i11]) c[k++] = i11;
                if (solid[i01]) c[k++] = i01;
                push_tri(vid_of(0, c[0]), vid_of(0, c[1]), vid_of(0, c[2]));
                push_tri(vid_of(1, c[0]), vid_of(1, c[2]), vid_of(1, c[1]));
            }
        }
    }

    // Smooth normal accumulation per shared vertex
    std::vector<Vector3> smooth_n(static_cast<size_t>(side_off) * 2, Vector3(0, 0, 0));
    for (const auto &t : tris) {
        for (int k = 0; k < 3; ++k) smooth_n[t.v[k]] += t.n;
    }
    for (auto &n : smooth_n) {
        const float len = n.length();
        if (len > 1e-7f) n /= len;
        else n = Vector3(1, 0, 0);
    }

    // Hard-edge normal splitting above 40 degrees (cos(40 deg) ~= 0.766044)
    constexpr float HARD_COS = 0.766044f;
    std::vector<int32_t> smooth_out_idx(static_cast<size_t>(side_off) * 2, -1);

    PackedVector3Array out_verts, out_norms;
    PackedColorArray out_cols;
    PackedByteArray out_c0, out_c1;
    PackedInt32Array out_inds;

    auto emit_vertex = [&](int vid, const Vector3 &n) -> int32_t {
        const int gi = (vid < side_off) ? vid : (vid - side_off);
        const int si = sample_idx(gi % gw, gi / gw);
        const RGBA8 c = up_img[si];
        const uint8_t m = mat_grid[si];

        // Partly remove painted highlight (pull 60% toward average brightness)
        float r = c.r / 255.0f, g = c.g / 255.0f, b = c.b / 255.0f;
        const float cur_l = 0.2126f * r + 0.7152f * g + 0.0722f * b;
        if (avg_luma >= 0.0f && cur_l > 0.02f) { // a negative average: the paint as painted
            const float target_l = cur_l + 0.60f * (avg_luma - cur_l);
            const float s = clampf(target_l / cur_l, 0.5f, 2.2f);
            r = clampf(r * s, 0.0f, 1.0f);
            g = clampf(g * s, 0.0f, 1.0f);
            b = clampf(b * s, 0.0f, 1.0f);
        }

        const int32_t idx = static_cast<int32_t>(out_verts.size());
        out_verts.push_back(pos_of(vid));
        out_norms.push_back(n);
        out_cols.push_back(Color(r, g, b, 1.0f));

        out_c0.push_back(m == CLOTH    ? 255 : 0);
        out_c0.push_back(m == HARD     ? 255 : 0);
        out_c0.push_back(m == RUBBER   ? 255 : 0);
        out_c0.push_back(m == METAL    ? 255 : 0);

        out_c1.push_back(m == GLASS    ? 255 : 0);
        out_c1.push_back(m == LAMP     ? 255 : 0);
        out_c1.push_back(m == SKIN     ? 255 : 0);
        out_c1.push_back(m == DARKSKIN ? 255 : 0);
        return idx;
    };

    for (const auto &t : tris) {
        for (int k = 0; k < 3; ++k) {
            const int vid = t.v[k];
            if (t.n.dot(smooth_n[vid]) >= HARD_COS) {
                if (smooth_out_idx[vid] < 0) {
                    smooth_out_idx[vid] = emit_vertex(vid, smooth_n[vid]);
                }
                out_inds.push_back(smooth_out_idx[vid]);
            } else {
                out_inds.push_back(emit_vertex(vid, t.n));
            }
        }
    }

    Ref<ArrayMesh> mesh;
    mesh.instantiate();
    if (!out_verts.is_empty() && !out_inds.is_empty()) {
        Array arrays;
        arrays.resize(Mesh::ARRAY_MAX);
        arrays[Mesh::ARRAY_VERTEX]  = out_verts;
        arrays[Mesh::ARRAY_NORMAL]  = out_norms;
        arrays[Mesh::ARRAY_COLOR]   = out_cols;
        arrays[Mesh::ARRAY_CUSTOM0] = out_c0;
        arrays[Mesh::ARRAY_CUSTOM1] = out_c1;
        arrays[Mesh::ARRAY_INDEX]   = out_inds;
        const uint64_t flags =
            (static_cast<uint64_t>(Mesh::ARRAY_CUSTOM_RGBA8_UNORM) << Mesh::ARRAY_FORMAT_CUSTOM0_SHIFT) |
            (static_cast<uint64_t>(Mesh::ARRAY_CUSTOM_RGBA8_UNORM) << Mesh::ARRAY_FORMAT_CUSTOM1_SHIFT);
        mesh->add_surface_from_arrays(Mesh::PRIMITIVE_TRIANGLES, arrays, TypedArray<Array>(), Dictionary(), flags);
    }
    return mesh;
}

static std::unordered_map<int, ItemModel> g_item_cache;

static Ref<ShaderMaterial> load_material(const char *shader) {
    Ref<ShaderMaterial> mat;
    mat.instantiate();
    mat->set_shader(ResourceLoader::get_singleton()->load(shader));
    return mat;
}

// The white glints painted on coloured parts would come out as grey paint: give them the colour around them.
static BigPicture without_glints(const BigPicture &pic) {
    BigPicture out = pic;
    auto sat = [](const RGBA8 &c) {
        const int mx = std::max({c.r, c.g, c.b}), mn = std::min({c.r, c.g, c.b});
        return mx ? float(mx - mn) / mx : 0.0f;
    };
    for (int y = 0; y < SRC_H; ++y) {
        for (int x = 0; x < SRC_W; ++x) {
            const RGBA8 &c = pic.pixels[y * SRC_W + x];
            if (!c.a || luma(c) < 0.70f || sat(c) > 0.45f) continue;
            int r = 0, g = 0, b = 0, n = 0;
            for (int dy = -2; dy <= 2; ++dy) {
                for (int dx = -2; dx <= 2; ++dx) {
                    if (x + dx < 0 || x + dx >= SRC_W || y + dy < 0 || y + dy >= SRC_H) continue;
                    const RGBA8 &q = pic.pixels[(y + dy) * SRC_W + x + dx];
                    if (q.a && sat(q) > 0.55f && luma(q) > 0.25f) { r += q.r; g += q.g; b += q.b; ++n; }
                }
            }
            if (n >= 4) out.pixels[y * SRC_W + x] = {uint8_t(r / n), uint8_t(g / n), uint8_t(b / n), 255};
        }
    }
    return out;
}

// The weapons the units carry are seen from close by, so they are sculpted like the units.
static ItemModel build_sculpted_weapon(UnitKind kind) {
    ItemModel m;
    m.near_mesh = build_sculpt_mesh(kind, UnitPart::Torso, 0.006f);
    m.far_mesh = build_sculpt_mesh(kind, UnitPart::Torso, 0.022f);
    m.two_handed = true;
    const bool gauss = kind == UnitKind::GaussRifle;
    m.muzzle = gauss ? Vector3(0.0f, 0.145f, -0.78f) : Vector3(0.0f, 0.095f, -0.93f);
    m.support = gauss ? Vector3(0.0f, 0.00f, -0.36f) : Vector3(0.0f, -0.02f, -0.31f);
    m.length = gauss ? 1.12f : 1.04f;
    m.material = load_material("res://shaders/unit_sculpt.gdshader");
    if (gauss) {
        m.material->set_shader_parameter("col_hard", Vector3(0.06f, 0.42f, 0.62f));
        m.material->set_shader_parameter("col_metal", Vector3(0.46f, 0.56f, 0.62f));
        m.material->set_shader_parameter("col_rubber", Vector3(0.012f, 0.035f, 0.085f));
        m.material->set_shader_parameter("col_glass", Vector3(0.75f, 0.52f, 0.02f));
        m.material->set_shader_parameter("col_lamp", Vector3(1.0f, 0.36f, 0.03f));
    } else {
        m.material->set_shader_parameter("col_hard", Vector3(0.01f, 0.42f, 0.56f));
        m.material->set_shader_parameter("col_darkskin", Vector3(0.008f, 0.045f, 0.16f));
        m.material->set_shader_parameter("col_metal", Vector3(0.30f, 0.38f, 0.42f));
        m.material->set_shader_parameter("col_claw", Vector3(0.72f, 0.52f, 0.06f));
        m.material->set_shader_parameter("col_lamp", Vector3(1.0f, 0.22f, 0.02f));
    }
    return m;
}

} // namespace

const std::vector<ItemDef> &get_item_table() {
    static const std::vector<ItemDef> table = {
        {"gauss rifle",                 0, true,  0.022f},
        {"jet harpoon",                 1, true,  0.022f},
        {"dart pistol",                 3, false, 0.018f},
        {"gauss pistol",                5, false, 0.018f},
        {"heavy gauss",                 6, true,  0.024f},
        {"hydro-jet cannon",            7, true,  0.024f},
        {"gas cannon",                 11, true,  0.024f},
        {"torpedo launcher",           15, true,  0.025f},
        {"magna-blast grenade",        19, false, 0.012f},
        {"particle disturbance sensor",23, false, 0.016f},
        {"medi-kit",                   24, false, 0.016f},
        {"thermal tazer",              26, false, 0.018f},
        {"sonic cannon",               30, true,  0.024f},
        {"sonic-blasta rifle",         31, true,  0.022f},
        {"sonic pistol",               32, false, 0.018f},
        {"mc disruptor",               33, true,  0.022f},
        {"disruptor pulse launcher",   35, true,  0.025f},
        {"thermal shok launcher",      37, true,  0.024f},
        {"heavy thermic lance",        58, false, 0.022f},
        {"thermic lance",              59, false, 0.020f},
        {"vibro blade",                60, false, 0.018f},
    };
    return table;
}

const ItemDef *find_item_def(const std::string &name) {
    for (const auto &d : get_item_table()) {
        if (name == d.name) return &d;
    }
    return nullptr;
}

ItemModel build_item_model(const BigPicture &pic, bool two_handed, float metres_per_pixel, bool keep_paint) {
    ItemModel model;
    model.two_handed = two_handed;

    // 1. 8x xBR-style edge-following upscale (32x48 -> 64x96 -> 128x192 -> 256x384)
    const BigPicture clean = keep_paint ? pic : without_glints(pic);
    std::vector<RGBA8> img(clean.pixels.begin(), clean.pixels.end());
    img = upscale_xbr_2x(img, SRC_W, SRC_H);
    img = upscale_xbr_2x(img, SRC_W * 2, SRC_H * 2);
    img = upscale_xbr_2x(img, SRC_W * 4, SRC_H * 4);

    // 2. Exact 2D Euclidean distance to the outline
    const std::vector<float> edt = compute_outline_edt(img, UP_W, UP_H);

    // 3. Classify materials, find bounding box, grip (rightmost lower protrusion), and muzzle (topmost row)
    std::vector<uint8_t> mat_grid(static_cast<size_t>(UP_W) * UP_H, METAL);
    double luma_sum = 0.0;
    int opaque_cnt = 0;
    int min_y = UP_H, max_y = -1;
    int muzzle_x_sum = 0, muzzle_x_cnt = 0;
    int grip_x = -1, grip_y = UP_H / 2;

    for (int y = 0; y < UP_H; ++y) {
        for (int x = 0; x < UP_W; ++x) {
            const int idx = y * UP_W + x;
            if (img[idx].a == 0) continue;
            mat_grid[idx] = classify_item_material(img[idx]);
            luma_sum += luma(img[idx]);
            ++opaque_cnt;
            min_y = std::min(min_y, y);
            max_y = std::max(max_y, y);
        }
    }
    if (opaque_cnt == 0) return model;

    const float avg_luma = static_cast<float>(luma_sum / opaque_cnt);
    const int lower_start = min_y + ((max_y - min_y) * 55) / 100;
    for (int y = min_y; y <= max_y; ++y) {
        for (int x = 0; x < UP_W; ++x) {
            if (img[y * UP_W + x].a == 0) continue;
            if (y <= min_y + 8) {
                muzzle_x_sum += x;
                ++muzzle_x_cnt;
            }
            if (y >= lower_start && x > grip_x) {
                grip_x = x;
                grip_y = y;
            }
        }
    }

    const float px_m = metres_per_pixel / static_cast<float>(UP_SCALE);
    const float grip_px = (grip_x >= 0) ? float(grip_x - 10) : float(UP_W / 2);
    const float grip_py = float(grip_y);
    const float muzzle_px = (muzzle_x_cnt > 0) ? (float(muzzle_x_sum) / muzzle_x_cnt) : grip_px;

    model.grip = Vector3(0.0f, 0.0f, 0.0f);
    model.grip_picture = Vector2(grip_px / float(UP_SCALE), grip_py / float(UP_SCALE));
    model.muzzle = Vector3(0.0f, (grip_px - muzzle_px) * px_m, (float(min_y) - grip_py) * px_m);
    model.length = static_cast<float>(max_y - min_y) * px_m;
    model.support = Vector3(0.0f, 0.0f, model.muzzle.z * 0.45f);
    model.material = load_material("res://shaders/item.gdshader");

    // 4. Per-row thickness profile (round tube vs flat bevelled plate) + brightness surface relief (<= 8 mm)
    std::vector<float> height_m(static_cast<size_t>(UP_W) * UP_H, 0.0f);
    constexpr float MAX_RELIEF_M = 0.008f; // 8 mm max detail relief

    for (int y = min_y; y <= max_y; ++y) {
        int x0 = UP_W, x1 = -1;
        for (int x = 0; x < UP_W; ++x) {
            if (img[y * UP_W + x].a > 0) {
                x0 = std::min(x0, x);
                x1 = std::max(x1, x);
            }
        }
        if (x0 >= x1) continue;

        const float span = static_cast<float>(x1 - x0);
        const float xc = 0.5f * static_cast<float>(x0 + x1);
        const float half_r = 0.5f * span;

        // Detect tube/ball row: interior brightness rises to a highlight and falls at edges
        float row_luma_sum = 0.0f;
        int row_cnt = 0;
        float edge_luma = 0.0f, mid_luma = 0.0f;
        int edge_cnt = 0, mid_cnt = 0;
        for (int x = x0; x <= x1; ++x) {
            const int idx = y * UP_W + x;
            if (img[idx].a == 0) continue;
            const float lv = luma(img[idx]);
            row_luma_sum += lv;
            ++row_cnt;
            const float norm_d = std::abs(float(x) - xc) / std::max(half_r, 1.0f);
            if (norm_d < 0.45f) { mid_luma += lv; ++mid_cnt; }
            else if (norm_d > 0.70f) { edge_luma += lv; ++edge_cnt; }
        }
        const float row_avg = (row_cnt > 0) ? (row_luma_sum / row_cnt) : avg_luma;
        const bool is_round = (mid_cnt > 0 && edge_cnt > 0) &&
                              ((mid_luma / mid_cnt) > (edge_luma / edge_cnt) + 0.06f);

        const float max_half_thick = std::min(half_r * px_m, two_handed ? 0.042f : 0.026f);

        for (int x = x0; x <= x1; ++x) {
            const int idx = y * UP_W + x;
            if (img[idx].a == 0) continue;

            const float d_out = edt[idx] * px_m;
            float base_h = 0.0f;
            if (is_round) {
                const float u = clampf((float(x) - xc) / std::max(half_r, 1.0f), -1.0f, 1.0f);
                const float cyl_h = max_half_thick * std::sqrt(std::max(0.0f, 1.0f - u * u));
                base_h = std::min(cyl_h, d_out * 1.4f);
            } else {
                // Flat with bevelled edges (plate, grip, magazine)
                const float plateau = max_half_thick * 0.62f;
                const float bevel_w = std::max(0.008f, plateau * 0.6f);
                base_h = plateau * clampf(d_out / bevel_w, 0.0f, 1.0f);
            }

            // Raise/sink surface detail by relative brightness (clamped to +-8 mm, faded at outline)
            const float rel = clampf((luma(img[idx]) - row_avg) * 2.0f, -1.0f, 1.0f);
            const float outline_fade = clampf(d_out / 0.008f, 0.0f, 1.0f);
            height_m[idx] = std::max(0.001f, base_h + rel * MAX_RELIEF_M * outline_fade);
        }
    }

    // 5. Choose adaptive strides so near_mesh <= 25,000 tris and far_mesh <= 1,500 tris
    //    (Each opaque grid cell emits ~4 triangles across both mirrored sides)
    auto pick_stride = [&](int max_tris, int min_stride) -> int {
        const double est_area_px = static_cast<double>(opaque_cnt);
        for (int s = min_stride; s <= 16; ++s) {
            const double est_tris = (est_area_px / double(s * s)) * 4.2;
            if (est_tris <= static_cast<double>(max_tris)) return s;
        }
        return 16;
    };

    const int near_stride = pick_stride(24000, 3);
    const int far_stride  = pick_stride(1450, 10);

    model.near_mesh = mesh_height_field(img, height_m, mat_grid, UP_W, UP_H, near_stride, px_m, grip_px, grip_py, keep_paint ? -1.0f : avg_luma);
    model.far_mesh  = mesh_height_field(img, height_m, mat_grid, UP_W, UP_H, far_stride,  px_m, grip_px, grip_py, avg_luma);
    return model;
}

namespace {
String &model_dir() { // made on first use: a String may not be built while the library loads
    static String dir;
    return dir;
}

void collect_meshes(Node *node, const Transform3D &parent, std::vector<std::pair<Ref<Mesh>, Transform3D>> &out) {
    Transform3D here = parent;
    if (Node3D *n3 = Object::cast_to<Node3D>(node)) here = parent * n3->get_transform();
    if (MeshInstance3D *mi = Object::cast_to<MeshInstance3D>(node)) {
        if (mi->get_mesh().is_valid()) out.emplace_back(mi->get_mesh(), here);
    }
    for (int i = 0; i < node->get_child_count(); ++i) collect_meshes(node->get_child(i), here, out);
}

// The item modelled in Blender (tools/blender/items), rendered into the cache as item_NN.glb, in the picture's
// pixels: glTF x = picture x, y = toward the viewer, z = picture y - 48. Placed as build_item_model places the
// picture: grip at the origin, muzzle toward -Z, the item's top (the picture's left) toward +Y.
Ref<ArrayMesh> load_blender_item(int bigobs_index, float gx, float gy, float metres_per_pixel) {
    if (model_dir().is_empty()) model_dir() = ProjectSettings::get_singleton()->globalize_path("res://../cache/items/models");
    const String path = model_dir().path_join(vformat("item_%02d.glb", bigobs_index));
    if (!FileAccess::file_exists(path)) return Ref<ArrayMesh>();
    const float m = metres_per_pixel;
    const Transform3D place(Basis(Vector3(0, -m, 0), Vector3(m, 0, 0), Vector3(0, 0, m)),
        Vector3(0, gx * m, (float(SRC_H) - gy) * m));
    return load_glb_mesh(path, place);
}
} // namespace

// A model written by Blender (glTF binary) as one mesh, `place` applied, one surface for each material.
Ref<ArrayMesh> load_glb_mesh(const String &path, const Transform3D &place) {
    if (!FileAccess::file_exists(path)) return Ref<ArrayMesh>();
    Ref<GLTFDocument> doc;
    doc.instantiate();
    Ref<GLTFState> state;
    state.instantiate();
    if (doc->append_from_file(path, state) != OK) return Ref<ArrayMesh>();
    Node *scene = doc->generate_scene(state);
    if (!scene) return Ref<ArrayMesh>();
    std::vector<std::pair<Ref<Mesh>, Transform3D>> meshes;
    collect_meshes(scene, Transform3D(), meshes);
    std::vector<std::pair<Ref<Material>, Ref<SurfaceTool>>> by_material;
    for (auto &[mesh, xf] : meshes) {
        for (int s = 0; s < mesh->get_surface_count(); ++s) {
            const Ref<Material> mat = mesh->surface_get_material(s);
            Ref<SurfaceTool> st;
            for (auto &[m, t] : by_material) {
                if (m == mat) st = t;
            }
            if (st.is_null()) {
                st.instantiate();
                st->set_material(mat);
                by_material.emplace_back(mat, st);
            }
            st->append_from(mesh, s, place * xf);
        }
    }
    memdelete(scene);
    Ref<ArrayMesh> out;
    out.instantiate();
    for (auto &[mat, st] : by_material) {
        st->set_material(mat);
        st->commit(out);
    }
    return out->get_surface_count() > 0 ? out : Ref<ArrayMesh>();
}

void set_item_model_dir(const String &dir) {
    model_dir() = dir;
    g_item_cache.clear();
}

const ItemModel &get_cached_item_model(
    int bigobs_index,
    const std::vector<BigPicture> &bigobs,
    bool two_handed,
    float metres_per_pixel
) {
    auto it = g_item_cache.find(bigobs_index);
    if (it != g_item_cache.end()) {
        return it->second;
    }
    static const BigPicture empty_pic{};
    const BigPicture &pic = (bigobs_index >= 0 && bigobs_index < static_cast<int>(bigobs.size()))
        ? bigobs[bigobs_index] : empty_pic;
    ItemModel model;
    // Modelled in Blender: that model, held where the picture says the grip and muzzle are.
    ItemModel anchors = build_item_model(pic, two_handed, metres_per_pixel);
    const float px_m = metres_per_pixel / float(UP_SCALE);
    // build_item_model's grip in the picture's pixels, from where it put the muzzle and the length it found
    Ref<ArrayMesh> blender = load_blender_item(bigobs_index, anchors.grip_picture.x, anchors.grip_picture.y, metres_per_pixel);
    if (blender.is_valid()) {
        model = anchors;
        model.near_mesh = blender;
        model.far_mesh = blender;
        model.material = Ref<ShaderMaterial>(); // its own materials
    } else {
        model = bigobs_index == 0 ? build_sculpted_weapon(UnitKind::GaussRifle)
            : bigobs_index == 31 ? build_sculpted_weapon(UnitKind::SonicBlasta)
            : anchors;
    }
    (void)px_m;
    auto [ins, _] = g_item_cache.emplace(bigobs_index, model);
    return ins->second;
}

void clear_item_model_cache() {
    g_item_cache.clear();
}

} // namespace tftd
