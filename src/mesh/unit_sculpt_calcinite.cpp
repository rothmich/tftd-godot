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

// Irregular drooping canvas folds (0.03..0.06 wide, 0.015..0.025 deep)
inline float canvas_folds(const Vector3 &p, float weight) {
    const float droop = std::sin((p.y + 0.15f * std::cos(p.x * 7.0f)) * 24.0f + std::sin(p.z * 14.0f) * 1.6f);
    const float cross = std::cos((p.x * 16.0f + p.y * 18.0f) + std::sin(p.z * 12.0f));
    return (0.014f * droop + 0.008f * cross) * weight;
}

static SculptSample sculpt_calcinite_torso(const Vector3 &p) {
    const Vector3 mp(std::abs(p.x), p.y, p.z);

    // 1. FLATTENED DIVING HELMET: wider than high, radii (0.27, 0.235, 0.25) at (0, 2.40, 0)
    const Vector3 helm_c(0.0f, 2.40f, 0.0f);
    const Vector3 helm_r(0.27f, 0.235f, 0.25f);
    const float d_helm = sd_ellipsoid(p, helm_c, helm_r);
    SculptSample res{d_helm, METAL};

    if (sd_sphere(p, helm_c, 0.36f) < res.dist + 0.05f) {
        // Wide oval window in front (0.30 wide -> half-w 0.15, 0.12 high -> half-h 0.06, rounded ends), no cross bars
        const float win_area = sd_rect2(p.x, p.y - 2.40f, 0.15f, 0.06f, 0.055f);
        const float win_cut = std::max(win_area, 0.14f - p.z);
        if (win_cut < 0.02f) {
            const float recessed = smax(d_helm, -win_cut, 0.010f);
            const float glass_d = std::max(sd_ellipsoid(p, helm_c, {0.25f, 0.215f, 0.23f}), win_cut);
            res = (glass_d < recessed) ? SculptSample{glass_d, GLASS} : SculptSample{recessed, METAL};
        }

        // Raised steel frame (0.03 thick) around the front oval window
        const float frame_area = std::max(std::abs(win_area - 0.015f) - 0.022f, 0.14f - p.z);
        res = op_smooth_union(res, {sd_laid_on(d_helm, frame_area, 0.030f, 0.010f), HARD}, 0.010f);

        // 8 big round steel rivets (radius 0.026): 4 above and 4 below the window
        for (int r = 0; r < 4; ++r) {
            const float rx = -0.135f + r * 0.090f;
            const float rz = 0.25f * std::sqrt(1.0f - (rx * rx) / (0.27f * 0.27f) - 0.18f);
            res = op_union(res, {sd_sphere(p, {rx, 2.500f, rz}, 0.024f), HARD});
            res = op_union(res, {sd_sphere(p, {rx, 2.300f, rz}, 0.024f), HARD});
        }

        // Glowing green slime (LAMP) behind the front window
        res = op_union(res, {sd_ellipsoid(p, {0.0f, 2.40f, 0.18f}, {0.11f, 0.045f, 0.05f}), LAMP});

        // Steel discs on the sides of the helmet
        res = op_union(res, {sd_ellipsoid(mp, {0.275f, 2.40f, 0.0f}, {0.030f, 0.075f, 0.075f}), HARD});
    }

    // 2. WIDE RIVETED BRASS COLLAR OVER THE SHOULDERS (HARD = copper/brass tone)
    float d_collar = sd_ellipsoid(p, {0.0f, 2.08f, 0.0f}, {0.40f, 0.12f, 0.32f});
    d_collar = smax(d_collar, 1.97f - p.y, 0.018f);
    res = op_smooth_union(res, {d_collar, METAL}, 0.030f);

    if (sd_box(mp, {0.22f, 2.04f, 0.14f}, {0.26f, 0.10f, 0.24f}, 0.0f) < res.dist + 0.05f) {
        for (int b = 0; b < 5; ++b) {
            const float ang = 0.15f + b * 0.65f;
            const Vector3 bp(0.375f * std::sin(ang), 2.035f, 0.300f * std::cos(ang));
            res = op_union(res, {sd_sphere(mp, bp, 0.022f), HARD});
        }
        // Slime drip below collar
        const float d_drip = smin(
            sd_round_cone(mp, {0.14f, 1.98f, 0.28f}, {0.14f, 1.84f, 0.29f}, 0.018f, 0.012f),
            sd_sphere(mp, {0.14f, 1.84f, 0.29f}, 0.020f),
            0.010f
        );
        res = op_smooth_union(res, {d_drip, SKIN}, 0.012f);
    }

    // 3. HEAVY CANVAS SUIT with 7 blended diagonal folds (~0.02 deep, ~0.05 wide) over chest & back
    float d_suit = sd_ellipsoid(p, {0.0f, 1.78f, 0.0f}, {0.47f, 0.33f, 0.30f});
    d_suit = smin(d_suit, sd_round_cone(mp, {0.20f, 1.96f, -0.02f}, {0.58f, 1.88f, -0.02f}, 0.17f, 0.155f), 0.060f);
    d_suit = smin(d_suit, sd_ellipsoid(p, {0.0f, 1.46f, 0.0f}, {0.39f, 0.26f, 0.27f}), 0.060f);
    d_suit = smin(d_suit, sd_ellipsoid(p, {0.0f, 1.24f, 0.0f}, {0.38f, 0.20f, 0.26f}), 0.060f);

    // Heavy cloth hanging in diagonal folds, stronger on the sides, flat under the collar
    {
        const float slope = p.y + 0.42f * p.x * (p.z > 0.0f ? 1.0f : -1.0f) + 0.030f * std::sin(p.x * 11.0f + p.z * 5.0f);
        const float wave = 0.5f + 0.5f * std::cos(slope * 6.2831853f / 0.135f);
        const float fade = clampf((1.94f - p.y) / 0.14f, 0.0f, 1.0f) * clampf((p.y - 1.12f) / 0.10f, 0.0f, 1.0f);
        d_suit = (d_suit - 0.024f * wave * wave * fade) * 0.85f;
    }
    res = op_smooth_union(res, {d_suit, CLOTH}, 0.030f);

    // 4. BELT WITH 4 SQUARE STEEL-FRAMED POUCHES at y=1.42
    res = op_smooth_union(res, {sd_laid_on(d_suit, std::abs(p.y - 1.42f) - 0.052f, 0.026f, 0.010f), RUBBER}, 0.012f);
    res = op_union(res, {sd_box(p, {0.0f, 1.42f, 0.29f}, {0.062f, 0.052f, 0.026f}, 0.010f), METAL});

    if (sd_box(p, {0.0f, 1.42f, 0.0f}, {0.46f, 0.14f, 0.38f}, 0.0f) < res.dist + 0.05f) {
        static constexpr float POUCH_POS[4][3] = {
            { 0.22f, 1.42f,  0.22f},
            {-0.22f, 1.42f,  0.22f},
            { 0.36f, 1.42f, -0.02f},
            {-0.36f, 1.42f, -0.02f}
        };
        for (int i = 0; i < 4; ++i) {
            const Vector3 pc(POUCH_POS[i][0], POUCH_POS[i][1], POUCH_POS[i][2]);
            // Square pouch body + raised steel frame rim around it
            const float d_pbody = sd_box(p, pc, {0.058f, 0.068f, 0.046f}, 0.012f);
            const bool side = i >= 2;
            const Vector3 out = side ? Vector3(pc.x > 0.0f ? 0.058f : -0.058f, 0.0f, 0.0f) : Vector3(0.0f, 0.0f, 0.046f);
            const Vector3 rim = side ? Vector3(0.014f, 0.074f, 0.052f) : Vector3(0.064f, 0.074f, 0.014f);
            const Vector3 hole = side ? Vector3(0.050f, 0.046f, 0.026f) : Vector3(0.036f, 0.046f, 0.050f);
            const float d_pframe = smax(sd_box(p, pc + out, rim, 0.008f), -sd_box(p, pc + out, hole, 0.006f), 0.006f);
            res = op_union(res, {d_pbody, RUBBER});
            res = op_union(res, {d_pframe, HARD});
        }
    }

    return res;
}

static SculptSample sculpt_calcinite_arm(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    const Vector3 sh(0.60f, 1.88f, -0.02f);
    const Vector3 el(0.82f, 1.46f, -0.02f);

    // 6+ joined baggy sleeve volumes with deep drooping folds at shoulder & elbow
    float d = sd_ellipsoid(p, sh + Vector3(-0.02f, 0.01f, 0.0f), {0.16f, 0.155f, 0.15f});
    d = smin(d, sd_round_cone(p, sh, sh.lerp(el, 0.48f), 0.155f, 0.140f), 0.045f);
    d = smin(d, sd_ellipsoid(p, sh.lerp(el, 0.55f) + Vector3(0.02f, -0.02f, 0.02f), {0.135f, 0.15f, 0.135f}), 0.04f);
    d = smin(d, sd_round_cone(p, sh.lerp(el, 0.45f), el, 0.145f, 0.132f), 0.04f);
    d = smin(d, sd_sphere(p, el, 0.132f), 0.03f);
    // Deep elbow & armpit folds
    const float el_w = std::exp(-std::pow((p.y - 1.50f) / 0.12f, 2.0f));
    d += canvas_folds(p, 0.55f + 0.75f * el_w);
    return {d, CLOTH};
}

static SculptSample sculpt_calcinite_forearm(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    const Vector3 el(0.82f, 1.46f, -0.02f);
    const Vector3 wr(0.82f, 1.14f,  0.08f);
    const Vector3 pm(0.74f, 1.02f,  0.12f);

    float d_sl = sd_sphere(p, el, 0.132f);
    d_sl = smin(d_sl, sd_round_cone(p, el, wr, 0.135f, 0.108f), 0.035f);
    d_sl = smin(d_sl, sd_ellipsoid(p, el.lerp(wr, 0.65f), {0.125f, 0.10f, 0.120f}), 0.035f); // Bunched canvas above cuff
    d_sl += canvas_folds(p, 0.70f);
    SculptSample res{d_sl, CLOTH};

    // Wrist cuff with strap & buckle
    res = op_union(res, {sd_torus_y(p, wr, 0.108f, 0.025f), RUBBER});
    res = op_union(res, {sd_box(p, wr + Vector3(0.115f, 0.0f, 0.02f), {0.022f, 0.026f, 0.026f}, 0.008f), METAL});

    // Slimy swollen 4-fingered claws + slime drips from cuff
    float d_claw = sd_ellipsoid(p, (wr + pm) * 0.5f, {0.068f, 0.078f, 0.058f});
    for (int i = 0; i < 4; ++i) {
        const float oz = (static_cast<float>(i) - 1.5f) * 0.040f;
        const Vector3 kn = pm + Vector3( 0.020f,  0.018f, oz);
        const Vector3 md = pm + Vector3(-0.026f, -0.048f, oz + 0.028f);
        const Vector3 tp = pm + Vector3(-0.068f, -0.026f, oz + 0.018f);
        d_claw = smin(d_claw, smin(sd_round_cone(p, kn, md, 0.025f, 0.021f), sd_round_cone(p, md, tp, 0.021f, 0.012f), 0.010f), 0.012f);
    }
    d_claw = smin(d_claw, sd_round_cone(p, pm + Vector3(-0.02f, 0.045f, 0.05f), pm + Vector3(-0.068f, 0.0f, 0.082f), 0.024f, 0.014f), 0.012f);
    // Slime drip hanging from wrist cuff
    const float d_drip = smin(
        sd_round_cone(p, wr + Vector3(0.05f, -0.02f, 0.04f), wr + Vector3(0.05f, -0.14f, 0.04f), 0.018f, 0.012f),
        sd_sphere(p, wr + Vector3(0.05f, -0.14f, 0.04f), 0.020f),
        0.009f
    );
    res = op_smooth_union(res, {smin(d_claw, d_drip, 0.012f), SKIN}, 0.012f);
    return res;
}

static SculptSample sculpt_calcinite_leg(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    const Vector3 hip(0.26f, 1.30f,  0.00f);
    const Vector3 kn(0.40f,  0.74f,  0.04f);
    const Vector3 an(0.46f,  0.28f, -0.02f);

    // 7 baggy canvas leg volumes with deep knee folds & knee patch
    float d = sd_sphere(p, hip, 0.195f);
    d = smin(d, sd_round_cone(p, hip, kn, 0.205f, 0.165f), 0.05f);
    d = smin(d, sd_ellipsoid(p, hip.lerp(kn, 0.55f), {0.185f, 0.20f, 0.180f}), 0.045f);
    d = smin(d, sd_round_cone(p, kn, an, 0.170f, 0.145f), 0.045f);
    d = smin(d, sd_ellipsoid(p, kn.lerp(an, 0.65f), {0.160f, 0.14f, 0.155f}), 0.04f); // Bunched over boot top
    const float knee_w = std::exp(-std::pow((p.y - 0.74f) / 0.14f, 2.0f));
    d += canvas_folds(p, 0.50f + 0.80f * knee_w);
    // Canvas knee patch
    const float kpatch = std::max(sd_rect2(p.x - kn.x, p.y - kn.y, 0.095f, 0.105f, 0.022f), 0.08f - p.z);
    d = smin(d, sd_laid_on(d, kpatch, 0.014f, 0.009f), 0.010f);
    SculptSample res{d, CLOTH};

    // Lead-soled boot: leather upper, rounded brass toe cap, ankle strap with buckle, thick lead sole & heel
    float d_boot = sd_cylinder_y(p, {0.46f, 0.20f, -0.01f}, 0.148f, 0.16f, 0.025f);
    d_boot = smin(d_boot, sd_round_cone(p, {0.46f, 0.11f, -0.05f}, {0.50f, 0.10f, 0.20f}, 0.132f, 0.112f), 0.028f);
    d_boot = smin(d_boot, sd_torus_y(p, {0.46f, 0.26f, -0.01f}, 0.148f, 0.018f), 0.010f); // Ankle strap
    res = op_union(res, {smax(d_boot, -p.y, 0.010f), RUBBER});

    // Brass strap buckle & rounded toe cap
    res = op_union(res, {sd_box(p, {0.615f, 0.26f, 0.01f}, {0.022f, 0.026f, 0.028f}, 0.008f), METAL});
    const float d_toe = smax(sd_ellipsoid(p, {0.51f, 0.11f, 0.22f}, {0.118f, 0.085f, 0.115f}), 0.055f - p.y, 0.012f);
    res = op_union(res, {d_toe, METAL});

    // Thick lead sole (0.055m) with distinct heel block
    float d_sole = smax(sd_round_cone(p, {0.46f, 0.028f, -0.09f}, {0.51f, 0.028f, 0.28f}, 0.142f, 0.122f), -p.y, 0.008f);
    d_sole = smax(d_sole, p.y - 0.055f, 0.009f);
    float d_heel = smax(sd_box(p, {0.46f, 0.035f, -0.08f}, {0.135f, 0.035f, 0.085f}, 0.014f), -p.y, 0.008f);
    res = op_union(res, {std::min(d_sole, d_heel), HARD});
    return res;
}

} // namespace

SculptSample sculpt_calcinite(UnitPart part, const Vector3 &p) {
    switch (part) {
        case UnitPart::Torso:        return sculpt_calcinite_torso(p);
        case UnitPart::LeftArm:      return sculpt_calcinite_arm(p, true);
        case UnitPart::RightArm:     return sculpt_calcinite_arm(p, false);
        case UnitPart::LeftForearm:  return sculpt_calcinite_forearm(p, true);
        case UnitPart::RightForearm: return sculpt_calcinite_forearm(p, false);
        case UnitPart::LeftLeg:      return sculpt_calcinite_leg(p, true);
        case UnitPart::RightLeg:     return sculpt_calcinite_leg(p, false);
    }
    return {10.0f, CLOTH};
}

const UnitShape &shape_calcinite() {
    static const UnitShape s = {
        2.75f,
        {0.60f, 1.88f, -0.02f}, {0.82f, 1.46f, -0.02f}, {0.74f, 1.02f, 0.12f},
        {0.26f, 1.30f,  0.00f}, {0.18f, 1.54f,  0.38f},
        {
            make_box({-0.68f, 1.12f, -0.46f}, { 0.68f, 2.84f, 0.42f}),
            make_box({-0.98f, 1.30f, -0.20f}, {-0.42f, 2.06f, 0.18f}),
            make_box({ 0.42f, 1.30f, -0.20f}, { 0.98f, 2.06f, 0.18f}),
            make_box({-0.98f, 0.90f, -0.18f}, {-0.58f, 1.62f, 0.26f}),
            make_box({ 0.58f, 0.90f, -0.18f}, { 0.98f, 1.62f, 0.26f}),
            make_box({-0.68f, -0.04f, -0.22f}, {-0.04f, 1.52f, 0.40f}),
            make_box({ 0.04f, -0.04f, -0.22f}, { 0.68f, 1.52f, 0.40f})
        },
        {0.24f, 0.28f, 0.14f}, {0.36f, 0.34f, 0.32f}, {0.32f, 0.18f, 0.08f}, {0.62f, 0.34f, 0.12f},
        {0.08f, 0.48f, 0.52f}, {0.18f, 0.85f, 0.35f},
        {0.22f, 0.58f, 0.26f}, {0.12f, 0.34f, 0.16f}, {0.06f, 0.16f, 0.10f}, {0.72f, 0.66f, 0.48f}
    };
    return s;
}

} // namespace tftd
