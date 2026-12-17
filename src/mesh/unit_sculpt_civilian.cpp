#include "mesh/unit_sculpt_more.h"
#include "mesh/sculpt_people.h"

#include <algorithm>
#include <cmath>

using godot::AABB;
using godot::Vector3;

namespace tftd {

namespace {

inline AABB make_box(const Vector3 &mn, const Vector3 &mx) {
    return AABB(mn, mx - mn);
}

static SculptSample sculpt_civilian_torso(const Vector3 &p) {
    const Vector3 mp(std::abs(p.x), p.y, p.z);

    // 1. HEAD & NECK (human_head) + REAL-HAIRLINE BROWN HAIR (RUBBER) with 18 distinct strands
    SculptSample res = human_head(p, 1.0f);

    if (sd_sphere(p, {0.0f, 2.48f, -0.03f}, 0.24f) < res.dist + 0.05f) {
        // Short at sides & back of neck, fuller on top with side parting
        float d_hair = sd_ellipsoid(p, {0.0f, 2.47f, -0.035f}, {0.136f, 0.145f, 0.168f});
        // Real hairline: rises cleanly above forehead (z > 0.05) and curves behind ears
        const float hairline_y = 2.465f + 0.04f * clampf((p.z - 0.04f) / 0.10f, 0.0f, 1.0f) - 0.08f * clampf((-p.z - 0.02f) / 0.14f, 0.0f, 1.0f);
        d_hair = smax(d_hair, hairline_y - p.y, 0.018f);
        // Side parting groove at x = -0.052
        d_hair = smax(d_hair, -sd_capsule(p, {-0.052f, 2.585f, 0.08f}, {-0.052f, 2.585f, -0.08f}, 0.010f), 0.008f);

        // 18 separate strands standing 0.012 out of hair volume
        for (int s = 0; s < 18; ++s) {
            const float f = static_cast<float>(s) / 17.0f;
            const float ang = mixf(-2.5f, 2.5f, f);
            const Vector3 r0(0.085f * std::sin(ang), 2.575f, -0.03f + 0.095f * std::cos(ang));
            const Vector3 r1(0.140f * std::sin(ang + 0.10f), 2.435f + 0.035f * std::cos(ang), -0.03f + 0.165f * std::cos(ang + 0.10f));
            d_hair = smin(d_hair, sd_round_cone(p, r0, r1, 0.016f, 0.010f), 0.010f);
        }
        res = op_smooth_union(res, {d_hair, RUBBER}, 0.010f);
    }

    // 2. WORK SHIRT (CLOTH): sloping shoulders from neck (2.10) to tip (0.36, 1.98), smooth drape,
    //    slightly wider than body hanging over belt, oblique armpit & vertical waist folds only
    float d_shirt = sd_ellipsoid(p, {0.0f, 1.80f, 0.00f}, {0.31f, 0.25f, 0.185f});
    // Smooth sloping trapezius/shoulders from neck (0.08, 2.10) to shoulder tip (0.36, 1.98) — no ball puff
    d_shirt = smin(d_shirt, sd_round_cone(mp, {0.08f, 2.09f, -0.01f}, {0.36f, 1.98f, 0.00f}, 0.095f, 0.085f), 0.045f);
    // Slightly looser shirt drape hanging a little over the belt at y=1.39
    d_shirt = smin(d_shirt, sd_ellipsoid(p, {0.0f, 1.54f, 0.00f}, {0.265f, 0.20f, 0.175f}), 0.055f);
    d_shirt = smax(d_shirt, 1.38f - p.y, 0.016f);
    d_shirt += 0.004f * creases(p, 9.0f);

    // Hand-placed oblique armpit folds (4 per side) & short vertical waist tuck folds (6)
    if (sd_box(mp, {0.24f, 1.84f, 0.0f}, {0.16f, 0.18f, 0.22f}, 0.0f) < d_shirt + 0.04f) {
        static const Vector3 ap_a[4] = {
            {0.31f, 1.86f,  0.06f}, {0.31f, 1.84f,  0.04f},
            {0.31f, 1.86f, -0.06f}, {0.31f, 1.84f, -0.04f}
        };
        static const Vector3 ap_b[4] = {
            {0.14f, 1.92f,  0.16f}, {0.16f, 1.76f,  0.17f},
            {0.14f, 1.92f, -0.16f}, {0.16f, 1.76f, -0.17f}
        };
        d_shirt = smin(d_shirt, fold_ridges(mp, ap_a, ap_b, 4, 0.016f), 0.020f);
    }
    if (sd_box(p, {0.0f, 1.46f, 0.0f}, {0.30f, 0.14f, 0.22f}, 0.0f) < d_shirt + 0.04f) {
        static const Vector3 wa_a[6] = {
            {-0.18f, 1.40f,  0.16f}, {-0.06f, 1.40f,  0.17f}, { 0.08f, 1.40f,  0.17f},
            { 0.18f, 1.40f,  0.15f}, {-0.14f, 1.40f, -0.16f}, { 0.14f, 1.40f, -0.16f}
        };
        static const Vector3 wa_b[6] = {
            {-0.16f, 1.54f,  0.16f}, {-0.05f, 1.52f,  0.17f}, { 0.09f, 1.53f,  0.17f},
            { 0.17f, 1.52f,  0.15f}, {-0.12f, 1.54f, -0.16f}, { 0.12f, 1.54f, -0.16f}
        };
        d_shirt = smin(d_shirt, fold_ridges(p, wa_a, wa_b, 6, 0.015f), 0.020f);
    }

    // Open V-neck collar, lapels, and left breast pocket with flap
    d_shirt = smax(d_shirt, -sd_round_cone(p, {0.0f, 2.07f, 0.11f}, {0.0f, 1.92f, 0.16f}, 0.072f, 0.016f), 0.010f);
    d_shirt = smin(d_shirt, sd_round_cone(mp, {0.082f, 2.04f, 0.07f}, {0.115f, 1.93f, 0.160f}, 0.018f, 0.014f), 0.010f);
    const float pock = sd_box(p, {-0.12f, 1.79f, 0.175f}, {0.052f, 0.058f, 0.012f}, 0.005f);
    const float flap = sd_box(p, {-0.12f, 1.842f, 0.180f}, {0.055f, 0.016f, 0.012f}, 0.005f);
    d_shirt = smin(d_shirt, std::min(pock, flap), 0.008f);
    res = op_union(res, {d_shirt, CLOTH});

    // 3. TROUSERS PELVIS (HARD): seamless with legs (same radius at hip), fly seam, crotch folds (4)
    float d_pelv = sd_ellipsoid(p, {0.0f, 1.32f, 0.0f}, {0.255f, 0.16f, 0.170f});
    d_pelv = smin(d_pelv, sd_sphere(mp, {0.15f, 1.32f, 0.0f}, 0.122f), 0.040f);
    // Crotch folds radiating toward hips
    static const Vector3 cr_a[4] = {
        {0.02f, 1.18f,  0.08f}, {0.02f, 1.20f,  0.07f},
        {0.02f, 1.18f, -0.08f}, {0.02f, 1.20f, -0.07f}
    };
    static const Vector3 cr_b[4] = {
        {0.20f, 1.32f,  0.12f}, {0.22f, 1.26f,  0.11f},
        {0.20f, 1.32f, -0.12f}, {0.22f, 1.26f, -0.11f}
    };
    d_pelv = smin(d_pelv, fold_ridges(mp, cr_a, cr_b, 4, 0.015f), 0.020f);
    // Fine fly seam & pocket seam
    d_pelv = smax(d_pelv, -sd_capsule(p, {0.0f, 1.37f, 0.172f}, {0.0f, 1.22f, 0.165f}, 0.006f), 0.004f);
    res = op_union(res, {d_pelv, HARD});

    // Belt (DARKSKIN) with buckle (METAL)
    res = op_union(res, {sd_laid_on(std::min(d_shirt, d_pelv), std::abs(p.y - 1.40f) - 0.028f, 0.014f, 0.006f), DARKSKIN});
    res = op_union(res, {sd_box(p, {0.0f, 1.40f, 0.180f}, {0.034f, 0.030f, 0.014f}, 0.006f), METAL});
    return res;
}

static SculptSample sculpt_civilian_arm(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    const Vector3 sh(0.36f, 1.98f,  0.00f);
    const Vector3 el(0.44f, 1.52f, -0.02f);
    const Vector3 roll_pt = sh.lerp(el, 0.72f);

    // Smooth rolled-up sleeve starting cleanly at shoulder tip (r=0.085, no puff) + thick cuff roll
    float d_sl = sd_round_cone(p, sh, roll_pt, 0.085f, 0.078f);
    d_sl = smin(d_sl, sd_torus_y(p, roll_pt, 0.076f, 0.020f), 0.012f);
    d_sl += 0.004f * creases(p, 9.0f);
    SculptSample res{d_sl, CLOTH};

    // Bare lower upper-arm & elbow ball (SKIN)
    float d_skin = smin(sd_round_cone(p, roll_pt, el, 0.066f, 0.060f), sd_sphere(p, el, 0.062f), 0.020f);
    res = op_union(res, {d_skin, SKIN});
    return res;
}

static SculptSample sculpt_civilian_forearm(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    const Vector3 el(0.44f, 1.52f, -0.02f);
    const Vector3 wr(0.46f, 1.18f,  0.04f);
    const Vector3 pm(0.46f, 1.10f,  0.06f);

    float d = sd_sphere(p, el, 0.062f);
    d = smin(d, sd_round_cone(p, el, wr, 0.064f, 0.042f), 0.022f);
    d = smin(d, sd_ellipsoid(p, el.lerp(wr, 0.30f) + Vector3(0.014f, 0.0f, 0.014f), {0.052f, 0.090f, 0.052f}), 0.022f);
    SculptSample res{d, SKIN};
    res = op_smooth_union(res, person_hand(p, wr, pm), 0.015f);
    return res;
}

static SculptSample sculpt_civilian_leg(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    const Vector3 hip(0.15f, 1.32f,  0.00f);
    const Vector3 kn(0.17f,  0.74f,  0.02f);
    const Vector3 an(0.18f,  0.22f, -0.02f);

    // Smooth straight trousers (HARD), same radius at hip as pelvis, oblique folds at knee (3) & ankle (3) only
    float d = sd_sphere(p, hip, 0.122f);
    d = smin(d, sd_round_cone(p, hip, kn, 0.122f, 0.094f), 0.040f);
    d = smin(d, sd_round_cone(p, kn, an, 0.094f, 0.084f), 0.035f);
    d += 0.004f * creases(p, 9.0f);

    if (sd_sphere(p, kn, 0.22f) < d + 0.04f) {
        static const Vector3 kn_a[3] = {{0.10f, 0.78f, -0.06f}, {0.10f, 0.72f, -0.07f}, {0.12f, 0.66f, -0.06f}};
        static const Vector3 kn_b[3] = {{0.24f, 0.82f,  0.06f}, {0.25f, 0.74f,  0.08f}, {0.24f, 0.68f,  0.07f}};
        d = smin(d, fold_ridges(p, kn_a, kn_b, 3, 0.015f), 0.020f);
    }
    if (sd_sphere(p, an, 0.18f) < d + 0.04f) {
        static const Vector3 an_a[3] = {{0.11f, 0.28f,  0.05f}, {0.12f, 0.24f, -0.06f}, {0.24f, 0.26f,  0.04f}};
        static const Vector3 an_b[3] = {{0.24f, 0.23f,  0.06f}, {0.24f, 0.21f, -0.05f}, {0.12f, 0.21f,  0.05f}};
        d = smin(d, fold_ridges(p, an_a, an_b, 3, 0.014f), 0.020f);
    }
    // Fine outer pocket/leg seam
    d = smax(d, -sd_capsule(p, {0.27f, 1.30f, 0.01f}, {0.26f, 0.26f, -0.01f}, 0.005f), 0.004f);
    SculptSample res{d, HARD};

    // Boots with soles (DARKSKIN)
    float d_boot = smin(sd_cylinder_y(p, {0.18f, 0.14f, -0.01f}, 0.082f, 0.13f, 0.018f),
                        sd_round_cone(p, {0.18f, 0.07f, -0.04f}, {0.20f, 0.06f, 0.18f}, 0.076f, 0.066f), 0.022f);
    float d_sole = smax(sd_round_cone(p, {0.18f, 0.018f, -0.05f}, {0.20f, 0.018f, 0.20f}, 0.082f, 0.072f), -p.y, 0.008f);
    d_sole = smax(d_sole, p.y - 0.036f, 0.008f);
    res = op_union(res, {smax(std::min(d_boot, d_sole), -p.y, 0.008f), DARKSKIN});
    return res;
}

} // namespace

SculptSample sculpt_civilian(UnitPart part, const Vector3 &p) {
    switch (part) {
        case UnitPart::Torso:        return sculpt_civilian_torso(p);
        case UnitPart::LeftArm:      return sculpt_civilian_arm(p, true);
        case UnitPart::RightArm:     return sculpt_civilian_arm(p, false);
        case UnitPart::LeftForearm:  return sculpt_civilian_forearm(p, true);
        case UnitPart::RightForearm: return sculpt_civilian_forearm(p, false);
        case UnitPart::LeftLeg:      return sculpt_civilian_leg(p, true);
        case UnitPart::RightLeg:     return sculpt_civilian_leg(p, false);
    }
    return {10.0f, SKIN};
}

const UnitShape &shape_civilian() {
    static const UnitShape s = {
        2.60f,
        {0.36f, 1.98f,  0.00f}, {0.44f, 1.52f, -0.02f}, {0.46f, 1.10f,  0.06f},
        {0.15f, 1.32f,  0.00f}, {0.28f, 1.45f,  0.36f},
        {
            make_box({-0.46f, 1.14f, -0.26f}, { 0.46f, 2.66f, 0.26f}),
            make_box({-0.58f, 1.40f, -0.14f}, {-0.24f, 2.12f, 0.14f}),
            make_box({ 0.24f, 1.40f, -0.14f}, { 0.58f, 2.12f, 0.14f}),
            make_box({-0.58f, 0.96f, -0.14f}, {-0.32f, 1.62f, 0.20f}),
            make_box({ 0.32f, 0.96f, -0.14f}, { 0.58f, 1.62f, 0.20f}),
            make_box({-0.34f, -0.04f, -0.16f}, {-0.01f, 1.48f, 0.30f}),
            make_box({ 0.01f, -0.04f, -0.16f}, { 0.34f, 1.48f, 0.30f})
        },
        /* cloth */       {0.28f, 0.58f, 0.62f},
        /* hard */        {0.10f, 0.28f, 0.34f},
        /* rubber */      {0.10f, 0.045f, 0.015f},
        /* metal */       {0.50f, 0.45f, 0.30f},
        /* glass */       {0.02f, 0.02f, 0.03f},
        /* lamp */        {0.90f, 0.85f, 0.60f},
        /* skin */        {0.62f, 0.34f, 0.22f},
        /* skin_dark */   {0.48f, 0.24f, 0.15f},
        /* darkskin */    {0.07f, 0.035f, 0.02f},
        /* claw */        {0.90f, 0.90f, 0.90f},
        /* skin_scales */  0.0f
    };
    return s;
}

} // namespace tftd
