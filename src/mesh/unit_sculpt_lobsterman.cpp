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

// Armoured crustacean limb segment: widens toward lower end (b), overlaps next segment with a rolled rim,
// has an outer keel ridge and 2 small spines.
static float sd_crustacean_segment(
    const Vector3 &p,
    const Vector3 &a,
    const Vector3 &b,
    float r_top,
    float r_bot,
    const Vector3 &keel_dir
) {
    float d = sd_round_cone(p, a, b, r_top, r_bot);
    // Flared lower rim cuff
    const Vector3 rim_c = a.lerp(b, 0.88f);
    d = smin(d, sd_ellipsoid(p, rim_c, {r_bot * 1.16f, r_bot * 0.42f, r_bot * 1.16f}), 0.014f);
    // Longitudinal keel ridge along outer side
    const Vector3 k0 = a.lerp(b, 0.18f) + keel_dir * (r_top * 0.85f);
    const Vector3 k1 = a.lerp(b, 0.88f) + keel_dir * (r_bot * 0.92f);
    d = smin(d, sd_round_cone(p, k0, k1, 0.022f, 0.026f), 0.012f);
    // Two small rounded spines along the keel
    for (int s = 0; s < 2; ++s) {
        const Vector3 sp = k0.lerp(k1, 0.38f + s * 0.42f);
        d = smin(d, sd_round_cone(p, sp, sp + keel_dir * 0.042f, 0.020f, 0.011f), 0.010f);
    }
    return d;
}

static SculptSample sculpt_lobsterman_torso(const Vector3 &p) {
    const Vector3 mp(std::abs(p.x), p.y, p.z);

    // 1. BACK CARAPACE: 6 overlapping segments with thick rolled lower rims, toothed spine edges,
    //    central dorsal ridge, and scattered carapace bumps (0.008..0.020 high)
    const float d_shell_base = sd_ellipsoid(p, {0.0f, 1.98f, -0.14f}, {0.48f, 0.62f, 0.40f});
    float d_shell = smax(d_shell_base, p.z - 0.06f, 0.03f);
    for (int i = 0; i < 6; ++i) {
        const float py = 2.48f - i * 0.19f;
        const float curve_y = p.y - (py - 0.22f * p.x * p.x);
        const float plate_area = std::max(std::abs(curve_y) - 0.085f, p.z - 0.04f);
        const float step_h = 0.018f + 0.014f * clampf((0.085f - curve_y) / 0.17f, 0.0f, 1.0f);
        d_shell = smin(d_shell, sd_laid_on(d_shell_base, plate_area, step_h, 0.009f), 0.010f);

        // Thick rolled lower rim
        const float rim_area = std::max(std::abs(curve_y + 0.075f) - 0.018f, p.z - 0.04f);
        d_shell = smin(d_shell, sd_laid_on(d_shell_base, rim_area, 0.036f, 0.009f), 0.009f);

        // Toothed edge of small rounded spines along the lower rim
        for (int s = 0; s < 3; ++s) {
            const float sx = 0.10f + s * 0.13f;
            const float sy = py - 0.085f - 0.22f * sx * sx;
            const float sz = -0.50f + 0.22f * sx * sx + std::abs(py - 1.98f) * 0.22f;
            d_shell = smin(d_shell, sd_round_cone(mp, {sx, sy + 0.02f, sz + 0.03f}, {sx, sy - 0.02f, sz - 0.035f}, 0.022f, 0.012f), 0.009f);
        }
    }
    // Central dorsal keel ridge + scattered carapace bumps (0.008..0.020)
    d_shell = smin(d_shell, sd_capsule(p, {0.0f, 2.52f, -0.32f}, {0.0f, 1.44f, -0.48f}, 0.056f), 0.025f);
    if (p.z < -0.05f) {
        const float bump = std::sin(mp.x * 22.0f + std::sin(p.y * 18.0f)) * std::cos(p.y * 24.0f + p.z * 16.0f);
        d_shell -= 0.012f * std::max(0.0f, bump);
    }
    SculptSample res{d_shell, HARD};

    // 2. FRONT BODY: Flatter plated chest with centre ridge, 2 bevelled plates, 3 rib plates/side,
    //    and 5 curved overlapping lobster-tail belly segments with pointed side pleura plates
    const float d_chest_core = sd_ellipsoid(p, {0.0f, 1.92f, 0.12f}, {0.36f, 0.25f, 0.155f});
    res = op_union(res, {d_chest_core, DARKSKIN});

    const float cp_area = std::max(sd_rect2(mp.x - 0.165f, p.y - 1.98f, 0.135f, 0.105f, 0.022f), 0.04f - p.z);
    float d_cplates = sd_laid_on(d_chest_core, cp_area, 0.022f, 0.009f);
    d_cplates = smin(d_cplates, sd_round_cone(p, {0.0f, 2.10f, 0.24f}, {0.0f, 1.66f, 0.26f}, 0.034f, 0.024f), 0.012f);
    res = op_union(res, {d_cplates, HARD});

    for (int r = 0; r < 3; ++r) {
        const float ry = 1.85f - r * 0.072f;
        const float r_area = std::max(sd_rect2(mp.x - 0.19f, p.y - ry, 0.145f - r * 0.01f, 0.026f, 0.012f), 0.04f - p.z);
        res = op_union(res, {sd_laid_on(d_chest_core, r_area, 0.020f, 0.008f), HARD});
    }

    // Curved overlapping lobster-tail belly segments with a small pointed plate on each side
    for (int b = 0; b < 5; ++b) {
        const float by = 1.64f - b * 0.105f;
        const float rx = 0.34f - b * 0.026f;
        const float rz = 0.20f - b * 0.012f;
        const float arch = by - 0.18f * p.x * p.x;
        float d_seg = sd_ellipsoid(p, {0.0f, arch, 0.06f}, {rx, 0.056f, rz});
        // Pointed side pleura plate flaring outward
        const Vector3 pleura_a(rx * 0.88f, by - 0.01f, 0.04f);
        const Vector3 pleura_b(rx + 0.055f, by - 0.055f, -0.02f);
        d_seg = smin(d_seg, sd_round_cone(mp, pleura_a, pleura_b, 0.036f, 0.014f), 0.012f);
        res = op_union(res, {d_seg, HARD});
        if (b < 4) {
            res = op_union(res, {sd_ellipsoid(p, {0.0f, by - 0.055f, 0.05f}, {rx * 0.84f, 0.032f, rz * 0.84f}), DARKSKIN});
        }
    }

    // 3. FACE: Ridged cheeks, stalk eyes, several pairs of mouth legs (maxillipeds), curved antennae
    float d_face = sd_ellipsoid(p, {0.0f, 2.38f, 0.22f}, {0.175f, 0.155f, 0.18f});
    d_face = smin(d_face, sd_capsule(mp, {0.12f, 2.38f, 0.32f}, {0.20f, 2.32f, 0.20f}, 0.034f), 0.018f); // Ridged cheeks
    d_face = smin(d_face, sd_capsule(mp, {0.11f, 2.32f, 0.33f}, {0.18f, 2.26f, 0.22f}, 0.028f), 0.016f);
    res = op_smooth_union(res, {d_face, SKIN}, 0.03f);

    // Stalk eyes (dark stalks + glossy black eye globes)
    res = op_smooth_union(res, {sd_round_cone(mp, {0.08f, 2.44f, 0.33f}, {0.125f, 2.49f, 0.40f}, 0.022f, 0.018f), DARKSKIN}, 0.010f);
    res = op_union(res, {sd_sphere(mp, {0.130f, 2.50f, 0.415f}, 0.034f), GLASS});

    // 3 pairs of mouth legs (maxillipeds)
    for (int m = 0; m < 3; ++m) {
        const float mx = 0.045f + m * 0.038f;
        const float my = 2.30f - m * 0.022f;
        const Vector3 m0(mx, my, 0.35f);
        const Vector3 m1(mx + 0.02f, my - 0.05f, 0.42f);
        const Vector3 m2(mx - 0.025f, my - 0.10f, 0.40f);
        float dm = smin(sd_round_cone(mp, m0, m1, 0.020f, 0.015f), sd_round_cone(mp, m1, m2, 0.015f, 0.011f), 0.009f);
        res = op_smooth_union(res, {dm, (m == 1) ? SKIN : DARKSKIN}, 0.009f);
    }

    // Smoothly arched antennae (5 short round cones)
    static constexpr float ANT[6][4] = {
        {0.07f, 2.48f,  0.34f, 0.018f},
        {0.11f, 2.60f,  0.31f, 0.016f},
        {0.17f, 2.70f,  0.22f, 0.014f},
        {0.23f, 2.75f,  0.08f, 0.012f},
        {0.28f, 2.74f, -0.07f, 0.011f},
        {0.32f, 2.69f, -0.20f, 0.011f}
    };
    float d_ant = 10.0f;
    for (int i = 0; i < 5; ++i) {
        d_ant = smin(d_ant, sd_round_cone(mp, {ANT[i][0], ANT[i][1], ANT[i][2]},
                                              {ANT[i+1][0], ANT[i+1][1], ANT[i+1][2]}, ANT[i][3], ANT[i+1][3]), 0.009f);
    }
    res = op_union(res, {d_ant, DARKSKIN});

    // 4. TWO BIG RAISED CLAWS: plated upper arm widening to elbow, swollen palm with ridge & pits,
    //    serrated inner pincer edges with varied rounded teeth growing out of the pincers
    const Vector3 c_sh(0.45f, 1.95f, 0.04f);
    const Vector3 c_el(0.76f, 2.02f, 0.10f);
    const Vector3 c_palm(0.96f, 2.18f, 0.16f);

    float d_cu = sd_crustacean_segment(mp, c_sh, c_el, 0.105f, 0.135f, {0.0f, 1.0f, 0.0f});
    res = op_union(res, {d_cu, HARD});
    res = op_union(res, {sd_sphere(mp, c_el, 0.095f), DARKSKIN});

    // Swollen palm with dorsal ridge & pitted surface
    float d_palm = smin(sd_round_cone(mp, c_el, c_palm, 0.10f, 0.165f),
                        sd_ellipsoid(mp, c_palm, {0.145f, 0.165f, 0.135f}), 0.03f);
    d_palm = smin(d_palm, sd_capsule(mp, c_el + Vector3(0.02f, 0.09f, 0.0f), c_palm + Vector3(0.06f, 0.14f, 0.0f), 0.028f), 0.016f);
    const float pits = std::sin(mp.x * 34.0f) * std::sin(p.y * 34.0f) * std::cos(p.z * 34.0f);
    d_palm += 0.008f * std::max(0.0f, pits);
    res = op_union(res, {d_palm, HARD});

    // Outer pincer (HARD) with integrated serrated teeth growing out of its inner edge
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

    // Inner pincer (DARKSKIN) with integrated serrated teeth growing out of its inner edge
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

    return res;
}

static SculptSample sculpt_lobsterman_arm(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    const Vector3 sh(0.50f, 1.60f, 0.04f);
    const Vector3 el(0.80f, 1.45f, 0.06f);
    // Dark joint folds at shoulder & elbow, widening armoured plate segment with keel & spines
    SculptSample res{sd_sphere(p, sh, 0.082f), DARKSKIN};
    res = op_union(res, {sd_sphere(p, el, 0.072f), DARKSKIN});
    const float d_seg = sd_crustacean_segment(p, sh + Vector3(0.04f, -0.02f, 0.0f), el - Vector3(0.03f, -0.01f, 0.0f), 0.072f, 0.095f, {0.0f, 1.0f, 0.0f});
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

    // Dark blue three-fingered hand with knuckles
    float d_hand = sd_ellipsoid(p, (wr + pm) * 0.5f, {0.054f, 0.064f, 0.046f});
    for (int i = 0; i < 3; ++i) {
        const float oz = (i - 1) * 0.038f;
        const Vector3 kn = pm + Vector3( 0.018f,  0.020f, oz);
        const Vector3 md = pm + Vector3(-0.022f, -0.042f, oz + 0.024f);
        const Vector3 tp = pm + Vector3(-0.058f, -0.022f, oz + 0.015f);
        d_hand = smin(d_hand, smin(sd_capsule(p, kn, md, 0.020f), sd_capsule(p, md, tp, 0.017f), 0.009f), 0.010f);
    }
    d_hand = smin(d_hand, sd_capsule(p, pm + Vector3(-0.018f, 0.04f, 0.045f), pm + Vector3(-0.058f, 0.0f, 0.072f), 0.019f), 0.010f);
    res = op_smooth_union(res, {d_hand, DARKSKIN}, 0.012f);
    return res;
}

static SculptSample sculpt_lobsterman_leg(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    const Vector3 hip(0.22f, 1.16f,  0.00f);
    const Vector3 kn(0.32f,  0.66f,  0.06f);
    const Vector3 an(0.36f,  0.22f, -0.04f);
    const Vector3 ball(0.46f, 0.055f, 0.16f);

    // Dark joint skin folds at hip, knee, ankle
    SculptSample res{sd_sphere(p, hip, 0.100f), DARKSKIN};
    res = op_union(res, {sd_sphere(p, kn, 0.088f), DARKSKIN});
    res = op_union(res, {sd_sphere(p, an, 0.068f), DARKSKIN});

    // Widening armoured thigh & shin segments with keels, rims, and spines
    const float d_th = sd_crustacean_segment(p, hip + Vector3(0.02f, -0.05f, 0.01f), kn + Vector3(-0.01f, 0.05f, -0.01f), 0.098f, 0.125f, {1.0f, 0.0f, 0.0f});
    const float d_sh = sd_crustacean_segment(p, kn + Vector3(0.01f, -0.05f, -0.01f), an + Vector3(0.0f, 0.04f, 0.01f), 0.078f, 0.098f, {0.0f, 0.0f, 1.0f});
    res = op_union(res, {std::min(d_th, d_sh), HARD});

    // Pointed walking feet with two articulated joints per toe
    res = op_union(res, {smax(sd_round_cone(p, an, ball, 0.068f, 0.068f), -p.y, 0.010f), HARD});
    static constexpr float LTOES[3][2] = { {0.34f, 0.34f}, {0.56f, 0.38f}, {0.78f, 0.30f} };
    for (int t = 0; t < 3; ++t) {
        const Vector3 j1(mixf(ball.x, LTOES[t][0], 0.48f), 0.052f, mixf(ball.z, LTOES[t][1], 0.48f));
        const Vector3 tip(LTOES[t][0], 0.022f, LTOES[t][1]);
        res = op_union(res, {smax(sd_round_cone(p, ball, j1, 0.034f, 0.028f), -p.y, 0.008f), HARD});
        res = op_union(res, {sd_sphere(p, j1, 0.028f), DARKSKIN});
        res = op_union(res, {smax(sd_round_cone(p, j1, tip, 0.026f, 0.011f), -p.y, 0.008f), DARKSKIN});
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
        {0.24f, 0.56f, 0.22f}, {0.12f, 0.32f, 0.12f}, {0.03f, 0.09f, 0.24f}, {0.80f, 0.76f, 0.60f}
    };
    return s;
}

} // namespace tftd
