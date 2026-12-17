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

static SculptSample sculpt_zombie_torso(const Vector3 &p) {
    const Vector3 mp(std::abs(p.x), p.y, p.z);

    // 1. HUNCHED DROWNED BODY: upper back hump at (0, 1.86, -0.10), chest leaning forward, uneven shoulders
    float d_body = sd_ellipsoid(p, {0.0f, 1.66f, 0.14f}, {0.29f, 0.23f, 0.17f});
    d_body = smin(d_body, sd_ellipsoid(p, {0.0f, 1.86f, -0.08f}, {0.24f, 0.18f, 0.19f}), 0.065f); // Upper-back hump
    d_body = smin(d_body, sd_round_cone(p, { 0.10f, 1.82f, 0.12f}, { 0.36f, 1.80f, 0.10f}, 0.095f, 0.082f), 0.045f);
    d_body = smin(d_body, sd_round_cone(p, {-0.10f, 1.79f, 0.12f}, {-0.36f, 1.75f, 0.10f}, 0.095f, 0.082f), 0.045f);
    d_body = smin(d_body, sd_ellipsoid(p, {0.0f, 1.42f, 0.06f}, {0.21f, 0.19f, 0.145f}), 0.055f);
    d_body = smin(d_body, sd_ellipsoid(p, {0.0f, 1.22f, -0.02f}, {0.245f, 0.15f, 0.165f}), 0.050f);

    // Visible ribs exposed through shirt tears
    if (sd_box(mp, {0.14f, 1.56f, 0.22f}, {0.18f, 0.18f, 0.14f}, 0.0f) < d_body + 0.05f) {
        for (int r = 0; r < 5; ++r) {
            const float ry = 1.68f - r * 0.048f;
            d_body = smin(d_body, sd_capsule(mp, {0.04f, ry, 0.28f}, {0.22f, ry - 0.02f, 0.14f}, 0.018f), 0.014f);
        }
    }

    // Neck thrust forward + skull-like head at (0, 2.02, 0.30), tilted 12 degrees
    d_body = smin(d_body, sd_round_cone(p, {0.0f, 1.84f, 0.10f}, {0.0f, 1.98f, 0.26f}, 0.085f, 0.072f), 0.035f);
    const Vector3 hq = p - Vector3(0.0f, 2.02f, 0.30f);
    // 12 deg tilt: cos(12) = 0.978, sin(12) = 0.208
    const Vector3 hp(hq.x * 0.978f - hq.y * 0.208f, hq.x * 0.208f + hq.y * 0.978f, hq.z);
    const Vector3 hmp(std::abs(hp.x), hp.y, hp.z);

    float d_head = sd_ellipsoid(hp, {0.0f, 0.04f, -0.02f}, {0.138f, 0.165f, 0.160f});
    // Prominent brow ridge + hollow temples & cheeks
    d_head = smin(d_head, sd_capsule(hmp, {0.015f, 0.045f, 0.135f}, {0.105f, 0.040f, 0.105f}, 0.024f), 0.016f);
    d_head = smax(d_head, -sd_ellipsoid(hmp, {0.115f, 0.045f, 0.045f}, {0.038f, 0.048f, 0.055f}), 0.016f); // Hollow temples
    d_head = smax(d_head, -sd_ellipsoid(hmp, {0.095f, -0.065f, 0.085f}, {0.040f, 0.045f, 0.055f}), 0.016f); // Hollow cheeks
    // Crooked open jaw hanging down & shifted right
    const float d_jaw = sd_round_cone(hp, {0.015f, -0.05f, 0.01f}, {0.032f, -0.205f, 0.095f}, 0.095f, 0.048f);
    d_head = smin(d_head, d_jaw, 0.024f);

    d_body = smin(d_body, d_head, 0.035f);
    SculptSample res{d_body, SKIN};

    // 2. SKULL-LIKE FACE: deep sockets + small 0.014 LAMP eyes, rotted nose slits, 2 rows of teeth, torn left cheek, 10 wet hair strands
    if (sd_sphere(hq, {0.0f, -0.02f, 0.0f}, 0.34f) < res.dist + 0.06f) {
        // Deep sockets + small dull LAMP eyes (r=0.014)
        res = op_subtract(res, sd_ellipsoid(hmp, {0.050f, 0.008f, 0.132f}, {0.036f, 0.028f, 0.042f}), DARKSKIN, 0.010f);
        res = op_union(res, {sd_sphere(hmp, {0.050f, 0.008f, 0.108f}, 0.014f), LAMP});

        // Nose rotted away to two dark slits
        res = op_subtract(res, sd_capsule(hmp, {0.012f, -0.025f, 0.145f}, {0.022f, -0.058f, 0.140f}, 0.011f), DARKSKIN, 0.006f);

        // Open crooked mouth cavity + 2 rows of CLAW teeth
        res = op_subtract(res, sd_ellipsoid(hp, {0.015f, -0.115f, 0.118f}, {0.062f, 0.045f, 0.058f}), DARKSKIN, 0.008f);
        for (int t = -2; t <= 2; ++t) {
            const float tx = static_cast<float>(t) * 0.020f;
            res = op_union(res, {sd_round_cone(hp, {tx, -0.072f, 0.128f}, {tx, -0.098f, 0.128f}, 0.007f, 0.003f), CLAW});
            res = op_union(res, {sd_round_cone(hp, {tx + 0.014f, -0.162f, 0.118f}, {tx + 0.014f, -0.136f, 0.118f}, 0.007f, 0.003f), CLAW});
        }

        // Left cheek torn open
        res = op_subtract(res, sd_ellipsoid(hp, {-0.082f, -0.075f, 0.105f}, {0.040f, 0.034f, 0.036f}), DARKSKIN, 0.010f);

        // 10 long wet strands of hair (RUBBER) hanging from crown to shoulders
        for (int s = 0; s < 10; ++s) {
            const float f = static_cast<float>(s) / 9.0f;
            const float a = mixf(-2.3f, 2.3f, f);
            const Vector3 s0(0.08f * std::sin(a), 0.18f, -0.02f + 0.08f * std::cos(a));
            const Vector3 s1(0.15f * std::sin(a), -0.02f, -0.02f + 0.15f * std::cos(a));
            const Vector3 s2(0.18f * std::sin(a), -0.22f - (s % 3) * 0.04f, -0.06f + 0.12f * std::cos(a));
            float d_st = smin(sd_round_cone(hp, s0, s1, 0.014f, 0.011f), sd_round_cone(hp, s1, s2, 0.011f, 0.007f), 0.010f);
            res = op_smooth_union(res, {d_st, RUBBER}, 0.008f);
        }
    }

    // 3. THIN TORN SHIRT (CLOTH, 0.015 thick) with 9-point tattered hem & 5 long tears exposing ribs
    float d_shirt = std::abs(d_body - 0.010f) - 0.008f;
    const float hem_ang = std::atan2(p.x, p.z - 0.06f);
    // 9 uneven tatter points around the hem
    const float tatter_y = 1.38f + 0.075f * std::sin(hem_ang * 4.5f) + 0.035f * std::cos(hem_ang * 9.0f);
    d_shirt = smax(d_shirt, tatter_y - p.y, 0.008f);
    d_shirt = smax(d_shirt, p.y - 1.88f, 0.012f);

    // 5 long tears exposing ribs & grey-green skin
    static const Vector3 TEAR_A[5] = {
        { 0.12f, 1.72f,  0.26f}, {-0.14f, 1.66f,  0.24f}, { 0.02f, 1.54f,  0.24f},
        { 0.22f, 1.62f,  0.04f}, {-0.10f, 1.68f, -0.14f}
    };
    static const Vector3 TEAR_B[5] = {
        { 0.18f, 1.48f,  0.22f}, {-0.08f, 1.44f,  0.22f}, { 0.06f, 1.38f,  0.22f},
        { 0.20f, 1.42f, -0.04f}, {-0.16f, 1.46f, -0.12f}
    };
    for (int t = 0; t < 5; ++t) {
        d_shirt = smax(d_shirt, -sd_capsule(p, TEAR_A[t], TEAR_B[t], 0.042f), 0.008f);
    }
    res = op_union(res, {d_shirt, CLOTH});

    // Dark blue trouser pelvis (HARD)
    const float d_tr = smax(sd_ellipsoid(p, {0.0f, 1.22f, -0.02f}, {0.255f, 0.16f, 0.175f}), p.y - 1.38f, 0.014f);
    res = op_union(res, {d_tr, HARD});
    return res;
}

static SculptSample sculpt_zombie_arm(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    const float y_off = is_left ? -0.05f : 0.0f;
    const Vector3 sh(0.36f, 1.80f + y_off, 0.10f);
    const Vector3 el(0.45f, 1.36f + y_off, 0.16f);

    // Thin sinewy arm with visible bicep tendon & protruding elbow bone
    float d_arm = smin(sd_sphere(p, sh, 0.072f), sd_round_cone(p, sh, el, 0.066f, 0.052f), 0.022f);
    d_arm = smin(d_arm, sd_capsule(p, sh + Vector3(0.02f, -0.04f, 0.03f), el + Vector3(0.01f, 0.04f, 0.02f), 0.018f), 0.014f);
    d_arm = smin(d_arm, sd_sphere(p, el, 0.058f), 0.018f);
    d_arm = smin(d_arm, sd_sphere(p, el + Vector3(0.022f, -0.01f, -0.032f), 0.028f), 0.014f); // Elbow bone
    SculptSample res{d_arm, SKIN};

    const float d_sl = smax(sd_round_cone(p, sh, sh.lerp(el, 0.56f), 0.084f, 0.074f),
                            (1.56f + y_off + 0.035f * std::sin(p.z * 28.0f)) - p.y, 0.010f);
    res = op_union(res, {d_sl, CLOTH});
    return res;
}

static SculptSample sculpt_zombie_forearm(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    const float y_off = is_left ? -0.05f : 0.0f;
    const Vector3 el(0.45f, 1.36f + y_off, 0.16f);
    const Vector3 wr(0.46f, 1.04f + y_off, 0.30f);
    const Vector3 pm(0.46f, 0.96f + y_off, 0.34f);

    // Thin gaunt forearm with sinew ridge
    float d = smin(sd_sphere(p, el, 0.058f), sd_round_cone(p, el, wr, 0.056f, 0.036f), 0.020f);
    d = smin(d, sd_capsule(p, el + Vector3(0.024f, -0.02f, -0.015f), wr + Vector3(0.015f, 0.02f, -0.010f), 0.015f), 0.012f);
    d = smin(d, sd_ellipsoid(p, (wr + pm) * 0.5f, {0.034f, 0.048f, 0.040f}), 0.014f);
    SculptSample res{d, SKIN};

    // Long bony fingers with CLAW nails
    if (sd_sphere(p, pm, 0.18f) < res.dist + 0.05f) {
        for (int i = 0; i < 4; ++i) {
            const float oz = (static_cast<float>(i) - 1.5f) * 0.026f;
            const Vector3 k = pm + Vector3(0.004f,  0.006f, oz);
            const Vector3 m = k + Vector3(-0.014f, -0.060f, 0.022f);
            const Vector3 t = m + Vector3(-0.024f, -0.050f, 0.012f);
            res = op_smooth_union(res, {smin(sd_capsule(p, k, m, 0.010f), sd_capsule(p, m, t, 0.0085f), 0.006f), SKIN}, 0.008f);
            res = op_union(res, {sd_round_cone(p, t, t + Vector3(-0.010f, -0.024f, 0.006f), 0.0075f, 0.0035f), CLAW});
        }
        res = op_smooth_union(res, {sd_capsule(p, pm + Vector3(-0.012f, 0.024f, 0.036f), pm + Vector3(-0.040f, -0.030f, 0.060f), 0.010f), SKIN}, 0.008f);
    }
    return res;
}

static SculptSample sculpt_zombie_leg(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    const Vector3 hip(0.15f, 1.22f, -0.04f);
    const Vector3 kn(0.17f,  0.68f,  0.02f);
    const Vector3 an(0.18f,  0.14f, -0.04f);
    const Vector3 ball(0.19f, 0.045f, 0.10f);

    float d_skin = smin(sd_sphere(p, hip, 0.112f), sd_round_cone(p, hip, kn, 0.112f, 0.078f), 0.035f);
    d_skin = smin(d_skin, sd_round_cone(p, kn, an, 0.078f, 0.054f), 0.030f);
    d_skin = smin(d_skin, sd_round_cone(p, an, ball, 0.054f, 0.060f), 0.022f);
    d_skin = smax(d_skin, -p.y, 0.010f);
    SculptSample res{d_skin, SKIN};

    if (sd_box(p, {0.19f, 0.04f, 0.18f}, {0.12f, 0.08f, 0.12f}, 0.0f) < res.dist + 0.04f) {
        for (int t = 0; t < 4; ++t) {
            const float ox = (static_cast<float>(t) - 1.5f) * 0.028f;
            res = op_smooth_union(res, {smax(sd_round_cone(p, ball + Vector3(ox, -0.01f, 0.02f), ball + Vector3(ox, -0.015f, 0.10f), 0.014f, 0.009f), -p.y, 0.006f), SKIN}, 0.008f);
        }
    }

    // Dark blue trousers (HARD) with knee folds and frayed/torn hem (left torn off at knee)
    const float hem_y = is_left ? (0.68f + 0.045f * std::sin(p.z * 32.0f) + 0.02f * std::cos(p.x * 40.0f))
                                : (0.24f + 0.045f * std::sin(p.z * 32.0f) + 0.02f * std::cos(p.x * 40.0f));
    float d_tr = smin(sd_round_cone(p, hip, kn, 0.125f, 0.095f), sd_round_cone(p, kn, an, 0.095f, 0.082f), 0.035f);
    if (!is_left && sd_sphere(p, kn, 0.20f) < d_tr + 0.04f) {
        static const Vector3 kn_a[3] = {{0.10f, 0.72f, -0.06f}, {0.10f, 0.66f, -0.07f}, {0.12f, 0.60f, -0.06f}};
        static const Vector3 kn_b[3] = {{0.24f, 0.76f,  0.06f}, {0.25f, 0.68f,  0.08f}, {0.24f, 0.62f,  0.07f}};
        d_tr = smin(d_tr, fold_ridges(p, kn_a, kn_b, 3, 0.014f), 0.020f);
    }
    d_tr = smax(d_tr, hem_y - p.y, 0.008f);
    res = op_union(res, {d_tr, HARD});
    return res;
}

} // namespace

SculptSample sculpt_zombie(UnitPart part, const Vector3 &p) {
    switch (part) {
        case UnitPart::Torso:        return sculpt_zombie_torso(p);
        case UnitPart::LeftArm:      return sculpt_zombie_arm(p, true);
        case UnitPart::RightArm:     return sculpt_zombie_arm(p, false);
        case UnitPart::LeftForearm:  return sculpt_zombie_forearm(p, true);
        case UnitPart::RightForearm: return sculpt_zombie_forearm(p, false);
        case UnitPart::LeftLeg:      return sculpt_zombie_leg(p, true);
        case UnitPart::RightLeg:     return sculpt_zombie_leg(p, false);
    }
    return {10.0f, SKIN};
}

const UnitShape &shape_zombie() {
    static const UnitShape s = {
        2.35f,
        {0.36f, 1.80f,  0.10f}, {0.45f, 1.36f,  0.16f}, {0.46f, 0.96f,  0.34f},
        {0.15f, 1.22f, -0.04f}, {0.28f, 1.35f,  0.42f},
        {
            make_box({-0.46f, 1.04f, -0.28f}, { 0.46f, 2.38f, 0.54f}),
            make_box({-0.58f, 1.22f, -0.04f}, {-0.24f, 1.94f, 0.28f}),
            make_box({ 0.24f, 1.26f, -0.04f}, { 0.58f, 1.96f, 0.28f}),
            make_box({-0.58f, 0.74f,  0.04f}, {-0.32f, 1.44f, 0.48f}),
            make_box({ 0.32f, 0.78f,  0.04f}, { 0.58f, 1.48f, 0.48f}),
            make_box({-0.34f, -0.04f, -0.18f}, {-0.01f, 1.38f, 0.28f}),
            make_box({ 0.01f, -0.04f, -0.18f}, { 0.34f, 1.38f, 0.28f})
        },
        /* cloth */       {0.30f, 0.12f, 0.03f},
        /* hard */        {0.02f, 0.05f, 0.15f},
        /* rubber */      {0.03f, 0.03f, 0.02f},
        /* metal */       {0.38f, 0.36f, 0.32f},
        /* glass */       {0.02f, 0.02f, 0.03f},
        /* lamp */        {0.70f, 0.75f, 0.35f},
        /* skin */        {0.20f, 0.36f, 0.14f},
        /* skin_dark */   {0.07f, 0.14f, 0.07f},
        /* darkskin */    {0.03f, 0.04f, 0.03f},
        /* claw */        {0.60f, 0.58f, 0.42f},
        /* skin_scales */  0.0f
    };
    return s;
}

} // namespace tftd
