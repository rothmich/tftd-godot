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

// Armoured glove with 4 separate curled fingers, knuckle plates, and thumb
static SculptSample sd_aquaplastic_hand(const Vector3 &p, const Vector3 &wrist, const Vector3 &palm) {
    float d = sd_ellipsoid(p, (wrist + palm) * 0.5f, {0.056f, 0.066f, 0.048f});
    if (sd_sphere(p, palm, 0.16f) < d + 0.05f) {
        for (int i = 0; i < 4; ++i) {
            const float oz = (static_cast<float>(i) - 1.5f) * 0.036f;
            const Vector3 kn = palm + Vector3( 0.020f,  0.020f, oz);
            const Vector3 md = palm + Vector3(-0.024f, -0.044f, oz + 0.024f);
            const Vector3 tp = palm + Vector3(-0.062f, -0.020f, oz + 0.014f);
            d = smin(d, smin(sd_capsule(p, kn, md, 0.020f), sd_capsule(p, md, tp, 0.018f), 0.008f), 0.009f);
        }
        d = smin(d, sd_capsule(p, palm + Vector3(-0.02f, 0.042f, 0.046f), palm + Vector3(-0.062f, 0.0f, 0.076f), 0.020f), 0.009f);
    }
    SculptSample res{d, RUBBER};
    // Hard knuckle guard plate across back of hand
    res = op_union(res, {sd_box(p, palm + Vector3(0.038f, 0.024f, 0.0f), {0.018f, 0.028f, 0.068f}, 0.009f), METAL});
    return res;
}

static SculptSample sculpt_aquaplastic_torso(const Vector3 &p) {
    const Vector3 mp(std::abs(p.x), p.y, p.z);

    // 1. HELMET: contoured dome + centre ridge + bevelled visor frame with bolts + ear vents + breather + lamp
    float d_helm = sd_ellipsoid(p, {0.0f, 2.26f, 0.0f}, {0.34f, 0.35f, 0.36f});
    // Raised top ridge
    const float d_ridge = smax(sd_ellipsoid(p, {0.0f, 2.30f, -0.01f}, {0.048f, 0.37f, 0.37f}), 2.26f - p.y, 0.014f);
    d_helm = smin(d_helm, d_ridge, 0.012f);
    SculptSample res{d_helm, HARD};

    if (sd_sphere(p, {0.0f, 2.26f, 0.0f}, 0.44f) < res.dist + 0.05f) {
        // Recessed glossy visor in bevelled metal frame
        const float vis_area = sd_rect2(p.x, p.y - 2.29f, 0.19f, 0.125f, 0.055f);
        const float vis_cut = std::max(vis_area, 0.16f - p.z);
        if (vis_cut < 0.02f) {
            const float recessed = smax(d_helm, -vis_cut, 0.009f);
            const float glass_d = std::max(sd_ellipsoid(p, {0.0f, 2.26f, 0.0f}, {0.32f, 0.33f, 0.34f}), vis_cut);
            res = (glass_d < recessed) ? SculptSample{glass_d, GLASS} : SculptSample{recessed, HARD};
        }
        const float frame_area = std::max(std::abs(vis_area - 0.012f) - 0.020f, 0.16f - p.z);
        res = op_union(res, {sd_laid_on(d_helm, frame_area, 0.022f, 0.009f), METAL});

        // 6 visor frame bolts (3 mirrored)
        static constexpr float VBOLTS[3][2] = {{0.195f, 2.39f}, {0.205f, 2.29f}, {0.195f, 2.19f}};
        for (int b = 0; b < 3; ++b) {
            const float bx = VBOLTS[b][0], by = VBOLTS[b][1];
            const float bz = std::sqrt(std::max(0.01f, 0.36f * 0.36f - bx * bx - (by - 2.26f) * (by - 2.26f)));
            res = op_union(res, {sd_sphere(mp, {bx, by, bz + 0.010f}, 0.013f), METAL});
        }

        // Side ear pieces with vent slots
        float d_ear = sd_box(mp, {0.345f, 2.26f, -0.02f}, {0.032f, 0.085f, 0.095f}, 0.016f);
        res = op_union(res, {d_ear, METAL});
        res = op_subtract(res, sd_capsule(mp, {0.375f, 2.28f, -0.06f}, {0.375f, 2.28f, 0.02f}, 0.013f), RUBBER, 0.006f);
        res = op_subtract(res, sd_capsule(mp, {0.375f, 2.24f, -0.06f}, {0.375f, 2.24f, 0.02f}, 0.013f), RUBBER, 0.006f);

        // Helmet lamp on right temple
        res = op_union(res, {sd_capsule(p, {0.22f, 2.44f, 0.22f}, {0.24f, 2.44f, 0.30f}, 0.042f), METAL});
        res = op_union(res, {sd_sphere(p, {0.24f, 2.44f, 0.31f}, 0.032f), LAMP});

        // Breathing unit below visor + hose running back
        res = op_union(res, {sd_box(p, {0.0f, 2.09f, 0.32f}, {0.075f, 0.048f, 0.055f}, 0.014f), METAL});
        const float bh1 = sd_capsule(mp, {0.07f, 2.08f, 0.30f}, {0.24f, 2.02f, 0.04f}, 0.024f);
        const float bh2 = sd_capsule(mp, {0.24f, 2.02f, 0.04f}, {0.14f, 1.92f, -0.30f}, 0.024f);
        res = op_union(res, {smin(bh1, bh2, 0.02f), RUBBER});
    }

    // 2. SOFT UNDER-SUIT + RIBBED RUBBER WAIST + MOULDED CHEST PLATE
    float d_suit = sd_ellipsoid(p, {0.0f, 1.72f, 0.0f}, {0.36f, 0.28f, 0.25f});
    d_suit = smin(d_suit, sd_ellipsoid(p, {0.0f, 1.24f, 0.0f}, {0.31f, 0.16f, 0.21f}), 0.04f);
    d_suit += 0.004f * creases(p, 20.0f);
    res = op_union(res, {d_suit, CLOTH});

    // Ribbed rubber waist sleeve
    float d_waist = sd_cylinder_y(p, {0.0f, 1.44f, 0.0f}, 0.295f, 0.14f, 0.02f);
    if (std::abs(p.y - 1.44f) < 0.15f) {
        d_waist -= 0.009f * std::sin(p.y * 120.0f);
    }
    res = op_union(res, {d_waist, RUBBER});

    // Moulded chest plate: pectoral shapes, centre ridge, chest light in ring, small panels
    float d_chest = sd_ellipsoid(p, {0.0f, 1.78f, 0.03f}, {0.40f, 0.24f, 0.27f});
    d_chest = smax(d_chest, 1.58f - p.y, 0.022f);
    d_chest = smin(d_chest, sd_ellipsoid(mp, {0.16f, 1.82f, 0.18f}, {0.155f, 0.11f, 0.12f}), 0.025f); // Pectoral mould
    d_chest = smin(d_chest, sd_round_cone(p, {0.0f, 1.94f, 0.24f}, {0.0f, 1.60f, 0.27f}, 0.038f, 0.028f), 0.015f); // Centre ridge
    const float pan_area = std::max(sd_rect2(mp.x - 0.18f, p.y - 1.84f, 0.075f, 0.045f, 0.012f), 0.12f - p.z);
    d_chest = std::min(d_chest, sd_laid_on(d_chest, pan_area, 0.014f, 0.008f));
    res = op_union(res, {d_chest, HARD});

    // Chest light in metal ring at y=1.72
    res = op_union(res, {sd_capsule(p, {0.0f, 1.72f, 0.24f}, {0.0f, 1.72f, 0.295f}, 0.070f), METAL});
    res = op_union(res, {sd_sphere(p, {0.0f, 1.72f, 0.305f}, 0.052f), LAMP});

    // Layered shoulder plates (2 curved overlapping shells)
    float d_collar = sd_torus_y(p, {0.0f, 1.96f, 0.0f}, 0.27f, 0.048f);
    float d_sh1 = smax(sd_ellipsoid(mp, {0.50f, 1.97f, -0.02f}, {0.165f, 0.075f, 0.175f}), 1.91f - p.y, 0.014f);
    float d_sh2 = smax(sd_ellipsoid(mp, {0.55f, 1.89f, -0.02f}, {0.145f, 0.062f, 0.155f}), 1.83f - p.y, 0.012f);
    res = op_union(res, {std::min({d_collar, d_sh1, d_sh2}), METAL});

    // Segmented belly with 4 overlapping plates (bounded)
    if (sd_box(p, {0.0f, 1.48f, 0.18f}, {0.28f, 0.18f, 0.14f}, 0.0f) < res.dist + 0.05f) {
        for (int b = 0; b < 4; ++b) {
            const float by = 1.58f - b * 0.062f;
            const float area = std::max(sd_rect2(p.x, p.y - by, 0.22f - b * 0.012f, 0.026f, 0.012f), 0.08f - p.z);
            res = op_union(res, {sd_laid_on(d_waist, area, 0.022f, 0.008f), METAL});
        }
    }

    // Belt with buckle and pouches at y=1.32
    res = op_union(res, {sd_laid_on(d_suit, std::abs(p.y - 1.32f) - 0.045f, 0.024f, 0.008f), RUBBER});
    res = op_union(res, {sd_box(p, {0.0f, 1.32f, 0.25f}, {0.055f, 0.048f, 0.024f}, 0.009f), METAL});
    res = op_union(res, {sd_box(mp, {0.25f, 1.32f, 0.14f}, {0.060f, 0.068f, 0.050f}, 0.014f), METAL});

    // Back plate with two bottles, valve, and side hoses
    res = op_union(res, {sd_box(p, {0.0f, 1.72f, -0.29f}, {0.20f, 0.24f, 0.075f}, 0.024f), METAL});
    res = op_union(res, {sd_cylinder_y(mp, {0.095f, 1.70f, -0.37f}, 0.062f, 0.185f, 0.020f), HARD});
    res = op_union(res, {sd_cylinder_y(mp, {0.095f, 1.915f, -0.37f}, 0.024f, 0.032f, 0.008f), METAL});
    return res;
}

static SculptSample sculpt_aquaplastic_arm(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    const Vector3 sh(0.54f, 1.92f, -0.02f);
    const Vector3 el(0.70f, 1.52f, -0.02f);

    // Sculpted upper arm sleeve with suit folds + hard outer bicep plate + ribbed rubber elbow sleeve
    float d_sl = sd_ellipsoid(p, sh, {0.115f, 0.115f, 0.110f});
    d_sl = smin(d_sl, sd_round_cone(p, sh, el, 0.115f, 0.096f), 0.03f);
    d_sl = smin(d_sl, sd_ellipsoid(p, sh.lerp(el, 0.45f) + Vector3(0.02f, 0.0f, 0.03f), {0.085f, 0.12f, 0.085f}), 0.025f);
    d_sl += 0.004f * creases(p, 22.0f);
    SculptSample res{d_sl, CLOTH};

    // Hard outer upper-arm guard
    const float ua_plate = sd_laid_on(d_sl, sd_rect2(p.z, p.y - 1.74f, 0.065f, 0.10f, 0.020f), 0.018f, 0.008f);
    res = op_union(res, {smax(ua_plate, 0.58f - p.x, 0.010f), HARD});

    // Ribbed rubber elbow joint sleeve
    float d_el = sd_sphere(p, el, 0.102f);
    if (std::abs(p.y - el.y) < 0.09f) d_el -= 0.008f * std::sin(p.y * 130.0f);
    res = op_union(res, {d_el, RUBBER});
    return res;
}

static SculptSample sculpt_aquaplastic_forearm(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    const Vector3 el(0.70f, 1.52f, -0.02f);
    const Vector3 wr(0.70f, 1.20f,  0.09f);
    const Vector3 pm(0.62f, 1.08f,  0.13f);

    float d_el = sd_sphere(p, el, 0.100f);
    SculptSample res{d_el, RUBBER};

    // Forearm guard with raised plate edges
    float d_g = sd_round_cone(p, el + Vector3(0.0f, -0.03f, 0.01f), wr, 0.112f, 0.096f);
    const float edge1 = sd_laid_on(d_g, sd_rect2(p.z - 0.04f, p.y - 1.36f, 0.032f, 0.12f, 0.012f), 0.018f, 0.008f);
    const float edge2 = sd_laid_on(d_g, sd_rect2(p.z + 0.04f, p.y - 1.36f, 0.028f, 0.11f, 0.012f), 0.016f, 0.008f);
    res = op_union(res, {std::min({d_g, edge1, edge2}), METAL});

    // Wrist computer mounted on the LEFT arm only
    if (is_left) {
        const Vector3 wc_c(0.76f, 1.29f, 0.08f);
        res = op_union(res, {sd_box(p, wc_c, {0.032f, 0.062f, 0.042f}, 0.010f), HARD});
        res = op_union(res, {sd_box(p, wc_c + Vector3(0.024f, 0.0f, 0.0f), {0.012f, 0.042f, 0.028f}, 0.006f), LAMP});
    }

    res = op_union(res, sd_aquaplastic_hand(p, wr, pm));
    return res;
}

static SculptSample sculpt_aquaplastic_leg(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    const Vector3 hip(0.20f, 1.28f,  0.00f);
    const Vector3 kn(0.32f,  0.74f,  0.04f);
    const Vector3 an(0.38f,  0.26f, -0.02f);

    // Sculpted thigh with cloth folds + hard thigh plate with straps
    float d_th = sd_sphere(p, hip, 0.165f);
    d_th = smin(d_th, sd_round_cone(p, hip, kn, 0.165f, 0.125f), 0.04f);
    d_th = smin(d_th, sd_ellipsoid(p, hip.lerp(kn, 0.45f) + Vector3(0.02f, 0.0f, 0.04f), {0.12f, 0.18f, 0.11f}), 0.035f);
    d_th += 0.004f * creases(p, 20.0f);
    SculptSample res{d_th, CLOTH};

    // Thigh armour plate + retention straps
    const float tp_area = std::max(sd_rect2(p.z, p.y - 1.02f, 0.09f, 0.14f, 0.025f), 0.24f - p.x);
    res = op_union(res, {sd_laid_on(d_th, tp_area, 0.020f, 0.009f), HARD});
    res = op_union(res, {sd_laid_on(d_th, std::abs(p.y - 1.10f) - 0.018f, 0.014f, 0.008f), RUBBER});
    res = op_union(res, {sd_laid_on(d_th, std::abs(p.y - 0.92f) - 0.018f, 0.014f, 0.008f), RUBBER});

    // Ribbed rubber knee joint + domed knee pad
    float d_kn = sd_sphere(p, kn, 0.128f);
    if (std::abs(p.y - kn.y) < 0.08f) d_kn -= 0.008f * std::sin(p.y * 130.0f);
    res = op_union(res, {d_kn, RUBBER});
    res = op_union(res, {sd_ellipsoid(p, kn + Vector3(0.01f, 0.01f, 0.105f), {0.100f, 0.112f, 0.065f}), METAL});

    // Contoured shin guard with sharp front keel ridge
    float d_shin = sd_round_cone(p, kn + Vector3(0.0f, -0.04f, 0.0f), an + Vector3(0.0f, 0.04f, 0.0f), 0.135f, 0.115f);
    d_shin = smin(d_shin, sd_round_cone(p, kn + Vector3(0.01f, -0.06f, 0.11f), an + Vector3(0.01f, 0.06f, 0.095f), 0.036f, 0.026f), 0.015f);
    res = op_union(res, {d_shin, METAL});

    // Boot with straps, metal toe cap, heel, and profiled sole
    float d_boot = smin(sd_cylinder_y(p, {0.38f, 0.18f, 0.00f}, 0.135f, 0.16f, 0.022f),
                        sd_round_cone(p, {0.38f, 0.09f, -0.04f}, {0.46f, 0.08f, 0.22f}, 0.115f, 0.092f), 0.025f);
    d_boot = std::min(d_boot, sd_torus_y(p, {0.38f, 0.31f, 0.00f}, 0.135f, 0.016f));
    d_boot = std::min(d_boot, sd_torus_y(p, {0.38f, 0.19f, 0.00f}, 0.135f, 0.015f));
    res = op_union(res, {smax(d_boot, -p.y, 0.009f), RUBBER});

    // Metal toe cap
    res = op_union(res, {smax(sd_ellipsoid(p, {0.47f, 0.09f, 0.23f}, {0.098f, 0.072f, 0.095f}), 0.045f - p.y, 0.010f), METAL});

    // Profiled 0.045m sole with distinct heel
    float d_sole = smax(sd_round_cone(p, {0.38f, 0.022f, -0.06f}, {0.47f, 0.022f, 0.26f}, 0.122f, 0.100f), -p.y, 0.008f);
    d_sole = smax(d_sole, p.y - 0.045f, 0.008f);
    if (p.y < 0.020f) d_sole += 0.008f * std::max(0.0f, std::sin(p.z * 75.0f));
    float d_heel = smax(sd_box(p, {0.38f, 0.030f, -0.06f}, {0.115f, 0.030f, 0.070f}, 0.012f), -p.y, 0.008f);
    res = op_union(res, {std::min(d_sole, d_heel), RUBBER});
    return res;
}

} // namespace

SculptSample sculpt_aquaplastic(UnitPart part, const Vector3 &p) {
    switch (part) {
        case UnitPart::Torso:        return sculpt_aquaplastic_torso(p);
        case UnitPart::LeftArm:      return sculpt_aquaplastic_arm(p, true);
        case UnitPart::RightArm:     return sculpt_aquaplastic_arm(p, false);
        case UnitPart::LeftForearm:  return sculpt_aquaplastic_forearm(p, true);
        case UnitPart::RightForearm: return sculpt_aquaplastic_forearm(p, false);
        case UnitPart::LeftLeg:      return sculpt_aquaplastic_leg(p, true);
        case UnitPart::RightLeg:     return sculpt_aquaplastic_leg(p, false);
    }
    return {10.0f, CLOTH};
}

const UnitShape &shape_aquaplastic() {
    static const UnitShape s = {
        2.60f,
        {0.54f, 1.92f, -0.02f}, {0.70f, 1.52f, -0.02f}, {0.62f, 1.08f, 0.13f},
        {0.20f, 1.28f,  0.00f}, {0.16f, 1.48f,  0.36f},
        {
            make_box({-0.68f, 1.06f, -0.46f}, { 0.68f, 2.68f, 0.40f}),
            make_box({-0.84f, 1.38f, -0.18f}, {-0.38f, 2.08f, 0.16f}),
            make_box({ 0.38f, 1.38f, -0.18f}, { 0.84f, 2.08f, 0.16f}),
            make_box({-0.84f, 0.96f, -0.16f}, {-0.48f, 1.66f, 0.26f}),
            make_box({ 0.48f, 0.96f, -0.16f}, { 0.84f, 1.66f, 0.26f}),
            make_box({-0.60f, -0.04f, -0.20f}, {-0.02f, 1.48f, 0.38f}),
            make_box({ 0.02f, -0.04f, -0.20f}, { 0.60f, 1.48f, 0.38f})
        },
        {0.02f, 0.28f, 0.38f}, {0.04f, 0.44f, 0.54f}, {0.05f, 0.08f, 0.11f}, {0.56f, 0.60f, 0.64f},
        {0.02f, 0.12f, 0.18f}, {0.98f, 0.84f, 0.12f},
        {0.40f, 0.30f, 0.24f}, {0.30f, 0.22f, 0.18f}, {0.04f, 0.08f, 0.12f}, {0.75f, 0.75f, 0.72f}
    };
    return s;
}

} // namespace tftd
