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

    // 1. HEAD & NECK + SHORT HAIR (RUBBER) + SAILOR CAP (CLAW: low round crown + bowl-like upturned brim)
    SculptSample res = human_head(p, 0.96f);

    if (sd_sphere(p, {0.0f, 2.52f, -0.02f}, 0.26f) < res.dist + 0.05f) {
        float d_hair = smax(sd_ellipsoid(p, {0.0f, 2.46f, -0.03f}, {0.132f, 0.135f, 0.162f}), 2.42f - (p.y - p.z * 0.25f), 0.016f);
        res = op_smooth_union(res, {d_hair, RUBBER}, 0.010f);

        // Tilted Dixie-cup sailor cap: low round crown + thick upturned brim like a bowl around it
        const Vector3 q(p.x - 0.015f, p.y - 2.54f, p.z + 0.015f);
        const Vector3 pt(q.x * 0.985f + q.y * 0.17f, -q.x * 0.17f + q.y * 0.985f, q.z);
        float d_crown = sd_ellipsoid(pt, {0.0f, 0.025f, 0.0f}, {0.135f, 0.065f, 0.145f});
        const float r_brim = std::sqrt(pt.x * pt.x + pt.z * pt.z);
        const float bowl_y = -0.02f + 0.07f * clampf((r_brim - 0.12f) / 0.06f, 0.0f, 1.0f);
        float d_brim = smax(std::abs(r_brim - 0.145f) - 0.024f, std::abs(pt.y - bowl_y) - 0.042f, 0.016f);
        res = op_union(res, {smin(d_crown, d_brim, 0.014f), CLAW});
    }

    // 2. DARK TEAL UNIFORM (CLOTH): smooth drape, sloping shoulders, armpit/waist/crotch fold_ridges only
    float d_uni = sd_ellipsoid(p, {0.0f, 1.80f, 0.00f}, {0.30f, 0.25f, 0.180f});
    d_uni = smin(d_uni, sd_round_cone(mp, {0.08f, 2.09f, -0.01f}, {0.36f, 1.98f, 0.00f}, 0.095f, 0.085f), 0.045f);
    d_uni = smin(d_uni, sd_ellipsoid(p, {0.0f, 1.54f, 0.00f}, {0.245f, 0.20f, 0.165f}), 0.055f);
    d_uni = smin(d_uni, sd_ellipsoid(p, {0.0f, 1.32f, 0.00f}, {0.255f, 0.16f, 0.170f}), 0.050f);
    d_uni = smin(d_uni, sd_sphere(mp, {0.15f, 1.32f, 0.00f}, 0.122f), 0.040f);
    d_uni += 0.004f * creases(p, 9.0f);

    if (sd_box(mp, {0.24f, 1.84f, 0.0f}, {0.16f, 0.18f, 0.22f}, 0.0f) < d_uni + 0.04f) {
        static const Vector3 ap_a[4] = {
            {0.31f, 1.86f,  0.06f}, {0.31f, 1.84f,  0.04f},
            {0.31f, 1.86f, -0.06f}, {0.31f, 1.84f, -0.04f}
        };
        static const Vector3 ap_b[4] = {
            {0.14f, 1.92f,  0.16f}, {0.16f, 1.76f,  0.17f},
            {0.14f, 1.92f, -0.16f}, {0.16f, 1.76f, -0.17f}
        };
        d_uni = smin(d_uni, fold_ridges(mp, ap_a, ap_b, 4, 0.015f), 0.020f);
    }
    res = op_union(res, {d_uni, CLOTH});

    // 3. SAILOR COLLAR AS ONE GARMENT (0.015 thick via sd_laid_on): square at back (0.24 half-w, down to y=1.78),
    //    over shoulders into a V on the chest, with two dark stripes along its edge (material change only)
    const float back_sq = std::max(sd_rect2(p.x, p.y - 1.93f, 0.24f, 0.15f, 0.018f), p.z - 0.02f);
    const float front_v = std::max(sd_rect2(mp.x - (p.y - 1.78f) * 0.48f, p.y - 1.94f, 0.060f, 0.13f, 0.018f), -0.02f - p.z);
    const float col_area = smin(back_sq, front_v, 0.025f);
    const float d_collar = sd_laid_on(d_uni, col_area, 0.015f, 0.006f);
    const bool edge_stripe = (std::abs(col_area + 0.018f) < 0.007f) || (std::abs(col_area + 0.036f) < 0.007f);
    res = op_union(res, {d_collar, edge_stripe ? CLOTH : CLAW});

    // Dark neckerchief knot (HARD) on chest
    float d_knot = sd_ellipsoid(p, {0.0f, 1.82f, 0.184f}, {0.038f, 0.032f, 0.024f});
    d_knot = smin(d_knot, sd_round_cone(mp, {0.014f, 1.80f, 0.184f}, {0.032f, 1.69f, 0.178f}, 0.020f, 0.014f), 0.010f);
    res = op_union(res, {d_knot, HARD});

    return res;
}

static SculptSample sculpt_sailor_arm(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    const Vector3 sh(0.36f, 1.98f,  0.00f);
    const Vector3 el(0.44f, 1.52f, -0.02f);

    // Smooth sleeve starting cleanly at shoulder tip (r=0.085, no puff) + 4 fanlike elbow folds
    float d = smin(sd_round_cone(p, sh, el, 0.085f, 0.072f), sd_sphere(p, el, 0.072f), 0.025f);
    d += 0.004f * creases(p, 9.0f);
    if (sd_sphere(p, el, 0.18f) < d + 0.04f) {
        static const Vector3 el_a[4] = {{0.38f, 1.54f, 0.03f}, {0.38f, 1.52f, 0.03f}, {0.38f, 1.50f, 0.03f}, {0.39f, 1.56f, 0.02f}};
        static const Vector3 el_b[4] = {{0.50f, 1.60f, -0.04f}, {0.50f, 1.54f, -0.05f}, {0.50f, 1.48f, -0.05f}, {0.49f, 1.64f, -0.02f}};
        d = smin(d, fold_ridges(p, el_a, el_b, 4, 0.013f), 0.020f);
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

    // Clean cuff stripes decided strictly by distance along the arm axis (el -> wr), not by folds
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

    // Smooth flared trousers (CLOTH), knee (3) & ankle (3) fold_ridges only
    float d = sd_sphere(p, hip, 0.122f);
    d = smin(d, sd_round_cone(p, hip, kn, 0.122f, 0.094f), 0.040f);
    d = smin(d, sd_round_cone(p, kn, an, 0.094f, 0.122f), 0.040f);
    d += 0.004f * creases(p, 9.0f);

    if (sd_sphere(p, kn, 0.22f) < d + 0.04f) {
        static const Vector3 kn_a[3] = {{0.10f, 0.78f, -0.06f}, {0.10f, 0.72f, -0.07f}, {0.12f, 0.66f, -0.06f}};
        static const Vector3 kn_b[3] = {{0.24f, 0.82f,  0.06f}, {0.25f, 0.74f,  0.08f}, {0.24f, 0.68f,  0.07f}};
        d = smin(d, fold_ridges(p, kn_a, kn_b, 3, 0.015f), 0.020f);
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
