#include "mesh/triton_model.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <functional>
#include <limits>
#include <unordered_map>
#include <utility>
#include <vector>

namespace tftd {

namespace {

constexpr float PI = 3.14159265358979323846f;
constexpr float CX = 9.0f;
constexpr float DECK_Y = 0.20f;
constexpr float WALL_TOP_Y = 2.40f;
constexpr float IN_X_MIN = 5.95f;
constexpr float IN_X_MAX = 12.05f;
constexpr float SLIM_HW = 3.25f;      // x = 5.75 .. 12.25
constexpr float Z_STERN_OUT = 3.70f;
constexpr float Z_STERN_IN = 4.00f;
constexpr float Z_DOOR_A = 12.00f;
constexpr float Z_DOOR_MID = 14.00f;
constexpr float Z_DOOR_B = 16.00f;
constexpr float Z_BOW_IN = 18.00f;
constexpr float Z_BOW_SLOPE_START = 18.50f;
constexpr float Z_BOW_TIP = 23.40f;

// Materials (documented in specification)
enum Mat : uint8_t {
    M_HULL = 0,
    M_HULL_DARK = 1,
    M_GLASS = 2,
    M_YELLOW = 3,
    M_KEEL = 4,
    M_DECK = 5,
    M_WALL_TEAL = 6,
    M_CREAM = 7,
    M_CONSOLE = 8,
    M_SCREEN = 9,
    M_KEYS = 10,
    M_SEAT = 11,
    M_SEAT_METAL = 12,
    M_RUBBER = 13,
    M_LAMP = 14,
    M_METAL = 15
};

struct Vec2 {
    float x = 0.0f, y = 0.0f;
};

struct Vec3 {
    float x = 0.0f, y = 0.0f, z = 0.0f;
    Vec3 operator+(const Vec3 &o) const { return {x + o.x, y + o.y, z + o.z}; }
    Vec3 operator-(const Vec3 &o) const { return {x - o.x, y - o.y, z - o.z}; }
    Vec3 operator*(float s) const { return {x * s, y * s, z * s}; }
    Vec3 operator-() const { return {-x, -y, -z}; }
};

inline float dot(const Vec3 &a, const Vec3 &b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
inline Vec3 cross(const Vec3 &a, const Vec3 &b) {
    return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x};
}
inline float length(const Vec3 &v) { return std::sqrt(dot(v, v)); }
inline Vec3 normalize(const Vec3 &v, const Vec3 &fallback = {0.0f, 1.0f, 0.0f}) {
    const float l = length(v);
    if (l < 1e-8f || !std::isfinite(l)) return fallback;
    return v * (1.0f / l);
}
inline float clampf(float v, float lo, float hi) { return std::max(lo, std::min(hi, v)); }
inline float lerpf(float a, float b, float t) { return a + (b - a) * t; }
inline Vec3 lerp_v(const Vec3 &a, const Vec3 &b, float t) { return a + (b - a) * t; }
inline float smoothstep(float e0, float e1, float x) {
    const float t = clampf((x - e0) / (e1 - e0), 0.0f, 1.0f);
    return t * t * (3.0f - 2.0f * t);
}

inline uint8_t to_ao_byte(float ao) {
    const int v = static_cast<int>(std::lround(clampf(ao, 0.0f, 1.0f) * 255.0f));
    return static_cast<uint8_t>(std::clamp(v, 0, 255));
}

using AoFn = std::function<float(const Vec3 &p, const Vec3 &n)>;

static float exterior_ao(const Vec3 &p, const Vec3 &n) {
    float ao = 1.0f;
    // Ground contact darkening along the seabed (y = 0)
    if (p.y < 0.35f) {
        const float h = clampf(p.y / 0.35f, 0.0f, 1.0f);
        const float down = clampf(0.5f - 0.5f * n.y, 0.0f, 1.0f);
        ao *= lerpf(0.45f, 1.0f, smoothstep(0.0f, 1.0f, h)) * (1.0f - 0.25f * down);
    }
    // Wing-root fillet crevice
    const float ax = std::abs(p.x - CX);
    if (p.z > 3.0f && p.z < 11.2f && ax > 4.0f && ax < 5.3f && p.y > 0.65f && p.y < 1.55f) {
        const float d = std::abs(ax - 4.65f) + std::abs(p.y - 1.12f) * 1.4f;
        if (d < 0.45f) ao *= lerpf(0.62f, 1.0f, d / 0.45f);
    }
    return clampf(ao, 0.32f, 1.0f);
}

static float interior_ao(const Vec3 &p, const Vec3 &n) {
    float ao = 1.0f;
    // Wall-floor foot crevice
    if (p.y < 0.55f) {
        const float dw = std::min({
            std::abs(p.x - IN_X_MIN),
            std::abs(p.x - IN_X_MAX),
            std::abs(p.z - Z_STERN_IN),
            std::abs(p.z - Z_BOW_IN),
            std::abs(p.z - Z_DOOR_B)
        });
        const float h = clampf((p.y - DECK_Y) / 0.35f, 0.0f, 1.0f);
        const float w = clampf(dw / 0.35f, 0.0f, 1.0f);
        ao *= lerpf(0.52f, 1.0f, std::max(h, w));
    }
    // Vertical cabin corners
    const float dx_w = std::min(std::abs(p.x - IN_X_MIN), std::abs(p.x - IN_X_MAX));
    const float dz_w = std::min({std::abs(p.z - Z_STERN_IN), std::abs(p.z - Z_BOW_IN), std::abs(p.z - Z_DOOR_B)});
    const float c_dist = std::sqrt(dx_w * dx_w + dz_w * dz_w);
    if (c_dist < 0.45f) ao *= lerpf(0.58f, 1.0f, c_dist / 0.45f);

    // Under cabinet / consoles / seats
    if (p.y < 0.52f && n.y > 0.2f) {
        if (p.x < 8.05f && p.z > 5.8f && p.z < 10.2f) {
            const float d = std::max(0.0f, p.x - 7.85f);
            ao *= lerpf(0.45f, 1.0f, clampf(d / 0.30f, 0.0f, 1.0f));
        }
        if (p.x > 8.0f && p.x < 10.0f && p.z > 16.1f && p.z < 17.8f) {
            ao *= 0.52f;
        }
    }
    return clampf(ao, 0.30f, 1.0f);
}

static float combined_ao(const Vec3 &p, const Vec3 &n) {
    if (p.x > IN_X_MIN - 0.06f && p.x < IN_X_MAX + 0.06f &&
        p.z > Z_STERN_IN - 0.06f && p.z < Z_BOW_IN + 0.06f &&
        p.y >= DECK_Y - 0.02f && p.y <= WALL_TOP_Y + 0.02f) {
        if (p.y > WALL_TOP_Y - 0.03f && n.y > 0.7f) return 0.96f;
        return interior_ao(p, n);
    }
    return exterior_ao(p, n);
}

struct RawTri {
    Vec3 p[3];
    Vec3 fn;          // Face normal pointing outward (CW winding: cross(c - a, b - a))
    float area;
    uint8_t mat;
    uint8_t ao[3];
    uint32_t group;
    float crease_cos; // cos(crease_angle); > 0.9999 means always flat
};

struct VertKey {
    int32_t px, py, pz;
    int16_t nx, ny, nz;
    uint8_t mat, ao;
    bool operator==(const VertKey &o) const {
        return px == o.px && py == o.py && pz == o.pz &&
               nx == o.nx && ny == o.ny && nz == o.nz &&
               mat == o.mat && ao == o.ao;
    }
};

struct VertKeyHash {
    size_t operator()(const VertKey &k) const noexcept {
        uint64_t h = static_cast<uint64_t>(static_cast<uint32_t>(k.px)) * 73856093ULL;
        h ^= static_cast<uint64_t>(static_cast<uint32_t>(k.py)) * 19349663ULL;
        h ^= static_cast<uint64_t>(static_cast<uint32_t>(k.pz)) * 83492791ULL;
        h ^= static_cast<uint64_t>(static_cast<uint16_t>(k.nx)) * 2654435761ULL;
        h ^= static_cast<uint64_t>(static_cast<uint16_t>(k.ny)) * 40503ULL;
        h ^= static_cast<uint64_t>(static_cast<uint16_t>(k.nz)) * 12289ULL;
        h ^= (static_cast<uint64_t>(k.mat) << 8) | k.ao;
        return static_cast<size_t>(h);
    }
};

struct PosKey {
    int32_t x, y, z;
    bool operator==(const PosKey &o) const { return x == o.x && y == o.y && z == o.z; }
};

struct PosKeyHash {
    size_t operator()(const PosKey &k) const noexcept {
        return static_cast<size_t>(
            (static_cast<uint64_t>(static_cast<uint32_t>(k.x)) * 73856093ULL) ^
            (static_cast<uint64_t>(static_cast<uint32_t>(k.y)) * 19349663ULL) ^
            (static_cast<uint64_t>(static_cast<uint32_t>(k.z)) * 83492791ULL));
    }
};

inline PosKey make_pos_key(const Vec3 &p) {
    return {
        static_cast<int32_t>(std::lround(p.x * 2000.0f)),
        static_cast<int32_t>(std::lround(p.y * 2000.0f)),
        static_cast<int32_t>(std::lround(p.z * 2000.0f))
    };
}

class MeshBuilder {
public:
    uint32_t next_group() { return ++_group_seq; }

    // Adds a triangle with vertices wound CLOCKWISE when viewed from the side of `expected_out`.
    void add_tri(Vec3 a, Vec3 b, Vec3 c, uint8_t mat, float ao_a, float ao_b, float ao_c,
                 uint32_t group, float crease_cos, const Vec3 *expected_out = nullptr) {
        if (!std::isfinite(a.x) || !std::isfinite(a.y) || !std::isfinite(a.z) ||
            !std::isfinite(b.x) || !std::isfinite(b.y) || !std::isfinite(b.z) ||
            !std::isfinite(c.x) || !std::isfinite(c.y) || !std::isfinite(c.z)) {
            return;
        }
        // For Godot CW winding seen from outside, outward normal is cross(c - a, b - a).
        Vec3 out = cross(c - a, b - a);
        const float dbl_area = length(out);
        if (dbl_area < 1e-8f) return;

        Vec3 fn = out * (1.0f / dbl_area);
        if (expected_out && dot(fn, *expected_out) < 0.0f) {
            std::swap(b, c);
            std::swap(ao_b, ao_c);
            fn = -fn;
        }

        RawTri t;
        t.p[0] = a; t.p[1] = b; t.p[2] = c;
        t.fn = fn;
        t.area = dbl_area * 0.5f;
        t.mat = mat;
        t.ao[0] = to_ao_byte(ao_a);
        t.ao[1] = to_ao_byte(ao_b);
        t.ao[2] = to_ao_byte(ao_c);
        t.group = group;
        t.crease_cos = crease_cos;
        _tris.push_back(t);
    }

    void add_quad(const Vec3 &a, const Vec3 &b, const Vec3 &c, const Vec3 &d, uint8_t mat,
                  uint32_t group, float crease_cos, const Vec3 &expected_out,
                  const AoFn &ao_fn = combined_ao) {
        const float aa = ao_fn ? ao_fn(a, expected_out) : 1.0f;
        const float ab = ao_fn ? ao_fn(b, expected_out) : 1.0f;
        const float ac = ao_fn ? ao_fn(c, expected_out) : 1.0f;
        const float ad = ao_fn ? ao_fn(d, expected_out) : 1.0f;
        add_tri(a, b, c, mat, aa, ab, ac, group, crease_cos, &expected_out);
        add_tri(a, c, d, mat, aa, ac, ad, group, crease_cos, &expected_out);
    }

    void add_quad_cw(const Vec3 &a, const Vec3 &b, const Vec3 &c, const Vec3 &d, uint8_t mat,
                     uint32_t group, float crease_cos, const AoFn &ao_fn = combined_ao) {
        const Vec3 fn = normalize(cross(c - a, b - a));
        const float aa = ao_fn ? ao_fn(a, fn) : 1.0f;
        const float ab = ao_fn ? ao_fn(b, fn) : 1.0f;
        const float ac = ao_fn ? ao_fn(c, fn) : 1.0f;
        const float ad = ao_fn ? ao_fn(d, fn) : 1.0f;
        add_tri(a, b, c, mat, aa, ab, ac, group, crease_cos, nullptr);
        add_tri(a, c, d, mat, aa, ac, ad, group, crease_cos, nullptr);
    }

    TritonMesh finalize() const {
        struct GroupPosKey {
            uint32_t group;
            PosKey pos;
            bool operator==(const GroupPosKey &o) const { return group == o.group && pos == o.pos; }
        };
        struct GroupPosHash {
            size_t operator()(const GroupPosKey &k) const noexcept {
                return PosKeyHash{}(k.pos) ^ (static_cast<size_t>(k.group) * 2654435761ULL);
            }
        };

        std::unordered_map<GroupPosKey, std::vector<uint32_t>, GroupPosHash> adj;
        adj.reserve(_tris.size());
        for (uint32_t ti = 0; ti < static_cast<uint32_t>(_tris.size()); ++ti) {
            const auto &t = _tris[ti];
            if (t.crease_cos > 0.9999f) continue;
            for (int c = 0; c < 3; ++c) {
                adj[{t.group, make_pos_key(t.p[c])}].push_back(ti);
            }
        }

        TritonMesh out;
        out.pos.reserve(_tris.size() * 6);
        out.nrm.reserve(_tris.size() * 6);
        out.col.reserve(_tris.size() * 8);
        out.idx.reserve(_tris.size() * 3);

        std::unordered_map<VertKey, uint32_t, VertKeyHash> vmap;
        vmap.reserve(_tris.size() * 2);

        for (uint32_t ti = 0; ti < static_cast<uint32_t>(_tris.size()); ++ti) {
            const auto &t = _tris[ti];
            for (int c = 0; c < 3; ++c) {
                Vec3 vn = t.fn;
                if (t.crease_cos <= 0.9999f) {
                    const auto it = adj.find({t.group, make_pos_key(t.p[c])});
                    if (it != adj.end()) {
                        Vec3 acc{0.0f, 0.0f, 0.0f};
                        for (uint32_t oti : it->second) {
                            const auto &ot = _tris[oti];
                            if (dot(t.fn, ot.fn) >= t.crease_cos) {
                                acc = acc + ot.fn * ot.area;
                            }
                        }
                        vn = normalize(acc, t.fn);
                    }
                }
                if (dot(vn, t.fn) < 0.05f) vn = t.fn;

                const VertKey vk{
                    static_cast<int32_t>(std::lround(t.p[c].x * 2000.0f)),
                    static_cast<int32_t>(std::lround(t.p[c].y * 2000.0f)),
                    static_cast<int32_t>(std::lround(t.p[c].z * 2000.0f)),
                    static_cast<int16_t>(std::lround(clampf(vn.x, -1.0f, 1.0f) * 1000.0f)),
                    static_cast<int16_t>(std::lround(clampf(vn.y, -1.0f, 1.0f) * 1000.0f)),
                    static_cast<int16_t>(std::lround(clampf(vn.z, -1.0f, 1.0f) * 1000.0f)),
                    t.mat,
                    t.ao[c]
                };

                auto [it, inserted] = vmap.emplace(vk, static_cast<uint32_t>(out.pos.size() / 3));
                if (inserted) {
                    out.pos.push_back(t.p[c].x);
                    out.pos.push_back(t.p[c].y);
                    out.pos.push_back(t.p[c].z);
                    out.nrm.push_back(vn.x);
                    out.nrm.push_back(vn.y);
                    out.nrm.push_back(vn.z);
                    out.col.push_back(t.mat);
                    out.col.push_back(t.ao[c]);
                    out.col.push_back(0);
                    out.col.push_back(255);
                }
                out.idx.push_back(it->second);
            }
        }
        return out;
    }

private:
    std::vector<RawTri> _tris;
    uint32_t _group_seq = 0;
};

// -------------------- Geometric Primitive Helpers --------------------

// Watertight oriented box with chamfered edges: 6 faces + 12 bevel strips + 8 corner tris.
void add_beveled_box_oriented(
    MeshBuilder &mb,
    const Vec3 &center,
    const Vec3 &ex, const Vec3 &ey, const Vec3 &ez,
    float hx, float hy, float hz,
    float bevel,
    uint8_t mat,
    const AoFn &ao_fn = combined_ao,
    float crease_deg = 42.0f,
    const std::array<uint8_t, 6> *face_mats = nullptr // +x, -x, +y, -y, +z, -z
) {
    const float b = clampf(bevel, 0.0f, std::min({hx, hy, hz}) * 0.45f);
    const uint32_t g = mb.next_group();
    const float ccos = std::cos(crease_deg * PI / 180.0f);

    auto world = [&](float lx, float ly, float lz) {
        return center + ex * lx + ey * ly + ez * lz;
    };
    auto fm = [&](int i) -> uint8_t { return face_mats ? (*face_mats)[i] : mat; };

    if (b < 1e-4f) {
        const Vec3 p000 = world(-hx, -hy, -hz);
        const Vec3 p100 = world( hx, -hy, -hz);
        const Vec3 p010 = world(-hx,  hy, -hz);
        const Vec3 p110 = world( hx,  hy, -hz);
        const Vec3 p001 = world(-hx, -hy,  hz);
        const Vec3 p101 = world( hx, -hy,  hz);
        const Vec3 p011 = world(-hx,  hy,  hz);
        const Vec3 p111 = world( hx,  hy,  hz);
        mb.add_quad(p100, p110, p111, p101, fm(0), g, 1.0f,  ex, ao_fn);
        mb.add_quad(p001, p011, p010, p000, fm(1), g, 1.0f, -ex, ao_fn);
        mb.add_quad(p010, p011, p111, p110, fm(2), g, 1.0f,  ey, ao_fn);
        mb.add_quad(p001, p000, p100, p101, fm(3), g, 1.0f, -ey, ao_fn);
        mb.add_quad(p001, p101, p111, p011, fm(4), g, 1.0f,  ez, ao_fn);
        mb.add_quad(p100, p000, p010, p110, fm(5), g, 1.0f, -ez, ao_fn);
        return;
    }

    const float ix = hx - b;
    const float iy = hy - b;
    const float iz = hz - b;

    auto vx = [&](int sx, int sy, int sz, int axis) {
        const float px = (axis == 0 ? hx : ix) * static_cast<float>(sx);
        const float py = (axis == 1 ? hy : iy) * static_cast<float>(sy);
        const float pz = (axis == 2 ? hz : iz) * static_cast<float>(sz);
        return world(px, py, pz);
    };

    mb.add_quad(vx(+1,-1,-1,0), vx(+1,+1,-1,0), vx(+1,+1,+1,0), vx(+1,-1,+1,0), fm(0), g, ccos,  ex, ao_fn);
    mb.add_quad(vx(-1,-1,+1,0), vx(-1,+1,+1,0), vx(-1,+1,-1,0), vx(-1,-1,-1,0), fm(1), g, ccos, -ex, ao_fn);
    mb.add_quad(vx(-1,+1,-1,1), vx(-1,+1,+1,1), vx(+1,+1,+1,1), vx(+1,+1,-1,1), fm(2), g, ccos,  ey, ao_fn);
    mb.add_quad(vx(-1,-1,+1,1), vx(-1,-1,-1,1), vx(+1,-1,-1,1), vx(+1,-1,+1,1), fm(3), g, ccos, -ey, ao_fn);
    mb.add_quad(vx(-1,-1,+1,2), vx(+1,-1,+1,2), vx(+1,+1,+1,2), vx(-1,+1,+1,2), fm(4), g, ccos,  ez, ao_fn);
    mb.add_quad(vx(+1,-1,-1,2), vx(-1,-1,-1,2), vx(-1,+1,-1,2), vx(+1,+1,-1,2), fm(5), g, ccos, -ez, ao_fn);

    for (int sy : {-1, 1}) {
        for (int sz : {-1, 1}) {
            const Vec3 n = normalize(ey * static_cast<float>(sy) + ez * static_cast<float>(sz));
            mb.add_quad(vx(-1, sy, sz, 1), vx(+1, sy, sz, 1), vx(+1, sy, sz, 2), vx(-1, sy, sz, 2),
                        mat, g, ccos, n, ao_fn);
        }
    }
    for (int sx : {-1, 1}) {
        for (int sz : {-1, 1}) {
            const Vec3 n = normalize(ex * static_cast<float>(sx) + ez * static_cast<float>(sz));
            mb.add_quad(vx(sx, -1, sz, 0), vx(sx, +1, sz, 0), vx(sx, +1, sz, 2), vx(sx, -1, sz, 2),
                        mat, g, ccos, n, ao_fn);
        }
    }
    for (int sx : {-1, 1}) {
        for (int sy : {-1, 1}) {
            const Vec3 n = normalize(ex * static_cast<float>(sx) + ey * static_cast<float>(sy));
            mb.add_quad(vx(sx, sy, -1, 0), vx(sx, sy, +1, 0), vx(sx, sy, +1, 1), vx(sx, sy, -1, 1),
                        mat, g, ccos, n, ao_fn);
        }
    }

    for (int sx : {-1, 1}) {
        for (int sy : {-1, 1}) {
            for (int sz : {-1, 1}) {
                const Vec3 a = vx(sx, sy, sz, 0);
                const Vec3 b_pt = vx(sx, sy, sz, 1);
                const Vec3 c = vx(sx, sy, sz, 2);
                const Vec3 n = normalize(ex * static_cast<float>(sx) +
                                         ey * static_cast<float>(sy) +
                                         ez * static_cast<float>(sz));
                const float aoa = ao_fn ? ao_fn(a, n) : 1.0f;
                const float aob = ao_fn ? ao_fn(b_pt, n) : 1.0f;
                const float aoc = ao_fn ? ao_fn(c, n) : 1.0f;
                mb.add_tri(a, b_pt, c, mat, aoa, aob, aoc, g, ccos, &n);
            }
        }
    }
}

void add_beveled_box(
    MeshBuilder &mb,
    float x0, float x1, float y0, float y1, float z0, float z1,
    float bevel, uint8_t mat,
    const AoFn &ao_fn = combined_ao,
    float crease_deg = 42.0f,
    const std::array<uint8_t, 6> *face_mats = nullptr
) {
    const Vec3 c{(x0 + x1) * 0.5f, (y0 + y1) * 0.5f, (z0 + z1) * 0.5f};
    add_beveled_box_oriented(mb, c, {1, 0, 0}, {0, 1, 0}, {0, 0, 1},
                             (x1 - x0) * 0.5f, (y1 - y0) * 0.5f, (z1 - z0) * 0.5f,
                             bevel, mat, ao_fn, crease_deg, face_mats);
}

void make_basis(const Vec3 &axis_in, Vec3 &u, Vec3 &v, Vec3 &w) {
    w = normalize(axis_in);
    const Vec3 ref = (std::abs(w.y) < 0.9f) ? Vec3{0, 1, 0} : Vec3{1, 0, 0};
    u = normalize(cross(ref, w));
    v = cross(w, u);
}

// Lofts through cross-section rings, auto-orienting outward CW winding from signed volume.
void add_loft(
    MeshBuilder &mb,
    const std::vector<std::vector<Vec3>> &rings,
    bool closed_ring,
    bool cap_start,
    bool cap_end,
    const std::function<uint8_t(size_t, size_t)> &strip_mat_fn,
    uint8_t cap_start_mat,
    uint8_t cap_end_mat,
    float crease_deg = 48.0f,
    const AoFn &ao_fn = combined_ao
) {
    if (rings.size() < 2) return;
    const size_t R = rings.size();
    const size_t M = rings[0].size();
    if (M < 3) return;
    const size_t S = closed_ring ? M : (M - 1);

    Vec3 centroid{0, 0, 0};
    size_t vcount = 0;
    for (const auto &ring : rings) {
        for (const auto &p : ring) {
            centroid = centroid + p;
            ++vcount;
        }
    }
    centroid = centroid * (1.0f / static_cast<float>(vcount));

    double signed_vol = 0.0;
    auto acc_tri_vol = [&](const Vec3 &a, const Vec3 &b, const Vec3 &c) {
        const Vec3 oa = a - centroid, ob = b - centroid, oc = c - centroid;
        signed_vol += static_cast<double>(dot(oa, cross(oc, ob)));
    };
    for (size_t r = 0; r + 1 < R; ++r) {
        for (size_t s = 0; s < S; ++s) {
            const size_t sn = (s + 1) % M;
            const Vec3 &a = rings[r][s];
            const Vec3 &b = rings[r][sn];
            const Vec3 &c = rings[r + 1][sn];
            const Vec3 &d = rings[r + 1][s];
            acc_tri_vol(a, b, c);
            acc_tri_vol(a, c, d);
        }
    }
    if (cap_start && closed_ring) {
        Vec3 cs{0, 0, 0};
        for (const auto &p : rings[0]) cs = cs + p;
        cs = cs * (1.0f / static_cast<float>(M));
        for (size_t s = 0; s < M; ++s) {
            acc_tri_vol(cs, rings[0][(s + 1) % M], rings[0][s]);
        }
    }
    if (cap_end && closed_ring) {
        Vec3 ce{0, 0, 0};
        for (const auto &p : rings[R - 1]) ce = ce + p;
        ce = ce * (1.0f / static_cast<float>(M));
        for (size_t s = 0; s < M; ++s) {
            acc_tri_vol(ce, rings[R - 1][s], rings[R - 1][(s + 1) % M]);
        }
    }
    const bool flip = (signed_vol < 0.0);
    const uint32_t g = mb.next_group();
    const float ccos = std::cos(crease_deg * PI / 180.0f);

    for (size_t r = 0; r + 1 < R; ++r) {
        for (size_t s = 0; s < S; ++s) {
            const size_t sn = (s + 1) % M;
            const Vec3 &a = rings[r][s];
            const Vec3 &b = rings[r][sn];
            const Vec3 &c = rings[r + 1][sn];
            const Vec3 &d = rings[r + 1][s];
            const uint8_t m = strip_mat_fn(r, s);
            if (!flip) {
                mb.add_quad_cw(a, b, c, d, m, g, ccos, ao_fn);
            } else {
                mb.add_quad_cw(a, d, c, b, m, g, ccos, ao_fn);
            }
        }
    }

    auto cap_ring = [&](const std::vector<Vec3> &ring, bool is_end, uint8_t mat) {
        Vec3 ctr{0, 0, 0};
        for (const auto &p : ring) ctr = ctr + p;
        ctr = ctr * (1.0f / static_cast<float>(M));
        const uint32_t gc = mb.next_group();
        Vec3 avg_n{0, 0, 0};
        for (size_t s = 0; s < M; ++s) {
            const Vec3 &p0 = ring[s];
            const Vec3 &p1 = ring[(s + 1) % M];
            avg_n = avg_n + (is_end ? cross(p1 - ctr, p0 - ctr) : cross(p0 - ctr, p1 - ctr));
        }
        if (flip) avg_n = -avg_n;
        avg_n = normalize(avg_n, {0, 1, 0});
        for (size_t s = 0; s < M; ++s) {
            const Vec3 &p0 = ring[s];
            const Vec3 &p1 = ring[(s + 1) % M];
            const float ao_c = ao_fn ? ao_fn(ctr, avg_n) : 1.0f;
            const float ao_0 = ao_fn ? ao_fn(p0, avg_n) : 1.0f;
            const float ao_1 = ao_fn ? ao_fn(p1, avg_n) : 1.0f;
            if ((is_end && !flip) || (!is_end && flip)) {
                mb.add_tri(ctr, p0, p1, mat, ao_c, ao_0, ao_1, gc, 1.0f, &avg_n);
            } else {
                mb.add_tri(ctr, p1, p0, mat, ao_c, ao_1, ao_0, gc, 1.0f, &avg_n);
            }
        }
    };

    if (cap_start && closed_ring) cap_ring(rings[0], false, cap_start_mat);
    if (cap_end && closed_ring) cap_ring(rings[R - 1], true, cap_end_mat);
}

void add_lathe(
    MeshBuilder &mb,
    const Vec3 &origin,
    const Vec3 &axis,
    const std::vector<Vec2> &profile, // x = radius, y = axial offset along +axis
    int segs,
    const std::function<uint8_t(size_t)> &seg_mat_fn,
    bool cap_start = true,
    bool cap_end = true,
    float crease_deg = 52.0f,
    const AoFn &ao_fn = combined_ao
) {
    Vec3 u, v, w;
    make_basis(axis, u, v, w);
    std::vector<std::vector<Vec3>> rings(profile.size());
    for (size_t i = 0; i < profile.size(); ++i) {
        rings[i].reserve(segs);
        const float r = std::max(0.001f, profile[i].x);
        const float h = profile[i].y;
        for (int s = 0; s < segs; ++s) {
            const float a = static_cast<float>(s) * (2.0f * PI / static_cast<float>(segs));
            rings[i].push_back(origin + w * h + (u * std::cos(a) + v * std::sin(a)) * r);
        }
    }
    add_loft(mb, rings, true, cap_start, cap_end,
             [&](size_t r, size_t) { return seg_mat_fn(r); },
             seg_mat_fn(0), seg_mat_fn(profile.size() > 1 ? profile.size() - 2 : 0),
             crease_deg, ao_fn);
}

void add_tube(
    MeshBuilder &mb, const Vec3 &a, const Vec3 &b, float ra, float rb, int segs,
    uint8_t mat, bool cap_a = true, bool cap_b = true, const AoFn &ao_fn = combined_ao
) {
    const Vec3 d = b - a;
    const float L = length(d);
    if (L < 1e-5f) return;
    add_lathe(mb, a, d * (1.0f / L), {{ra, 0.0f}, {rb, L}}, segs,
              [mat](size_t) { return mat; }, cap_a, cap_b, 55.0f, ao_fn);
}

void add_poly_extrude(
    MeshBuilder &mb,
    const Vec3 &origin,
    const Vec3 &ex, const Vec3 &ey, const Vec3 &ez,
    const std::vector<Vec2> &poly_ccw,
    float depth,
    float bevel,
    uint8_t mat,
    const AoFn &ao_fn = combined_ao,
    float crease_deg = 42.0f
) {
    const size_t N = poly_ccw.size();
    if (N < 3) return;
    Vec2 ctr{0, 0};
    for (const auto &q : poly_ccw) { ctr.x += q.x; ctr.y += q.y; }
    ctr.x /= static_cast<float>(N);
    ctr.y /= static_cast<float>(N);

    auto inset_poly = [&](float amt) {
        std::vector<Vec2> out(N);
        for (size_t i = 0; i < N; ++i) {
            const Vec2 d{poly_ccw[i].x - ctr.x, poly_ccw[i].y - ctr.y};
            const float l = std::sqrt(d.x * d.x + d.y * d.y);
            const float s = (l > 1e-4f) ? clampf((l - amt) / l, 0.25f, 1.0f) : 1.0f;
            out[i] = {ctr.x + d.x * s, ctr.y + d.y * s};
        }
        return out;
    };

    auto lift = [&](const std::vector<Vec2> &p2, float z) {
        std::vector<Vec3> r;
        r.reserve(N);
        for (const auto &q : p2) r.push_back(origin + ex * q.x + ey * q.y + ez * z);
        return r;
    };

    const float b = clampf(bevel, 0.0f, depth * 0.4f);
    std::vector<std::vector<Vec3>> rings;
    if (b > 1e-4f) {
        const auto inner = inset_poly(b);
        rings.push_back(lift(inner, 0.0f));
        rings.push_back(lift(poly_ccw, b));
        rings.push_back(lift(poly_ccw, depth - b));
        rings.push_back(lift(inner, depth));
    } else {
        rings.push_back(lift(poly_ccw, 0.0f));
        rings.push_back(lift(poly_ccw, depth));
    }
    add_loft(mb, rings, true, true, true,
             [mat](size_t, size_t) { return mat; }, mat, mat, crease_deg, ao_fn);
}

// Raised mitered frame wrapping an inner plate sitting just proud of the parent surface so it is never buried.
void add_framed_panel(
    MeshBuilder &mb,
    const Vec3 &center,
    const Vec3 &right, const Vec3 &up, const Vec3 &normal,
    float w, float h, float frame_w, float frame_proud, float recess_depth,
    uint8_t frame_mat, uint8_t inner_mat,
    float bevel = 0.012f,
    const AoFn &ao_fn = combined_ao
) {
    const float hw = w * 0.5f;
    const float hh = h * 0.5f;
    const float ih = std::max(0.02f, hh - frame_w);

    const float inner_top = 0.016f;
    const float frame_top = inner_top + std::max(0.018f, recess_depth);
    const float frame_bot = -std::max(0.025f, frame_proud);
    add_beveled_box_oriented(
        mb, center + normal * (inner_top * 0.5f - 0.004f),
        right, up, normal, std::max(0.02f, hw - frame_w * 0.5f), std::max(0.02f, hh - frame_w * 0.5f),
        inner_top * 0.5f + 0.004f, 0.003f, inner_mat,
        [&](const Vec3 &p, const Vec3 &n) { return (ao_fn ? ao_fn(p, n) : 1.0f) * 0.78f; }, 35.0f
    );

    const float bar_hz = (frame_top - frame_bot) * 0.5f;
    const float bar_cz = (frame_top + frame_bot) * 0.5f;
    add_beveled_box_oriented(mb, center + up * (hh - frame_w * 0.5f) + normal * bar_cz,
                             right, up, normal, hw, frame_w * 0.5f, bar_hz, bevel, frame_mat, ao_fn);
    add_beveled_box_oriented(mb, center - up * (hh - frame_w * 0.5f) + normal * bar_cz,
                             right, up, normal, hw, frame_w * 0.5f, bar_hz, bevel, frame_mat, ao_fn);
    add_beveled_box_oriented(mb, center + right * (hw - frame_w * 0.5f) + normal * bar_cz,
                             right, up, normal, frame_w * 0.5f, ih, bar_hz, bevel, frame_mat, ao_fn);
    add_beveled_box_oriented(mb, center - right * (hw - frame_w * 0.5f) + normal * bar_cz,
                             right, up, normal, frame_w * 0.5f, ih, bar_hz, bevel, frame_mat, ao_fn);
}

// Stadium (rounded-end) viewport with glass placed proud of the uncut hull skin inside a deeper bezel ring.
void add_stadium_viewport(
    MeshBuilder &mb,
    const Vec3 &center,
    const Vec3 &right, const Vec3 &up, const Vec3 &normal,
    float w, float h, float frame_w, float proud, float recess,
    uint8_t frame_mat, uint8_t glass_mat,
    int arc_segs = 10,
    const AoFn &ao_fn = combined_ao
) {
    const float r_in = h * 0.5f;
    const float r_out = r_in + frame_w;
    const float straight = std::max(0.01f, (w - h) * 0.5f);

    std::vector<Vec2> outer_pts, inner_pts;
    outer_pts.reserve(arc_segs * 2 + 2);
    inner_pts.reserve(arc_segs * 2 + 2);
    for (int i = 0; i <= arc_segs; ++i) {
        const float a = -PI * 0.5f + PI * static_cast<float>(i) / static_cast<float>(arc_segs);
        outer_pts.push_back({straight + r_out * std::cos(a), r_out * std::sin(a)});
        inner_pts.push_back({straight + r_in * std::cos(a), r_in * std::sin(a)});
    }
    for (int i = 0; i <= arc_segs; ++i) {
        const float a = PI * 0.5f + PI * static_cast<float>(i) / static_cast<float>(arc_segs);
        outer_pts.push_back({-straight + r_out * std::cos(a), r_out * std::sin(a)});
        inner_pts.push_back({-straight + r_in * std::cos(a), r_in * std::sin(a)});
    }

    const size_t N = outer_pts.size();
    std::vector<std::vector<Vec3>> ring_sections(N);
    const float z0 = -0.055f;
    const float z1 = 0.018f + std::max(proud, recess);
    const float bv = frame_w * 0.25f;
    for (size_t i = 0; i < N; ++i) {
        const Vec2 &op = outer_pts[i];
        const Vec2 &ip = inner_pts[i];
        const Vec2 dir = {op.x - ip.x, op.y - ip.y};
        const float dl = std::sqrt(dir.x * dir.x + dir.y * dir.y);
        const Vec2 d = {dir.x / dl, dir.y / dl};
        const Vec2 ob{op.x - d.x * bv, op.y - d.y * bv};
        const Vec2 ib{ip.x + d.x * bv, ip.y + d.y * bv};
        ring_sections[i] = {
            center + right * op.x + up * op.y + normal * z0,
            center + right * op.x + up * op.y + normal * (z1 - bv * 0.5f),
            center + right * ob.x + up * ob.y + normal * z1,
            center + right * ib.x + up * ib.y + normal * z1,
            center + right * ip.x + up * ip.y + normal * (z1 - bv * 0.5f),
            center + right * ip.x + up * ip.y + normal * z0,
        };
    }
    ring_sections.push_back(ring_sections[0]);
    add_loft(mb, ring_sections, true, false, false,
             [frame_mat](size_t, size_t) { return frame_mat; }, frame_mat, frame_mat, 45.0f, ao_fn);

    add_poly_extrude(mb, center - normal * 0.012f, right, up, normal, inner_pts, 0.032f, 0.003f, glass_mat,
                     [&](const Vec3 &p, const Vec3 &n) { return (ao_fn ? ao_fn(p, n) : 1.0f) * 0.76f; }, 30.0f);
}

// -------------------- Hull Outer Cross-Section Profile --------------------

// Smooth swell factor: 1.0 on z <= 9.6, tapers smoothly to 0.0 at z = 12.0.
float hull_swell(float z) {
    if (z <= 9.6f) return 1.0f;
    if (z >= 12.0f) return 0.0f;
    return 1.0f - smoothstep(9.6f, 12.0f, z);
}

constexpr int PROFILE_PTS = 14;
std::array<Vec2, PROFILE_PTS> half_profile(float z) {
    static constexpr std::array<Vec2, PROFILE_PTS> SLIM = {{
        {0.00f, 0.00f}, // 0 keel center
        {1.25f, 0.00f}, // 1 flat skid
        {2.25f, 0.02f}, // 2
        {2.82f, 0.08f}, // 3
        {3.10f, 0.185f},// 4 sub-deck seam line (keeps lower hull strictly convex)
        {3.22f, 0.36f}, // 5
        {3.25f, 0.62f}, // 6
        {3.25f, 0.96f}, // 7
        {3.25f, 1.32f}, // 8
        {3.25f, 1.66f}, // 9
        {3.25f, 1.98f}, // 10
        {3.25f, 2.24f}, // 11
        {3.25f, 2.35f}, // 12 chamfer start
        {3.22f, 2.40f}, // 13 top rim outer edge
    }};
    static constexpr std::array<Vec2, PROFILE_PTS> SWOL = {{
        {0.00f, 0.00f}, // 0 keel center
        {1.80f, 0.00f}, // 1 flat skid
        {3.15f, 0.03f}, // 2
        {3.95f, 0.10f}, // 3
        {4.39f, 0.185f},// 4 sub-deck seam line
        {4.72f, 0.42f}, // 5
        {4.80f, 0.72f}, // 6 widest foot x = 4.2 / 13.8
        {4.70f, 1.04f}, // 7 wing root blend
        {4.46f, 1.38f}, // 8
        {4.12f, 1.72f}, // 9 sloped viewport cheek
        {3.76f, 2.04f}, // 10
        {3.46f, 2.26f}, // 11
        {3.32f, 2.35f}, // 12 chamfer start
        {3.22f, 2.40f}, // 13 top rim outer edge
    }};

    const float s = hull_swell(z);
    std::array<Vec2, PROFILE_PTS> out;
    for (int i = 0; i < PROFILE_PTS; ++i) {
        out[i] = {lerpf(SLIM[i].x, SWOL[i].x, s), lerpf(SLIM[i].y, SWOL[i].y, s)};
    }
    return out;
}

void sample_hull_side(float z, float y, float &out_u, Vec3 &out_n) {
    const auto p = half_profile(z);
    const auto p_dz = half_profile(z + 0.05f);
    for (int i = 4; i + 1 < PROFILE_PTS; ++i) {
        if (y >= p[i].y && y <= p[i + 1].y) {
            const float t = (y - p[i].y) / std::max(1e-4f, p[i + 1].y - p[i].y);
            out_u = lerpf(p[i].x, p[i + 1].x, t);
            const float u_next = lerpf(p_dz[i].x, p_dz[i + 1].x, t);
            const Vec3 dy_v{p[i + 1].x - p[i].x, p[i + 1].y - p[i].y, 0.0f};
            const Vec3 dz_v{u_next - out_u, 0.0f, 0.05f};
            out_n = normalize(cross(dz_v, dy_v));
            if (out_n.x < 0.0f) out_n = -out_n;
            return;
        }
    }
    out_u = SLIM_HW;
    out_n = {1, 0, 0};
}

// -------------------- HULL Sub-Assemblies --------------------

void build_lower_hull_and_deck(MeshBuilder &mb) {
    const std::vector<float> zs = {
        3.70f, 4.00f, 5.50f, 7.00f, 8.50f, 9.60f, 10.10f, 10.60f, 11.10f, 11.60f, 12.00f,
        14.00f, 16.00f, 18.00f
    };

    std::vector<std::vector<Vec3>> rings;
    rings.reserve(zs.size());
    for (float z : zs) {
        const auto hp = half_profile(z);
        std::vector<Vec3> r;
        for (int i = 4; i >= 1; --i) r.push_back({CX - hp[i].x, hp[i].y, z});
        r.push_back({CX, 0.0f, z});
        for (int i = 1; i <= 4; ++i) r.push_back({CX + hp[i].x, hp[i].y, z});
        rings.push_back(std::move(r));
    }

    add_loft(mb, rings, true, true, true,
             [](size_t, size_t s) -> uint8_t {
                 return (s <= 7) ? M_KEEL : M_RUBBER;
             },
             M_KEEL, M_KEEL, 42.0f, exterior_ao);

    // 1.0 x 1.0 grating deck plates inside x = 5.95..12.05, z = 4.00..18.00, top at y = 0.20.
    for (int iz = 4; iz < 18; ++iz) {
        for (int ix = 6; ix < 12; ++ix) {
            const float x0 = (ix == 6) ? (IN_X_MIN + 0.01f) : (static_cast<float>(ix) + 0.015f);
            const float x1 = (ix == 11) ? (IN_X_MAX - 0.01f) : (static_cast<float>(ix + 1) - 0.015f);
            const float z0 = (iz == 4) ? (Z_STERN_IN + 0.01f) : (static_cast<float>(iz) + 0.015f);
            const float z1 = (iz == 17) ? (Z_BOW_IN - 0.01f) : (static_cast<float>(iz + 1) - 0.015f);
            add_beveled_box(mb, x0, x1, 0.16f, DECK_Y, z0, z1, 0.008f, M_DECK, interior_ao, 32.0f);
            for (int k = 0; k < 2; ++k) {
                const float sz = lerpf(z0 + 0.24f, z1 - 0.24f, static_cast<float>(k));
                add_beveled_box(mb, x0 + 0.05f, x1 - 0.05f, DECK_Y - 0.003f, DECK_Y + 0.004f,
                                sz - 0.025f, sz + 0.025f, 0.002f, M_HULL_DARK, interior_ao, 25.0f);
            }
        }
    }
}

void build_side_wall(MeshBuilder &mb, bool starboard, float z_start, float z_end) {
    std::vector<float> zs;
    const float step_candidates[] = {
        3.70f, 4.00f, 5.20f, 6.40f, 7.60f, 8.80f, 9.80f, 10.20f,
        10.45f, 10.70f, 10.95f, 11.20f, 11.45f, 11.70f, 11.90f, 12.00f,
        12.20f, 12.60f, 13.40f, 14.80f, 16.00f, 17.00f, 18.00f
    };
    zs.push_back(z_start);
    for (float z : step_candidates) {
        if (z > z_start + 0.02f && z < z_end - 0.02f) zs.push_back(z);
    }
    zs.push_back(z_end);

    const float sign = starboard ? 1.0f : -1.0f;
    const float in_x = starboard ? IN_X_MAX : IN_X_MIN;

    std::vector<std::vector<Vec3>> rings;
    rings.reserve(zs.size());
    for (float z : zs) {
        const auto hp = half_profile(z);
        std::vector<Vec3> r;
        r.push_back({in_x, 0.185f, z});
        for (int i = 4; i < PROFILE_PTS; ++i) {
            r.push_back({CX + sign * hp[i].x, hp[i].y, z});
        }
        r.push_back({in_x, WALL_TOP_Y, z});
        r.push_back({in_x, 0.32f, z});
        rings.push_back(std::move(r));
    }

    add_loft(mb, rings, true, true, true,
             [](size_t, size_t s) -> uint8_t {
                 if (s == 0) return M_KEEL;
                 if (s >= 1 && s <= 8) return (s == 1) ? M_HULL_DARK : M_HULL;
                 if (s == 9) return M_HULL;
                 if (s == 10) return M_CREAM;
                 if (s == 11) return M_WALL_TEAL;
                 return M_RUBBER;
             },
             M_HULL_DARK, M_HULL_DARK, 38.0f, combined_ao);
}

void build_stern_and_thrusters(MeshBuilder &mb) {
    const auto hp = half_profile(4.0f);
    std::vector<std::vector<Vec3>> rings;
    for (float z : {Z_STERN_OUT, Z_STERN_IN}) {
        std::vector<Vec3> r;
        for (int i = 1; i < PROFILE_PTS; ++i) r.push_back({CX + hp[i].x, hp[i].y, z});
        for (int i = PROFILE_PTS - 1; i >= 1; --i) r.push_back({CX - hp[i].x, hp[i].y, z});
        rings.push_back(std::move(r));
    }
    add_loft(mb, rings, true, true, true,
             [](size_t, size_t s) -> uint8_t {
                 if (s == 12) return M_CREAM;
                 return (s >= 1 && s <= 2) || (s >= 22 && s <= 23) ? M_KEEL : M_HULL;
             },
             M_HULL_DARK, M_WALL_TEAL, 36.0f, combined_ao);

    add_beveled_box(mb, IN_X_MIN + 0.01f, IN_X_MAX - 0.01f, 0.20f, 0.32f, 4.00f, 4.04f, 0.008f, M_RUBBER, interior_ao);

    // Two deep ringed thruster nozzles extending aft (-z) outside the stern
    for (float tx : {7.45f, 10.55f}) {
        const Vec3 origin{tx, 1.18f, 3.72f};
        const std::vector<Vec2> nozzle_prof = {
            {0.52f, 0.00f},
            {0.50f, 0.22f},
            {0.46f, 0.45f},
            {0.49f, 0.52f},
            {0.49f, 0.78f},
            {0.45f, 0.84f},
            {0.39f, 0.84f},
            {0.36f, 0.72f},
            {0.34f, 0.18f},
            {0.18f, 0.18f},
        };
        add_lathe(mb, origin, {0, 0, -1}, nozzle_prof, 28,
                  [](size_t s) -> uint8_t {
                      if (s == 2 || s == 3 || s == 4) return M_METAL;
                      if (s == 5 || s == 6) return M_RUBBER;
                      return M_HULL_DARK;
                  },
                  true, true, 48.0f, exterior_ao);

        add_lathe(mb, origin + Vec3{0, 0, -0.14f}, {0, 0, -1},
                  {{0.16f, 0.0f}, {0.14f, 0.35f}, {0.06f, 0.50f}}, 16,
                  [](size_t) { return M_METAL; }, true, true, 55.0f, exterior_ao);
        add_lathe(mb, origin + Vec3{0, 0, -0.20f}, {0, 0, -1},
                  {{0.33f, 0.0f}, {0.33f, 0.06f}, {0.18f, 0.06f}, {0.18f, 0.0f}}, 24,
                  [](size_t) { return M_RUBBER; }, true, true, 45.0f, exterior_ao);
        add_lathe(mb, origin + Vec3{0, 0, -0.28f}, {0, 0, -1},
                  {{0.24f, 0.0f}, {0.24f, 0.03f}, {0.18f, 0.03f}, {0.18f, 0.0f}}, 24,
                  [](size_t) { return M_GLASS; }, true, true, 45.0f, exterior_ao);
        for (int k = 0; k < 5; ++k) {
            const float a = static_cast<float>(k) * (2.0f * PI / 5.0f);
            const Vec3 rdir{std::cos(a), std::sin(a), 0.0f};
            const Vec3 tdir{-std::sin(a), std::cos(a), 0.0f};
            add_beveled_box_oriented(mb, origin + rdir * 0.25f + Vec3{0, 0, -0.36f},
                                     rdir, tdir, {0, 0, 1}, 0.13f, 0.015f, 0.08f, 0.004f,
                                     M_METAL, exterior_ao);
        }
    }

    // Stern recessed vents & mooring lugs
    add_framed_panel(mb, {CX, 1.72f, 3.68f}, {-1, 0, 0}, {0, 1, 0}, {0, 0, -1},
                     1.75f, 0.44f, 0.07f, 0.04f, 0.05f, M_HULL_DARK, M_RUBBER, 0.015f, exterior_ao);
    for (int i = 0; i < 6; ++i) {
        const float vy = 1.57f + static_cast<float>(i) * 0.06f;
        add_beveled_box(mb, CX - 0.80f, CX + 0.80f, vy - 0.014f, vy + 0.014f, 3.62f, 3.68f,
                        0.004f, M_METAL, exterior_ao);
    }
    add_framed_panel(mb, {CX, 0.90f, 3.68f}, {-1, 0, 0}, {0, 1, 0}, {0, 0, -1},
                     1.10f, 0.55f, 0.06f, 0.03f, 0.04f, M_METAL, M_RUBBER, 0.012f, exterior_ao);
    for (float lx : {6.3f, 11.7f}) {
        add_beveled_box(mb, lx - 0.10f, lx + 0.10f, 2.02f, 2.26f, 3.55f, 3.74f, 0.02f, M_METAL, exterior_ao);
    }
}

void build_wing(MeshBuilder &mb, bool starboard) {
    const float sign = starboard ? 1.0f : -1.0f;
    // Exact stripe split at |x - 9| = 6.86..7.14 (x = 1.86..2.14 / 15.86..16.14)
    const std::vector<float> us = {4.35f, 5.00f, 6.00f, 6.86f, 7.14f, 8.00f, 8.80f};

    auto wing_station = [&](float u) {
        const float span_t = clampf((u - 5.0f) / (8.80f - 5.0f), 0.0f, 1.0f);
        const float z_te = lerpf(3.00f, 2.20f, span_t);
        const float z_le = lerpf(11.00f, 6.00f, span_t);
        const float y_top = lerpf(1.10f, 0.65f, span_t);
        const float thick = lerpf(0.45f, 0.20f, span_t);
        return std::array<float, 4>{z_te, z_le, y_top, y_top - thick};
    };

    std::vector<std::vector<Vec3>> rings;
    rings.reserve(us.size());
    for (float u : us) {
        const auto st = wing_station(u);
        const float z_te = st[0], z_le = st[1], y_top = st[2], y_bot = st[3];
        const float chord = z_le - z_te;
        const float yc = 0.5f * (y_top + y_bot);
        const float ht = 0.5f * (y_top - y_bot);

        std::vector<Vec3> r;
        for (int i = 0; i <= 7; ++i) {
            const float f = static_cast<float>(i) / 7.0f;
            const float t = f * f * (1.25f - 0.25f * f);
            const float camber = std::sqrt(std::max(0.0f, 1.0f - (2.0f * t - 1.0f) * (2.0f * t - 1.0f)));
            const float top_h = (t < 0.02f) ? 0.0f : lerpf(0.35f, 1.0f, camber) * (1.0f - 0.85f * t * t);
            const float y = (i == 7) ? (yc + 0.02f * ht) : (yc + ht * clampf(top_h, 0.02f, 1.0f));
            r.push_back({CX + sign * u, y, z_le - t * chord});
        }
        for (int i = 6; i >= 1; --i) {
            const float f = static_cast<float>(i) / 7.0f;
            const float t = f * f * (1.25f - 0.25f * f);
            const float camber = std::sqrt(std::max(0.0f, 1.0f - (2.0f * t - 1.0f) * (2.0f * t - 1.0f)));
            const float bot_h = lerpf(0.25f, 1.0f, camber) * (1.0f - 0.72f * t * t);
            r.push_back({CX + sign * u, yc - ht * clampf(bot_h, 0.08f, 1.0f), z_le - t * chord});
        }
        rings.push_back(std::move(r));
    }

    add_loft(mb, rings, true, true, true,
             [](size_t r, size_t s) -> uint8_t {
                 const bool is_top = (s <= 6);
                 if (r == 3 && is_top) return M_YELLOW;
                 if (r == 3 && !is_top) return M_KEEL;
                 return is_top ? M_HULL : M_KEEL;
             },
             M_HULL, M_HULL_DARK, 44.0f, exterior_ao);

    // Smooth concave wing-root fillet
    std::vector<std::vector<Vec3>> fillet_rings;
    for (float z : {3.90f, 4.80f, 6.00f, 7.20f, 8.40f, 9.50f, 10.40f}) {
        float hu = 0.0f, hu_hi = 0.0f;
        Vec3 hn, hn_hi;
        sample_hull_side(z, 1.15f, hu, hn);
        sample_hull_side(z, 1.48f, hu_hi, hn_hi);
        const float yw = 1.09f;
        const float uw = hu + 0.45f;
        std::vector<Vec3> r;
        r.push_back({CX + sign * (hu - 0.25f), yw - 0.12f, z});
        r.push_back({CX + sign * (uw), yw - 0.02f, z});
        for (int k = 1; k <= 4; ++k) {
            const float a = static_cast<float>(k) * (PI * 0.5f / 4.0f);
            const float fu = lerpf(uw, hu_hi, 1.0f - std::cos(a));
            const float fy = lerpf(yw, 1.48f, 1.0f - std::sin(PI * 0.5f - a));
            r.push_back({CX + sign * fu, fy, z});
        }
        r.push_back({CX + sign * (hu_hi - 0.25f), 1.48f, z});
        fillet_rings.push_back(std::move(r));
    }
    add_loft(mb, fillet_rings, true, true, true,
             [](size_t, size_t) { return M_HULL; }, M_HULL, M_HULL, 48.0f, exterior_ao);

    auto wing_top_pt = [&](float u, float z, Vec3 &n_out) -> Vec3 {
        const auto st = wing_station(u);
        const float span_t = clampf((u - 5.0f) / 3.8f, 0.0f, 1.0f);
        const float t = clampf((st[1] - z) / std::max(0.2f, st[1] - st[0]), 0.0f, 1.0f);
        const float yc = 0.5f * (st[2] + st[3]);
        const float ht = 0.5f * (st[2] - st[3]);
        const float camber = std::sqrt(std::max(0.0f, 1.0f - (2.0f * t - 1.0f) * (2.0f * t - 1.0f)));
        const float y = yc + ht * clampf(lerpf(0.35f, 1.0f, camber) * (1.0f - 0.85f * t * t), 0.02f, 1.0f);
        n_out = normalize({-sign * 0.118f * (1.0f - 0.2f * span_t), 1.0f, 0.05f});
        return {CX + sign * u, y, z};
    };

    // Recessed dark slot (0.9 x 0.25)
    {
        Vec3 wn;
        const Vec3 sc = wing_top_pt(5.85f, 6.60f, wn);
        Vec3 right = normalize(Vec3{sign, 0.0f, 0.0f} - wn * (sign * wn.x));
        Vec3 fwd = normalize(cross(right, wn));
        if (fwd.z < 0.0f) fwd = -fwd;
        add_framed_panel(mb, sc + wn * 0.012f, right, fwd, wn, 0.90f, 0.25f, 0.045f, 0.035f, 0.045f,
                         M_HULL_DARK, M_RUBBER, 0.008f, exterior_ao);
    }

    // Raised darker hull panels
    for (float pz : {4.70f, 8.20f}) {
        const float pu = (pz < 6.0f) ? 5.65f : 5.55f;
        Vec3 wn;
        const Vec3 pc = wing_top_pt(pu, pz, wn);
        Vec3 right = normalize(Vec3{sign, 0.0f, 0.0f} - wn * (sign * wn.x));
        Vec3 fwd = normalize(cross(right, wn));
        if (fwd.z < 0.0f) fwd = -fwd;
        add_beveled_box_oriented(mb, pc + wn * 0.015f, right, fwd, wn,
                                 0.62f, (pz < 6.0f) ? 0.58f : 0.45f, 0.018f, 0.012f, M_HULL_DARK, exterior_ao);
    }

    // Wingtip bumper pod + nav light
    const float x_tip = CX + sign * 8.80f;
    add_beveled_box(mb, x_tip - 0.14f, x_tip + 0.14f, 0.44f, 0.68f, 2.35f, 5.85f,
                    0.06f, M_RUBBER, exterior_ao, 50.0f);
    add_beveled_box(mb, x_tip + sign * 0.08f - 0.06f, x_tip + sign * 0.08f + 0.06f,
                    0.50f, 0.62f, 5.45f, 5.75f, 0.02f, M_LAMP, exterior_ao, 45.0f);
}

// Bow cross-section parameters for z in [18.0 .. 23.4].
float bow_top_y(float z) {
    if (z <= Z_BOW_SLOPE_START) return WALL_TOP_Y;
    const float t = clampf((z - Z_BOW_SLOPE_START) / (Z_BOW_TIP - Z_BOW_SLOPE_START), 0.0f, 1.0f);
    return lerpf(WALL_TOP_Y, 0.95f, t);
}

float bow_half_w(float z) {
    // Hold full slim width across z = 18.0..18.5 so bow mates seamlessly with roof and side walls.
    if (z <= Z_BOW_SLOPE_START) return SLIM_HW;
    const float t = clampf((z - Z_BOW_SLOPE_START) / (Z_BOW_TIP - Z_BOW_SLOPE_START), 0.0f, 1.0f);
    return lerpf(SLIM_HW, 1.80f, std::pow(t, 1.05f));
}

float bow_keel_y(float z) {
    if (z <= Z_BOW_SLOPE_START) return 0.00f;
    const float t = clampf((z - Z_BOW_SLOPE_START) / (Z_BOW_TIP - Z_BOW_SLOPE_START), 0.0f, 1.0f);
    return lerpf(0.00f, 0.34f, t * t);
}

std::array<Vec3, 14> bow_ring(float z) {
    const float yt = bow_top_y(z);
    const float yb = bow_keel_y(z);
    const bool nose_cap = (z > Z_BOW_TIP);
    const float nt = nose_cap ? clampf((z - Z_BOW_TIP) / 0.50f, 0.0f, 1.0f) : 0.0f;
    const float hw = nose_cap ? lerpf(1.80f, 1.02f, nt) : bow_half_w(z);
    const float y0 = nose_cap ? lerpf(yb, yt, 0.28f * nt) : yb;
    const float y1 = nose_cap ? lerpf(yt, 0.72f, nt) : yt;
    const float h = y1 - y0;
    const float t_slope = clampf((z - Z_BOW_SLOPE_START) / (Z_BOW_TIP - Z_BOW_SLOPE_START), 0.0f, 1.0f);

    const float top_deck_hw = lerpf(hw * 0.99f, hw * 0.58f, smoothstep(0.0f, 0.30f, t_slope));
    const float sh_drop = lerpf(0.00f, 0.22f * h, smoothstep(0.0f, 0.30f, t_slope));
    const float upper_hw = lerpf(hw, hw * 0.94f, smoothstep(0.0f, 0.35f, t_slope));
    const float upper_y = lerpf(y1 - 0.10f, y0 + 0.62f * h, smoothstep(0.0f, 0.28f, t_slope));

    return {{
        {CX, y1, z},
        {CX + top_deck_hw * 0.62f, y1 - 0.01f * t_slope, z},
        {CX + top_deck_hw, y1 - sh_drop, z},
        {CX + upper_hw, upper_y, z},
        {CX + hw, y0 + 0.36f * h, z},
        {CX + hw * 0.90f, y0 + 0.12f * h, z},
        {CX + hw * 0.52f, y0, z},
        {CX, y0, z},
        {CX - hw * 0.52f, y0, z},
        {CX - hw * 0.90f, y0 + 0.12f * h, z},
        {CX - hw, y0 + 0.36f * h, z},
        {CX - upper_hw, upper_y, z},
        {CX - top_deck_hw, y1 - sh_drop, z},
        {CX - top_deck_hw * 0.62f, y1 - 0.01f * t_slope, z},
    }};
}

// Places a flush beveled polygon window (glass strictly outside hull surface, framed by deeper perimeter bars).
void add_surface_pane(
    MeshBuilder &mb,
    const Vec3 &a, const Vec3 &b, const Vec3 &c, const Vec3 &d,
    bool is_tri, float frame_w, float frame_h, uint8_t frame_mat, uint8_t glass_mat, const Vec3 &expected_out
) {
    Vec3 ctr = is_tri ? (a + b + c) * (1.0f / 3.0f) : (a + b + c + d) * 0.25f;
    Vec3 n = normalize(cross(c - a, b - a), expected_out);
    if (dot(n, expected_out) < 0.0f) n = -n;

    Vec3 ex = normalize(b - a);
    Vec3 ey = normalize(cross(n, ex));
    auto to2 = [&](const Vec3 &p) -> Vec2 {
        const Vec3 q = p - ctr;
        return {dot(q, ex), dot(q, ey)};
    };
    std::vector<Vec2> outer = is_tri
        ? std::vector<Vec2>{to2(a), to2(b), to2(c)}
        : std::vector<Vec2>{to2(a), to2(b), to2(c), to2(d)};

    float signed_area = 0.0f;
    for (size_t i = 0; i < outer.size(); ++i) {
        const Vec2 &p0 = outer[i];
        const Vec2 &p1 = outer[(i + 1) % outer.size()];
        signed_area += p0.x * p1.y - p1.x * p0.y;
    }
    if (signed_area < 0.0f) std::reverse(outer.begin(), outer.end());

    std::vector<Vec2> inner(outer.size());
    for (size_t i = 0; i < outer.size(); ++i) {
        const float l = std::sqrt(outer[i].x * outer[i].x + outer[i].y * outer[i].y);
        const float s = (l > 1e-4f) ? clampf((l - frame_w) / l, 0.35f, 1.0f) : 1.0f;
        inner[i] = {outer[i].x * s, outer[i].y * s};
    }

    add_poly_extrude(mb, ctr - n * 0.025f, ex, ey, n, inner, 0.048f, 0.003f, glass_mat, exterior_ao, 30.0f);

    const size_t N = outer.size();
    for (size_t i = 0; i < N; ++i) {
        const Vec2 p0 = outer[i];
        const Vec2 p1 = outer[(i + 1) % N];
        const Vec2 edge{p1.x - p0.x, p1.y - p0.y};
        const float el = std::sqrt(edge.x * edge.x + edge.y * edge.y);
        if (el < 1e-4f) continue;
        const Vec2 ed{edge.x / el, edge.y / el};
        const Vec2 in_n{-ed.y, ed.x};
        const Vec2 mid2{(p0.x + p1.x) * 0.5f + in_n.x * (frame_w * 0.5f),
                        (p0.y + p1.y) * 0.5f + in_n.y * (frame_w * 0.5f)};
        const Vec3 bc = ctr + ex * mid2.x + ey * mid2.y + n * ((frame_h - 0.04f) * 0.5f);
        const Vec3 bx = ex * ed.x + ey * ed.y;
        const Vec3 by = ex * in_n.x + ey * in_n.y;
        add_beveled_box_oriented(mb, bc, bx, by, n,
                                 el * 0.5f + frame_w * 0.25f, frame_w * 0.5f, (frame_h + 0.04f) * 0.5f,
                                 0.009f, frame_mat, exterior_ao);
    }
}

void build_bow(MeshBuilder &mb) {
    const std::vector<float> zs = {
        18.00f, 18.50f, 19.05f, 19.60f, 20.50f, 21.40f, 21.95f, 22.55f, 23.05f, 23.40f, 23.72f, 23.90f
    };

    std::vector<std::vector<Vec3>> rings;
    rings.reserve(zs.size());
    for (float z : zs) {
        const auto ar = bow_ring(z);
        rings.emplace_back(ar.begin(), ar.end());
    }

    add_loft(mb, rings, true, true, true,
             [](size_t r, size_t s) -> uint8_t {
                 if (r >= 9 && (s >= 1 && s <= 12)) return M_HULL_DARK;
                 if (s >= 4 && s <= 9) return M_KEEL;
                 return M_HULL;
             },
             M_WALL_TEAL, M_RUBBER, 44.0f, combined_ao);

    // Interior forward cabin wall finish strictly inside z <= 18.00 (no overlap sparkle with bow top)
    add_beveled_box(mb, IN_X_MIN + 0.01f, IN_X_MAX - 0.01f, 0.20f, 0.32f, 17.96f, 18.00f, 0.008f, M_RUBBER, interior_ao);
    add_beveled_box(mb, IN_X_MIN, IN_X_MAX, 2.33f, WALL_TOP_Y + 0.002f, 17.94f, 18.00f, 0.012f, M_CREAM, combined_ao);

    const auto r196 = bow_ring(19.60f);
    const auto r214 = bow_ring(21.40f);
    const auto r186 = bow_ring(18.85f);
    const auto r195 = bow_ring(19.65f);

    const float slope_ang = std::atan2(WALL_TOP_Y - 0.95f, Z_BOW_TIP - Z_BOW_SLOPE_START);
    const Vec3 slope_n{0.0f, std::cos(slope_ang), std::sin(slope_ang)};
    const Vec3 slope_fwd{0.0f, -std::sin(slope_ang), std::cos(slope_ang)};

    // Broad front trapezoidal cockpit window
    add_surface_pane(mb,
        {r196[13].x + 0.14f, r196[13].y, r196[13].z},
        {r196[1].x  - 0.14f, r196[1].y,  r196[1].z},
        {r214[1].x  - 0.08f, r214[1].y,  r214[1].z},
        {r214[13].x + 0.08f, r214[13].y, r214[13].z},
        false, 0.065f, 0.062f, M_METAL, M_GLASS, slope_n);

    for (float sx : {-0.48f, 0.48f}) {
        const Vec3 a{CX + sx * 1.00f, bow_top_y(19.65f) + 0.028f, 19.65f};
        const Vec3 b{CX + sx * 0.78f, bow_top_y(21.35f) + 0.028f, 21.35f};
        const Vec3 d = normalize(b - a);
        const Vec3 s = normalize(cross(d, slope_n));
        add_beveled_box_oriented(mb, (a + b) * 0.5f, d, s, slope_n,
                                 length(b - a) * 0.5f, 0.026f, 0.032f, 0.006f, M_METAL, exterior_ao);
    }

    // Flanking triangular cockpit panes
    add_surface_pane(mb,
        lerp_v(r196[1], r196[2], 0.12f),
        lerp_v(r196[2], r196[3], 0.65f),
        lerp_v(r214[1], r214[2], 0.25f),
        r214[1],
        true, 0.058f, 0.058f, M_METAL, M_GLASS, {0.58f, 0.76f, 0.28f});
    add_surface_pane(mb,
        lerp_v(r196[13], r196[12], 0.12f),
        lerp_v(r214[13], r214[12], 0.25f),
        lerp_v(r196[12], r196[11], 0.65f),
        r214[13],
        true, 0.058f, 0.058f, M_METAL, M_GLASS, {-0.58f, 0.76f, 0.28f});

    // Two dark triangular sensor panes on the bow shoulders near z = 19.2
    add_surface_pane(mb,
        lerp_v(r186[2], r186[3], 0.08f),
        lerp_v(r186[2], r186[3], 0.90f),
        lerp_v(r195[2], r195[3], 0.48f),
        r195[2],
        true, 0.048f, 0.056f, M_METAL, M_GLASS, {0.72f, 0.62f, 0.30f});
    add_surface_pane(mb,
        lerp_v(r186[12], r186[11], 0.08f),
        lerp_v(r195[12], r195[11], 0.48f),
        lerp_v(r186[12], r186[11], 0.90f),
        r195[12],
        true, 0.048f, 0.056f, M_METAL, M_GLASS, {-0.72f, 0.62f, 0.30f});

    // Oval escape hatch ahead of cockpit window
    {
        const Vec3 hc{CX, bow_top_y(22.35f) + 0.005f, 22.35f};
        std::vector<Vec2> oval, oval_in;
        for (int i = 0; i < 20; ++i) {
            const float a = static_cast<float>(i) * (2.0f * PI / 20.0f);
            oval.push_back({0.58f * std::cos(a), 0.42f * std::sin(a)});
            oval_in.push_back({0.46f * std::cos(a), 0.32f * std::sin(a)});
        }
        add_poly_extrude(mb, hc - slope_n * 0.03f, {1, 0, 0}, slope_fwd, slope_n, oval, 0.085f, 0.02f, M_HULL_DARK, exterior_ao, 45.0f);
        add_poly_extrude(mb, hc + slope_n * 0.045f, {1, 0, 0}, slope_fwd, slope_n, oval_in, 0.045f, 0.015f, M_METAL, exterior_ao, 45.0f);
    }

    // Cheek lamps
    const auto r220 = bow_ring(22.05f);
    for (int idx_p : {4, 10}) {
        const float sign = (idx_p == 4) ? 1.0f : -1.0f;
        const Vec3 lc = lerp_v(r220[idx_p], r220[idx_p == 4 ? 3 : 11], 0.55f);
        const Vec3 ln = normalize({sign * 0.78f, 0.16f, 0.60f});
        add_lathe(mb, lc - ln * 0.04f, ln,
                  {{0.15f, 0.0f}, {0.15f, 0.075f}, {0.10f, 0.095f}, {0.095f, 0.055f}}, 16,
                  [](size_t s) { return (s >= 2) ? M_METAL : M_HULL_DARK; }, true, true, 48.0f, exterior_ao);
        add_lathe(mb, lc + ln * 0.02f, ln, {{0.095f, 0.0f}, {0.090f, 0.052f}}, 16,
                  [](size_t) { return M_LAMP; }, true, true, 55.0f, exterior_ao);
    }

    // Blunt chin framed intake slot
    add_framed_panel(mb, {CX, 0.60f, 23.86f}, {1, 0, 0}, {0, 1, 0}, {0, 0, 1},
                     1.68f, 0.26f, 0.055f, 0.04f, 0.05f, M_METAL, M_RUBBER, 0.012f, exterior_ao);
    for (int i = 0; i < 3; ++i) {
        const float ly = 0.52f + static_cast<float>(i) * 0.08f;
        add_beveled_box(mb, CX - 0.76f, CX + 0.76f, ly - 0.012f, ly + 0.012f, 23.87f, 23.92f,
                        0.004f, M_HULL_DARK, exterior_ao);
    }
}

void build_exterior_side_details(MeshBuilder &mb) {
    for (bool starboard : {false, true}) {
        const float sign = starboard ? 1.0f : -1.0f;
        // 3 slanted rounded-end viewports high up on each swollen side
        for (float vz : {5.40f, 7.60f, 9.60f}) {
            float hu = 0.0f;
            Vec3 hn;
            sample_hull_side(vz, 1.88f, hu, hn);
            const Vec3 vn{sign * hn.x, hn.y, hn.z};
            const Vec3 vr = normalize(Vec3{0.0f, 0.0f, 1.0f} - vn * vn.z);
            const Vec3 vu = normalize(cross(vn, vr));
            const Vec3 vc{CX + sign * hu, 1.88f, vz};
            add_stadium_viewport(mb, vc + vn * 0.01f, vr, vu, vn, 0.70f, 0.22f, 0.052f, 0.040f, 0.042f,
                                 M_METAL, M_GLASS, 8, exterior_ao);
        }

        // Shallow hull seams
        for (float sz : {4.40f, 6.50f, 8.60f, 10.20f}) {
            const auto hp = half_profile(sz);
            for (int i = 5; i < PROFILE_PTS - 2; ++i) {
                const Vec3 a{CX + sign * (hp[i].x + 0.006f), hp[i].y, sz};
                const Vec3 b{CX + sign * (hp[i + 1].x + 0.006f), hp[i + 1].y, sz};
                add_tube(mb, a, b, 0.012f, 0.012f, 6, M_HULL_DARK, true, true, exterior_ao);
            }
        }

        // Shoulder grab rail
        auto build_rail = [&](float z0, float z1) {
            const int segs = std::max(2, static_cast<int>((z1 - z0) / 1.2f));
            for (int i = 0; i < segs; ++i) {
                const float za = lerpf(z0, z1, static_cast<float>(i) / segs);
                const float zb = lerpf(z0, z1, static_cast<float>(i + 1) / segs);
                float ua = 0.0f, ub = 0.0f;
                Vec3 na, nb;
                sample_hull_side(za, 2.26f, ua, na);
                sample_hull_side(zb, 2.26f, ub, nb);
                const Vec3 pa{CX + sign * (ua + 0.11f), 2.30f, za};
                const Vec3 pb{CX + sign * (ub + 0.11f), 2.30f, zb};
                add_tube(mb, pa, pb, 0.024f, 0.024f, 8, M_METAL, true, true, exterior_ao);
                add_tube(mb, {CX + sign * (ua - 0.02f), 2.26f, za}, pa, 0.018f, 0.018f, 6, M_METAL, true, true, exterior_ao);
                if (i + 1 == segs) {
                    add_tube(mb, {CX + sign * (ub - 0.02f), 2.26f, zb}, pb, 0.018f, 0.018f, 6, M_METAL, true, true, exterior_ao);
                }
            }
        };
        if (!starboard) {
            build_rail(4.20f, 17.80f);
        } else {
            build_rail(4.20f, 11.75f);
            build_rail(16.25f, 17.80f);
        }
    }

    // Two framed service panels on the slim PORT side
    for (float pz : {13.65f, 16.05f}) {
        add_framed_panel(mb, {5.74f, 1.26f, pz}, {0, 0, 1}, {0, 1, 0}, {-1, 0, 0},
                         1.55f, 1.18f, 0.06f, 0.03f, 0.03f, M_METAL, M_HULL_DARK, 0.012f, exterior_ao);
        add_beveled_box(mb, 5.70f, 5.75f, 1.12f, 1.40f, pz + 0.56f, pz + 0.62f, 0.008f, M_METAL, exterior_ao);
    }
}

void build_starboard_doorway_and_ramp(MeshBuilder &mb) {
    // Heavy rounded doorway frame at z = 12..16, y = 0.2..2.2
    add_beveled_box(mb, 11.98f, 12.34f, 0.20f, 2.24f, 11.86f, 12.04f, 0.045f, M_METAL, exterior_ao);
    add_beveled_box(mb, 11.98f, 12.34f, 0.20f, 2.24f, 15.96f, 16.14f, 0.045f, M_METAL, exterior_ao);
    add_beveled_box(mb, 11.98f, 12.36f, 2.18f, 2.38f, 11.86f, 16.14f, 0.045f, M_METAL, exterior_ao);

    // Black-and-yellow striped sill
    const int stripes = 12;
    for (int i = 0; i < stripes; ++i) {
        const float z0 = lerpf(12.00f, 16.00f, static_cast<float>(i) / stripes);
        const float z1 = lerpf(12.00f, 16.00f, static_cast<float>(i + 1) / stripes);
        const uint8_t sm = (i % 2 == 0) ? M_YELLOW : M_RUBBER;
        add_beveled_box(mb, 12.06f, 12.40f, 0.14f, 0.21f, z0, z1, 0.008f, sm, exterior_ao, 30.0f);
    }

    // Short ramp down to sea bed (max x = 13.55 <= 13.6)
    const std::vector<Vec2> ramp_poly = {
        {12.36f, 0.00f}, {13.55f, 0.00f}, {13.55f, 0.03f}, {12.36f, 0.19f}
    };
    add_poly_extrude(mb, {0.0f, 0.0f, 12.18f}, {1, 0, 0}, {0, 1, 0}, {0, 0, 1},
                     ramp_poly, 3.64f, 0.015f, M_DECK, exterior_ao, 35.0f);
    for (float rz : {12.22f, 15.78f}) {
        const Vec3 a{12.36f, 0.20f, rz};
        const Vec3 b{13.54f, 0.03f, rz};
        const Vec3 dir = normalize(b - a);
        const Vec3 up = normalize(cross({0, 0, 1}, dir));
        add_beveled_box_oriented(mb, (a + b) * 0.5f, dir, up, {0, 0, 1},
                                 length(b - a) * 0.5f, 0.035f, 0.045f, 0.008f, M_YELLOW, exterior_ao);
    }
}

// -------------------- CABIN Interior & Furniture --------------------

void build_cabin_walls_detail(MeshBuilder &mb) {
    // Vertical cream ribs every 1.0 m (staying outside the x = 6..12 keep-clear box)
    for (int z = 5; z <= 17; ++z) {
        const float fz = static_cast<float>(z);
        add_beveled_box(mb, 5.93f, 5.995f, 0.32f, 2.34f, fz - 0.055f, fz + 0.055f, 0.010f, M_CREAM, interior_ao);
        if (z < 12 || z > 16) {
            add_beveled_box(mb, 12.005f, 12.07f, 0.32f, 2.34f, fz - 0.055f, fz + 0.055f, 0.010f, M_CREAM, interior_ao);
        }
    }
    for (int x = 7; x <= 11; ++x) {
        const float fx = static_cast<float>(x);
        add_beveled_box(mb, fx - 0.055f, fx + 0.055f, 0.32f, 2.34f, 3.98f, 4.045f, 0.010f, M_CREAM, interior_ao);
        add_beveled_box(mb, fx - 0.055f, fx + 0.055f, 0.32f, 2.34f, 17.955f, 18.02f, 0.010f, M_CREAM, interior_ao);
    }

    // Horizontal cream pipes at y = 0.70 and y = 1.50
    for (float py : {0.70f, 1.50f}) {
        add_tube(mb, {5.98f, py, 4.06f}, {5.98f, py, 17.94f}, 0.025f, 0.025f, 8, M_CREAM, true, true, interior_ao);
        add_tube(mb, {12.02f, py, 4.06f}, {12.02f, py, 11.90f}, 0.025f, 0.025f, 8, M_CREAM, true, true, interior_ao);
        add_tube(mb, {12.02f, py, 16.10f}, {12.02f, py, 17.94f}, 0.025f, 0.025f, 8, M_CREAM, true, true, interior_ao);
        add_tube(mb, {6.02f, py, 4.03f}, {11.98f, py, 4.03f}, 0.025f, 0.025f, 8, M_CREAM, true, true, interior_ao);
    }

    // Cold-white lamp strips beneath the top rim
    add_beveled_box(mb, 5.95f, 5.998f, 2.25f, 2.33f, 4.20f, 17.80f, 0.008f, M_LAMP, interior_ao);
    add_beveled_box(mb, 12.002f, 12.05f, 2.25f, 2.33f, 4.20f, 11.80f, 0.008f, M_LAMP, interior_ao);
    add_beveled_box(mb, 12.002f, 12.05f, 2.25f, 2.33f, 16.20f, 17.80f, 0.008f, M_LAMP, interior_ao);

    // Junction boxes
    for (float pz : {5.5f, 8.5f, 10.5f, 13.5f, 15.0f, 17.0f}) {
        add_beveled_box(mb, 5.94f, 5.99f, 1.00f, 1.24f, pz - 0.14f, pz + 0.14f, 0.008f, M_HULL_DARK, interior_ao);
    }
    for (float pz : {5.5f, 8.5f, 10.5f, 17.0f}) {
        add_beveled_box(mb, 12.01f, 12.06f, 1.00f, 1.24f, pz - 0.14f, pz + 0.14f, 0.008f, M_HULL_DARK, interior_ao);
    }
}

void build_partition(MeshBuilder &mb) {
    // Solid bulkhead at z = 16.0 (0.08 thick, y = 0.2..2.2, x = 5.95..12.05) with closed hatch and wheel
    add_beveled_box(mb, IN_X_MIN, IN_X_MAX, DECK_Y, 2.20f, 15.96f, 16.04f, 0.012f, M_WALL_TEAL, interior_ao);
    add_beveled_box(mb, IN_X_MIN, IN_X_MAX, 2.13f, 2.22f, 15.94f, 16.06f, 0.015f, M_CREAM, interior_ao);
    add_beveled_box(mb, IN_X_MIN, IN_X_MAX, DECK_Y, 0.30f, 15.94f, 16.06f, 0.008f, M_RUBBER, interior_ao);
    for (float rx : {6.85f, 7.95f, 10.05f, 11.15f}) {
        add_beveled_box(mb, rx - 0.045f, rx + 0.045f, 0.30f, 2.13f, 15.94f, 16.06f, 0.008f, M_CREAM, interior_ao);
    }

    add_beveled_box(mb, 8.38f, 9.62f, 0.26f, 2.04f, 15.92f, 16.08f, 0.035f, M_METAL, interior_ao);
    add_beveled_box(mb, 8.48f, 9.52f, 0.36f, 1.94f, 15.90f, 16.10f, 0.025f, M_HULL_DARK, interior_ao);
    for (float side : {-1.0f, 1.0f}) {
        const float wz = 16.00f + side * 0.145f;
        const Vec3 wc{CX, 1.18f, wz};
        add_lathe(mb, {CX, 1.18f, 16.00f + side * 0.09f}, {0, 0, side},
                  {{0.06f, 0.0f}, {0.045f, 0.07f}}, 12,
                  [](size_t) { return M_METAL; }, true, true, 50.0f, interior_ao);
        const int segs = 20;
        for (int i = 0; i < segs; ++i) {
            const float a0 = static_cast<float>(i) * (2.0f * PI / segs);
            const float a1 = static_cast<float>(i + 1) * (2.0f * PI / segs);
            add_tube(mb, wc + Vec3{0.24f * std::cos(a0), 0.24f * std::sin(a0), 0.0f},
                         wc + Vec3{0.24f * std::cos(a1), 0.24f * std::sin(a1), 0.0f},
                     0.020f, 0.020f, 6, M_YELLOW, true, true, interior_ao);
        }
        for (int s = 0; s < 6; ++s) {
            const float a = static_cast<float>(s) * (2.0f * PI / 6.0f);
            add_tube(mb, wc, wc + Vec3{0.24f * std::cos(a), 0.24f * std::sin(a), 0.0f},
                     0.014f, 0.014f, 6, M_METAL, true, true, interior_ao);
        }
        for (float lx : {8.54f, 9.46f}) {
            for (float ly : {0.58f, 1.72f}) {
                const float lz_a = 16.00f + side * 0.08f;
                const float lz_b = 16.00f + side * 0.135f;
                add_beveled_box(mb, lx - 0.04f, lx + 0.04f, ly - 0.025f, ly + 0.025f,
                                std::min(lz_a, lz_b), std::max(lz_a, lz_b), 0.006f, M_METAL, interior_ao);
            }
        }
    }
}

void build_swivel_seat(MeshBuilder &mb, float cx, float cz, float facing_z) {
    const Vec3 base{cx, DECK_Y, cz};
    add_lathe(mb, base, {0, 1, 0},
              {{0.36f, 0.00f}, {0.34f, 0.05f}, {0.14f, 0.09f}, {0.075f, 0.11f},
               {0.075f, 0.42f}, {0.16f, 0.45f}},
              20, [](size_t s) { return (s <= 1) ? M_RUBBER : M_SEAT_METAL; },
              true, true, 50.0f, interior_ao);

    const float sy = DECK_Y + 0.48f;
    add_beveled_box(mb, cx - 0.29f, cx + 0.29f, sy - 0.04f, sy + 0.02f, cz - 0.27f, cz + 0.27f,
                    0.02f, M_SEAT_METAL, interior_ao);
    add_beveled_box(mb, cx - 0.27f, cx + 0.27f, sy + 0.01f, sy + 0.10f, cz - 0.25f, cz + 0.25f,
                    0.04f, M_SEAT, interior_ao, 50.0f);

    const float back_z = cz - facing_z * 0.24f;
    const Vec3 bk_ctr{cx, DECK_Y + 0.86f, back_z};
    std::vector<std::vector<Vec3>> back_rings;
    for (int i = 0; i <= 6; ++i) {
        const float u = static_cast<float>(i) / 6.0f;
        const float ang = lerpf(-0.55f, 0.55f, u);
        const float lx = 0.28f * std::sin(ang);
        const float lz = facing_z * (0.09f * (1.0f - std::cos(ang)));
        std::vector<Vec3> col;
        col.push_back({cx + lx, bk_ctr.y - 0.28f, back_z + lz - facing_z * 0.045f});
        col.push_back({cx + lx, bk_ctr.y + 0.27f, back_z + lz - facing_z * 0.065f});
        col.push_back({cx + lx, bk_ctr.y + 0.29f, back_z + lz + facing_z * 0.045f});
        col.push_back({cx + lx, bk_ctr.y - 0.28f, back_z + lz + facing_z * 0.045f});
        back_rings.push_back(std::move(col));
    }
    add_loft(mb, back_rings, true, true, true,
             [](size_t, size_t s) { return (s == 0 || s == 1) ? M_SEAT_METAL : M_SEAT; },
             M_SEAT_METAL, M_SEAT_METAL, 45.0f, interior_ao);

    add_beveled_box(mb, cx - 0.14f, cx + 0.14f, DECK_Y + 1.03f, DECK_Y + 1.15f,
                    back_z - facing_z * 0.05f - 0.04f, back_z - facing_z * 0.05f + 0.06f,
                    0.03f, M_SEAT, interior_ao, 50.0f);

    add_beveled_box(mb, cx - 0.045f, cx + 0.045f, sy - 0.02f, sy + 0.34f,
                    back_z - facing_z * 0.04f - 0.03f, back_z - facing_z * 0.04f + 0.03f,
                    0.01f, M_SEAT_METAL, interior_ao);
    for (float sx : {-0.29f, 0.29f}) {
        add_beveled_box(mb, cx + sx - 0.02f, cx + sx + 0.02f, sy + 0.02f, sy + 0.24f,
                        cz - 0.04f, cz + 0.04f, 0.008f, M_SEAT_METAL, interior_ao);
        add_beveled_box(mb, cx + sx - 0.035f, cx + sx + 0.035f, sy + 0.22f, sy + 0.27f,
                        cz - 0.18f, cz + 0.18f, 0.015f, M_RUBBER, interior_ao);
    }
}

void build_cabin_furniture(MeshBuilder &mb) {
    // Flight console block in x = 8..10, z = 16..18 (height 1.9, screens toward -z, yoke toward +z)
    add_beveled_box(mb, 8.22f, 9.78f, DECK_Y, 1.88f, 16.34f, 17.64f, 0.055f, M_CONSOLE, interior_ao);
    add_beveled_box(mb, 8.18f, 9.82f, DECK_Y, 0.32f, 16.30f, 17.68f, 0.015f, M_RUBBER, interior_ao);
    add_beveled_box(mb, 8.28f, 9.72f, 1.86f, 1.91f, 16.40f, 17.58f, 0.018f, M_HULL_DARK, interior_ao);
    for (int i = 0; i < 4; ++i) {
        const float gz = 16.65f + static_cast<float>(i) * 0.14f;
        add_beveled_box(mb, 8.50f, 9.50f, 1.90f, 1.922f, gz - 0.025f, gz + 0.025f, 0.004f, M_RUBBER, interior_ao);
    }
    for (float sx : {8.62f, 9.38f}) {
        add_framed_panel(mb, {sx, 1.46f, 16.33f}, {-1, 0, 0}, {0, 1, 0}, {0, 0, -1},
                         0.56f, 0.42f, 0.04f, 0.025f, 0.03f, M_RUBBER, M_SCREEN, 0.010f, interior_ao);
        for (int k = 0; k < 5; ++k) {
            const float kx = sx - 0.20f + static_cast<float>(k) * 0.10f;
            add_beveled_box(mb, kx - 0.025f, kx + 0.025f, 1.12f, 1.16f, 16.30f, 16.34f,
                            0.005f, M_KEYS, interior_ao);
        }
    }
    add_framed_panel(mb, {CX, 1.56f, 17.65f}, {1, 0, 0}, {0, 1, 0}, {0, 0, 1},
                     1.16f, 0.38f, 0.04f, 0.03f, 0.03f, M_RUBBER, M_SCREEN, 0.010f, interior_ao);
    add_tube(mb, {CX, 1.15f, 17.56f}, {CX, 1.24f, 17.88f}, 0.045f, 0.038f, 10, M_SEAT_METAL, true, true, interior_ao);
    add_beveled_box(mb, CX - 0.28f, CX + 0.28f, 1.21f, 1.27f, 17.86f, 17.92f, 0.015f, M_RUBBER, interior_ao);
    for (float gx : {CX - 0.25f, CX + 0.25f}) {
        add_tube(mb, {gx, 1.22f, 17.89f}, {gx, 1.40f, 17.88f}, 0.024f, 0.022f, 8, M_RUBBER, true, true, interior_ao);
    }

    build_swivel_seat(mb, 7.00f, 17.00f, 1.0f);
    build_swivel_seat(mb, 11.00f, 17.00f, 1.0f);

    // Port cabinet spanning z = 6..10 (1.7 wide per square, 2.1 high above deck)
    add_beveled_box(mb, 6.15f, 7.85f, DECK_Y, 2.26f, 6.30f, 9.70f, 0.045f, M_CONSOLE, interior_ao);
    add_beveled_box(mb, 6.12f, 7.88f, DECK_Y, 0.30f, 6.27f, 9.73f, 0.012f, M_RUBBER, interior_ao);
    add_beveled_box(mb, 6.15f, 7.85f, 2.24f, 2.30f, 6.30f, 9.70f, 0.020f, M_CONSOLE, interior_ao);

    for (int d = 0; d < 4; ++d) {
        const float dz = 6.72f + static_cast<float>(d) * 0.85f;
        add_framed_panel(mb, {7.86f, 1.28f, dz}, {0, 0, -1}, {0, 1, 0}, {1, 0, 0},
                         0.72f, 1.66f, 0.045f, 0.025f, 0.02f, M_HULL_DARK, M_CONSOLE, 0.008f, interior_ao);
        add_beveled_box(mb, 7.88f, 7.93f, 1.18f, 1.42f, dz + 0.24f, dz + 0.28f, 0.008f, M_METAL, interior_ao);
        for (int lv = 0; lv < 3; ++lv) {
            const float ly = 1.88f + static_cast<float>(lv) * 0.045f;
            add_beveled_box(mb, 7.85f, 7.88f, ly - 0.008f, ly + 0.008f, dz - 0.22f, dz + 0.22f,
                            0.003f, M_RUBBER, interior_ao);
        }
    }

    // +z end (z = 9.70): large sloping desk with keys, dials, and amber screen
    {
        add_beveled_box(mb, 6.20f, 7.80f, 0.90f, 1.06f, 9.65f, 10.02f, 0.020f, M_CONSOLE, interior_ao);
        const Vec3 dc{7.00f, 1.08f, 9.86f};
        const Vec3 dn = normalize({0.0f, 0.94f, 0.34f});
        const Vec3 df = normalize(cross({1, 0, 0}, dn));
        add_beveled_box_oriented(mb, dc, {1, 0, 0}, df, dn, 0.72f, 0.16f, 0.025f, 0.008f, M_RUBBER, interior_ao);
        for (int row = 0; row < 2; ++row) {
            for (int col = 0; col < 7; ++col) {
                const float kx = 6.46f + static_cast<float>(col) * 0.18f;
                const float kz = 9.79f + static_cast<float>(row) * 0.10f;
                add_beveled_box(mb, kx - 0.03f, kx + 0.03f, 1.09f, 1.13f, kz - 0.02f, kz + 0.02f,
                                0.004f, (col == 6 && row == 1) ? M_YELLOW : M_KEYS, interior_ao);
            }
        }
        add_framed_panel(mb, {7.00f, 1.62f, 9.705f}, {1, 0, 0}, {0, 1, 0}, {0, 0, 1},
                         1.16f, 0.66f, 0.055f, 0.035f, 0.035f, M_RUBBER, M_SCREEN, 0.012f, interior_ao);
    }

    // -z end (z = 6.30): smaller sloping desk facing seat at z = 5.0
    {
        add_beveled_box(mb, 6.40f, 7.60f, 0.90f, 1.05f, 6.00f, 6.34f, 0.020f, M_CONSOLE, interior_ao);
        for (int col = 0; col < 5; ++col) {
            const float kx = 6.62f + static_cast<float>(col) * 0.19f;
            add_beveled_box(mb, kx - 0.03f, kx + 0.03f, 1.05f, 1.09f, 6.12f, 6.17f, 0.004f, M_KEYS, interior_ao);
        }
        add_framed_panel(mb, {7.00f, 1.56f, 6.29f}, {-1, 0, 0}, {0, 1, 0}, {0, 0, -1},
                         0.84f, 0.48f, 0.05f, 0.03f, 0.03f, M_RUBBER, M_SCREEN, 0.010f, interior_ao);
    }

    build_swivel_seat(mb, 7.00f, 5.00f, 1.0f);
    build_swivel_seat(mb, 7.00f, 11.00f, -1.0f);
}

// -------------------- DOORS (DOOR_A & DOOR_B) --------------------

void build_sliding_door(MeshBuilder &mb, float z0, float z1, bool is_a) {
    const float z_mid = 0.5f * (z0 + z1);
    const float x0 = 12.00f, x1 = 12.10f;
    const float meet_z = is_a ? z1 : z0;
    const float outer_z = is_a ? z0 : z1;
    const float in_dir = is_a ? 1.0f : -1.0f;

    add_beveled_box(mb, x0, x1, 0.21f, 2.19f,
                    is_a ? z0 : (z0 + 0.035f),
                    is_a ? (z1 - 0.035f) : z1,
                    0.015f, M_HULL, exterior_ao, 40.0f);

    // Black rubber meeting seal at z = 14.0
    add_beveled_box(mb, x0 - 0.008f, x1 + 0.008f, 0.21f, 2.19f,
                    is_a ? (meet_z - 0.04f) : meet_z,
                    is_a ? meet_z : (meet_z + 0.04f),
                    0.010f, M_RUBBER, exterior_ao, 45.0f);

    for (float ry : {0.42f, 0.90f, 1.84f, 2.04f}) {
        add_beveled_box(mb, x0 - 0.022f, x1 + 0.022f, ry - 0.035f, ry + 0.035f,
                        z0 + 0.10f, z1 - 0.10f, 0.008f, M_HULL_DARK, exterior_ao);
    }
    add_beveled_box(mb, x0 - 0.022f, x1 + 0.022f, 0.30f, 2.10f,
                    outer_z + in_dir * 0.14f - 0.04f, outer_z + in_dir * 0.14f + 0.04f,
                    0.008f, M_HULL_DARK, exterior_ao);

    for (float sign : {-1.0f, 1.0f}) {
        const float wx = (sign < 0.0f) ? (x0 - 0.005f) : (x1 + 0.005f);
        add_lathe(mb, {wx, 1.44f, z_mid}, {sign, 0, 0},
                  {{0.25f, -0.012f}, {0.25f, 0.038f}, {0.19f, 0.052f}, {0.175f, 0.020f}}, 24,
                  [](size_t) { return M_METAL; }, true, true, 48.0f, exterior_ao);
        add_lathe(mb, {wx, 1.44f, z_mid}, {sign, 0, 0},
                  {{0.176f, -0.010f}, {0.176f, 0.026f}}, 24,
                  [](size_t) { return M_GLASS; }, true, true, 48.0f, exterior_ao);

        const float hz = meet_z - in_dir * 0.24f;
        const float hx = (sign < 0.0f) ? (x0 - 0.06f) : (x1 + 0.06f);
        add_tube(mb, {hx, 0.98f, hz}, {hx, 1.28f, hz}, 0.018f, 0.018f, 8, M_METAL, true, true, exterior_ao);
        add_tube(mb, {wx, 1.00f, hz}, {hx, 1.00f, hz}, 0.016f, 0.016f, 6, M_METAL, true, true, exterior_ao);
        add_tube(mb, {wx, 1.26f, hz}, {hx, 1.26f, hz}, 0.016f, 0.016f, 6, M_METAL, true, true, exterior_ao);
    }
}

// -------------------- ROOF & CONNING TOWER --------------------

void build_deck_hatch(MeshBuilder &mb, float cx, float cz) {
    add_beveled_box(mb, cx - 0.88f, cx + 0.88f, 2.58f, 2.64f, cz - 0.88f, cz + 0.88f,
                    0.025f, M_HULL_DARK, exterior_ao);
    for (float off : {-0.74f, 0.74f}) {
        add_beveled_box(mb, cx - 0.84f, cx + 0.84f, 2.63f, 2.67f, cz + off - 0.04f, cz + off + 0.04f,
                        0.008f, M_METAL, exterior_ao);
    }

    add_lathe(mb, {cx, 2.62f, cz}, {0, 1, 0},
              {{0.73f, 0.00f}, {0.72f, 0.08f}, {0.66f, 0.14f}, {0.58f, 0.14f}, {0.55f, 0.08f}},
              28, [](size_t s) { return (s == 1 || s == 2) ? M_METAL : M_HULL_DARK; },
              true, true, 50.0f, exterior_ao);
    add_lathe(mb, {cx, 2.68f, cz}, {0, 1, 0},
              {{0.56f, 0.00f}, {0.52f, 0.06f}, {0.20f, 0.09f}}, 24,
              [](size_t) { return M_HULL; }, true, true, 50.0f, exterior_ao);

    add_beveled_box(mb, cx - 0.56f, cx + 0.56f, 2.72f, 2.78f, cz - 0.035f, cz + 0.035f, 0.008f, M_METAL, exterior_ao);
    add_beveled_box(mb, cx - 0.035f, cx + 0.035f, 2.72f, 2.78f, cz - 0.56f, cz + 0.56f, 0.008f, M_METAL, exterior_ao);
    add_lathe(mb, {cx, 2.76f, cz}, {0, 1, 0},
              {{0.04f, 0.0f}, {0.04f, 0.06f}, {0.14f, 0.06f}, {0.14f, 0.085f}}, 14,
              [](size_t) { return M_YELLOW; }, true, true, 48.0f, exterior_ao);
}

void build_roof(MeshBuilder &mb) {
    add_beveled_box(mb, 5.75f, 12.25f, 2.40f, 2.60f, 3.70f, 18.55f, 0.055f, M_HULL, exterior_ao, 40.0f);

    // Forward fairing closing roof top seamlessly onto the bow slope
    const std::vector<Vec2> lip_poly = {
        {18.35f, 2.38f}, {18.82f, 2.29f}, {18.52f, 2.58f}, {18.35f, 2.60f}
    };
    add_poly_extrude(mb, {5.82f, 0.0f, 0.0f}, {0, 0, 1}, {0, 1, 0}, {1, 0, 0},
                     lip_poly, 6.36f, 0.025f, M_HULL_DARK, exterior_ao, 42.0f);

    for (float pz : {14.6f, 16.0f, 17.4f}) {
        add_beveled_box(mb, 6.00f, 12.00f, 2.58f, 2.615f, pz - 0.02f, pz + 0.02f, 0.004f, M_HULL_DARK, exterior_ao);
    }
    for (float px : {6.45f, 11.55f}) {
        add_beveled_box(mb, px - 0.42f, px + 0.42f, 2.58f, 2.63f, 8.20f, 17.80f, 0.015f, M_HULL_DARK, exterior_ao);
        add_tube(mb, {px, 2.70f, 8.40f}, {px, 2.70f, 17.60f}, 0.022f, 0.022f, 8, M_METAL, true, true, exterior_ao);
        for (float rz : {8.40f, 11.40f, 14.50f, 17.60f}) {
            add_tube(mb, {px, 2.62f, rz}, {px, 2.70f, rz}, 0.018f, 0.018f, 6, M_METAL, true, true, exterior_ao);
        }
    }

    build_deck_hatch(mb, CX, 9.0f);
    build_deck_hatch(mb, CX, 11.0f);
    build_deck_hatch(mb, CX, 13.0f);

    // Conning tower (sail) over x = 8..10, z = 4..8, height 1.75
    std::vector<std::vector<Vec3>> sail_rings;
    const std::array<std::array<float, 5>, 4> st = {{
        {2.58f, 1.00f, 4.00f, 8.00f, 0.24f},
        {2.70f, 0.96f, 4.06f, 7.92f, 0.22f},
        {4.26f, 0.78f, 4.28f, 7.36f, 0.20f},
        {4.35f, 0.72f, 4.34f, 7.28f, 0.18f},
    }};
    for (const auto &s : st) {
        const float y = s[0], hw = s[1], zb = s[2], zf = s[3], cr = s[4];
        std::vector<Vec3> r;
        const Vec2 corners[4] = {
            {CX + hw - cr, zf - cr},
            {CX - hw + cr, zf - cr},
            {CX - hw + cr, zb + cr},
            {CX + hw - cr, zb + cr},
        };
        const float a0[4] = {0.0f, PI * 0.5f, PI, 1.5f * PI};
        for (int c = 0; c < 4; ++c) {
            for (int k = 0; k <= 3; ++k) {
                const float a = a0[c] + static_cast<float>(k) * (PI * 0.5f / 3.0f);
                r.push_back({corners[c].x + cr * std::cos(a), y, corners[c].y + cr * std::sin(a)});
            }
        }
        sail_rings.push_back(std::move(r));
    }
    add_loft(mb, sail_rings, true, true, true,
             [](size_t, size_t) { return M_HULL; }, M_HULL_DARK, M_HULL_DARK, 45.0f, exterior_ao);

    // Sloped front window
    {
        const Vec3 fn = normalize({0.0f, 0.34f, 0.94f});
        const Vec3 fu = normalize(cross({1, 0, 0}, fn));
        add_stadium_viewport(mb, {CX, 3.68f, 7.59f}, {1, 0, 0}, fu, fn,
                             0.78f, 0.24f, 0.048f, 0.042f, 0.040f, M_METAL, M_GLASS, 10, exterior_ao);
    }

    // Two yellow vertical marks per side
    for (float sign : {-1.0f, 1.0f}) {
        const float slope_x = -sign * 0.115f;
        const Vec3 sn = normalize({sign, -slope_x * sign, 0.0f});
        for (float mz : {5.15f, 5.75f}) {
            const Vec3 mc{CX + sign * 0.875f, 3.48f, mz};
            add_beveled_box_oriented(mb, mc, {0, 0, 1}, {0, 1, 0}, sn,
                                     0.11f, 0.58f, 0.025f, 0.008f, M_YELLOW, exterior_ao);
        }
    }

    // Round top hatch at front of sail
    add_lathe(mb, {CX, 4.34f, 6.55f}, {0, 1, 0},
              {{0.44f, 0.0f}, {0.42f, 0.07f}, {0.34f, 0.10f}}, 20,
              [](size_t s) { return (s == 0) ? M_METAL : M_HULL_DARK; },
              true, true, 50.0f, exterior_ao);

    // Ladder rungs up the back face
    for (int i = 0; i < 6; ++i) {
        const float ly = 2.86f + static_cast<float>(i) * 0.24f;
        const float t = clampf((ly - 2.70f) / 1.56f, 0.0f, 1.0f);
        const float lz = lerpf(4.06f, 4.28f, t) - 0.08f;
        add_tube(mb, {CX - 0.22f, ly, lz}, {CX + 0.22f, ly, lz}, 0.018f, 0.018f, 6, M_METAL, true, true, exterior_ao);
        for (float lx : {CX - 0.22f, CX + 0.22f}) {
            add_tube(mb, {lx, ly, lz}, {lx, ly, lz + 0.12f}, 0.016f, 0.016f, 6, M_METAL, true, true, exterior_ao);
        }
    }

    // Periscope and three antennas reaching up to y = 5.38
    add_lathe(mb, {CX, 4.33f, 5.10f}, {0, 1, 0},
              {{0.12f, 0.0f}, {0.09f, 0.18f}, {0.065f, 0.24f}, {0.060f, 0.88f}, {0.08f, 0.96f}},
              14, [](size_t) { return M_METAL; }, true, true, 52.0f, exterior_ao);
    add_beveled_box(mb, CX - 0.08f, CX + 0.08f, 5.20f, 5.38f, 5.02f, 5.24f, 0.018f, M_HULL_DARK, exterior_ao);
    add_beveled_box(mb, CX - 0.055f, CX + 0.055f, 5.24f, 5.34f, 5.22f, 5.27f, 0.006f, M_GLASS, exterior_ao);

    const std::array<Vec3, 3> ant_base = {{
        {CX - 0.34f, 4.33f, 4.72f},
        {CX + 0.34f, 4.33f, 4.72f},
        {CX - 0.26f, 4.33f, 5.55f},
    }};
    const float ant_top_y[3] = {5.38f, 5.12f, 5.26f};
    for (int i = 0; i < 3; ++i) {
        add_tube(mb, ant_base[i], {ant_base[i].x, 4.50f, ant_base[i].z},
                 0.042f, 0.032f, 10, M_RUBBER, true, true, exterior_ao);
        add_tube(mb, {ant_base[i].x, 4.50f, ant_base[i].z}, {ant_base[i].x, ant_top_y[i], ant_base[i].z},
                 0.022f, 0.008f, 8, M_METAL, true, true, exterior_ao);
    }
}

} // namespace

TritonMesh build_triton(TritonPart part) {
    MeshBuilder mb;
    switch (part) {
        case TritonPart::HULL: {
            build_lower_hull_and_deck(mb);
            build_side_wall(mb, false, Z_STERN_IN, Z_BOW_IN);
            build_side_wall(mb, true, Z_STERN_IN, Z_DOOR_A);
            const std::array<uint8_t, 6> lintel_mats{
                M_HULL, M_WALL_TEAL, M_CREAM, M_RUBBER, M_HULL_DARK, M_HULL_DARK
            };
            add_beveled_box(mb, IN_X_MAX, CX + SLIM_HW, 2.20f, WALL_TOP_Y, Z_DOOR_A, Z_DOOR_B,
                            0.00f, M_HULL, combined_ao, 1.0f, &lintel_mats);
            build_side_wall(mb, true, Z_DOOR_B, Z_BOW_IN);
            build_stern_and_thrusters(mb);
            build_wing(mb, false);
            build_wing(mb, true);
            build_bow(mb);
            build_exterior_side_details(mb);
            build_starboard_doorway_and_ramp(mb);
            build_cabin_walls_detail(mb);
            build_partition(mb);
            build_cabin_furniture(mb);
            break;
        }
        case TritonPart::ROOF:
            build_roof(mb);
            break;
        case TritonPart::DOOR_A:
            build_sliding_door(mb, Z_DOOR_A, Z_DOOR_MID, true);
            break;
        case TritonPart::DOOR_B:
            build_sliding_door(mb, Z_DOOR_MID, Z_DOOR_B, false);
            break;
    }
    return mb.finalize();
}

} // namespace tftd
