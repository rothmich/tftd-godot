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

static SculptSample sculpt_sailor_torso(const Vector3 &p) {
    const Vector3 mp(std::abs(p.x), p.y, p.z);

    // 1. HEAD & NECK + SHORT HAIR TAPERING INTO NAPE + DIXIE-CUP SAILOR CAP (CLAW)
    SculptSample res = human_head(p, 0.96f);

    if (sd_sphere(p, {0.0f, 2.52f, -0.02f}, 0.26f) < res.dist + 0.05f) {
        const float d_skull = sd_ellipsoid(p, {0.0f, 2.43f, -0.02f}, {0.125f, 0.165f, 0.160f});
        const float hl_y = mixf(2.44f, 2.30f, clampf((-p.z) / 0.14f, 0.0f, 1.0f));
        const float nape_taper = clampf((p.y - hl_y) / 0.06f, 0.0f, 1.0f);
        float d_hair = smax(d_skull - 0.012f * nape_taper, hl_y - p.y, 0.012f);
        res = op_smooth_union(res, {d_hair, RUBBER}, 0.008f);

        const Vector3 q(p.x - 0.015f, p.y - 2.54f, p.z + 0.015f);
        const Vector3 pt(q.x * 0.985f + q.y * 0.17f, -q.x * 0.17f + q.y * 0.985f, q.z);
        float d_crown = sd_ellipsoid(pt, {0.0f, 0.025f, 0.0f}, {0.135f, 0.065f, 0.145f});
        const float r_brim = std::sqrt(pt.x * pt.x + pt.z * pt.z);
        const float bowl_y = -0.02f + 0.07f * clampf((r_brim - 0.12f) / 0.06f, 0.0f, 1.0f);
        float d_brim = smax(std::abs(r_brim - 0.145f) - 0.024f, std::abs(pt.y - bowl_y) - 0.042f, 0.016f);
        res = op_union(res, {smin(d_crown, d_brim, 0.014f), CLAW});
    }

    // 2. ONE SINGLE SMOOTH TAPERED UNIFORM TOP HANGING STRAIGHT TO HIPS (y=1.20) — no hip bulge/briefs
    const Vector3 p_t(p.x * 0.80f, p.y, p.z * 1.15f);
    float d_core = sd_round_cone(p_t, {0.0f, 1.98f, 0.0f}, {0.0f, 1.20f, 0.0f}, 0.228f, 0.192f) * 0.80f;
    float d_uni = smin(d_core, sd_round_cone(mp, {0.08f, 2.08f, -0.01f}, {0.36f, 1.98f, 0.00f}, 0.092f, 0.085f), 0.055f);
    d_uni = smax(d_uni, 1.20f - p.y, 0.025f);
    d_uni += 0.004f * creases(p, 9.0f);

    if (sd_box(mp, {0.24f, 1.84f, 0.0f}, {0.16f, 0.18f, 0.22f}, 0.0f) < d_uni + 0.04f) {
        static const Vector3 ap_a[4] = {
            {0.29f, 1.86f,  0.03f}, {0.29f, 1.84f,  0.02f},
            {0.29f, 1.86f, -0.03f}, {0.29f, 1.84f, -0.02f}
        };
        static const Vector3 ap_b[4] = {
            {0.16f, 1.90f,  0.125f}, {0.18f, 1.78f,  0.135f},
            {0.16f, 1.90f, -0.125f}, {0.18f, 1.78f, -0.135f}
        };
        d_uni = smin(d_uni, fold_ridges(mp, ap_a, ap_b, 4, 0.009f), 0.022f);
    }
    res = op_union(res, {d_uni, CLOTH});

    // 3. SAILOR COLLAR LYING ON THE BODY (0.012 thick: max(|d_uni - 0.006| - 0.006, col_2d))
    //    White cloth with two clean straight blue stripes (0.010 wide, 0.012 from outer edge)
    if (sd_box(p, {0.0f, 1.92f, 0.0f}, {0.32f, 0.24f, 0.26f}, 0.0f) < res.dist + 0.05f) {
        float col_2d = 1.0f;
        float outer_dist = 1.0f; // Positive distance inward from the outer hem of the collar

        if (p.z <= 0.0f) {
            // Back square flap: |x| <= 0.24, y in [1.78, 2.08]
            col_2d = sd_rect2(p.x, p.y - 1.93f, 0.24f, 0.15f, 0.010f);
            // Distance inward from left, right, and bottom edges of the square flap
            outer_dist = std::min(0.24f - mp.x, p.y - 1.78f);
        } else {
            // Front V collar: outer edge slopes from (0.24, 2.08) down to (0.04, 1.78),
            // inner V opening from (0.08, 2.08) down to (0.00, 1.82)
            const float out_x = mixf(0.04f, 0.24f, clampf((p.y - 1.78f) / 0.30f, 0.0f, 1.0f));
            const float in_x  = mixf(0.00f, 0.08f, clampf((p.y - 1.82f) / 0.26f, 0.0f, 1.0f));
            const float d_out = mp.x - out_x;
            const float d_in  = in_x - mp.x;
            const float d_y   = std::max(1.78f - p.y, p.y - 2.08f);
            col_2d = std::max({d_out, d_in, d_y});
            // Perpendicular distance inward from the slanted outer edge (cos ~ 0.83)
            outer_dist = (out_x - mp.x) * 0.83f;
        }

        const float d_collar = std::max(std::abs(d_uni - 0.006f) - 0.006f, col_2d);
        const bool stripe = (outer_dist >= 0.012f && outer_dist <= 0.022f) ||
                            (outer_dist >= 0.030f && outer_dist <= 0.040f);
        res = op_union(res, {d_collar, stripe ? CLOTH : CLAW});
    }

    // Dark neckerchief knot (HARD) at the base of the front V
    float d_knot = sd_ellipsoid(p, {0.0f, 1.82f, 0.168f}, {0.036f, 0.030f, 0.022f});
    d_knot = smin(d_knot, sd_round_cone(mp, {0.014f, 1.80f, 0.168f}, {0.032f, 1.69f, 0.164f}, 0.018f, 0.013f), 0.010f);
    res = op_union(res, {d_knot, HARD});

    return res;
}

static SculptSample sculpt_sailor_arm(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    const Vector3 sh(0.36f, 1.98f,  0.00f);
    const Vector3 el(0.44f, 1.52f, -0.02f);

    float d = smin(sd_round_cone(p, sh, el, 0.085f, 0.072f), sd_sphere(p, el, 0.072f), 0.025f);
    d += 0.004f * creases(p, 9.0f);
    if (sd_sphere(p, el, 0.18f) < d + 0.04f) {
        static const Vector3 el_a[4] = {{0.39f, 1.54f, 0.02f}, {0.39f, 1.52f, 0.02f}, {0.39f, 1.50f, 0.02f}, {0.40f, 1.56f, 0.01f}};
        static const Vector3 el_b[4] = {{0.49f, 1.59f, -0.03f}, {0.49f, 1.54f, -0.04f}, {0.49f, 1.48f, -0.04f}, {0.48f, 1.63f, -0.02f}};
        d = smin(d, fold_ridges(p, el_a, el_b, 4, 0.009f), 0.020f);
    }
    return {d, CLOTH};
}

static SculptSample sculpt_sailor_forearm(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    const Vector3 el(0.44f, 1.52f, -0.02f);
    const Vector3 wr(0.46f, 1.18f,  0.04f);
    const Vector3 pm(0.46f, 1.10f,  0.06f);

    float d_sl = smin(sd_sphere(p, el, 0.072f), sd_round_cone(p, el, wr, 0.072f, 0.058f), 0.022f);
    d_sl += 0.004f * creases(p, 9.0f);

    const Vector3 ab = wr - el;
    const float dist_from_wr = (wr - p).dot(ab.normalized());
    const bool stripe = (std::abs(dist_from_wr - 0.030f) < 0.009f) || (std::abs(dist_from_wr - 0.058f) < 0.009f);
    SculptSample res{d_sl, stripe ? CLAW : CLOTH};

    res = op_union(res, person_hand(p, wr, pm));
    return res;
}

static SculptSample sculpt_sailor_leg(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    const Vector3 hip(0.15f, 1.32f,  0.00f);
    const Vector3 kn(0.17f,  0.74f,  0.02f);
    const Vector3 an(0.18f,  0.14f, -0.01f);

    float d = sd_sphere(p, hip, 0.116f);
    d = smin(d, sd_round_cone(p, hip, kn, 0.116f, 0.094f), 0.040f);
    d = smin(d, sd_round_cone(p, kn, an, 0.094f, 0.118f), 0.040f);
    d += 0.004f * creases(p, 9.0f);

    if (sd_sphere(p, kn, 0.22f) < d + 0.04f) {
        static const Vector3 kn_a[3] = {{0.11f, 0.78f, -0.05f}, {0.11f, 0.72f, -0.06f}, {0.13f, 0.66f, -0.05f}};
        static const Vector3 kn_b[3] = {{0.23f, 0.81f,  0.05f}, {0.24f, 0.74f,  0.06f}, {0.23f, 0.68f,  0.05f}};
        d = smin(d, fold_ridges(p, kn_a, kn_b, 3, 0.010f), 0.020f);
    }
    SculptSample res{smax(d, 0.07f - p.y, 0.012f), CLOTH};

    float d_shoe = sd_round_cone(p, {0.18f, 0.06f, -0.04f}, {0.20f, 0.05f, 0.19f}, 0.072f, 0.060f);
    res = op_union(res, {smax(d_shoe, -p.y, 0.008f), DARKSKIN});
    return res;
}

} // namespace

SculptSample sculpt_sailor(UnitPart part, const Vector3 &p) {
    switch (part) {
        case UnitPart::Torso:        return sculpt_sailor_torso(p);
        case UnitPart::LeftArm:      return sculpt_sailor_arm(p, true);
        case UnitPart::RightArm:     return sculpt_sailor_arm(p, false);
        case UnitPart::LeftForearm:  return sculpt_sailor_forearm(p, true);
        case UnitPart::RightForearm: return sculpt_sailor_forearm(p, false);
        case UnitPart::LeftLeg:      return sculpt_sailor_leg(p, true);
        case UnitPart::RightLeg:     return sculpt_sailor_leg(p, false);
    }
    return {10.0f, CLOTH};
}

const UnitShape &shape_sailor() {
    static const UnitShape s = {
        2.60f,
        {0.36f, 1.98f,  0.00f}, {0.44f, 1.52f, -0.02f}, {0.46f, 1.10f,  0.06f},
        {0.15f, 1.32f,  0.00f}, {0.28f, 1.45f,  0.36f},
        {
            make_box({-0.46f, 1.14f, -0.26f}, { 0.46f, 2.68f, 0.26f}),
            make_box({-0.58f, 1.40f, -0.14f}, {-0.24f, 2.12f, 0.14f}),
            make_box({ 0.24f, 1.40f, -0.14f}, { 0.58f, 2.12f, 0.14f}),
            make_box({-0.58f, 0.96f, -0.14f}, {-0.32f, 1.62f, 0.20f}),
            make_box({ 0.32f, 0.96f, -0.14f}, { 0.58f, 1.62f, 0.20f}),
            make_box({-0.36f, -0.04f, -0.18f}, {-0.01f, 1.48f, 0.30f}),
            make_box({ 0.01f, -0.04f, -0.18f}, { 0.36f, 1.48f, 0.30f})
        },
        /* cloth */       {0.03f, 0.17f, 0.20f},
        /* hard */        {0.02f, 0.04f, 0.08f},
        /* rubber */      {0.10f, 0.045f, 0.015f},
        /* metal */       {0.50f, 0.45f, 0.30f},
        /* glass */       {0.02f, 0.02f, 0.03f},
        /* lamp */        {0.90f, 0.85f, 0.60f},
        /* skin */        {0.62f, 0.34f, 0.22f},
        /* skin_dark */   {0.48f, 0.24f, 0.15f},
        /* darkskin */    {0.03f, 0.03f, 0.04f},
        /* claw */        {0.82f, 0.84f, 0.84f},
        /* skin_scales */  0.0f
    };
    return s;
}

} // namespace tftd
