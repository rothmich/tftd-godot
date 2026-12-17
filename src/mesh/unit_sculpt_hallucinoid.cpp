#include "mesh/unit_sculpt_more.h"
#include "mesh/sculpt_ops.h"

#include <algorithm>
#include <array>
#include <cmath>

using godot::AABB;
using godot::Vector3;

namespace tftd {

namespace {

inline AABB make_box(const Vector3 &mn, const Vector3 &mx) {
    return AABB(mn, mx - mn);
}

inline AABB empty_box() {
    return make_box({0.0f, 0.0f, 0.0f}, {0.01f, 0.01f, 0.01f});
}

struct CellSphere {
    Vector3 c;
    float r;
};

// Thread-safe C++11 magic-static golden-angle table (NO bool flag)
static const std::array<CellSphere, 45> &hallucinoid_upper_cells() {
    static const std::array<CellSphere, 45> cells = []() {
        std::array<CellSphere, 45> arr{};
        constexpr float GOLDEN = 2.39996323f;
        for (int i = 0; i < 45; ++i) {
            const float f = (static_cast<float>(i) + 0.5f) / 45.0f;
            const float rad = std::sqrt(f);
            const float a = static_cast<float>(i) * GOLDEN;
            const float x = rad * 1.06f * std::cos(a);
            const float z = rad * 1.02f * std::sin(a);
            // Pack over the lens (centre (0, 1.62, 0), radii (1.20, 0.50, 1.15))
            const float dome_y = 0.42f * std::sqrt(std::max(0.0f, 1.0f - rad * rad * 0.88f));
            const float r = mixf(0.30f, 0.16f, f * 0.75f + 0.25f * std::abs(std::sin(static_cast<float>(i) * 1.7f)));
            arr[i] = {Vector3(x, 1.56f + dome_y, z), r};
        }
        return arr;
    }();
    return cells;
}

static const std::array<CellSphere, 14> &hallucinoid_lower_cells() {
    static const std::array<CellSphere, 14> cells = []() {
        std::array<CellSphere, 14> arr{};
        constexpr float GOLDEN = 2.39996323f;
        for (int i = 0; i < 14; ++i) {
            const float f = (static_cast<float>(i) + 0.5f) / 14.0f;
            const float rad = std::sqrt(f) * 0.58f;
            const float a = static_cast<float>(i) * GOLDEN + 0.5f;
            const float x = rad * std::cos(a);
            const float z = rad * std::sin(a);
            const float y = 1.24f + 0.12f * (1.0f - f);
            const float r = mixf(0.24f, 0.16f, f);
            arr[i] = {Vector3(x, y, z), r};
        }
        return arr;
    }();
    return cells;
}

static SculptSample sculpt_hallucinoid_torso(const Vector3 &p) {
    // 1. Flat heap of 45 swollen orange cells (SKIN) packed over lens (0, 1.62, 0) radii (1.20, 0.50, 1.15)
    float d_upper = sd_ellipsoid(p, {0.0f, 1.62f, 0.0f}, {1.12f, 0.44f, 1.08f});

    if (sd_ellipsoid(p, {0.0f, 1.68f, 0.0f}, {1.45f, 0.72f, 1.40f}) < d_upper + 0.10f) {
        const auto &cells = hallucinoid_upper_cells();
        for (const auto &cs : cells) {
            // Fast per-cell AABB/distance rejection
            const Vector3 q = p - cs.c;
            const float bound = cs.r + 0.12f;
            if (std::abs(q.x) > bound || std::abs(q.y) > bound || std::abs(q.z) > bound) continue;
            d_upper = smin(d_upper, q.length() - cs.r, 0.040f);
        }
    }
    SculptSample res{d_upper, SKIN};

    // 2. Smaller darker lump of cells (DARKSKIN) underneath
    if (sd_ellipsoid(p, {0.0f, 1.26f, 0.0f}, {0.92f, 0.42f, 0.90f}) < res.dist + 0.08f) {
        float d_lower = sd_ellipsoid(p, {0.0f, 1.26f, 0.0f}, {0.68f, 0.24f, 0.66f});
        const auto &lcells = hallucinoid_lower_cells();
        for (const auto &cs : lcells) {
            const Vector3 q = p - cs.c;
            const float bound = cs.r + 0.10f;
            if (std::abs(q.x) > bound || std::abs(q.y) > bound || std::abs(q.z) > bound) continue;
            d_lower = smin(d_lower, q.length() - cs.r, 0.040f);
        }
        res = op_smooth_union(res, {d_lower, DARKSKIN}, 0.040f);
    }

    return res;
}

// LeftForearm = transparent jelly bell (GLASS): flattened dome (0, 1.62, 0), radii (1.72, 0.90, 1.70),
// cut off at y=1.50 with 16-lobe wavy lower edge and 16 raised radial ribs 0.06 wide
static SculptSample sculpt_hallucinoid_bell(const Vector3 &p) {
    const float ang = std::atan2(p.x, p.z);
    const float r_xz = std::sqrt(p.x * p.x + p.z * p.z);

    float d = sd_ellipsoid(p, {0.0f, 1.62f, 0.0f}, {1.72f, 0.90f, 1.70f});

    // 16 raised radial ribs (~0.06 wide) running over the dome
    if (r_xz > 0.15f && p.y > 1.40f) {
        const float rib = std::pow(0.5f + 0.5f * std::cos(ang * 16.0f), 8.0f);
        const float fade = clampf((r_xz - 0.15f) / 0.35f, 0.0f, 1.0f);
        d -= 0.032f * rib * fade;
    }

    // Cut off at y=1.50 with 16-lobe wavy lower edge
    const float wave_y = 1.50f + 0.065f * std::cos(ang * 16.0f);
    d = smax(d, wave_y - p.y, 0.035f);
    return {d, GLASS};
}

// 4 thick muscular tentacles (SKIN, r=0.17..0.05, 1.5 long, curled tips + underside suckers)
// + 6 thin pale tentacles (CLAW, r=0.035..0.025) per side
static SculptSample sculpt_hallucinoid_tentacles(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    if (sd_box(p, {0.82f, 0.76f, 0.0f}, {0.98f, 0.80f, 1.75f}, 0.0f) > 0.18f) {
        return {10.0f, SKIN};
    }

    // 1. 4 thick muscular tentacles on +X side, rooted under body at r=0.60, y=1.34
    static constexpr float THICK_ANG[4] = {0.38f, 1.15f, 1.95f, 2.75f};
    float d_thick = 10.0f;
    constexpr int SEGS = 7;

    for (int i = 0; i < 4; ++i) {
        const float a = THICK_ANG[i];
        const float ca = std::sin(a); // +X
        const float cz = std::cos(a); // Z
        const Vector3 r0(ca * 0.60f, 1.38f, cz * 0.60f);
        const Vector3 r_end(ca * 1.48f, 0.16f, cz * 1.48f);

        if (sd_capsule(p, r0, r_end, 0.32f) > d_thick + 0.08f) continue;

        Vector3 prev = r0;
        for (int s = 1; s <= SEGS; ++s) {
            const float t0 = static_cast<float>(s - 1) / static_cast<float>(SEGS);
            const float t1 = static_cast<float>(s) / static_cast<float>(SEGS);
            // Outward & downward sweep, curling up at the tip (t > 0.70)
            const float curl = clampf((t1 - 0.70f) / 0.30f, 0.0f, 1.0f);
            const float rad_out = mixf(0.60f, 1.50f, t1) + 0.10f * std::sin(t1 * 3.14159f);
            const float y = mixf(1.38f, 0.14f, t1) + 0.16f * curl * curl;
            const float sway = 0.08f * std::sin(t1 * 4.5f + static_cast<float>(i));
            const Vector3 cur(ca * rad_out - cz * sway, y, cz * rad_out + ca * sway);

            const float rad0 = mixf(0.17f, 0.05f, t0);
            const float rad1 = mixf(0.17f, 0.05f, t1);
            d_thick = smin(d_thick, sd_round_cone(p, prev, cur, rad0, rad1), 0.025f);

            // Suckers as small bumps on the underside (>= 0.045 diameter -> r >= 0.028)
            if (s >= 2 && s <= SEGS - 1) {
                const Vector3 sk = (prev + cur) * 0.5f + Vector3(0.0f, -rad1 * 0.85f, 0.0f);
                d_thick = smin(d_thick, sd_sphere(p, sk, 0.030f), 0.015f);
            }
            prev = cur;
        }
    }
    SculptSample res{d_thick, SKIN};

    // 2. 6 thin pale tentacles (CLAW, r=0.035..0.025) between the thick ones
    static constexpr float THIN_ANG[6] = {0.14f, 0.74f, 1.54f, 2.34f, 2.98f, 1.02f};
    float d_thin = 10.0f;
    for (int i = 0; i < 6; ++i) {
        const float a = THIN_ANG[i];
        const float ca = std::sin(a);
        const float cz = std::cos(a);
        const float r_root = (i == 5) ? 0.38f : 0.72f;
        const Vector3 r0(ca * r_root, 1.38f, cz * r_root);
        const Vector3 r_end(ca * (r_root + 0.42f), 0.20f + (i % 3) * 0.10f, cz * (r_root + 0.42f));

        if (sd_capsule(p, r0, r_end, 0.20f) > std::min(res.dist, d_thin) + 0.06f) continue;

        Vector3 prev = r0;
        for (int s = 1; s <= 6; ++s) {
            const float t0 = static_cast<float>(s - 1) / 6.0f;
            const float t1 = static_cast<float>(s) / 6.0f;
            Vector3 cur = r0.lerp(r_end, t1);
            cur.x += 0.09f * std::sin(t1 * 5.0f + static_cast<float>(i) * 1.4f) * t1;
            cur.z += 0.09f * std::cos(t1 * 4.2f + static_cast<float>(i)) * t1;
            d_thin = smin(d_thin, sd_round_cone(p, prev, cur, mixf(0.035f, 0.025f, t0), mixf(0.035f, 0.025f, t1)), 0.020f);
            prev = cur;
        }
    }
    res = op_smooth_union(res, {d_thin, CLAW}, 0.020f);
    return res;
}

} // namespace

SculptSample sculpt_hallucinoid(UnitPart part, const Vector3 &p) {
    switch (part) {
        case UnitPart::Torso:       return sculpt_hallucinoid_torso(p);
        case UnitPart::LeftForearm: return sculpt_hallucinoid_bell(p);
        case UnitPart::LeftLeg:     return sculpt_hallucinoid_tentacles(p, true);
        case UnitPart::RightLeg:    return sculpt_hallucinoid_tentacles(p, false);
        default:                    return {10.0f, SKIN};
    }
}

const UnitShape &shape_hallucinoid() {
    static const UnitShape s = {
        2.55f,
        {0.0f, 1.0f, 0.0f}, {0.0f, 1.0f, 0.0f}, {0.0f, 1.0f, 0.0f},
        {0.55f, 1.32f, 0.0f}, {0.0f, 1.0f, 0.0f},
        {
            /* 0 Torso */        make_box({-1.45f, 0.96f, -1.40f}, { 1.45f, 2.34f, 1.40f}),
            /* 1 LeftArm */      empty_box(),
            /* 2 RightArm */     empty_box(),
            /* 3 LeftForearm */  make_box({-1.78f, 1.40f, -1.76f}, { 1.78f, 2.56f, 1.76f}),
            /* 4 RightForearm */ empty_box(),
            /* 5 LeftLeg */      make_box({-1.76f, 0.04f, -1.76f}, { 0.08f, 1.46f, 1.76f}),
            /* 6 RightLeg */     make_box({-0.08f, 0.04f, -1.76f}, { 1.76f, 1.46f, 1.76f})
        },
        /* cloth */       {0.75f, 0.33f, 0.06f},
        /* hard */        {0.75f, 0.33f, 0.06f},
        /* rubber */      {0.35f, 0.17f, 0.05f},
        /* metal */       {0.45f, 0.48f, 0.50f},
        /* glass */       {0.55f, 0.80f, 0.90f},
        /* lamp */        {0.40f, 0.80f, 1.00f},
        /* skin */        {0.75f, 0.33f, 0.06f},
        /* skin_dark */   {0.42f, 0.14f, 0.03f},
        /* darkskin */    {0.35f, 0.17f, 0.05f},
        /* claw */        {0.75f, 0.85f, 0.88f},
        /* skin_scales */  0.0f
    };
    return s;
}

} // namespace tftd
