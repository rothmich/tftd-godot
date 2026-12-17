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

    // 1. GAUNT HUNCHED SKIN BODY: sunken stomach, thin bony shoulders (no padded blocks)
    const Vector3 sp0(0.0f, 1.22f, -0.04f);
    const Vector3 sp1(0.0f, 1.46f,  0.01f);
    const Vector3 sp2(0.0f, 1.72f,  0.07f);
    const Vector3 sp3(0.0f, 1.84f,  0.14f);

    const Vector3 p_flat(p.x * 0.84f, p.y, p.z * 1.18f);
    float d_trunk = sd_round_cone(p_flat, sp0, sp1, 0.175f, 0.145f) * 0.84f;
    d_trunk = smin(d_trunk, sd_round_cone(p_flat, sp1, sp2, 0.145f, 0.205f) * 0.84f, 0.055f);
    d_trunk = smin(d_trunk, sd_round_cone(p_flat, sp2, sp3, 0.195f, 0.145f) * 0.84f, 0.050f);

    // Sunken hollow belly
    d_trunk = smax(d_trunk, -sd_ellipsoid(p, {0.0f, 1.44f, 0.16f}, {0.16f, 0.11f, 0.10f}), 0.025f);

    // Thin bony shoulders sloping downward (left 0.05 lower)
    d_trunk = smin(d_trunk, sd_round_cone(p, { 0.10f, 1.81f, 0.12f}, { 0.36f, 1.80f, 0.10f}, 0.056f, 0.050f), 0.032f);
    d_trunk = smin(d_trunk, sd_round_cone(p, {-0.10f, 1.78f, 0.12f}, {-0.36f, 1.75f, 0.10f}, 0.056f, 0.050f), 0.032f);

    // Ribs visible under the skin in the shirt holes
    if (sd_box(mp, {0.14f, 1.58f, 0.20f}, {0.18f, 0.18f, 0.16f}, 0.0f) < d_trunk + 0.05f) {
        for (int r = 0; r < 5; ++r) {
            const float ry = 1.69f - r * 0.046f;
            d_trunk = smin(d_trunk, sd_capsule(mp, {0.04f, ry, 0.22f}, {0.20f, ry - 0.02f, 0.09f}, 0.015f), 0.012f);
        }
    }

    const float d_neck = sd_round_cone(p, {0.0f, 1.84f, 0.14f}, {0.0f, 1.98f, 0.27f}, 0.064f, 0.060f);
    float d_body = smin(d_trunk, d_neck, 0.032f);

    // Skull-like head at (0, 2.02, 0.30), tilted 12 deg
    const Vector3 hq = p - Vector3(0.0f, 2.02f, 0.30f);
    const Vector3 hp(hq.x * 0.978f - hq.y * 0.208f, hq.x * 0.208f + hq.y * 0.978f, hq.z);
    const Vector3 hmp(std::abs(hp.x), hp.y, hp.z);

    float d_head = sd_ellipsoid(hp, {0.0f, 0.04f, -0.02f}, {0.138f, 0.165f, 0.160f});
    d_head = smin(d_head, sd_capsule(hmp, {0.015f, 0.045f, 0.135f}, {0.105f, 0.040f, 0.105f}, 0.024f), 0.016f);
    d_head = smax(d_head, -sd_ellipsoid(hmp, {0.115f, 0.045f, 0.045f}, {0.038f, 0.048f, 0.055f}), 0.016f);
    d_head = smax(d_head, -sd_ellipsoid(hmp, {0.095f, -0.065f, 0.085f}, {0.040f, 0.045f, 0.055f}), 0.016f);
    d_head = smin(d_head, sd_round_cone(hp, {0.015f, -0.05f, 0.01f}, {0.032f, -0.205f, 0.095f}, 0.095f, 0.048f), 0.024f);

    d_body = smin(d_body, d_head, 0.035f);
    SculptSample res{d_body, SKIN};

    // Stitched wound across lower right chest/belly (groove + 6 cross stitches)
    if (sd_box(p, {0.11f, 1.54f, 0.18f}, {0.12f, 0.12f, 0.08f}, 0.0f) < res.dist + 0.03f) {
        const Vector3 wa(0.06f, 1.62f, 0.21f);
        const Vector3 wb(0.16f, 1.48f, 0.18f);
        res = op_subtract(res, sd_capsule(p, wa, wb, 0.008f), DARKSKIN, 0.004f);
        for (int s = 0; s < 6; ++s) {
            const float f = (static_cast<float>(s) + 0.5f) / 6.0f;
            const Vector3 sc = wa.lerp(wb, f);
            res = op_union(res, {sd_capsule(p, sc + Vector3(-0.016f, -0.008f, 0.004f), sc + Vector3(0.016f, 0.008f, 0.004f), 0.0045f), DARKSKIN});
        }
    }

    // 2. FACE DETAILS + 10 THIN WET HAIR STRANDS (DARKSKIN)
    if (sd_sphere(hq, {0.0f, -0.04f, -0.02f}, 0.38f) < res.dist + 0.06f) {
        res = op_subtract(res, sd_ellipsoid(hmp, {0.050f, 0.008f, 0.132f}, {0.036f, 0.028f, 0.042f}), DARKSKIN, 0.010f);
        res = op_union(res, {sd_sphere(hmp, {0.050f, 0.008f, 0.108f}, 0.014f), LAMP});
        res = op_subtract(res, sd_capsule(hmp, {0.012f, -0.025f, 0.145f}, {0.022f, -0.058f, 0.140f}, 0.011f), DARKSKIN, 0.006f);

        res = op_subtract(res, sd_ellipsoid(hp, {0.015f, -0.115f, 0.118f}, {0.062f, 0.045f, 0.058f}), DARKSKIN, 0.008f);
        for (int t = -2; t <= 2; ++t) {
            const float tx = static_cast<float>(t) * 0.020f;
            res = op_union(res, {sd_round_cone(hp, {tx, -0.072f, 0.128f}, {tx, -0.098f, 0.128f}, 0.007f, 0.003f), CLAW});
            res = op_union(res, {sd_round_cone(hp, {tx + 0.014f, -0.162f, 0.118f}, {tx + 0.014f, -0.136f, 0.118f}, 0.007f, 0.003f), CLAW});
        }
        res = op_subtract(res, sd_ellipsoid(hp, {-0.082f, -0.075f, 0.105f}, {0.040f, 0.034f, 0.036f}), DARKSKIN, 0.010f);

        for (int s = 0; s < 10; ++s) {
            const float a = (s < 5) ? mixf(1.05f, 2.95f, static_cast<float>(s) / 4.0f)
                                    : mixf(-1.05f, -2.95f, static_cast<float>(s - 5) / 4.0f);
            const Vector3 s0(0.06f * std::sin(a), 0.19f, -0.02f + 0.06f * std::cos(a));
            const Vector3 s1(0.140f * std::sin(a), 0.05f, -0.02f + 0.155f * std::cos(a));
            const Vector3 s2(0.148f * std::sin(a), -0.12f - (s % 3) * 0.03f, -0.06f + 0.135f * std::cos(a));
            float d_st = smin(sd_round_cone(hp, s0, s1, 0.010f, 0.009f), sd_round_cone(hp, s1, s2, 0.009f, 0.006f), 0.010f);
            res = op_smooth_union(res, {d_st, DARKSKIN}, 0.006f);
        }
    }

    // 3. THIN TORN SHIRT (CLOTH, 0.010 thick hugging bony shoulders) + fraying hem threads + 5 tears
    float d_shirt = std::abs(d_trunk - 0.012f) - 0.009f; // 0.018 thick: thinner lets the ribs through in dots
    const float collar_y = 1.93f - 0.15f * clampf((p.z - 0.06f) / 0.16f, 0.0f, 1.0f);
    d_shirt = smax(d_shirt, p.y - collar_y, 0.008f);
    const float hem_ang = std::atan2(p.x, p.z - 0.02f);
    const float tatter_y = 1.36f + 0.065f * std::sin(hem_ang * 4.5f) + 0.030f * std::cos(hem_ang * 9.0f);
    d_shirt = smax(d_shirt, tatter_y - p.y, 0.008f);

    static const Vector3 TEAR_A[5] = {
        { 0.12f, 1.70f,  0.22f}, {-0.14f, 1.64f,  0.20f}, { 0.02f, 1.54f,  0.20f},
        { 0.21f, 1.62f,  0.04f}, {-0.10f, 1.68f, -0.10f}
    };
    static const Vector3 TEAR_B[5] = {
        { 0.17f, 1.48f,  0.18f}, {-0.08f, 1.44f,  0.18f}, { 0.06f, 1.38f,  0.18f},
        { 0.19f, 1.42f, -0.04f}, {-0.15f, 1.46f, -0.08f}
    };
    for (int t = 0; t < 5; ++t) {
        d_shirt = smax(d_shirt, -sd_capsule(p, TEAR_A[t], TEAR_B[t], 0.040f), 0.008f);
    }

    // Fraying threads (short thin cones hanging from tattered hem)
    if (sd_box(p, {0.0f, 1.34f, 0.02f}, {0.30f, 0.12f, 0.22f}, 0.0f) < d_shirt + 0.04f) {
        for (int f = 0; f < 8; ++f) {
            const float a = static_cast<float>(f) * (6.2831853f / 8.0f) + 0.2f;
            const Vector3 ft(0.21f * std::sin(a), 1.37f, 0.02f + 0.15f * std::cos(a));
            d_shirt = smin(d_shirt, sd_round_cone(p, ft, ft - Vector3(0.0f, 0.065f + (f % 3) * 0.02f, 0.0f), 0.009f, 0.004f), 0.006f);
        }
    }
    res = op_union(res, {d_shirt, CLOTH});

    // 4. DARK BLUE TROUSER PELVIS (HARD) strictly outside d_trunk
    float d_tr = smax(d_trunk - 0.016f, p.y - 1.38f, 0.014f);
    res = op_union(res, {d_tr, HARD});
    return res;
}

static SculptSample sculpt_zombie_arm(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    const float y_off = is_left ? -0.05f : 0.0f;
    const Vector3 sh(0.36f, 1.80f + y_off, 0.10f);
    const Vector3 el(0.45f, 1.36f + y_off, 0.16f);

    float d_arm = smin(sd_sphere(p, sh, 0.052f), sd_round_cone(p, sh, el, 0.052f, 0.046f), 0.020f);
    d_arm = smin(d_arm, sd_capsule(p, sh + Vector3(0.02f, -0.04f, 0.03f), el + Vector3(0.01f, 0.04f, 0.02f), 0.014f), 0.014f);
    d_arm = smin(d_arm, sd_sphere(p, el, 0.052f), 0.018f);
    SculptSample res{d_arm, SKIN};

    // Exposed bone (CLAW) poking through the right elbow
    if (!is_left) {
        res = op_union(res, {sd_round_cone(p, el + Vector3(0.012f, 0.0f, -0.015f), el + Vector3(0.036f, -0.012f, -0.042f), 0.020f, 0.010f), CLAW});
    } else {
        res = op_smooth_union(res, {sd_sphere(p, el + Vector3(0.020f, -0.01f, -0.028f), 0.022f), SKIN}, 0.012f);
    }

    // Thin torn sleeve hugging the bony shoulder (no padded block)
    const float d_sl = smax(sd_round_cone(p, sh, sh.lerp(el, 0.50f), 0.060f, 0.055f),
                            (1.58f + y_off + 0.035f * std::sin(p.z * 28.0f)) - p.y, 0.008f);
    res = op_union(res, {d_sl, CLOTH});
    return res;
}

static SculptSample sculpt_zombie_forearm(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    const float y_off = is_left ? -0.05f : 0.0f;
    const Vector3 el(0.45f, 1.36f + y_off, 0.16f);
    const Vector3 wr(0.46f, 1.04f + y_off, 0.30f);
    const Vector3 pm(0.46f, 0.96f + y_off, 0.34f);

    float d = smin(sd_sphere(p, el, 0.052f), sd_round_cone(p, el, wr, 0.050f, 0.035f), 0.020f);
    d = smin(d, sd_capsule(p, el + Vector3(0.024f, -0.02f, -0.015f), wr + Vector3(0.015f, 0.02f, -0.010f), 0.014f), 0.012f);
    d = smin(d, sd_ellipsoid(p, (wr + pm) * 0.5f, {0.034f, 0.048f, 0.040f}), 0.014f);
    SculptSample res{d, SKIN};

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

    float d_skin = smin(sd_sphere(p, hip, 0.106f), sd_round_cone(p, hip, kn, 0.106f, 0.076f), 0.035f);
    d_skin = smin(d_skin, sd_round_cone(p, kn, an, 0.076f, 0.054f), 0.030f);
    d_skin = smin(d_skin, sd_round_cone(p, an, ball, 0.054f, 0.060f), 0.022f);
    d_skin = smax(d_skin, -p.y, 0.010f);
    SculptSample res{d_skin, SKIN};

    // Bare toes with CLAW toenails
    if (sd_box(p, {0.19f, 0.04f, 0.18f}, {0.12f, 0.08f, 0.12f}, 0.0f) < res.dist + 0.04f) {
        for (int t = 0; t < 4; ++t) {
            const float ox = (static_cast<float>(t) - 1.5f) * 0.028f;
            const Vector3 t_end = ball + Vector3(ox, -0.015f, 0.10f);
            res = op_smooth_union(res, {smax(sd_round_cone(p, ball + Vector3(ox, -0.01f, 0.02f), t_end, 0.014f, 0.009f), -p.y, 0.006f), SKIN}, 0.008f);
            res = op_union(res, {sd_ellipsoid(p, t_end + Vector3(0.0f, 0.008f, 0.002f), {0.007f, 0.003f, 0.007f}), CLAW});
        }
    }

    const float hem_y = is_left ? (0.68f + 0.045f * std::sin(p.z * 32.0f) + 0.02f * std::cos(p.x * 40.0f))
                                : (0.24f + 0.045f * std::sin(p.z * 32.0f) + 0.02f * std::cos(p.x * 40.0f));
    float d_tr = smin(sd_round_cone(p, hip, kn, 0.124f, 0.094f), sd_round_cone(p, kn, an, 0.094f, 0.082f), 0.035f);
    if (!is_left && sd_sphere(p, kn, 0.20f) < d_tr + 0.04f) {
        static const Vector3 kn_a[3] = {{0.11f, 0.72f, -0.05f}, {0.11f, 0.66f, -0.06f}, {0.13f, 0.60f, -0.05f}};
        static const Vector3 kn_b[3] = {{0.23f, 0.75f,  0.05f}, {0.24f, 0.68f,  0.06f}, {0.23f, 0.62f,  0.05f}};
        d_tr = smin(d_tr, fold_ridges(p, kn_a, kn_b, 3, 0.010f), 0.020f);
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
