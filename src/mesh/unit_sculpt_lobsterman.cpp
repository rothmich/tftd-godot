#include "mesh/unit_sculpt_more.h"
#include "mesh/sculpt_ops.h"

#include <algorithm>
#include <cmath>

using godot::AABB;
using godot::Vector3;

namespace tftd {

namespace {

inline AABB make_box(const Vector3 &mn, const Vector3 &mx) {
    return AABB(mn, mx - mn);
}

// Armoured crustacean limb segment with flared lower rim, outer keel, and 2 short thick thorns
static float sd_crustacean_segment(
    const Vector3 &p,
    const Vector3 &a,
    const Vector3 &b,
    float r_top,
    float r_bot,
    const Vector3 &keel_dir
) {
    float d = sd_round_cone(p, a, b, r_top, r_bot);
    const Vector3 rim_c = a.lerp(b, 0.88f);
    d = smin(d, sd_ellipsoid(p, rim_c, {r_bot * 1.15f, r_bot * 0.40f, r_bot * 1.15f}), 0.014f);
    const Vector3 k0 = a.lerp(b, 0.18f) + keel_dir * (r_top * 0.85f);
    const Vector3 k1 = a.lerp(b, 0.88f) + keel_dir * (r_bot * 0.92f);
    d = smin(d, sd_round_cone(p, k0, k1, 0.022f, 0.026f), 0.012f);
    for (int s = 0; s < 2; ++s) {
        const Vector3 sp = k0.lerp(k1, 0.38f + s * 0.42f);
        d = smin(d, sd_round_cone(p, sp, sp + keel_dir * 0.036f, 0.020f, 0.011f), 0.010f);
    }
    return d;
}

static SculptSample sculpt_lobsterman_torso(const Vector3 &p) {
    const Vector3 mp(std::abs(p.x), p.y, p.z);

    // 1. BACK CARAPACE: 6 overlapping segments with smooth rolled rims, 0.03 groove, and surface-projected thorns
    const Vector3 shell_c(0.0f, 1.98f, -0.14f);
    const Vector3 shell_r(0.48f, 0.62f, 0.40f);
    const float d_shell_base = sd_ellipsoid(p, shell_c, shell_r);
    float d_shell = smax(d_shell_base, p.z - 0.06f, 0.03f);

    if (sd_box(p, {0.0f, 1.98f, -0.26f}, {0.56f, 0.68f, 0.38f}, 0.0f) < d_shell + 0.05f) {
        for (int i = 0; i < 6; ++i) {
            const float py = 2.48f - i * 0.19f;
            const float curve_y = p.y - (py - 0.22f * p.x * p.x);

            const float rim_y = curve_y + 0.075f;
            const float rim_area = std::max(std::abs(rim_y) - 0.025f, p.z - 0.04f);
            const float d_rim = smax(d_shell_base - 0.012f, rim_area, 0.015f);
            d_shell = smin(d_shell, d_rim, 0.020f);

            const float groove_y = curve_y + 0.105f;
            const float groove_area = std::max(std::abs(groove_y) - 0.015f, p.z - 0.04f);
            const float d_groove = smax(d_shell_base + 0.010f, groove_area, 0.010f);
            d_shell = smax(d_shell, -d_groove, 0.010f);

            for (int s = 0; s < 3; ++s) {
                const float sx = 0.10f + s * 0.13f;
                const float sy = py - 0.075f - 0.22f * sx * sx;
                const float sz = -0.49f + 0.22f * sx * sx + std::abs(py - 1.98f) * 0.20f;
                const Vector3 c(sx, sy, sz);
                const Vector3 q = c - shell_c;
                Vector3 n(
                    q.x / (shell_r.x * shell_r.x),
                    q.y / (shell_r.y * shell_r.y),
                    q.z / (shell_r.z * shell_r.z)
                );
                const float nlen = n.length();
                if (nlen > 1e-5f) n /= nlen;
                const Vector3 root = c - n * sd_ellipsoid(c, shell_c, shell_r);
                const float d_thorn = sd_round_cone(mp, root - n * 0.020f, root + n * 0.045f, 0.022f, 0.008f);
                d_shell = smin(d_shell, d_thorn, 0.010f);
            }
        }
        d_shell = smin(d_shell, sd_capsule(p, {0.0f, 2.52f, -0.32f}, {0.0f, 1.44f, -0.48f}, 0.056f), 0.025f);
        if (p.z < -0.05f) {
            const float bump = std::sin(mp.x * 22.0f + std::sin(p.y * 18.0f)) * std::cos(p.y * 24.0f + p.z * 16.0f);
            d_shell -= 0.012f * std::max(0.0f, bump);
        }
    }
    SculptSample res{d_shell, HARD};

    // 2. FRONT BODY & 7 OVERLAPPING ROOF-TILE CHEST/BELLY PLATES (y=1.95 down to y=1.12)
    const float d_body = sd_ellipsoid(p, {0.0f, 1.60f, 0.06f}, {0.32f, 0.56f, 0.19f});
    res = op_union(res, {d_body, DARKSKIN});

    if (sd_box(p, {0.0f, 1.54f, 0.14f}, {0.42f, 0.56f, 0.26f}, 0.0f) < res.dist + 0.05f) {
        const float x_norm = p.x / 0.30f;
        const float curved_y = p.y + 0.05f * x_norm * x_norm;

        for (int i = 0; i < 7; ++i) {
            const float cy = mixf(1.95f, 1.12f, static_cast<float>(i) / 6.0f);
            const float band_top = cy + 0.062f;
            const float band_bot = cy - 0.062f;
            const float d_band = std::max(curved_y - band_top, band_bot - curved_y);

            const float ramp = clampf((band_top - curved_y) / 0.124f, 0.0f, 1.0f);
            const float out_off = 0.012f + 0.012f * ramp;

            float d_plate = std::abs(d_body - out_off) - 0.016f;
            d_plate = smax(d_plate, d_band, 0.008f);
            d_plate = smax(d_plate, -0.03f - p.z, 0.012f);

            const float d_rim_band = std::abs(curved_y - band_bot) - 0.009f;
            float d_rim = std::abs(d_body - (out_off + 0.004f)) - 0.009f;
            d_rim = smax(d_rim, d_rim_band, 0.006f);
            d_rim = smax(d_rim, -0.03f - p.z, 0.010f);

            d_plate = smin(d_plate, d_rim, 0.008f);
            res = op_union(res, {d_plate, HARD});
        }
    }

    // Orange shell cap covering shoulder of lower arm
    float d_low_cap = smax(sd_ellipsoid(mp, {0.49f, 1.64f, 0.04f}, {0.135f, 0.105f, 0.135f}), 1.56f - p.y, 0.016f);
    res = op_union(res, {d_low_cap, HARD});

    // 3. ARMOURED HEAD SHIELD (~(0, 2.06, 0.34), 0.36 wide x 0.26 high) between claw shoulders,
    //    centre ridge + edge knobs, 2 large dark green domed eyes (SKIN) & 0.018 orange rims,
    //    6 closing mandibles below, and 2 curved antennae rooted above eyes
    if (sd_sphere(p, {0.0f, 2.12f, 0.36f}, 0.52f) < res.dist + 0.06f) {
        const Vector3 shield_c(0.0f, 2.08f, 0.30f);
        float d_shield = sd_ellipsoid(p, shield_c, {0.22f, 0.17f, 0.18f});
        // Ridge down middle + edge knobs
        d_shield = smin(d_shield, sd_round_cone(p, {0.0f, 2.18f, 0.45f}, {0.0f, 1.94f, 0.45f}, 0.026f, 0.018f), 0.015f);
        for (int k = 0; k < 4; ++k) {
            const float ang = -1.1f + k * 0.73f;
            const Vector3 kp(0.17f * std::sin(ang), 2.06f + 0.12f * std::cos(ang), 0.43f);
            d_shield = smin(d_shield, sd_ellipsoid(mp, kp, {0.024f, 0.024f, 0.022f}), 0.012f);
        }
        res = op_smooth_union(res, {d_shield, HARD}, 0.030f);

        // Two large oval green eyes (SKIN) at (0.088, 2.12, 0.47), radii (0.070, 0.095, 0.055),
        // with a raised orange rim
        const Vector3 eye_c(0.088f, 2.12f, 0.47f);
        const float d_eye = sd_ellipsoid(mp, eye_c, {0.070f, 0.095f, 0.055f});
        const float d_eye_rim = sd_ellipsoid(mp, eye_c - Vector3(0.0f, 0.0f, 0.022f), {0.088f, 0.113f, 0.036f});
        res = op_smooth_union(res, {d_eye_rim, HARD}, 0.020f);
        res = op_union(res, {d_eye, SKIN});

        // Hard brow plate over each eye, low in the middle: cuts the top of the eyes into a glare
        const float d_brow = sd_round_cone(mp, {0.020f, 2.150f, 0.515f}, {0.185f, 2.245f, 0.430f}, 0.032f, 0.026f);
        res = op_smooth_union(res, {d_brow, HARD}, 0.014f);

        // Small mouth of 6 short mandibles (3 per side) closing toward middle, dark inside
        res = op_subtract(res, sd_ellipsoid(p, {0.0f, 1.98f, 0.45f}, {0.045f, 0.035f, 0.045f}), DARKSKIN, 0.010f);
        for (int m = 0; m < 3; ++m) {
            const float my = 2.01f - m * 0.024f;
            const Vector3 outer_m(0.075f, my, 0.465f);
            const Vector3 inner_m(0.016f, my - 0.008f, 0.485f);
            res = op_smooth_union(res, {sd_round_cone(mp, outer_m, inner_m, 0.018f, 0.009f), HARD}, 0.009f);
        }

        // Two long curved antennae rooted above the eyes
        static constexpr float ANT[6][4] = {
            {0.088f, 2.21f,  0.46f, 0.018f},
            {0.125f, 2.42f,  0.40f, 0.016f},
            {0.180f, 2.58f,  0.26f, 0.014f},
            {0.235f, 2.68f,  0.10f, 0.012f},
            {0.285f, 2.70f, -0.07f, 0.011f},
            {0.325f, 2.66f, -0.20f, 0.011f}
        };
        float d_ant = 10.0f;
        for (int i = 0; i < 5; ++i) {
            d_ant = smin(d_ant, sd_round_cone(mp, {ANT[i][0], ANT[i][1], ANT[i][2]},
                                                  {ANT[i+1][0], ANT[i+1][1], ANT[i+1][2]}, ANT[i][3], ANT[i+1][3]), 0.009f);
        }
        res = op_union(res, {d_ant, HARD});
    }

    // 4. TWO BIG RAISED CLAWS (bounded)
    if (sd_box(mp, {0.88f, 2.26f, 0.16f}, {0.48f, 0.42f, 0.24f}, 0.0f) < res.dist + 0.05f) {
        const Vector3 c_sh(0.45f, 1.95f, 0.04f);
        const Vector3 c_el(0.76f, 2.02f, 0.10f);
        const Vector3 c_palm(0.96f, 2.18f, 0.16f);

        res = op_union(res, {sd_crustacean_segment(mp, c_sh, c_el, 0.105f, 0.135f, {0.0f, 1.0f, 0.0f}), HARD});
        res = op_union(res, {sd_sphere(mp, c_el, 0.095f), DARKSKIN});

        float d_palm = smin(sd_round_cone(mp, c_el, c_palm, 0.10f, 0.165f),
                            sd_ellipsoid(mp, c_palm, {0.145f, 0.165f, 0.135f}), 0.03f);
        d_palm = smin(d_palm, sd_capsule(mp, c_el + Vector3(0.02f, 0.09f, 0.0f), c_palm + Vector3(0.06f, 0.14f, 0.0f), 0.028f), 0.016f);
        const float pits = std::sin(mp.x * 34.0f) * std::sin(p.y * 34.0f) * std::cos(p.z * 34.0f);
        d_palm += 0.008f * std::max(0.0f, pits);
        res = op_union(res, {d_palm, HARD});

        const Vector3 p_out_mid(1.16f, 2.34f, 0.19f);
        const Vector3 p_out_tip(1.26f, 2.55f, 0.23f);
        float d_pout = smin(sd_round_cone(mp, c_palm + Vector3(0.06f, 0.04f, 0.0f), p_out_mid, 0.098f, 0.070f),
                            sd_round_cone(mp, p_out_mid, p_out_tip, 0.070f, 0.022f), 0.02f);
        static constexpr float TEETH_R[4] = {0.024f, 0.018f, 0.026f, 0.016f};
        for (int t = 0; t < 4; ++t) {
            const float f = 0.12f + t * 0.24f;
            const Vector3 tp = p_out_mid.lerp(p_out_tip, f) + Vector3(-0.048f + f * 0.018f, 0.012f, 0.012f);
            d_pout = smin(d_pout, sd_sphere(mp, tp, TEETH_R[t]), 0.010f);
        }
        res = op_union(res, {d_pout, HARD});

        const Vector3 p_in_mid(0.98f, 2.38f, 0.23f);
        const Vector3 p_in_tip(1.06f, 2.54f, 0.27f);
        float d_pin = smin(sd_round_cone(mp, c_palm + Vector3(-0.04f, 0.08f, 0.04f), p_in_mid, 0.070f, 0.048f),
                           sd_round_cone(mp, p_in_mid, p_in_tip, 0.048f, 0.018f), 0.02f);
        for (int t = 0; t < 3; ++t) {
            const float f = 0.18f + t * 0.28f;
            const Vector3 tp = p_in_mid.lerp(p_in_tip, f) + Vector3(0.040f - f * 0.012f, -0.010f, -0.010f);
            d_pin = smin(d_pin, sd_sphere(mp, tp, TEETH_R[t] * 0.85f), 0.009f);
        }
        res = op_union(res, {d_pin, DARKSKIN});
    }

    return res;
}

static SculptSample sculpt_lobsterman_arm(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    const Vector3 sh(0.50f, 1.60f, 0.04f);
    const Vector3 el(0.80f, 1.45f, 0.06f);

    // Joint ball tucked inside torso's orange shoulder cap; orange shell starts right at shoulder
    SculptSample res{sd_sphere(p, sh, 0.075f), DARKSKIN};
    res = op_union(res, {sd_sphere(p, el, 0.072f), DARKSKIN});
    const float d_seg = sd_crustacean_segment(p, sh + Vector3(0.02f, -0.01f, 0.0f), el - Vector3(0.03f, -0.01f, 0.0f), 0.082f, 0.095f, {0.0f, 1.0f, 0.0f});
    res = op_union(res, {d_seg, HARD});
    return res;
}

static SculptSample sculpt_lobsterman_forearm(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    const Vector3 el(0.80f, 1.45f, 0.06f);
    const Vector3 wr(0.77f, 1.20f, 0.10f);
    const Vector3 pm(0.75f, 1.10f, 0.14f);

    SculptSample res{sd_sphere(p, el, 0.072f), DARKSKIN};
    const float d_seg = sd_crustacean_segment(p, el + Vector3(-0.01f, -0.03f, 0.01f), wr, 0.068f, 0.084f, {1.0f, 0.0f, 0.0f});
    res = op_union(res, {d_seg, HARD});

    float d_hand = sd_ellipsoid(p, (wr + pm) * 0.5f, {0.054f, 0.064f, 0.046f});
    if (sd_sphere(p, pm, 0.15f) < d_hand + 0.05f) {
        for (int i = 0; i < 3; ++i) {
            const float oz = (i - 1) * 0.038f;
            const Vector3 kn = pm + Vector3( 0.018f,  0.020f, oz);
            const Vector3 md = pm + Vector3(-0.022f, -0.042f, oz + 0.024f);
            const Vector3 tp = pm + Vector3(-0.058f, -0.022f, oz + 0.015f);
            d_hand = smin(d_hand, smin(sd_capsule(p, kn, md, 0.020f), sd_capsule(p, md, tp, 0.017f), 0.009f), 0.010f);
        }
        d_hand = smin(d_hand, sd_capsule(p, pm + Vector3(-0.018f, 0.04f, 0.045f), pm + Vector3(-0.058f, 0.0f, 0.072f), 0.019f), 0.010f);
    }
    res = op_smooth_union(res, {d_hand, DARKSKIN}, 0.012f);
    return res;
}

static SculptSample sculpt_lobsterman_leg(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    const Vector3 hip(0.22f, 1.16f,  0.00f);
    const Vector3 kn(0.32f,  0.66f,  0.06f);
    const Vector3 an(0.36f,  0.22f, -0.04f);
    const Vector3 ball(0.46f, 0.055f, 0.16f);

    SculptSample res{sd_sphere(p, hip, 0.115f), DARKSKIN};
    res = op_union(res, {sd_sphere(p, kn, 0.088f), DARKSKIN});
    res = op_union(res, {sd_sphere(p, an, 0.068f), DARKSKIN});

    // Thigh: thicker at the top (0.13), with an outer keel and 2 longitudinal ridges
    const Vector3 th_a = hip + Vector3(0.02f, -0.04f, 0.01f);
    const Vector3 th_b = kn  + Vector3(-0.01f, 0.05f, -0.01f);
    float d_th = sd_crustacean_segment(p, th_a, th_b, 0.130f, 0.105f, {1.0f, 0.0f, 0.0f});
    // Two additional longitudinal armour ridges (front & rear-outer)
    d_th = smin(d_th, sd_round_cone(p, th_a + Vector3(0.04f, -0.02f, 0.105f), th_b + Vector3(0.03f, 0.02f, 0.088f), 0.024f, 0.020f), 0.012f);
    d_th = smin(d_th, sd_round_cone(p, th_a + Vector3(0.06f, -0.02f, -0.095f), th_b + Vector3(0.05f, 0.02f, -0.080f), 0.024f, 0.020f), 0.012f);

    const float d_sh = sd_crustacean_segment(p, kn + Vector3(0.01f, -0.05f, -0.01f), an + Vector3(0.0f, 0.04f, 0.01f), 0.078f, 0.098f, {0.0f, 0.0f, 1.0f});
    res = op_union(res, {std::min(d_th, d_sh), HARD});

    // Pointed walking feet with two articulated joints per toe (bounded)
    res = op_union(res, {smax(sd_round_cone(p, an, ball, 0.068f, 0.068f), -p.y, 0.010f), HARD});
    if (sd_box(p, {0.54f, 0.05f, 0.24f}, {0.30f, 0.09f, 0.20f}, 0.0f) < res.dist + 0.05f) {
        static constexpr float LTOES[3][2] = { {0.34f, 0.34f}, {0.56f, 0.38f}, {0.78f, 0.30f} };
        for (int t = 0; t < 3; ++t) {
            const Vector3 j1(mixf(ball.x, LTOES[t][0], 0.48f), 0.052f, mixf(ball.z, LTOES[t][1], 0.48f));
            const Vector3 tip(LTOES[t][0], 0.022f, LTOES[t][1]);
            res = op_union(res, {smax(sd_round_cone(p, ball, j1, 0.034f, 0.028f), -p.y, 0.008f), HARD});
            res = op_union(res, {sd_sphere(p, j1, 0.028f), DARKSKIN});
            res = op_union(res, {smax(sd_round_cone(p, j1, tip, 0.026f, 0.011f), -p.y, 0.008f), DARKSKIN});
        }
    }
    return res;
}

} // namespace

SculptSample sculpt_lobsterman(UnitPart part, const Vector3 &p) {
    switch (part) {
        case UnitPart::Torso:        return sculpt_lobsterman_torso(p);
        case UnitPart::LeftArm:      return sculpt_lobsterman_arm(p, true);
        case UnitPart::RightArm:     return sculpt_lobsterman_arm(p, false);
        case UnitPart::LeftForearm:  return sculpt_lobsterman_forearm(p, true);
        case UnitPart::RightForearm: return sculpt_lobsterman_forearm(p, false);
        case UnitPart::LeftLeg:      return sculpt_lobsterman_leg(p, true);
        case UnitPart::RightLeg:     return sculpt_lobsterman_leg(p, false);
    }
    return {10.0f, HARD};
}

const UnitShape &shape_lobsterman() {
    static const UnitShape s = {
        2.65f,
        {0.50f, 1.60f, 0.04f}, {0.80f, 1.45f, 0.06f}, {0.75f, 1.10f, 0.14f},
        {0.22f, 1.16f, 0.00f}, {0.16f, 1.44f, 0.38f},
        {
            make_box({-1.36f, 1.05f, -0.58f}, { 1.36f, 2.86f, 0.48f}),
            make_box({-0.90f, 1.34f, -0.10f}, {-0.38f, 1.72f, 0.20f}),
            make_box({ 0.38f, 1.34f, -0.10f}, { 0.90f, 1.72f, 0.20f}),
            make_box({-0.90f, 0.98f, -0.08f}, {-0.60f, 1.56f, 0.28f}),
            make_box({ 0.60f, 0.98f, -0.08f}, { 0.90f, 1.56f, 0.28f}),
            make_box({-0.84f, -0.04f, -0.16f}, {-0.04f, 1.32f, 0.44f}),
            make_box({ 0.04f, -0.04f, -0.16f}, { 0.84f, 1.32f, 0.44f})
        },
        {0.75f, 0.25f, 0.04f}, {0.85f, 0.28f, 0.03f}, {0.04f, 0.10f, 0.24f}, {0.42f, 0.38f, 0.34f},
        {0.01f, 0.01f, 0.02f}, {0.95f, 0.50f, 0.05f},
        {0.05f, 0.24f, 0.09f}, {0.02f, 0.10f, 0.05f}, {0.03f, 0.09f, 0.24f}, {0.80f, 0.76f, 0.60f}
    };
    return s;
}

} // namespace tftd
