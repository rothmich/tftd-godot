#include "mesh/human_body.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <vector>
#include <unordered_map>
#include <functional>

#include <godot_cpp/classes/file_access.hpp>
#include <godot_cpp/classes/mesh.hpp>
#include <godot_cpp/variant/array.hpp>
#include <godot_cpp/variant/color.hpp>
#include <godot_cpp/variant/dictionary.hpp>
#include <godot_cpp/variant/packed_byte_array.hpp>
#include <godot_cpp/variant/packed_color_array.hpp>
#include <godot_cpp/variant/packed_float32_array.hpp>
#include <godot_cpp/variant/packed_int32_array.hpp>
#include <godot_cpp/variant/packed_vector3_array.hpp>
#include <godot_cpp/variant/transform3d.hpp>
#include <godot_cpp/variant/vector2.hpp>
#include <godot_cpp/variant/typed_array.hpp>
#include <godot_cpp/variant/utility_functions.hpp>

using namespace godot;

namespace tftd {

namespace {

// Written by tools/blender/export_body.py: 'THB3', u32 vertices, u32 triangles, u32 styles; per vertex, for each style,
// 9 f32 position, normal and rest position (sculpt space) and 8 u8 material shares (cloth, hard, rubber, metal, glass,
// lamp, skin, darkskin; claw the remainder); then u8 part (0 skin, 1 eye, 2 tooth, 3 hair, 4 cap or glasses), 4 u8 bones, 4 u8 weights;
// then u32 indices.
constexpr int MAX_STYLES = 3;
constexpr int STYLE_BYTES = 36 + 8;

struct BodyData {
    std::vector<Vector3> pos[MAX_STYLES], nrm[MAX_STYLES], rest[MAX_STYLES];
    std::vector<uint8_t> part;
    std::vector<std::array<uint8_t, 8>> shares[MAX_STYLES];
    std::vector<std::array<uint8_t, 4>> bones, weights;
    std::vector<int32_t> idx;
    int styles = 0;
    bool tried = false;
};

// file: 0 the men and the zombie, 1 the woman, 2 the tourist
const BodyData &body_data(bool fine, int file) {
    static const char *NAMES[3] = {"human_body_", "human_woman_", "human_tourist_"};
    static BodyData bodies[6];
    BodyData &b = bodies[(fine ? 1 : 0) + file * 2];
    if (b.tried) return b;
    b.tried = true;
    const String path = String("res://meshes/") + NAMES[file] + (fine ? "near.bin" : "far.bin");
    const PackedByteArray raw = FileAccess::get_file_as_bytes(path);
    const uint8_t *d = raw.ptr();
    const int64_t n = raw.size();
    uint32_t nv = 0, nt = 0, ns = 0;
    if (n >= 16 && std::memcmp(d, "THB3", 4) == 0) {
        std::memcpy(&nv, d + 4, 4);
        std::memcpy(&nt, d + 8, 4);
        std::memcpy(&ns, d + 12, 4);
    }
    const int64_t vertex_bytes = int64_t(ns) * STYLE_BYTES + 9;
    if (nv == 0 || ns == 0 || ns > MAX_STYLES || n < 16 + int64_t(nv) * vertex_bytes + int64_t(nt) * 12) {
        UtilityFunctions::push_warning("Human body mesh missing or damaged: ", path);
        return b;
    }
    b.styles = static_cast<int>(ns);
    const uint8_t *q = d + 16;
    for (uint32_t i = 0; i < nv; ++i, q += vertex_bytes) {
        for (int s = 0; s < b.styles; ++s) {
            float f[9];
            std::memcpy(f, q + s * STYLE_BYTES, sizeof(f));
            b.pos[s].emplace_back(f[0], f[1], f[2]);
            b.nrm[s].emplace_back(f[3], f[4], f[5]);
            b.rest[s].emplace_back(f[6], f[7], f[8]);
            std::array<uint8_t, 8> m;
            std::memcpy(m.data(), q + s * STYLE_BYTES + sizeof(f), 8);
            b.shares[s].push_back(m);
        }
        const uint8_t *r = q + b.styles * STYLE_BYTES;
        b.part.push_back(r[0]);
        b.bones.push_back({r[1], r[2], r[3], r[4]});
        b.weights.push_back({r[5], r[6], r[7], r[8]});
    }
    b.idx.resize(size_t(nt) * 3);
    std::memcpy(b.idx.data(), q, b.idx.size() * 4);
    for (int32_t i : b.idx) {
        if (i < 0 || uint32_t(i) >= nv) {
            UtilityFunctions::push_warning("Human body mesh has a bad index: ", path);
            b.pos[0].clear();
            return b;
        }
    }
    return b;
}

float smooth(float e0, float e1, float x) {
    const float t = std::clamp((x - e0) / (e1 - e0), 0.0f, 1.0f);
    return t * t * (3.0f - 2.0f * t);
}

// How much of a scalp point is hair: 0 skin, 1 hair. Measured on this head: forehead top at y 2.52,
// ears at |x| 0.10..0.14, y 2.34..2.46, z -0.06..0.00.
float hair_mask(const Vector3 &p, HumanStyle style) {
    if (p.y < 2.25f) return 0.0f;
    const float a = std::abs(std::atan2(p.x, p.z + 0.01f)); // 0 at the face, pi at the back
    // Hairline height around the head: forehead, temples, sideburns in front of the ears, behind them, nape.
    static constexpr float A[] = {0.0f, 0.9f, 1.25f, 1.55f, 2.1f, 3.1416f};
    static constexpr float H[] = {2.525f, 2.505f, 2.44f, 2.40f, 2.38f, 2.34f};
    float hl = H[5];
    for (int i = 0; i < 5; ++i) {
        if (a <= A[i + 1]) {
            hl = H[i] + (H[i + 1] - H[i]) * (a - A[i]) / (A[i + 1] - A[i]);
            break;
        }
    }
    if (style == HumanStyle::Sailor) hl += 0.01f; // a shorter navy cut
    float m = smooth(hl - 0.004f, hl + 0.014f, p.y);
    const Vector3 ear(std::abs(p.x) - 0.122f, p.y - 2.40f, p.z + 0.028f);
    const float e = (ear.x / 0.040f) * (ear.x / 0.040f) + (ear.y / 0.065f) * (ear.y / 0.065f) + (ear.z / 0.045f) * (ear.z / 0.045f);
    if (e < 1.6f) m *= smooth(1.0f, 1.6f, e);
    return m;
}

// Material slots of the sculpt shader: CLOTH, HARD, RUBBER, METAL in CUSTOM0, GLASS, LAMP, SKIN, DARKSKIN in
// CUSTOM1, CLAW is what is left.
enum Slot { CLOTH = 0, HARD = 1, RUBBER = 2, METAL = 3, GLASS = 4, LAMP = 5, SKIN = 6, DARKSKIN = 7 };

// ---- the scientists: a lab coat to the knees, shirt and dark trousers, glasses ----
// The coat is the body puffed out and draped where it covers it, plus a skirt of its own from the waist to the knees
// (cloth that hangs free of the legs, skinned to the trunk and the thighs). Their glasses are a frame of their own,
// marked with COLOR.g = 0 so that the shader can leave them out (instance uniform `glasses`). Game axes here: z forward.

struct Dressed {
    std::vector<Vector3> pos, nrm, rest;
    std::vector<std::array<uint8_t, 8>> shares;
};

// A garment added to the body: positions in game axes, with their bones.
struct Extra {
    std::vector<Vector3> pos, nrm;
    std::vector<std::array<uint8_t, 8>> shares;
    std::vector<std::array<int, 4>> bones;
    std::vector<std::array<float, 4>> weights;
    std::vector<float> ao, glasses;
    std::vector<int32_t> idx;
    float rest_scale = 1.0f; // positions over rest positions (the woman's rest is the man's size)
    int flip = 1; // the file's winding: +1 if (b - a) x (c - a) points out of its triangles in game axes

    int add(const Vector3 &p, const Vector3 &n, int slot, std::array<int, 4> b, std::array<float, 4> w, float a, bool glass) {
        pos.push_back(p);
        nrm.push_back(n.normalized());
        std::array<uint8_t, 8> s{};
        if (slot >= 0) s[slot] = 255;
        shares.push_back(s);
        bones.push_back(b);
        weights.push_back(w);
        ao.push_back(a);
        glasses.push_back(glass ? 1.0f : 0.0f);
        return static_cast<int>(pos.size()) - 1;
    }
    void tri(int a, int b, int c, const Vector3 &out) {
        const Vector3 n = (pos[b] - pos[a]).cross(pos[c] - pos[a]);
        if (n.dot(out) * flip < 0.0f) std::swap(b, c);
        idx.push_back(a);
        idx.push_back(b);
        idx.push_back(c);
    }
    void quad(int a, int b, int c, int d, const Vector3 &out) {
        tri(a, b, c, out);
        tri(a, c, d, out);
    }
    // A square bar along the points; ref: a direction across it (the up of a bar, the axis of a ring).
    void bar(const std::vector<Vector3> &pts, bool closed, float half_w, float half_h, const Vector3 &ref, int slot, int bone, bool glass) {
        const int n = static_cast<int>(pts.size());
        std::vector<std::array<int, 4>> rings;
        Vector3 mid;
        for (const Vector3 &p : pts) mid += p;
        mid /= static_cast<float>(n);
        for (int k = 0; k < n; ++k) {
            const Vector3 nx = pts[closed ? (k + 1) % n : std::min(k + 1, n - 1)];
            const Vector3 pv = pts[closed ? (k + n - 1) % n : std::max(k - 1, 0)];
            const Vector3 d = (nx - pv).normalized();
            Vector3 w = d.cross(ref);
            if (w.length() < 1e-4f) w = d.cross(Vector3(1, 0, 0));
            w.normalize();
            const Vector3 v = w.cross(d).normalized();
            std::array<int, 4> r;
            static constexpr float CA[4] = {-1, 1, 1, -1}, CB[4] = {-1, -1, 1, 1};
            for (int e = 0; e < 4; ++e) {
                const Vector3 off = w * (half_w * CA[e]) + v * (half_h * CB[e]);
                r[e] = add(pts[k] + off, off, slot, {bone, 0, 0, 0}, {1, 0, 0, 0}, 1.0f, glass);
            }
            rings.push_back(r);
        }
        const int segs = closed ? n : n - 1;
        for (int k = 0; k < segs; ++k) {
            const auto &a = rings[k], &b = rings[(k + 1) % n];
            const Vector3 c = (pts[k] + pts[(k + 1) % n]) * 0.5f;
            for (int e = 0; e < 4; ++e) {
                const int f = (e + 1) % 4;
                const Vector3 fc = (pos[a[e]] + pos[a[f]] + pos[b[e]] + pos[b[f]]) * 0.25f;
                quad(a[e], a[f], b[f], b[e], fc - c);
            }
        }
        if (!closed) {
            quad(rings[0][0], rings[0][1], rings[0][2], rings[0][3], pts[0] - pts[1]);
            quad(rings[n - 1][0], rings[n - 1][1], rings[n - 1][2], rings[n - 1][3], pts[n - 1] - pts[n - 2]);
        }
    }
};

// Above 0 on the bare neck, below 0 under the collar: a smooth line (export_body.py has the man's).
float neck_g(const Vector3 &p, bool woman) {
    if (woman) { // a collar standing close round her neck, high on the slope of her shoulders
        const float ex = p.x / 0.105f, ez = (p.z + 0.045f) / 0.095f;
        const float r = std::sqrt(ex * ex + ez * ez);
        return std::max(std::min((p.y - 1.975f) / 0.02f, (1.0f - r) / 0.06f), (p.y - 2.20f) / 0.02f);
    }
    // His collar close round the neck too (a wide opening bared the slope of the shoulders: a thick neck).
    const float ex = p.x / COAT_NECK_M[0], ez = (p.z + COAT_NECK_M[1]) / COAT_NECK_M[2];
    const float r = std::sqrt(ex * ex + ez * ez);
    return std::max(std::min((p.y - COAT_NECK_M[3]) / 0.02f, (1.0f - r) / 0.06f), (p.y - COAT_NECK_M[4]) / 0.02f);
}

enum Garment : uint8_t { BARE, COAT, TROUSERS, SHOES };

// Convex hull of 2D points, counter-clockwise (monotone chain).
std::vector<Vector2> hull2(std::vector<Vector2> pts) {
    std::sort(pts.begin(), pts.end(), [](const Vector2 &a, const Vector2 &b) { return a.x < b.x || (a.x == b.x && a.y < b.y); });
    if (pts.size() < 3) return pts;
    auto cross = [](const Vector2 &o, const Vector2 &a, const Vector2 &b) { return (a.x - o.x) * (b.y - o.y) - (a.y - o.y) * (b.x - o.x); };
    std::vector<Vector2> h(2 * pts.size());
    size_t k = 0;
    for (size_t i = 0; i < pts.size(); ++i) {
        while (k >= 2 && cross(h[k - 2], h[k - 1], pts[i]) <= 0.0f) --k;
        h[k++] = pts[i];
    }
    for (size_t i = pts.size() - 1, t = k + 1; i > 0; --i) {
        while (k >= t && cross(h[k - 2], h[k - 1], pts[i - 1]) <= 0.0f) --k;
        h[k++] = pts[i - 1];
    }
    h.resize(k - 1);
    return h;
}

// Distance from c along the unit direction d to the edge of the hull.
float ray_to_hull(const Vector2 &c, const Vector2 &d, const std::vector<Vector2> &hull) {
    float best = -1.0f;
    for (size_t k = 0; k < hull.size(); ++k) {
        const Vector2 a = hull[k], b = hull[(k + 1) % hull.size()];
        const float ex = b.x - a.x, ez = b.y - a.y;
        const float den = d.x * ez - d.y * ex;
        if (std::abs(den) < 1e-12f) continue;
        const float s = ((a.x - c.x) * ez - (a.y - c.y) * ex) / den;
        const float u = ((a.x - c.x) * d.y - (a.y - c.y) * d.x) / den;
        if (s > 0.0f && u >= -1e-6f && u <= 1.0f + 1e-6f && (best < 0.0f || s < best)) best = s;
    }
    return best;
}

Dressed dress_lab_coat(const BodyData &b, int g, bool woman, bool fine, Extra &extra) {
    Dressed d{b.pos[g], b.nrm[g], b.rest[g], b.shares[g]};
    const size_t nv = d.pos.size();
    const float dy = woman ? -0.065f : 0.0f; // her shoulders are lower
    std::vector<uint8_t> code(nv, BARE);
    std::vector<float> puff(nv, 0.0f), share(nv, 1.0f); // share: of the coat, along its edges at the neck and the wrists
    auto lin = [](float e0, float e1, float x) { return std::clamp((x - e0) / (e1 - e0), 0.0f, 1.0f); };
    for (size_t i = 0; i < nv; ++i) {
        if (b.part[i] != 0) continue;
        const Vector3 r = d.pos[i]; // the standing body as it is (her rest positions are a little larger)
        const auto &w = d.shares[i];
        const bool arm = b.weights[i][1] + b.weights[i][2] > 128;
        if (arm) {
            if (r.y > LAB_COAT_CUFF - 0.006f) { // a clean line round the wrist, the sleeve closing in on it
                code[i] = COAT;
                share[i] = lin(LAB_COAT_CUFF - 0.004f, LAB_COAT_CUFF + 0.004f, r.y);
                puff[i] = (w[CLOTH] > 128 ? 0.014f : 0.022f) * lin(LAB_COAT_CUFF - 0.006f, LAB_COAT_CUFF + 0.030f, r.y);
            }
            continue;
        }
        const float g = neck_g(r, woman);
        if (r.y > 2.20f + dy || g > 1.6f) continue; // head and neck
        const float m = lin(1.6f, -1.6f, g); // the neckline as a smooth line, not along the mesh's edges
        if (woman) {
            code[i] = r.y > 1.24f ? COAT : r.y > 0.105f ? TROUSERS : SHOES;
            puff[i] = code[i] == COAT ? 0.018f * m : code[i] == TROUSERS ? 0.010f : 0.006f;
        } else {
            code[i] = w[RUBBER] > 128 ? SHOES : (w[HARD] > 128 && r.y < 1.36f) ? TROUSERS : COAT;
            puff[i] = code[i] == COAT ? 0.011f * m : 0.0f;
        }
        if (code[i] == COAT) share[i] = m;
    }
    // Neighbours, for draping.
    std::vector<std::vector<int>> nb(nv);
    for (size_t t = 0; t + 2 < b.idx.size(); t += 3) {
        for (int e = 0; e < 3; ++e) {
            const int a = b.idx[t + e], c = b.idx[t + (e + 1) % 3];
            nb[a].push_back(c);
            nb[c].push_back(a);
        }
    }
    for (auto &l : nb) {
        std::sort(l.begin(), l.end());
        l.erase(std::unique(l.begin(), l.end()), l.end());
    }
    std::vector<Vector3> P(nv);
    for (size_t i = 0; i < nv; ++i) P[i] = d.pos[i] + d.nrm[i] * puff[i];
    // Taut over the trunk: each slice of the coat moves out toward its convex outline, as cloth stretched over the chest
    // and shoulder blades would. The sleeves hang as tubes from their widest point, not over the muscles.
    {
        constexpr float BAND = 0.012f;
        std::unordered_map<int, std::vector<int>> slices;
        std::unordered_map<int, std::vector<int>> sleeves; // key: side and band
        for (size_t i = 0; i < nv; ++i) {
            if (code[i] == SHOES && woman) { // shoes: no toes; a slice of each foot to its outline
                slices[(static_cast<int>(std::floor(P[i].y / BAND)) + 1000) * 2 + (P[i].x > 0.0f ? 1 : 0) + 100000].push_back(static_cast<int>(i));
                continue;
            }
            if (code[i] != COAT || share[i] <= 0.0f) continue;
            const int band = static_cast<int>(std::floor(P[i].y / BAND));
            if (b.weights[i][1] + b.weights[i][2] > 128) {
                // below the shoulder cap, above where the sleeve closes in on the wrist
                if (d.pos[i].y < (woman ? 1.83f : 1.90f) && d.pos[i].y > LAB_COAT_CUFF + 0.03f) sleeves[band * 2 + (P[i].x > 0.0f ? 1 : 0)].push_back(static_cast<int>(i));
            }
            else slices[band].push_back(static_cast<int>(i));
        }
        for (auto &[key, idx] : slices) {
            if (idx.size() < 6) continue;
            std::vector<Vector2> pts;
            Vector2 c;
            for (int i : idx) {
                pts.emplace_back(P[i].x, P[i].z);
                c += pts.back();
            }
            c /= static_cast<float>(idx.size());
            const std::vector<Vector2> hull = hull2(pts);
            if (hull.size() < 3) continue;
            for (int i : idx) {
                const Vector2 q(P[i].x, P[i].z), dv = q - c;
                const float r = dv.length();
                if (r < 1e-5f) continue;
                const float to = ray_to_hull(c, dv / r, hull);
                if (to > r) {
                    const Vector2 n = c + dv * (1.0f + (code[i] == SHOES ? 1.0f : woman ? 0.85f : 0.55f) * share[i] * (to - r) / r);
                    P[i] = Vector3(n.x, P[i].y, n.y);
                }
            }
        }
        for (int side = 0; side < 2; ++side) {
            std::vector<int> keys;
            for (auto &[key, idx] : sleeves) if ((key & 1) == side && idx.size() >= 4) keys.push_back(key);
            std::sort(keys.begin(), keys.end(), std::greater<int>()); // from the shoulder down
            std::vector<Vector2> cen(keys.size());
            std::vector<float> rad(keys.size());
            for (size_t k = 0; k < keys.size(); ++k) {
                const auto &idx = sleeves[keys[k]];
                Vector2 c;
                for (int i : idx) c += Vector2(P[i].x, P[i].z);
                cen[k] = c / static_cast<float>(idx.size());
                std::vector<float> rr;
                for (int i : idx) rr.push_back(Vector2(P[i].x, P[i].z).distance_to(cen[k]));
                std::sort(rr.begin(), rr.end());
                rad[k] = rr[static_cast<size_t>(0.9f * (rr.size() - 1))];
            }
            for (int pass = 0; pass < 6; ++pass) { // smooth the line of the arm and its width
                std::vector<Vector2> c2 = cen;
                std::vector<float> r2 = rad;
                for (size_t k = 1; k + 1 < keys.size(); ++k) {
                    c2[k] = (cen[k - 1] + cen[k] * 2.0f + cen[k + 1]) * 0.25f;
                    r2[k] = (rad[k - 1] + rad[k] * 2.0f + rad[k + 1]) * 0.25f;
                }
                cen = c2;
                rad = r2;
            }
            float run = 0.0f;
            for (size_t k = 0; k < keys.size(); ++k) {
                run = k == 0 ? rad[k] : std::max(rad[k], run - (woman ? 0.15f : 0.4f) * BAND); // narrowing a little toward the cuff
                for (int i : sleeves[keys[k]]) {
                    const Vector2 q(P[i].x, P[i].z), dv = q - cen[k];
                    const float r = dv.length();
                    if (r < 1e-5f || run <= r) continue;
                    const Vector2 n = cen[k] + dv * ((r + (woman ? 0.6f : 0.35f) * (run - r)) / r);
                    P[i] = Vector3(n.x, P[i].y, n.y);
                }
            }
        }
    }
    // Cloth bridges the hollows (between the breasts, the toes, the muscles of the forearm) and gives little on a bulge.
    std::vector<int> drape;
    for (size_t i = 0; i < nv; ++i) {
        if (code[i] == BARE || (!woman && code[i] != COAT) || nb[i].empty()) continue;
        bool same = true;
        for (int j : nb[i]) same = same && (code[j] == code[i] || (share[i] < 0.999f && code[j] == BARE)); // the neckline drapes too
        if (same) drape.push_back(static_cast<int>(i));
    }
    const int passes = fine ? 70 : 18;
    std::vector<Vector3> next(nv);
    for (int k = 0; k < passes; ++k) {
        for (int i : drape) {
            Vector3 avg;
            for (int j : nb[i]) avg += P[j];
            const Vector3 m = avg / static_cast<float>(nb[i].size()) - P[i];
            const float out = m.dot(d.nrm[i]);
            next[i] = P[i] + m * ((out > 0.0f ? 0.5f : (code[i] == SHOES ? 0.35f : 0.12f)) * share[i]);
        }
        for (int i : drape) P[i] = next[i];
    }
    // Normals of the cloth, from its new faces.
    std::vector<Vector3> fn(nv);
    for (size_t t = 0; t + 2 < b.idx.size(); t += 3) {
        const int a = b.idx[t], c = b.idx[t + 1], e = b.idx[t + 2];
        const Vector3 n = (P[c] - P[a]).cross(P[e] - P[a]);
        fn[a] += n; fn[c] += n; fn[e] += n;
    }
    for (size_t i = 0; i < nv; ++i) {
        if (code[i] == BARE) continue;
        const Vector3 delta = P[i] - d.pos[i];
        d.pos[i] = P[i];
        d.rest[i] += delta / extra.rest_scale;
        if (fn[i].length() > 1e-12f) {
            const Vector3 n = fn[i].normalized() * static_cast<float>(extra.flip);
            if (n.dot(d.nrm[i]) > 0.0f) d.nrm[i] = n;
        }
        std::array<uint8_t, 8> s{};
        if (code[i] == COAT) {
            s[CLOTH] = static_cast<uint8_t>(std::lround(255.0f * share[i]));
            s[SKIN] = static_cast<uint8_t>(255 - s[CLOTH]);
        } else {
            s[code[i] == TROUSERS ? HARD : RUBBER] = 255;
        }
        d.shares[i] = s;
    }

    // The skirt of the coat: rings from the waist down to the knees, as wide as what is widest above them.
    const float top = woman ? 1.55f : 1.60f, hem = woman ? 0.675f : 0.70f;
    const int K = fine ? 16 : 7, N = fine ? 64 : 28;
    std::vector<std::vector<float>> R(K, std::vector<float>(N, 0.0f));
    std::vector<float> ring_y(K), ring_z(K);
    float run_z = 0.0f;
    for (int k = 0; k < K; ++k) {
        const float y = top + (hem - top) * k / (K - 1);
        ring_y[k] = y;
        float zlo = 1e9f, zhi = -1e9f;
        for (size_t i = 0; i < nv; ++i) {
            if (b.part[i] != 0 || b.weights[i][1] + b.weights[i][2] > 128 || std::abs(d.pos[i].y - y) > 0.03f) continue;
            zlo = std::min(zlo, static_cast<float>(d.pos[i].z));
            zhi = std::max(zhi, static_cast<float>(d.pos[i].z));
        }
        const float zc = zlo < zhi ? (zlo + zhi) * 0.5f : run_z;
        run_z = k == 0 ? zc : run_z + (zc - run_z) * 0.5f; // the coat does not follow the shape of the bottom
        ring_z[k] = run_z;
        for (size_t i = 0; i < nv; ++i) {
            if (b.part[i] != 0 || b.weights[i][1] + b.weights[i][2] > 128 || std::abs(d.pos[i].y - y) > 0.03f) continue;
            const float x = d.pos[i].x, z = d.pos[i].z - ring_z[k];
            const float a = std::atan2(x, z);
            const int j = (static_cast<int>(std::lround(a / (2.0f * 3.14159265f) * N)) + N) % N;
            R[k][j] = std::max(R[k][j], std::sqrt(x * x + z * z));
        }
        for (int pass = 0; pass < N; ++pass) { // empty sectors from their neighbours
            bool empty = false;
            for (int j = 0; j < N; ++j) {
                if (R[k][j] > 0.0f) continue;
                R[k][j] = std::max(R[k][(j + 1) % N], R[k][(j + N - 1) % N]) * 0.999f;
                empty = empty || R[k][j] == 0.0f;
            }
            if (!empty) break;
        }
        for (int pass = 0; pass < 2; ++pass) { // a sector's outermost point may be on its edge
            std::vector<float> m = R[k];
            for (int j = 0; j < N; ++j) m[j] = std::max({R[k][j], R[k][(j + 1) % N] * 0.985f, R[k][(j + N - 1) % N] * 0.985f});
            R[k] = m;
        }
        if (k > 0) {
            for (int j = 0; j < N; ++j) R[k][j] = std::max(R[k][j], R[k - 1][j]); // it hangs straight down
        }
    }
    for (int k = 0; k < K; ++k) {
        for (int pass = 0; pass < 4; ++pass) {
            std::vector<float> m = R[k];
            for (int j = 0; j < N; ++j) m[j] = (R[k][(j + N - 1) % N] + 2.0f * R[k][j] + R[k][(j + 1) % N]) * 0.25f;
            for (int j = 0; j < N; ++j) R[k][j] = std::max(m[j], R[k][j] * 0.99f);
        }
    }
    std::vector<std::vector<int>> outer(K, std::vector<int>(N)), inner(K, std::vector<int>(N));
    std::vector<std::vector<Vector3>> at(K, std::vector<Vector3>(N));
    for (int k = 0; k < K; ++k) {
        const float t = static_cast<float>(k) / (K - 1);
        const float ease = -0.004f + 0.034f * t + 0.016f * t * t; // tucked into the coat at the top: no ledge
        for (int j = 0; j < N; ++j) {
            const float a = 2.0f * 3.14159265f * j / N;
            const float ripple = 0.006f * t * std::sin(7.0f * a + 1.3f) * std::sin(3.0f * a); // a little fall in the cloth
            const float r = R[k][j] + ease + ripple;
            at[k][j] = Vector3(std::sin(a) * r, ring_y[k], ring_z[k] + std::cos(a) * r);
        }
    }
    for (int k = 0; k < K; ++k) {
        const float t = static_cast<float>(k) / (K - 1);
        const float leg = 0.94f * std::pow(t, 0.7f);
        for (int j = 0; j < N; ++j) {
            const Vector3 p = at[k][j];
            const Vector3 across = at[k][(j + 1) % N] - at[k][(j + N - 1) % N];
            const Vector3 down = at[std::min(k + 1, K - 1)][j] - at[std::max(k - 1, 0)][j];
            Vector3 n = down.cross(across);
            const Vector3 radial(p.x, 0.0f, p.z - ring_z[k]);
            if (n.dot(radial) < 0.0f) n = -n;
            const float right = std::clamp(0.5f + p.x / 0.20f, 0.0f, 1.0f); // the right leg is bone 6, on +x
            const std::array<int, 4> bones = {0, 5, 6, 0};
            const std::array<float, 4> w = {1.0f - leg, leg * (1.0f - right), leg * right, 0.0f};
            outer[k][j] = extra.add(p, n, CLOTH, bones, w, 1.0f, false);
            inner[k][j] = extra.add(p - radial.normalized() * 0.007f, -n, CLOTH, bones, w, 0.35f, false);
        }
    }
    for (int k = 0; k + 1 < K; ++k) {
        for (int j = 0; j < N; ++j) {
            const int f = (j + 1) % N;
            const Vector3 c(0.0f, (ring_y[k] + ring_y[k + 1]) * 0.5f, ring_z[k]);
            const Vector3 mid = (at[k][j] + at[k][f] + at[k + 1][j] + at[k + 1][f]) * 0.25f;
            const Vector3 out(mid.x - c.x, 0.0f, mid.z - c.z);
            extra.quad(outer[k][j], outer[k][f], outer[k + 1][f], outer[k + 1][j], out);
            extra.quad(inner[k][j], inner[k][f], inner[k + 1][f], inner[k + 1][j], -out);
        }
    }
    for (int j = 0; j < N; ++j) { // the hem, and the top edge inside the coat
        const int f = (j + 1) % N;
        extra.quad(outer[K - 1][j], outer[K - 1][f], inner[K - 1][f], inner[K - 1][j], Vector3(0, -1, 0));
        extra.quad(outer[0][j], outer[0][f], inner[0][f], inner[0][j], Vector3(0, 1, 0));
    }

    // What the skirt covers draws in a little, so that a hip or a thigh swinging in a stride stays under it.
    for (size_t i = 0; i < nv; ++i) {
        if (b.part[i] != 0 || b.weights[i][1] + b.weights[i][2] > 128) continue;
        const float y = d.pos[i].y;
        const float in = lin(hem + 0.02f, hem + 0.10f, y) * lin(top - 0.02f, top - 0.12f, y);
        if (in <= 0.0f) continue;
        const Vector3 move = d.nrm[i] * (-0.024f * in);
        d.pos[i] += move;
        d.rest[i] += move / extra.rest_scale;
    }

    // Glasses: two thin dark frames before the eyes, a bridge over the nose and the arms back to the ears.
    Vector3 eye[2];
    float eye_front = -1e9f;
    int count[2] = {0, 0};
    for (size_t i = 0; i < nv; ++i) {
        if (b.part[i] != 1) continue;
        const int s = d.pos[i].x > 0.0f ? 1 : 0;
        eye[s] += d.pos[i];
        ++count[s];
        eye_front = std::max(eye_front, static_cast<float>(d.pos[i].z));
    }
    if (count[0] == 0 || count[1] == 0) return d;
    for (int s = 0; s < 2; ++s) eye[s] /= static_cast<float>(count[s]);
    // The face, to keep clear of it: the frontmost skin near (x, y), and the widest near (y, z).
    auto face_z = [&](float x, float y) {
        float z = -1e9f;
        for (size_t i = 0; i < nv; ++i) {
            const Vector3 &p = d.pos[i];
            if (b.part[i] != 0 || p.y < 2.30f || std::abs(p.x - x) > 0.007f || std::abs(p.y - y) > 0.007f) continue;
            z = std::max(z, static_cast<float>(p.z));
        }
        return z;
    };
    auto side_x = [&](float y, float z) {
        float x = 0.0f;
        for (size_t i = 0; i < nv; ++i) {
            const Vector3 &p = d.pos[i];
            if (b.part[i] != 0 || std::abs(p.y - y) > 0.010f || std::abs(p.z - z) > 0.010f) continue;
            x = std::max(x, std::abs(static_cast<float>(p.x)));
        }
        return x;
    };
    const int M = fine ? 24 : 12;
    const float rx = 0.029f, ry = 0.0195f, hw = fine ? 0.0026f : 0.0034f;
    const float plane = eye_front + 0.020f;
    for (int s = 0; s < 2; ++s) {
        const float sx = s == 1 ? 1.0f : -1.0f;
        const Vector3 c(sx * 0.0525f, eye[s].y + 0.002f, plane);
        std::vector<Vector3> ring;
        for (int m = 0; m < M; ++m) {
            const float a = 2.0f * 3.14159265f * m / M, ca = std::cos(a), sa = std::sin(a);
            const float x = c.x + rx * std::copysign(std::pow(std::abs(ca), 0.6f), ca);
            const float y = c.y + ry * std::copysign(std::pow(std::abs(sa), 0.6f), sa) - 0.003f * std::abs(ca) * (sa < 0 ? 1.0f : 0.0f);
            const float z = std::max(plane - 0.006f * (std::abs(x) > 0.07f ? 1.0f : 0.0f), face_z(x, y) + 0.006f);
            ring.push_back(Vector3(x, y, z));
        }
        extra.bar(ring, true, hw, hw, Vector3(0, 0, 1), RUBBER, 9, true);
        const float ox = c.x + sx * rx, oy = c.y + 0.006f;
        std::vector<Vector3> arm;
        for (const Vector3 &q : {Vector3(ox, oy, plane - 0.002f), Vector3(sx * 0.100f, oy + 0.002f, plane - 0.030f),
                 Vector3(sx * 0.115f, oy + 0.004f, plane - 0.075f), Vector3(sx * 0.125f, oy + 0.004f, eye[s].z - 0.120f),
                 Vector3(sx * 0.128f, oy - 0.006f, eye[s].z - 0.150f)}) {
            const float clear = side_x(q.y, q.z) + 0.005f;
            arm.push_back(Vector3(sx * std::max(std::abs(static_cast<float>(q.x)), clear), q.y, q.z));
        }
        extra.bar(arm, false, hw * 0.8f, hw, Vector3(0, 1, 0), RUBBER, 9, true);
    }
    const float by = (eye[0].y + eye[1].y) * 0.5f + 0.008f;
    const float ix = 0.0525f - rx;
    extra.bar({Vector3(-ix, by, plane), Vector3(0.0f, by + 0.002f, std::max(plane - 0.004f, face_z(0.0f, by) + 0.005f)), Vector3(ix, by, plane)},
        false, hw * 0.8f, hw, Vector3(0, 1, 0), RUBBER, 9, true);
    return d;
}

} // namespace

float human_rest_scale(bool woman) {
    const BodyData &b = body_data(true, woman ? 1 : 0);
    if (b.pos[0].empty()) return 1.0f;
    size_t top = 0;
    for (size_t i = 0; i < b.pos[0].size(); ++i) {
        if (b.part[i] == 0 && b.pos[0][i].y > b.pos[0][top].y) top = i;
    }
    return b.rest[0][top].y > 0.1f ? static_cast<float>(b.pos[0][top].y / b.rest[0][top].y) : 1.0f;
}

Ref<ArrayMesh> build_human_body(bool fine, HumanStyle style, Vector3 joints[3]) {
    const bool scientist = style == HumanStyle::Scientist || style == HumanStyle::ScientistF;
    const bool woman = style == HumanStyle::Passenger || style == HumanStyle::ScientistF;
    const bool tourist = style == HumanStyle::Tourist;
    const BodyData &b = body_data(fine, woman ? 1 : tourist ? 2 : 0);
    const int g = woman || tourist || scientist ? 0 : static_cast<int>(style);
    if (b.pos[0].empty() || g >= b.styles) return Ref<ArrayMesh>();
    const bool zombie = style == HumanStyle::Zombie;
    const int64_t nfile = static_cast<int64_t>(b.pos[0].size());

    // The scientists are dressed here; the others come dressed from the file.
    Dressed dressed;
    Extra extra;
    const std::vector<Vector3> *POS = &b.pos[g], *NRM = &b.nrm[g], *REST = &b.rest[g];
    const std::vector<std::array<uint8_t, 8>> *SHARES = &b.shares[g];
    if (scientist) {
        float turn = 0.0f; // which way the file winds its faces
        for (size_t t = 0; t + 2 < b.idx.size() && t < 3000; t += 3) {
            const Vector3 &a = b.pos[g][b.idx[t]];
            const Vector3 n = (b.pos[g][b.idx[t + 1]] - a).cross(b.pos[g][b.idx[t + 2]] - a);
            turn += n.dot(b.nrm[g][b.idx[t]] + b.nrm[g][b.idx[t + 1]] + b.nrm[g][b.idx[t + 2]]) > 0.0f ? 1.0f : -1.0f;
        }
        extra.flip = turn >= 0.0f ? 1 : -1;
        extra.rest_scale = human_rest_scale(woman);
        dressed = dress_lab_coat(b, g, woman, fine, extra);
        POS = &dressed.pos; NRM = &dressed.nrm; REST = &dressed.rest; SHARES = &dressed.shares;
    }
    const int64_t nv = nfile + static_cast<int64_t>(extra.pos.size());

    PackedVector3Array verts, norms;
    PackedColorArray cols;
    PackedByteArray c0, c1;
    PackedInt32Array bones, inds;
    PackedFloat32Array weights, rest;
    verts.resize(nv); norms.resize(nv); cols.resize(nv); c0.resize(nv * 4); c1.resize(nv * 4);
    bones.resize(nv * 4); weights.resize(nv * 4); rest.resize(nv * 3);
    uint8_t *w0 = c0.ptrw(), *w1 = c1.ptrw();
    // The file knows seven bones; the knees and the neck are split off here, by height on the standing body.
    constexpr float KNEE = 0.74f, NECK = 2.23f;
    Vector3 lo[3], hi[3];
    for (int j = 0; j < 3; ++j) {
        lo[j] = Vector3(1e9f, 1e9f, 1e9f);
        hi[j] = -lo[j];
    }
    const float hair = woman ? 0.0f : tourist ? 0.003f : zombie ? 0.002f : style == HumanStyle::Sailor ? 0.006f : 0.011f;

    for (int64_t i = 0; i < nfile; ++i) {
        Vector3 p = (*POS)[i];
        const Vector3 n = (*NRM)[i];
        const Vector3 r = (*REST)[i]; // standing straight
        uint8_t w[8] = {};
        if (b.part[i] == 1) {
            if (zombie) w[LAMP] = 255; // clouded over, with a dull glow
            else if (n.z > 0.87f) w[GLASS] = 255; // iris; the rest of the eye is white (CLAW)
        } else {
            std::memcpy(w, (*SHARES)[i].data(), 8); // garments and painted details, from the exporter
            if (b.part[i] == 0 && w[SKIN] > 0) {
                const float m = hair_mask(r, style);
                p += n * (hair * m);
                const uint8_t to_hair = static_cast<uint8_t>(std::lround(w[SKIN] * m));
                w[SKIN] -= to_hair;
                w[DARKSKIN] += to_hair;
            }
        }
        // Sculpt space looks along +z, Godot along -z.
        verts.set(i, Vector3(p.x, p.y, -p.z));
        rest.set(i * 3, r.x); // Godot hands the shader posed vertices; patterns must stay on the cloth
        rest.set(i * 3 + 1, r.y);
        rest.set(i * 3 + 2, -r.z);
        norms.set(i, Vector3(n.x, n.y, -n.z));
        const float arm = (b.weights[i][1] + b.weights[i][2]) / 255.0f; // the shader paints swimwear on the trunk only
        cols.set(i, Color(arm, 1.0f, 1.0f, 1.0f));
        for (int k = 0; k < 4; ++k) {
            w0[i * 4 + k] = w[k];
            w1[i * 4 + k] = w[k + 4];
            bones.set(i * 4 + k, b.bones[i][k]);
            weights.set(i * 4 + k, b.weights[i][k] / 255.0f);
        }
        if (b.weights[i][1] == 0 && b.weights[i][2] == 0) { // not on an arm: the two arm slots are free
            const float leg = b.weights[i][3] / 255.0f, trunk = b.weights[i][0] / 255.0f;
            const float shin = leg * smooth(KNEE + 0.075f, KNEE - 0.075f, r.y), head = trunk * smooth(NECK - 0.05f, NECK + 0.05f, r.y) *
                (r.y < NECK + 0.01f ? 1.0f - smooth(0.12f, 0.17f, std::abs(r.x)) : 1.0f); // not the slope of the shoulders
            bones.set(i * 4 + 1, b.bones[i][3] + 2); // 5, 6 -> 7, 8
            weights.set(i * 4 + 1, shin);
            weights.set(i * 4 + 3, leg - shin);
            bones.set(i * 4 + 2, 9);
            weights.set(i * 4 + 2, head);
            weights.set(i * 4, trunk - head);
            const int j = leg > 0.5f && std::abs(r.y - KNEE) < 0.03f ? (b.bones[i][3] == 5 ? 0 : 1)
                : trunk > 0.5f && std::abs(r.y - NECK) < 0.03f && std::abs(r.x) < 0.14f && b.part[i] == 0 ? 2 : -1;
            if (j >= 0) {
                lo[j] = lo[j].min(verts[i]);
                hi[j] = hi[j].max(verts[i]);
            }
        }
    }
    for (int j = 0; j < 3; ++j) joints[j] = (lo[j] + hi[j]) * 0.5f;
    // The scientist's coat skirt and glasses, after the body.
    for (size_t e = 0; e < extra.pos.size(); ++e) {
        const int64_t i = nfile + static_cast<int64_t>(e);
        const Vector3 &p = extra.pos[e], &n = extra.nrm[e];
        verts.set(i, Vector3(p.x, p.y, -p.z));
        norms.set(i, Vector3(n.x, n.y, -n.z));
        rest.set(i * 3, p.x / extra.rest_scale);
        rest.set(i * 3 + 1, p.y / extra.rest_scale);
        rest.set(i * 3 + 2, -p.z / extra.rest_scale);
        cols.set(i, Color(0.0f, extra.glasses[e] > 0.5f ? 0.0f : 1.0f, 1.0f, extra.ao[e]));
        for (int k = 0; k < 4; ++k) {
            w0[i * 4 + k] = extra.shares[e][k];
            w1[i * 4 + k] = extra.shares[e][k + 4];
            bones.set(i * 4 + k, extra.bones[e][k]);
            weights.set(i * 4 + k, extra.weights[e][k]);
        }
    }
    // Blender winds its faces the other way round; with the mirror in z they come out as Godot wants them.
    inds.resize(static_cast<int64_t>(b.idx.size() + extra.idx.size()));
    for (size_t t = 0; t < b.idx.size(); ++t) inds.set(static_cast<int64_t>(t), b.idx[t]);
    for (size_t t = 0; t < extra.idx.size(); ++t) inds.set(static_cast<int64_t>(b.idx.size() + t), static_cast<int32_t>(nfile + extra.idx[t]));

    Array arrays;
    arrays.resize(Mesh::ARRAY_MAX);
    arrays[Mesh::ARRAY_VERTEX] = verts;
    arrays[Mesh::ARRAY_NORMAL] = norms;
    arrays[Mesh::ARRAY_COLOR] = cols;
    arrays[Mesh::ARRAY_CUSTOM0] = c0;
    arrays[Mesh::ARRAY_CUSTOM1] = c1;
    arrays[Mesh::ARRAY_CUSTOM2] = rest;
    arrays[Mesh::ARRAY_BONES] = bones;
    arrays[Mesh::ARRAY_WEIGHTS] = weights;
    arrays[Mesh::ARRAY_INDEX] = inds;
    const uint64_t flags = // the material weights are bytes, as the sculpt mesher writes them
        (static_cast<uint64_t>(Mesh::ARRAY_CUSTOM_RGBA8_UNORM) << Mesh::ARRAY_FORMAT_CUSTOM0_SHIFT) |
        (static_cast<uint64_t>(Mesh::ARRAY_CUSTOM_RGBA8_UNORM) << Mesh::ARRAY_FORMAT_CUSTOM1_SHIFT) |
        (static_cast<uint64_t>(Mesh::ARRAY_CUSTOM_RGB_FLOAT) << Mesh::ARRAY_FORMAT_CUSTOM2_SHIFT);
    Ref<ArrayMesh> mesh;
    mesh.instantiate();
    mesh->add_surface_from_arrays(Mesh::PRIMITIVE_TRIANGLES, arrays, TypedArray<Array>(), Dictionary(), flags);
    return mesh;
}

Ref<Skin> human_body_skin(const std::array<Vector3, 10> &pivots) {
    Ref<Skin> skin;
    skin.instantiate();
    for (int i = 0; i < 10; ++i) skin->add_bind(i, Transform3D(Basis(), -pivots[i]));
    return skin;
}

} // namespace tftd
