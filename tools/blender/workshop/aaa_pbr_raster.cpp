// Multi-threaded 4096x4096 4-map PBR texture rasterizer (BaseColor, Tangent Normal, ORM, Emissive).
// Scale-invariant orthonormal tangent-space finite differences + smooth triplanar blending
// for hard-surface panels, satin alien alloys and woven fabrics.

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <thread>
#include <vector>

namespace {
constexpr int N = 4096;
constexpr float PI = 3.14159265358979323846f;
using u8 = uint8_t;
using u32 = uint32_t;

inline float sat(float x) { return x < 0.f ? 0.f : (x > 1.f ? 1.f : x); }
inline float smoothstep(float a, float b, float x) {
    float t = sat((x - a) / (b - a));
    return t * t * (3.f - 2.f * t);
}
inline float ramp(float x) {
    x = sat(x);
    return x * x * (3.f - 2.f * x);
}
inline float band(float v, float spread) { return ramp(1.f - std::abs(v) / spread); }
inline u8 to_u8(float x) {
    float v = x * 255.f + 0.5f;
    return static_cast<u8>(v < 0.f ? 0.f : (v > 255.f ? 255.f : v));
}
inline u8 lin_to_srgb_u8(float x) {
    x = sat(x);
    float s = (x <= 0.0031308f) ? (12.92f * x) : (1.055f * std::pow(x, 1.f / 2.4f) - 0.055f);
    return to_u8(s);
}

inline float hash3(int x, int y, int z, u32 seed) {
    u32 h = (u32(x) * 3729282983u ^ u32(y) * 2147483647u ^ u32(z) * 13984457u) + seed;
    h ^= h >> 16;
    h *= 0x7feb352du;
    h ^= h >> 15;
    h *= 0x846ca68bu;
    h ^= h >> 16;
    return float(h >> 8) * (1.f / 8388608.f) - 1.f;
}

inline float vnoise(float x, float y, float z, u32 seed) {
    int a = static_cast<int>(std::floor(x));
    int b = static_cast<int>(std::floor(y));
    int c = static_cast<int>(std::floor(z));
    float i = ramp(x - a), j = ramp(y - b), k = ramp(z - c);
    auto layer = [&](int t) {
        float n00 = hash3(a, b, t, seed), n10 = hash3(a + 1, b, t, seed);
        float n01 = hash3(a, b + 1, t, seed), n11 = hash3(a + 1, b + 1, t, seed);
        return (n00 * (1.f - i) + n10 * i) * (1.f - j) + (n01 * (1.f - i) + n11 * i) * j;
    };
    return layer(c) * (1.f - k) + layer(c + 1) * k;
}

inline float fbm3(float x, float y, float z, u32 seed) {
    float a = vnoise(x, y, z, seed);
    float b = vnoise(x * 2.13f + 7.1f, y * 2.13f - 3.7f, z * 2.13f + 5.3f, seed + 17);
    float c = vnoise(x * 4.41f - 11.3f, y * 4.41f + 9.2f, z * 4.41f - 4.8f, seed + 37);
    return 0.56f * a + 0.29f * b + 0.15f * c;
}

// Clean staggered architectural panel seams & micro-rivets
inline void panel_grid(float u, float v, float scale, float &seam, float &rivet, float &tile_tone) {
    float su = u * scale;
    float sv = v * scale;
    int iu = static_cast<int>(std::floor(su));
    sv += (iu & 1) ? 0.5f : 0.0f;
    int iv = static_cast<int>(std::floor(sv));
    float fu = su - std::floor(su);
    float fv = sv - std::floor(sv);
    float du = std::min(fu, 1.f - fu);
    float dv = std::min(fv, 1.f - fv);
    float d_edge = std::min(du, dv);
    seam = 1.f - smoothstep(0.005f, 0.017f, d_edge);

    float ru = std::abs(du - 0.048f);
    float rv = std::abs(dv - 0.048f);
    float spacing = 0.16f;
    float mu = std::abs(std::fmod(fu + 10.f, spacing) - 0.5f * spacing);
    float mv = std::abs(std::fmod(fv + 10.f, spacing) - 0.5f * spacing);
    float r1 = (du < 0.08f && fv > 0.04f && fv < 0.96f) ? (1.f - smoothstep(0.008f, 0.016f, std::hypot(ru, mv))) : 0.f;
    float r2 = (dv < 0.08f && fu > 0.04f && fu < 0.96f) ? (1.f - smoothstep(0.008f, 0.016f, std::hypot(rv, mu))) : 0.f;
    rivet = std::max(r1, r2);
    tile_tone = hash3(iu, iv, 11, 0x51a7u);
}

// Sleek alien geometric-organic panel seams (hexagonal / stepped precursor alloy panels, NOT bumpy triangles!)
inline void alien_panel_grid(float u, float v, float scale, float &seam, float &accent, float &tile_tone) {
    float su = u * scale;
    float sv = v * scale * 0.72f;
    int iu = static_cast<int>(std::floor(su));
    sv += (iu & 1) ? 0.35f : 0.0f;
    int iv = static_cast<int>(std::floor(sv));
    float fu = su - std::floor(su);
    float fv = sv - std::floor(sv);
    // Chamfered octagonal/bevelled alien panel border
    float du = std::min(fu, 1.f - fu);
    float dv = std::min(fv, 1.f - fv);
    float diag = (du + dv) * 0.78f;
    float d_edge = std::min(std::min(du, dv), diag - 0.055f);
    seam = 1.f - smoothstep(0.004f, 0.016f, std::max(0.f, d_edge));
    // Subtle inner engraved circuit border inset inside each alien plate
    float inner = std::abs(d_edge - 0.065f);
    accent = (1.f - smoothstep(0.003f, 0.010f, inner)) * (hash3(iu, iv, 3, 0x91e7u) > -0.15f ? 1.f : 0.f);
    tile_tone = hash3(iu, iv, 7, 0x7713u);
}

// Evaluate scale-invariant micro-surface height (in normalized [-1, 1] units) using smooth triplanar weights
inline float micro_height_2d(float pu, float pv, float x, float y, float z, int theme, u32 seed) {
    if (theme == 0) {
        // Marine aerospace titanium: crisp hull panel grooves, micro-rivets, fine directional brushed grain
        float seam, rivet, tile;
        panel_grid(pu, pv, 1.75f, seam, rivet, tile);
        float brush = vnoise(pu * 110.f, pv * 14.f, (x + y + z) * 9.f, seed + 3);
        float fine = vnoise(x * 55.f, y * 55.f, z * 55.f, seed + 9);
        return -0.60f * seam + 0.25f * rivet + 0.055f * brush + 0.035f * fine;
    } else if (theme == 1) {
        // Sleek Precursor/TFTD deep-sea alien alloy: precision machined bevelled panels + subtle etched lines + satin micro-grain
        float seam, accent, tile;
        alien_panel_grid(pu, pv, 1.45f, seam, accent, tile);
        float brush = vnoise(pu * 95.f, pv * 22.f, (x + y + z) * 12.f, seed + 5);
        float micro_cell = vnoise(x * 46.f, y * 46.f, z * 46.f, seed + 11);
        return -0.58f * seam - 0.22f * accent + 0.045f * brush + 0.030f * micro_cell;
    } else if (theme == 2) {
        // Heavy dive-tech ripstop neoprene / ballistic nylon weave + stitch lines + cloth micro-folds
        float w1 = std::sin(pu * 260.f);
        float w2 = std::sin(pv * 260.f);
        float weave = 0.20f * w1 * w2;
        float rip_u = band(std::sin(pu * 52.f), 0.12f);
        float rip_v = band(std::sin(pv * 52.f), 0.12f);
        float fold = fbm3(x * 11.f, y * 11.f, z * 11.f, seed + 4);
        return weave + 0.14f * std::max(rip_u, rip_v) + 0.16f * fold;
    } else if (theme == 3) {
        // Tactical composite polymer / anodized gear casing
        float seam, rivet, tile;
        panel_grid(pu, pv, 3.6f, seam, rivet, tile);
        float pebble = vnoise(x * 160.f, y * 160.f, z * 160.f, seed + 6);
        return -0.42f * seam + 0.16f * rivet + 0.08f * pebble;
    } else if (theme == 4) {
        // Human organic skin: ultra-subtle micro-pores
        float pores = vnoise(x * 220.f, y * 220.f, z * 220.f, seed + 12);
        return 0.04f * pores;
    } else if (theme == 5) {
        // Machined brass / chrome / titanium hardware: fine brushed lathe grain
        float lathe = std::sin(pu * 220.f) * 0.5f + std::sin(pv * 180.f) * 0.5f;
        float brush = vnoise(pu * 140.f, pv * 24.f, (x + y + z) * 18.f, seed + 7);
        return 0.09f * lathe + 0.07f * brush;
    } else if (theme == 6) {
        // Pressure glass / visor: optical smoothness
        return 0.008f * vnoise(x * 80.f, y * 80.f, z * 80.f, seed + 19);
    } else if (theme == 7) {
        // Emissive energy core / display / lamp lens: subtle honeycomb/scanline grid
        float cell = std::sin(pu * 70.f) * std::sin(pv * 70.f);
        return 0.06f * cell;
    } else {
        // Rubber / vulcanized grip / boot tread: crisp diamond knurling
        float k1 = std::sin((pu + pv) * 190.f);
        float k2 = std::sin((pu - pv) * 190.f);
        float grit = vnoise(x * 130.f, y * 130.f, z * 130.f, seed + 15);
        return 0.28f * k1 * k2 + 0.08f * grit;
    }
}

inline float micro_height_triplanar(float x, float y, float z, float wx, float wy, float wz, int theme, u32 seed) {
    float h = 0.f;
    if (wx > 0.01f) h += wx * micro_height_2d(y, z, x, y, z, theme, seed);
    if (wy > 0.01f) h += wy * micro_height_2d(x, z, x, y, z, theme, seed);
    if (wz > 0.01f) h += wz * micro_height_2d(x, y, x, y, z, theme, seed);
    return h;
}

struct ShadeOut {
    float ar, ag, ab;
    float ao, rough, metal;
    float er, eg, eb;
    float normal_strength;
};

inline ShadeOut evaluate_surface(
    float x, float y, float z, float wx, float wy, float wz,
    float br, float bg, float bb,
    float base_metal, float base_rough,
    float em_r, float em_g, float em_b, float em_strength,
    float baked_ao, float edge, float crease,
    int theme, u32 seed
) {
    ShadeOut o{};
    float wide = vnoise(x * 1.9f, y * 1.9f, z * 1.9f, seed);
    float mid = vnoise(x * 8.5f, y * 8.5f, z * 8.5f, seed + 1);
    float fine = vnoise(x * 36.f, y * 36.f, z * 36.f, seed + 2);
    float micro = vnoise(x * 125.f, y * 125.f, z * 125.f, seed + 3);

    float ao = sat(1.f - baked_ao * 0.72f - crease * 0.30f);
    float rough = base_rough;
    float metal = base_metal;
    float r = br, g = bg, b = bb;
    float nstr = 0.24f;

    // Triplanar blended panel masks
    auto blend_panel = [&](float scale, bool alien, float &seam, float &detail, float &tile) {
        seam = detail = tile = 0.f;
        float s, d, t;
        if (wx > 0.01f) {
            if (alien) alien_panel_grid(y, z, scale, s, d, t); else panel_grid(y, z, scale, s, d, t);
            seam += wx * s; detail += wx * d; tile += wx * t;
        }
        if (wy > 0.01f) {
            if (alien) alien_panel_grid(x, z, scale, s, d, t); else panel_grid(x, z, scale, s, d, t);
            seam += wy * s; detail += wy * d; tile += wy * t;
        }
        if (wz > 0.01f) {
            if (alien) alien_panel_grid(x, y, scale, s, d, t); else panel_grid(x, y, scale, s, d, t);
            seam += wz * s; detail += wz * d; tile += wz * t;
        }
    };

    if (theme == 0) {
        // Marine aerospace titanium plating
        float seam, rivet, tile;
        blend_panel(1.75f, false, seam, rivet, tile);
        float chip = smoothstep(0.46f, 0.80f, edge * 0.90f + 0.35f * mid + 0.22f * fine);
        float salt = smoothstep(0.36f, 0.82f, wide * 0.55f + mid * 0.35f + crease * 0.42f) * 0.16f;
        float grime = sat(seam * 0.55f + crease * 0.45f + baked_ao * 0.35f);
        float panel_mod = 1.f + 0.075f * tile + 0.055f * wide + 0.035f * mid + 0.02f * micro;

        r = br * panel_mod;
        g = bg * panel_mod;
        b = bb * panel_mod;
        float bare = chip * 0.19f;
        r = r * (1.f - bare) + 0.64f * bare;
        g = g * (1.f - bare) + 0.71f * bare;
        b = b * (1.f - bare) + 0.75f * bare;
        r = r * (1.f - salt) + 0.46f * salt;
        g = g * (1.f - salt) + 0.56f * salt;
        b = b * (1.f - salt) + 0.59f * salt;
        float dark = 1.f - 0.46f * seam + 0.12f * rivet;
        r *= dark; g *= dark; b *= dark;

        ao = sat(ao * (1.f - 0.38f * seam));
        rough = sat(base_rough + 0.06f * wide + 0.05f * mid + 0.16f * grime + 0.12f * salt - 0.055f * chip - 0.035f * rivet);
        metal = sat(base_metal + 0.24f * chip + 0.12f * rivet - 0.20f * salt - 0.15f * seam);
        // Keep fine machining below the specular aliasing threshold at craft scale.
        rough = std::max(0.32f, rough);
        nstr = 0.065f;
    } else if (theme == 1) {
        // Sleek cinematic deep-sea alien alloy (satin iridescent hull with crisp bevelled alien panels)
        float seam, accent, tile;
        blend_panel(1.45f, true, seam, accent, tile);
        float irid = 0.5f + 0.5f * std::sin(wide * 3.8f + mid * 2.2f + edge * 2.0f);
        float edge_wear = smoothstep(0.45f, 0.82f, edge * 0.92f + 0.28f * mid);
        float panel_mod = 1.f + 0.08f * tile + 0.06f * wide + 0.035f * mid + 0.02f * fine;
        float dark = 1.f - 0.48f * seam - 0.22f * accent;

        r = br * panel_mod * dark;
        g = bg * panel_mod * dark;
        b = bb * panel_mod * dark;
        // Subtle turquoise-teal iridescent highlight along sculpted edges & etched lines
        float sheen = (0.14f * edge_wear + 0.05f * irid);
        r += sheen * 0.14f;
        g += sheen * 0.30f;
        b += sheen * 0.34f;
        // Faint cyan-teal inlay tint in etched circuit grooves
        r = r * (1.f - 0.28f * accent) + 0.12f * accent;
        g = g * (1.f - 0.28f * accent) + 0.34f * accent;
        b = b * (1.f - 0.28f * accent) + 0.42f * accent;

        ao = sat(ao * (1.f - 0.42f * seam));
        rough = sat(base_rough + 0.05f * wide + 0.04f * mid + 0.16f * seam + 0.09f * crease - 0.10f * edge_wear);
        metal = sat(base_metal + 0.14f * edge_wear - 0.18f * seam);
        nstr = 0.10f;
    } else if (theme == 2) {
        // Heavy dive fabric / ripstop neoprene coverall
        float pu = (wx > 0.5f) ? y : x;
        float pv = (wz > 0.5f) ? y : z;
        float weave = 0.065f * std::sin(pu * 260.f) * std::sin(pv * 260.f);
        float wear = smoothstep(0.38f, 0.86f, edge * 0.82f + 0.32f * wide);
        float mod = 1.f + weave + 0.07f * wide + 0.045f * mid - 0.16f * crease;
        r = br * mod + 0.06f * wear;
        g = bg * mod + 0.07f * wear;
        b = bb * mod + 0.08f * wear;
        rough = sat(base_rough + 0.06f * mid + 0.07f * crease - 0.05f * wear);
        metal = sat(base_metal);
        nstr = 0.32f;
    } else if (theme == 3) {
        // Tactical composite polymer / anodized gear casing
        float seam, rivet, tile;
        blend_panel(3.6f, false, seam, rivet, tile);
        float scuff = smoothstep(0.46f, 0.82f, edge * 0.92f + 0.32f * fine);
        float mod = 1.f + 0.055f * tile + 0.045f * mid + 0.03f * micro - 0.32f * seam;
        r = br * mod + 0.16f * scuff;
        g = bg * mod + 0.18f * scuff;
        b = bb * mod + 0.20f * scuff;
        ao = sat(ao * (1.f - 0.32f * seam));
        rough = sat(base_rough + 0.06f * micro + 0.12f * seam - 0.12f * scuff);
        metal = sat(base_metal + 0.22f * scuff);
        nstr = 0.24f;
    } else if (theme == 4) {
        // Human organic skin with warm subsurface tonal life
        float flush = smoothstep(-0.2f, 0.6f, wide * 0.7f + mid * 0.4f);
        float mod = 1.f + 0.045f * wide + 0.025f * mid - 0.06f * crease;
        r = br * mod + 0.040f * flush;
        g = bg * mod + 0.010f * flush;
        b = bb * mod - 0.008f * flush;
        rough = sat(base_rough + 0.04f * mid - 0.05f * edge);
        metal = 0.0f;
        nstr = 0.10f;
    } else if (theme == 5) {
        // Machined brass / chrome / titanium hardware
        float patina = smoothstep(0.30f, 0.76f, crease * 0.80f + baked_ao * 0.60f + 0.28f * mid);
        float mod = 1.f + 0.06f * fine + 0.07f * edge - 0.22f * patina;
        r = br * mod;
        g = bg * mod;
        b = bb * mod;
        rough = sat(base_rough + 0.05f * fine + 0.22f * patina - 0.09f * edge);
        metal = sat(base_metal - 0.18f * patina);
        nstr = 0.20f;
    } else if (theme == 6) {
        // Pressure glass / visor
        float mod = 1.f + 0.025f * wide;
        r = br * mod; g = bg * mod; b = bb * mod;
        rough = sat(base_rough + 0.02f * fine);
        metal = sat(base_metal);
        nstr = 0.04f;
    } else if (theme == 7) {
        // Emissive energy core / display / lamp lens
        float pulse = 0.88f + 0.12f * fine;
        r = br * pulse; g = bg * pulse; b = bb * pulse;
        rough = sat(base_rough);
        metal = sat(base_metal);
        nstr = 0.10f;
    } else {
        // Rubber / vulcanized grip / boot sole
        float pu = (wx > 0.5f) ? y : x;
        float pv = (wz > 0.5f) ? y : z;
        float knurl = 0.07f * std::sin((pu + pv) * 190.f) * std::sin((pu - pv) * 190.f);
        float salt = smoothstep(0.48f, 0.86f, crease * 0.65f + mid * 0.45f) * 0.12f;
        float mod = 1.f + knurl + 0.045f * micro + 0.06f * edge;
        r = br * mod + salt * 0.34f;
        g = bg * mod + salt * 0.40f;
        b = bb * mod + salt * 0.42f;
        rough = sat(base_rough + 0.06f * micro - 0.08f * edge);
        metal = 0.03f;
        nstr = 0.34f;
    }

    float alb_ao = 0.54f + 0.46f * ao;
    o.ar = sat(r * alb_ao);
    o.ag = sat(g * alb_ao);
    o.ab = sat(b * alb_ao);
    o.ao = ao;
    o.rough = rough;
    o.metal = metal;

    if (em_strength > 0.001f) {
        float pulse = 0.88f + 0.12f * fine;
        float gain = sat(em_strength / 3.0f) * pulse;
        o.er = sat(em_r * gain);
        o.eg = sat(em_g * gain);
        o.eb = sat(em_b * gain);
    } else {
        o.er = o.eg = o.eb = 0.f;
    }
    o.normal_strength = nstr;
    return o;
}

inline float edge_fn(float ax, float ay, float bx, float by, float cx, float cy) {
    return (cx - ax) * (by - ay) - (cy - ay) * (bx - ax);
}
// Evaluate a shared edge in a canonical direction. A sample exactly on the
// edge belongs to one triangle only. Counting it twice used to force a new
// UV layout even on flat, perfectly adjacent pairs of triangles.
struct Edge {
    double ax, ay, dx, dy;
    bool inclusive;

    Edge(float x0, float y0, float x1, float y1, float sign) {
        const bool forward = y0 < y1 || (y0 == y1 && x0 < x1);
        if (!forward) {
            std::swap(x0, x1);
            std::swap(y0, y1);
            sign = -sign;
        }
        ax = x0;
        ay = y0;
        dx = (double(x1) - ax) * sign;
        dy = (double(y1) - ay) * sign;
        inclusive = sign > 0;
    }

    bool sample(float x, float y, float &weight) const {
        const double value = (x - ax) * dy - (y - ay) * dx;
        weight = float(value);
        return value > 0 || (value == 0 && inclusive);
    }
};
} // namespace

#ifdef _WIN32
#define AAA_EXPORT extern "C" __declspec(dllexport)
#else
#define AAA_EXPORT extern "C" __attribute__((visibility("default")))
#endif

AAA_EXPORT int raster_pbr(
    const float *verts,      // 16 floats per vertex
    const u32 *indices,      // 3 u32 per triangle
    const float *uv,         // 6 floats per triangle (in [0, 4096] pixel space)
    int num_tris,
    u32 seed,
    float world_scale,
    u8 *albedo_out,          // 4096*4096*3
    u8 *normal_out,          // 4096*4096*3
    u8 *orm_out,             // 4096*4096*3
    u8 *emissive_out,        // 4096*4096*3
    u8 *used_out             // 4096*4096
) {
    const int nthreads = std::max(1, std::min(12, static_cast<int>(std::thread::hardware_concurrency())));
    constexpr int BANDS = 64;
    constexpr int BAND_H = N / BANDS;
    std::vector<std::vector<int>> bins(BANDS);
    for (int t = 0; t < num_tris; ++t) {
        const float *u = uv + 6 * t;
        float miny = std::min({u[1], u[3], u[5]});
        float maxy = std::max({u[1], u[3], u[5]});
        int b0 = std::max(0, std::min(BANDS - 1, static_cast<int>(std::floor(miny)) / BAND_H));
        int b1 = std::max(0, std::min(BANDS - 1, static_cast<int>(std::ceil(maxy)) / BAND_H));
        for (int b = b0; b <= b1; ++b) bins[b].push_back(t);
    }

    std::vector<int> overlap_counts(nthreads, 0);
    auto worker = [&](int tid) {
        int local_overlaps = 0;
        for (int band = tid; band < BANDS; band += nthreads) {
            int by0 = band * BAND_H;
            int by1 = by0 + BAND_H - 1;
            for (int t : bins[band]) {
                const float *u = uv + 6 * t;
                float u0 = u[0], v0 = u[1], u1 = u[2], v1 = u[3], u2 = u[4], v2 = u[5];
                float area = edge_fn(u0, v0, u1, v1, u2, v2);
                if (std::abs(area) < 1e-6f) continue;
                float inv_area = 1.f / area;

                int x0 = std::max(0, static_cast<int>(std::floor(std::min({u0, u1, u2}))));
                int x1 = std::min(N - 1, static_cast<int>(std::ceil(std::max({u0, u1, u2}))));
                int y0 = std::max(by0, static_cast<int>(std::floor(std::min({v0, v1, v2}))));
                int y1 = std::min(by1, static_cast<int>(std::ceil(std::max({v0, v1, v2}))));
                if (x0 > x1 || y0 > y1) continue;

                const float *A = verts + 16 * indices[3 * t];
                const float *B = verts + 16 * indices[3 * t + 1];
                const float *C = verts + 16 * indices[3 * t + 2];

                float e1x = B[0] - A[0], e1y = B[1] - A[1], e1z = B[2] - A[2];
                float e2x = C[0] - A[0], e2y = C[1] - A[1], e2z = C[2] - A[2];
                float fnx = e1y * e2z - e1z * e2y;
                float fny = e1z * e2x - e1x * e2z;
                float fnz = e1x * e2y - e1y * e2x;
                float fnl = std::sqrt(fnx * fnx + fny * fny + fnz * fnz);
                if (fnl < 1e-10f) continue;
                fnx /= fnl; fny /= fnl; fnz /= fnl;

                // Smooth triplanar weights (power 6 keeps crisp projection without hard seams!)
                float twx = std::pow(std::abs(fnx), 6.f);
                float twy = std::pow(std::abs(fny), 6.f);
                float twz = std::pow(std::abs(fnz), 6.f);
                float tws = 1.f / std::max(twx + twy + twz, 1e-6f);
                twx *= tws; twy *= tws; twz *= tws;

                // Orthonormal MikkTSpace-aligned tangent (T_hat) and bitangent (B_hat) in world space
                float du1 = u1 - u0, dv1 = v1 - v0;
                float du2 = u2 - u0, dv2 = v2 - v0;
                float det = du1 * dv2 - du2 * dv1;
                float tx = 1.f, ty = 0.f, tz = 0.f;
                float bx = 0.f, by = 1.f, bz = 0.f;
                bool has_tb = false;
                if (std::abs(det) > 1e-8f) {
                    float inv_det = 1.f / det;
                    tx = (dv2 * e1x - dv1 * e2x) * inv_det;
                    ty = (dv2 * e1y - dv1 * e2y) * inv_det;
                    tz = (dv2 * e1z - dv1 * e2z) * inv_det;
                    // Gram-Schmidt orthogonalize T against face normal N
                    float ndt = fnx * tx + fny * ty + fnz * tz;
                    tx -= fnx * ndt; ty -= fny * ndt; tz -= fnz * ndt;
                    float tl = std::sqrt(tx * tx + ty * ty + tz * tz);
                    if (tl > 1e-7f) {
                        tx /= tl; ty /= tl; tz /= tl;
                        // Bitangent from N x T scaled by UV handedness sign
                        float b_raw_x = (-du2 * e1x + du1 * e2x) * inv_det;
                        float b_raw_y = (-du2 * e1y + du1 * e2y) * inv_det;
                        float b_raw_z = (-du2 * e1z + du1 * e2z) * inv_det;
                        bx = fny * tz - fnz * ty;
                        by = fnz * tx - fnx * tz;
                        bz = fnx * ty - fny * tx;
                        float handed = (bx * b_raw_x + by * b_raw_y + bz * b_raw_z) < 0.f ? -1.f : 1.f;
                        bx *= handed; by *= handed; bz *= handed;
                        has_tb = true;
                    }
                }

                int theme = static_cast<int>(std::lround(A[15]));
                float sign = area > 0.f ? 1.f : -1.f;
                const Edge e0(u1, v1, u2, v2, sign);
                const Edge e1(u2, v2, u0, v0, sign);
                const Edge e2(u0, v0, u1, v1, sign);
                // Fixed small world-space finite difference step (scale-invariant across 1m..30m models!)
                constexpr float EPS = 0.0045f;

                for (int y = y0; y <= y1; ++y) {
                    float py = y + 0.5f;
                    for (int x = x0; x <= x1; ++x) {
                        float px = x + 0.5f;
                        float w0, w1, w2;
                        if (!e0.sample(px, py, w0) || !e1.sample(px, py, w1)
                            || !e2.sample(px, py, w2)) continue;
                        float s = std::abs(inv_area);
                        w0 *= s; w1 *= s; w2 *= s;

                        size_t idx = static_cast<size_t>(y) * N + x;
                        if (used_out[idx]) local_overlaps++;
                        used_out[idx] = 1;

                        float wx = (w0 * A[0] + w1 * B[0] + w2 * C[0]) * world_scale;
                        float wy = (w0 * A[1] + w1 * B[1] + w2 * C[1]) * world_scale;
                        float wz = (w0 * A[2] + w1 * B[2] + w2 * C[2]) * world_scale;
                        float br = w0 * A[3] + w1 * B[3] + w2 * C[3];
                        float bg = w0 * A[4] + w1 * B[4] + w2 * C[4];
                        float bb = w0 * A[5] + w1 * B[5] + w2 * C[5];
                        float bm = w0 * A[6] + w1 * B[6] + w2 * C[6];
                        float bs = w0 * A[7] + w1 * B[7] + w2 * C[7];
                        float er = w0 * A[8] + w1 * B[8] + w2 * C[8];
                        float eg = w0 * A[9] + w1 * B[9] + w2 * C[9];
                        float eb = w0 * A[10] + w1 * B[10] + w2 * C[10];
                        float es = w0 * A[11] + w1 * B[11] + w2 * C[11];
                        float bao = w0 * A[12] + w1 * B[12] + w2 * C[12];
                        float edg = w0 * A[13] + w1 * B[13] + w2 * C[13];
                        float crs = w0 * A[14] + w1 * B[14] + w2 * C[14];

                        ShadeOut sh = evaluate_surface(
                            wx, wy, wz, twx, twy, twz, br, bg, bb, bm, bs,
                            er, eg, eb, es, bao, edg, crs, theme, seed
                        );

                        float nx = 0.f, ny = 0.f, nz = 1.f;
                        if (has_tb && sh.normal_strength > 0.001f) {
                            float h0 = micro_height_triplanar(wx, wy, wz, twx, twy, twz, theme, seed);
                            float hu = micro_height_triplanar(wx + tx * EPS, wy + ty * EPS, wz + tz * EPS, twx, twy, twz, theme, seed);
                            float hv = micro_height_triplanar(wx + bx * EPS, wy + by * EPS, wz + bz * EPS, twx, twy, twz, theme, seed);
                            // Limit the gradient at sharp seams
                            float dhu = std::clamp((hu - h0) / EPS, -2.5f, 2.5f) * sh.normal_strength * 0.14f;
                            float dhv = std::clamp((hv - h0) / EPS, -2.5f, 2.5f) * sh.normal_strength * 0.14f;
                            nx = -dhu;
                            ny = -dhv;
                            nz = 1.f;
                            float inv_len = 1.f / std::sqrt(nx * nx + ny * ny + nz * nz);
                            nx *= inv_len; ny *= inv_len; nz *= inv_len;
                        }

                        size_t off = idx * 3;
                        albedo_out[off + 0] = lin_to_srgb_u8(sh.ar);
                        albedo_out[off + 1] = lin_to_srgb_u8(sh.ag);
                        albedo_out[off + 2] = lin_to_srgb_u8(sh.ab);

                        normal_out[off + 0] = to_u8(nx * 0.5f + 0.5f);
                        normal_out[off + 1] = to_u8(ny * 0.5f + 0.5f);
                        normal_out[off + 2] = to_u8(nz * 0.5f + 0.5f);

                        orm_out[off + 0] = to_u8(sh.ao);
                        orm_out[off + 1] = to_u8(sh.rough);
                        orm_out[off + 2] = to_u8(sh.metal);

                        emissive_out[off + 0] = lin_to_srgb_u8(sh.er);
                        emissive_out[off + 1] = lin_to_srgb_u8(sh.eg);
                        emissive_out[off + 2] = lin_to_srgb_u8(sh.eb);
                    }
                }
            }
        }
        overlap_counts[tid] = local_overlaps;
    };

    std::vector<std::thread> threads;
    for (int i = 0; i < nthreads; ++i) threads.emplace_back(worker, i);
    for (auto &th : threads) th.join();

    int total_overlaps = 0;
    for (int c : overlap_counts) total_overlaps += c;
    return total_overlaps;
}

AAA_EXPORT void dilate_pbr(
    u8 *albedo, u8 *normal, u8 *orm, u8 *emissive, u8 *used, int radius
) {
    const int nthreads = std::max(1, std::min(12, static_cast<int>(std::thread::hardware_concurrency())));
    std::vector<u8> next_used(static_cast<size_t>(N) * N);
    for (int pass = 0; pass < radius; ++pass) {
        std::copy(used, used + static_cast<size_t>(N) * N, next_used.begin());
        auto worker = [&](int tid) {
            int y0 = (N * tid) / nthreads;
            int y1 = (N * (tid + 1)) / nthreads;
            for (int y = y0; y < y1; ++y) {
                for (int x = 0; x < N; ++x) {
                    size_t idx = static_cast<size_t>(y) * N + x;
                    if (used[idx]) continue;
                    int cnt = 0;
                    int ar = 0, ag = 0, ab = 0;
                    int nr = 0, ng = 0, nb = 0;
                    int or_ = 0, og = 0, ob = 0;
                    int er = 0, eg = 0, eb = 0;
                    for (int dy = -1; dy <= 1; ++dy) {
                        int yy = y + dy;
                        if (yy < 0 || yy >= N) continue;
                        for (int dx = -1; dx <= 1; ++dx) {
                            if (dx == 0 && dy == 0) continue;
                            int xx = x + dx;
                            if (xx < 0 || xx >= N) continue;
                            size_t ni = static_cast<size_t>(yy) * N + xx;
                            if (!used[ni]) continue;
                            size_t no = ni * 3;
                            ar += albedo[no]; ag += albedo[no + 1]; ab += albedo[no + 2];
                            nr += normal[no]; ng += normal[no + 1]; nb += normal[no + 2];
                            or_ += orm[no]; og += orm[no + 1]; ob += orm[no + 2];
                            er += emissive[no]; eg += emissive[no + 1]; eb += emissive[no + 2];
                            cnt++;
                        }
                    }
                    if (cnt > 0) {
                        size_t o = idx * 3;
                        albedo[o] = ar / cnt; albedo[o + 1] = ag / cnt; albedo[o + 2] = ab / cnt;
                        normal[o] = nr / cnt; normal[o + 1] = ng / cnt; normal[o + 2] = nb / cnt;
                        orm[o] = or_ / cnt; orm[o + 1] = og / cnt; orm[o + 2] = ob / cnt;
                        emissive[o] = er / cnt; emissive[o + 1] = eg / cnt; emissive[o + 2] = eb / cnt;
                        next_used[idx] = 1;
                    }
                }
            }
        };
        std::vector<std::thread> threads;
        for (int i = 0; i < nthreads; ++i) threads.emplace_back(worker, i);
        for (auto &th : threads) th.join();
        std::copy(next_used.begin(), next_used.end(), used);
    }
}
