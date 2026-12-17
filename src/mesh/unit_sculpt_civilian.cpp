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

    // 1. NECK: the head itself is the ready-made mesh added in mesh_head.cpp
    SculptSample res{mesh_head_neck(p), SKIN};

    // 2. KHAKI WORK SHIRT (CLOTH):
    //    Clean sloping shoulder line from neck (0.08, 2.09) to tip (0.33, 1.98) — NO shoulder balls!
    //    Total shoulder width with arm deltoid caps = +-0.40. Open collar shows 0.05+ of neck.
    const Vector3 p_c(p.x * 0.78f, p.y, p.z * 1.18f);
    float d_shirt = sd_round_cone(p_c, {0.0f, 1.96f, 0.015f}, {0.0f, 1.46f, 0.00f}, 0.242f, 0.192f) * 0.78f;
    // Straight sloping trapezius/shoulder line, tapering cleanly into the arm joint (no puff above line)
    d_shirt = smin(d_shirt, sd_round_cone(mp, {0.08f, 2.085f, -0.01f}, {0.33f, 1.975f, 0.00f}, 0.082f, 0.072f), 0.045f);
    // Flat belly (no pot belly)
    d_shirt = smax(d_shirt, p.z - (0.176f - 0.025f * clampf((1.72f - p.y) / 0.28f, 0.0f, 1.0f)), 0.030f);
    // Soft loose overhang over belt at y = 1.425
    d_shirt = smin(d_shirt, sd_ellipsoid(p, {0.0f, 1.430f, 0.00f}, {0.250f, 0.042f, 0.160f}), 0.024f);
    d_shirt = smax(d_shirt, 1.392f - p.y, 0.014f);
    d_shirt += 0.004f * creases(p, 9.0f);

    // Open collar at y = 2.095 with V-opening down to y = 2.02 so 0.05+ of strong neck shows clearly
    // Collar round the neck of the ready-made head (half width 0.125, half depth 0.097, centre z -0.0455).
    // The old V opening showed the inside of the shirt: there is no chest under it.
    const float nx = p.x / 0.137f, nz = (p.z + 0.0455f) / 0.109f;
    const float r_nk = std::sqrt(nx * nx + nz * nz) * 0.115f;
    float d_collar = smax(std::abs(r_nk - 0.117f) - 0.013f, std::abs(p.y - 2.098f) - 0.024f, 0.008f);
    d_shirt = smax(d_shirt, -(r_nk - 0.113f), 0.006f); // the neck comes up through the shirt
    d_collar = smax(d_collar, -sd_box(p, {0.0f, 2.095f, 0.095f}, {0.036f, 0.028f, 0.045f}, 0.006f), 0.005f);
    d_shirt = smin(d_shirt, d_collar, 0.010f);

    // Button placket down shirt front below open collar
    const float placket_area = std::max(sd_rect2(p.x, p.y - 1.72f, 0.013f, 0.30f, 0.004f), 0.08f - p.z);
    d_shirt = std::min(d_shirt, sd_laid_on(d_shirt, placket_area, 0.005f, 0.003f));

    // 5 shallow vertical dents in tucked shirt overhang
    if (sd_box(p, {0.0f, 1.47f, 0.0f}, {0.28f, 0.12f, 0.20f}, 0.0f) < d_shirt + 0.04f) {
        static const Vector3 dn_a[5] = {
            {-0.16f, 1.41f,  0.155f}, {-0.06f, 1.41f,  0.162f}, { 0.06f, 1.41f,  0.162f},
            { 0.16f, 1.41f,  0.150f}, { 0.00f, 1.41f, -0.155f}
        };
        static const Vector3 dn_b[5] = {
            {-0.15f, 1.54f,  0.155f}, {-0.05f, 1.53f,  0.162f}, { 0.07f, 1.53f,  0.162f},
            { 0.15f, 1.54f,  0.150f}, { 0.00f, 1.54f, -0.155f}
        };
        for (int i = 0; i < 5; ++i) {
            d_shirt = smax(d_shirt, -sd_capsule(p, dn_a[i], dn_b[i], 0.009f), 0.010f);
        }
    }

    // Recessed spindle armpit folds
    if (sd_box(mp, {0.24f, 1.84f, 0.0f}, {0.16f, 0.18f, 0.20f}, 0.0f) < d_shirt + 0.04f) {
        static const Vector3 ap_a[4] = {
            {0.29f, 1.86f,  0.03f}, {0.29f, 1.84f,  0.02f},
            {0.29f, 1.86f, -0.03f}, {0.29f, 1.84f, -0.02f}
        };
        static const Vector3 ap_b[4] = {
            {0.16f, 1.90f,  0.125f}, {0.18f, 1.78f,  0.132f},
            {0.16f, 1.90f, -0.125f}, {0.18f, 1.78f, -0.132f}
        };
        d_shirt = smin(d_shirt, fold_ridges(mp, ap_a, ap_b, 4, 0.009f), 0.022f);
    }

    // Left breast pocket with flap
    const float pock = sd_box(p, {-0.12f, 1.82f, 0.168f}, {0.052f, 0.058f, 0.012f}, 0.005f);
    const float flap = sd_box(p, {-0.12f, 1.872f, 0.173f}, {0.055f, 0.016f, 0.012f}, 0.005f);
    d_shirt = smin(d_shirt, std::min(pock, flap), 0.008f);
    res = op_union(res, {d_shirt, CLOTH});

    // 6 front shirt buttons + pocket flap button (CLAW)
    if (sd_box(p, {-0.04f, 1.74f, 0.18f}, {0.16f, 0.30f, 0.05f}, 0.0f) < res.dist + 0.03f) {
        for (int b = 0; b < 6; ++b) {
            const float by = 1.99f - static_cast<float>(b) * 0.095f;
            const float bz = (by > 1.72f) ? 0.178f : 0.162f;
            res = op_union(res, {sd_ellipsoid(p, {0.0f, by, bz}, {0.007f, 0.007f, 0.0045f}), CLAW});
        }
        res = op_union(res, {sd_ellipsoid(p, {-0.12f, 1.866f, 0.186f}, {0.007f, 0.007f, 0.0045f}), CLAW});
    }

    // 3. BLUE JEANS PELVIS (HARD): fly seam, 2 back pockets, 5 belt loops
    float d_pelv = sd_ellipsoid(p, {0.0f, 1.32f, 0.0f}, {0.245f, 0.155f, 0.158f});
    d_pelv = smin(d_pelv, sd_sphere(mp, {0.15f, 1.32f, 0.0f}, 0.120f), 0.040f);
    d_pelv = smax(d_pelv, -sd_capsule(p, {0.0f, 1.37f, 0.160f}, {0.0f, 1.22f, 0.155f}, 0.006f), 0.004f);
    const float bp_area = std::max(sd_rect2(mp.x - 0.105f, p.y - 1.29f, 0.055f, 0.060f, 0.008f), p.z + 0.07f);
    d_pelv = std::min(d_pelv, sd_laid_on(d_pelv, bp_area, 0.006f, 0.004f));
    res = op_union(res, {d_pelv, HARD});

    // Belt (DARKSKIN) + buckle (METAL) + 5 belt loops (HARD)
    const float d_belt = sd_laid_on(std::min(d_shirt, d_pelv), std::abs(p.y - 1.40f) - 0.028f, 0.014f, 0.006f);
    res = op_union(res, {d_belt, DARKSKIN});
    res = op_union(res, {sd_box(p, {0.0f, 1.40f, 0.166f}, {0.034f, 0.030f, 0.014f}, 0.006f), METAL});

    if (sd_box(p, {0.0f, 1.40f, 0.0f}, {0.29f, 0.06f, 0.20f}, 0.0f) < res.dist + 0.03f) {
        static constexpr float LOOP_ANG[5] = {0.55f, -0.55f, 1.57f, -1.57f, 3.14159f};
        for (int l = 0; l < 5; ++l) {
            const float a = LOOP_ANG[l];
            const Vector3 lc(0.248f * std::sin(a), 1.40f, 0.162f * std::cos(a));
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

    // Smooth deltoid cap (outer edge at x ~ 0.40) draping directly into loose sleeve — no shoulder ball
    float d_sl = sd_round_cone(p, sh + Vector3(-0.03f, 0.00f, 0.0f), roll_pt, 0.074f, 0.078f);
    d_sl = smin(d_sl, sd_torus_y(p, roll_pt + Vector3(0.0f, 0.020f, 0.0f), 0.080f, 0.013f), 0.008f);
    d_sl = smin(d_sl, sd_torus_y(p, roll_pt - Vector3(0.0f, 0.006f, 0.0f), 0.077f, 0.015f), 0.008f);
    d_sl += 0.004f * creases(p, 9.0f);
    SculptSample res{d_sl, CLOTH};

    // Muscular lower bicep + bony elbow point (SKIN)
    float d_skin = sd_round_cone(p, roll_pt, el, 0.066f, 0.056f);
    d_skin = smin(d_skin, sd_sphere(p, el, 0.056f), 0.018f);
    d_skin = smin(d_skin, sd_sphere(p, el + Vector3(0.015f, -0.008f, -0.026f), 0.023f), 0.014f);
    res = op_union(res, {d_skin, SKIN});
    return res;
}

static SculptSample sculpt_civilian_forearm(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    const Vector3 el(0.44f, 1.52f, -0.02f);
    const Vector3 wr(0.46f, 1.18f,  0.04f);
    const Vector3 pm(0.46f, 1.10f,  0.06f);

    float d = sd_sphere(p, el, 0.056f);
    d = smin(d, sd_round_cone(p, el, el.lerp(wr, 0.25f), 0.058f, 0.066f), 0.020f);
    d = smin(d, sd_round_cone(p, el.lerp(wr, 0.25f), wr, 0.066f, 0.038f), 0.022f);
    SculptSample res{d, SKIN};
    res = op_smooth_union(res, person_hand(p, wr, pm), 0.015f);
    return res;
}

static SculptSample sculpt_civilian_leg(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    const Vector3 hip(0.15f, 1.32f,  0.00f);
    const Vector3 kn(0.17f,  0.74f,  0.02f);
    const Vector3 calf(0.175f, 0.52f, -0.025f);
    const Vector3 an(0.18f,  0.22f, -0.02f);

    float d = sd_sphere(p, hip, 0.122f);
    d = smin(d, sd_round_cone(p, hip, kn, 0.124f, 0.094f), 0.040f);
    d = smin(d, sd_sphere(p, kn + Vector3(0.0f, 0.01f, 0.048f), 0.052f), 0.035f);
    d = smin(d, sd_round_cone(p, kn, calf, 0.094f, 0.098f), 0.035f);
    d = smin(d, sd_round_cone(p, calf, an, 0.098f, 0.080f), 0.035f);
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

    float d_boot = smin(sd_cylinder_y(p, {0.18f, 0.14f, -0.01f}, 0.076f, 0.13f, 0.018f),
                        sd_round_cone(p, {0.18f, 0.075f, -0.05f}, {0.20f, 0.060f, 0.195f}, 0.072f, 0.062f), 0.022f);
    const float d_welt = smax(sd_round_cone(p, {0.18f, 0.022f, -0.065f}, {0.20f, 0.022f, 0.215f}, 0.080f, 0.070f),
                              std::abs(p.y - 0.022f) - 0.007f, 0.005f);
    float d_sole = smax(sd_round_cone(p, {0.18f, 0.008f, -0.06f}, {0.20f, 0.008f, 0.21f}, 0.078f, 0.068f), -p.y, 0.005f);
    d_sole = smax(d_sole, p.y - 0.016f, 0.005f);
    const float d_heel = smax(sd_box(p, {0.18f, 0.014f, -0.065f}, {0.064f, 0.014f, 0.046f}, 0.008f), -p.y, 0.005f);
    d_boot = std::min({d_boot, d_welt, d_sole, d_heel});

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
        // Joints of the ready-made body (human_body.h); the body itself is a skinned mesh, not a sculpture.
        {0.335f, 2.00f, -0.069f}, {0.376f, 1.629f, -0.065f}, {0.43f, 1.25f, 0.03f},
        {0.125f, 1.33f, -0.028f}, {0.28f, 1.45f, 0.36f},
        {
            make_box({0.0f, 0.0f, 0.0f}, {0.01f, 0.01f, 0.01f}),
            make_box({0.0f, 0.0f, 0.0f}, {0.01f, 0.01f, 0.01f}), make_box({0.0f, 0.0f, 0.0f}, {0.01f, 0.01f, 0.01f}),
            make_box({0.0f, 0.0f, 0.0f}, {0.01f, 0.01f, 0.01f}), make_box({0.0f, 0.0f, 0.0f}, {0.01f, 0.01f, 0.01f}),
            make_box({0.0f, 0.0f, 0.0f}, {0.01f, 0.01f, 0.01f}), make_box({0.0f, 0.0f, 0.0f}, {0.01f, 0.01f, 0.01f})
        },
        /* cloth */       {0.40f, 0.33f, 0.21f},
        /* hard */        {0.05f, 0.09f, 0.20f},
        /* rubber */      {0.09f, 0.045f, 0.02f},
        /* metal */       {0.50f, 0.45f, 0.30f},
        /* glass */       {0.02f, 0.02f, 0.03f},
        /* lamp */        {0.90f, 0.85f, 0.60f},
        /* skin */        {0.55f, 0.32f, 0.22f},
        /* skin_dark */   {0.42f, 0.22f, 0.14f},
        /* darkskin */    {0.06f, 0.035f, 0.018f},
        /* claw */        {0.90f, 0.90f, 0.90f},
        /* skin_scales */  0.0f
    };
    return s;
}

} // namespace tftd
