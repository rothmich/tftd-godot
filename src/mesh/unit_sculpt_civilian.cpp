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

    // 1. HEAD & NECK + HAIR (DARKSKIN, y > 2.15) TAPERING INTO NAPE
    SculptSample res = human_head(p, 1.0f);

    if (sd_sphere(p, {0.0f, 2.48f, -0.03f}, 0.24f) < res.dist + 0.05f) {
        const float d_skull = sd_ellipsoid(p, {0.0f, 2.43f, -0.02f}, {0.125f, 0.165f, 0.160f});
        const float top_t = clampf((p.y - 2.46f) / 0.12f, 0.0f, 1.0f);
        float thick = mixf(0.014f, 0.024f, top_t);

        float hl_y = 2.52f;
        if (p.z < 0.08f) {
            hl_y = mixf(2.52f, 2.38f, clampf((0.08f - p.z) / 0.10f, 0.0f, 1.0f));
        }
        if (p.z < -0.03f) {
            hl_y = mixf(2.38f, 2.28f, clampf((-0.03f - p.z) / 0.12f, 0.0f, 1.0f));
            const float nape_taper = clampf((p.y - hl_y) / 0.08f, 0.0f, 1.0f);
            thick *= nape_taper * nape_taper;
        }
        const float ear_cut = sd_ellipsoid(mp, {0.128f, 2.368f, -0.015f}, {0.030f, 0.044f, 0.032f});

        float d_hair = smax(d_skull - thick, hl_y - p.y, 0.014f);
        d_hair = smax(d_hair, -ear_cut, 0.010f);
        d_hair = smax(d_hair, -sd_capsule(p, {-0.048f, 2.595f, 0.07f}, {-0.048f, 2.595f, -0.09f}, 0.008f), 0.007f);
        const float flow = std::atan2(p.x + 0.048f, p.z + 0.02f);
        d_hair += 0.0026f * std::sin(flow * 26.0f + p.y * 14.0f);

        res = op_smooth_union(res, {d_hair, DARKSKIN}, 0.008f);
    }

    // 2. WORK SHIRT (CLOTH): turned-down collar, button placket + 6 buttons, pocket flap + button,
    //    soft overhang over belt with 5 shallow dents, recessed armpit spindle folds
    float d_shirt = sd_ellipsoid(p, {0.0f, 1.80f, 0.00f}, {0.31f, 0.25f, 0.185f});
    d_shirt = smin(d_shirt, sd_round_cone(mp, {0.08f, 2.06f, -0.01f}, {0.36f, 1.98f, 0.00f}, 0.092f, 0.085f), 0.045f);
    d_shirt = smin(d_shirt, sd_ellipsoid(p, {0.0f, 1.54f, 0.00f}, {0.265f, 0.20f, 0.175f}), 0.055f);
    d_shirt = smin(d_shirt, sd_ellipsoid(p, {0.0f, 1.430f, 0.00f}, {0.268f, 0.045f, 0.182f}), 0.025f);
    d_shirt = smax(d_shirt, 1.392f - p.y, 0.014f);
    d_shirt += 0.004f * creases(p, 9.0f);

    // Turned-down collar closing cleanly around neck
    const float r_nk = std::sqrt(p.x * p.x + (p.z + 0.015f) * (p.z + 0.015f));
    float d_collar = smax(std::abs(r_nk - 0.072f) - 0.010f, std::abs(p.y - 2.065f) - 0.024f, 0.008f);
    d_collar = smax(d_collar, -sd_box(p, {0.0f, 2.065f, 0.082f}, {0.018f, 0.028f, 0.030f}, 0.006f), 0.005f);
    d_shirt = smin(d_shirt, d_collar, 0.012f);

    // Button placket down shirt front (raised 0.004, 0.026 wide)
    const float placket_area = std::max(sd_rect2(p.x, p.y - 1.72f, 0.013f, 0.30f, 0.004f), 0.08f - p.z);
    d_shirt = std::min(d_shirt, sd_laid_on(d_shirt, placket_area, 0.005f, 0.003f));

    // 5 shallow vertical dents in tucked shirt overhang
    if (sd_box(p, {0.0f, 1.47f, 0.0f}, {0.30f, 0.12f, 0.22f}, 0.0f) < d_shirt + 0.04f) {
        static const Vector3 dn_a[5] = {
            {-0.17f, 1.41f,  0.17f}, {-0.06f, 1.41f,  0.18f}, { 0.07f, 1.41f,  0.18f},
            { 0.17f, 1.41f,  0.16f}, { 0.00f, 1.41f, -0.17f}
        };
        static const Vector3 dn_b[5] = {
            {-0.16f, 1.54f,  0.17f}, {-0.05f, 1.53f,  0.18f}, { 0.08f, 1.53f,  0.18f},
            { 0.16f, 1.54f,  0.16f}, { 0.00f, 1.54f, -0.17f}
        };
        for (int i = 0; i < 5; ++i) {
            d_shirt = smax(d_shirt, -sd_capsule(p, dn_a[i], dn_b[i], 0.010f), 0.010f);
        }
    }

    // Flat-starting recessed armpit spindle folds
    if (sd_box(mp, {0.24f, 1.84f, 0.0f}, {0.16f, 0.18f, 0.22f}, 0.0f) < d_shirt + 0.04f) {
        static const Vector3 ap_a[4] = {
            {0.29f, 1.86f,  0.03f}, {0.29f, 1.84f,  0.02f},
            {0.29f, 1.86f, -0.03f}, {0.29f, 1.84f, -0.02f}
        };
        static const Vector3 ap_b[4] = {
            {0.16f, 1.90f,  0.125f}, {0.18f, 1.78f,  0.135f},
            {0.16f, 1.90f, -0.125f}, {0.18f, 1.78f, -0.135f}
        };
        d_shirt = smin(d_shirt, fold_ridges(mp, ap_a, ap_b, 4, 0.009f), 0.022f);
    }

    // Left breast pocket with flap
    const float pock = sd_box(p, {-0.12f, 1.79f, 0.175f}, {0.052f, 0.058f, 0.012f}, 0.005f);
    const float flap = sd_box(p, {-0.12f, 1.842f, 0.180f}, {0.055f, 0.016f, 0.012f}, 0.005f);
    d_shirt = smin(d_shirt, std::min(pock, flap), 0.008f);
    res = op_union(res, {d_shirt, CLOTH});

    // 6 front shirt buttons (r=0.007, raised 0.004) + 1 pocket flap button (CLAW)
    if (sd_box(p, {-0.04f, 1.74f, 0.19f}, {0.16f, 0.30f, 0.05f}, 0.0f) < res.dist + 0.03f) {
        for (int b = 0; b < 6; ++b) {
            const float by = 1.99f - static_cast<float>(b) * 0.095f;
            const float bz = (by > 1.70f) ? 0.186f : 0.178f;
            res = op_union(res, {sd_ellipsoid(p, {0.0f, by, bz}, {0.007f, 0.007f, 0.0045f}), CLAW});
        }
        res = op_union(res, {sd_ellipsoid(p, {-0.12f, 1.836f, 0.193f}, {0.007f, 0.007f, 0.0045f}), CLAW});
    }

    // 3. TROUSERS PELVIS (HARD): fly seam, crotch folds, 2 back pockets, 5 belt loops
    float d_pelv = sd_ellipsoid(p, {0.0f, 1.32f, 0.0f}, {0.255f, 0.16f, 0.170f});
    d_pelv = smin(d_pelv, sd_sphere(mp, {0.15f, 1.32f, 0.0f}, 0.122f), 0.040f);
    static const Vector3 cr_a[4] = {
        {0.02f, 1.19f,  0.07f}, {0.02f, 1.21f,  0.06f},
        {0.02f, 1.19f, -0.07f}, {0.02f, 1.21f, -0.06f}
    };
    static const Vector3 cr_b[4] = {
        {0.19f, 1.31f,  0.11f}, {0.21f, 1.26f,  0.10f},
        {0.19f, 1.31f, -0.11f}, {0.21f, 1.26f, -0.10f}
    };
    d_pelv = smin(d_pelv, fold_ridges(mp, cr_a, cr_b, 4, 0.010f), 0.020f);
    d_pelv = smax(d_pelv, -sd_capsule(p, {0.0f, 1.37f, 0.172f}, {0.0f, 1.22f, 0.165f}, 0.006f), 0.004f);

    // Two back pockets on the trousers
    const float bp_area = std::max(sd_rect2(mp.x - 0.105f, p.y - 1.29f, 0.055f, 0.060f, 0.008f), p.z + 0.08f);
    d_pelv = std::min(d_pelv, sd_laid_on(d_pelv, bp_area, 0.006f, 0.004f));
    res = op_union(res, {d_pelv, HARD});

    // Belt (DARKSKIN) with buckle (METAL) + 5 belt loops (HARD)
    const float d_belt = sd_laid_on(std::min(d_shirt, d_pelv), std::abs(p.y - 1.40f) - 0.028f, 0.014f, 0.006f);
    res = op_union(res, {d_belt, DARKSKIN});
    res = op_union(res, {sd_box(p, {0.0f, 1.40f, 0.180f}, {0.034f, 0.030f, 0.014f}, 0.006f), METAL});

    if (sd_box(p, {0.0f, 1.40f, 0.0f}, {0.30f, 0.06f, 0.22f}, 0.0f) < res.dist + 0.03f) {
        static constexpr float LOOP_ANG[5] = {0.55f, -0.55f, 1.57f, -1.57f, 3.14159f};
        for (int l = 0; l < 5; ++l) {
            const float a = LOOP_ANG[l];
            const Vector3 lc(0.258f * std::sin(a), 1.40f, 0.176f * std::cos(a));
            res = op_union(res, {sd_box(p, lc, {0.010f, 0.034f, 0.010f}, 0.004f), HARD});
        }
    }
    return res;
}

static SculptSample sculpt_civilian_arm(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    const Vector3 sh(0.36f, 1.98f,  0.00f);
    const Vector3 el(0.44f, 1.52f, -0.02f);
    const Vector3 roll_pt = sh.lerp(el, 0.72f);

    // Rolled sleeve cuffs as two distinct layers (inner folded layer + outer rolled lip)
    float d_sl = sd_round_cone(p, sh, roll_pt, 0.085f, 0.078f);
    d_sl = smin(d_sl, sd_torus_y(p, roll_pt + Vector3(0.0f, 0.020f, 0.0f), 0.079f, 0.014f), 0.008f);
    d_sl = smin(d_sl, sd_torus_y(p, roll_pt - Vector3(0.0f, 0.006f, 0.0f), 0.076f, 0.016f), 0.008f);
    d_sl += 0.004f * creases(p, 9.0f);
    SculptSample res{d_sl, CLOTH};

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

    float d = sd_sphere(p, hip, 0.122f);
    d = smin(d, sd_round_cone(p, hip, kn, 0.122f, 0.094f), 0.040f);
    d = smin(d, sd_round_cone(p, kn, an, 0.094f, 0.084f), 0.035f);
    d += 0.004f * creases(p, 9.0f);

    if (sd_sphere(p, kn, 0.22f) < d + 0.04f) {
        static const Vector3 kn_a[3] = {{0.11f, 0.78f, -0.05f}, {0.11f, 0.72f, -0.06f}, {0.13f, 0.66f, -0.05f}};
        static const Vector3 kn_b[3] = {{0.23f, 0.81f,  0.05f}, {0.24f, 0.74f,  0.06f}, {0.23f, 0.68f,  0.05f}};
        d = smin(d, fold_ridges(p, kn_a, kn_b, 3, 0.010f), 0.020f);
    }
    if (sd_sphere(p, an, 0.18f) < d + 0.04f) {
        static const Vector3 an_a[3] = {{0.12f, 0.27f,  0.04f}, {0.13f, 0.24f, -0.05f}, {0.23f, 0.26f,  0.03f}};
        static const Vector3 an_b[3] = {{0.23f, 0.23f,  0.05f}, {0.23f, 0.21f, -0.04f}, {0.13f, 0.21f,  0.04f}};
        d = smin(d, fold_ridges(p, an_a, an_b, 3, 0.009f), 0.020f);
    }
    d = smax(d, -sd_capsule(p, {0.27f, 1.30f, 0.01f}, {0.26f, 0.26f, -0.01f}, 0.005f), 0.004f);
    SculptSample res{d, HARD};

    // Shoes (RUBBER): upper + welt rim + 0.015 thick sole + distinct heel + 4 crossing lace ridges
    float d_boot = smin(sd_cylinder_y(p, {0.18f, 0.14f, -0.01f}, 0.080f, 0.13f, 0.018f),
                        sd_round_cone(p, {0.18f, 0.075f, -0.04f}, {0.20f, 0.062f, 0.18f}, 0.074f, 0.064f), 0.022f);
    // Welt rim at sole junction (y = 0.022)
    const float d_welt = smax(sd_round_cone(p, {0.18f, 0.022f, -0.055f}, {0.20f, 0.022f, 0.205f}, 0.083f, 0.073f),
                              std::abs(p.y - 0.022f) - 0.007f, 0.005f);
    // Sole 0.015 thick + distinct heel block
    float d_sole = smax(sd_round_cone(p, {0.18f, 0.008f, -0.05f}, {0.20f, 0.008f, 0.20f}, 0.080f, 0.070f), -p.y, 0.005f);
    d_sole = smax(d_sole, p.y - 0.016f, 0.005f);
    const float d_heel = smax(sd_box(p, {0.18f, 0.014f, -0.055f}, {0.066f, 0.014f, 0.045f}, 0.008f), -p.y, 0.005f);
    d_boot = std::min({d_boot, d_welt, d_sole, d_heel});

    // 4 crossing lace ridges on the vamp
    if (sd_box(p, {0.19f, 0.13f, 0.07f}, {0.08f, 0.07f, 0.08f}, 0.0f) < d_boot + 0.03f) {
        for (int l = 0; l < 4; ++l) {
            const float ly = 0.155f - static_cast<float>(l) * 0.018f;
            const float lz = 0.055f + static_cast<float>(l) * 0.018f;
            d_boot = smin(d_boot, sd_capsule(p, {0.155f, ly + 0.006f, lz}, {0.220f, ly - 0.006f, lz + 0.008f}, 0.006f), 0.004f);
            d_boot = smin(d_boot, sd_capsule(p, {0.220f, ly + 0.006f, lz}, {0.155f, ly - 0.006f, lz + 0.008f}, 0.006f), 0.004f);
        }
    }
    res = op_union(res, {smax(d_boot, -p.y, 0.006f), RUBBER});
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
        /* rubber */      {0.07f, 0.035f, 0.02f},
        /* metal */       {0.50f, 0.45f, 0.30f},
        /* glass */       {0.02f, 0.02f, 0.03f},
        /* lamp */        {0.90f, 0.85f, 0.60f},
        /* skin */        {0.62f, 0.34f, 0.22f},
        /* skin_dark */   {0.48f, 0.24f, 0.15f},
        /* darkskin */    {0.10f, 0.045f, 0.015f},
        /* claw */        {0.90f, 0.90f, 0.90f},
        /* skin_scales */  0.0f
    };
    return s;
}

} // namespace tftd
