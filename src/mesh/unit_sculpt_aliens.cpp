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

// Helper: 4 curled fingers + thumb (~0.04m thick) for rifle-holding hands
static float sd_curled_hand(const Vector3 &p, const Vector3 &wrist, const Vector3 &palm, bool three_finger) {
    float d = sd_ellipsoid(p, (wrist + palm) * 0.5f, {0.055f, 0.065f, 0.048f});
    const int n = three_finger ? 3 : 4;
    for (int i = 0; i < n; ++i) {
        const float off_z = (static_cast<float>(i) - 0.5f * (n - 1)) * 0.036f;
        const Vector3 kn = palm + Vector3(0.02f,  0.02f, off_z);
        const Vector3 md = palm + Vector3(-0.02f, -0.04f, off_z + 0.025f);
        const Vector3 tp = palm + Vector3(-0.06f, -0.02f, off_z + 0.015f);
        float df = smin(sd_capsule(p, kn, md, 0.021f), sd_capsule(p, md, tp, 0.019f), 0.008f);
        d = smin(d, df, 0.010f);
    }
    const Vector3 th0 = palm + Vector3(-0.02f, 0.04f, 0.045f);
    const Vector3 th1 = palm + Vector3(-0.06f, 0.00f, 0.075f);
    d = smin(d, sd_capsule(p, th0, th1, 0.021f), 0.010f);
    return d;
}

// ============================================================================
// 1. GILLMAN (2.55 m tall)
// ============================================================================

static SculptSample gillman_body_base(const Vector3 &p, bool is_deepone) {
    const Vector3 mp(std::abs(p.x), p.y, p.z);
    // Ape-like fish man: shoulders 0.57 at y=1.8, waist 0.31 at y=1.5, hips 0.40 at y=1.2
    float d = sd_ellipsoid(p, {0.0f, 1.82f, 0.06f}, {0.50f, 0.36f, 0.28f});
    d = smin(d, sd_ellipsoid(p, {0.0f, 1.50f, 0.04f}, {0.31f, 0.24f, 0.24f}), 0.07f);
    d = smin(d, sd_ellipsoid(p, {0.0f, 1.22f, 0.02f}, {0.39f, 0.22f, 0.25f}), 0.06f);
    // Broad hunch & shoulder muscles
    d = smin(d, sd_ellipsoid(mp, {0.42f, 1.84f, 0.02f}, {0.19f, 0.17f, 0.20f}), 0.06f);
    d = smin(d, sd_ellipsoid(mp, {0.21f, 1.82f, 0.22f}, {0.20f, 0.13f, 0.13f}), 0.04f); // Pecs
    d = smin(d, sd_ellipsoid(mp, {0.24f, 1.86f, -0.14f}, {0.22f, 0.20f, 0.14f}), 0.05f); // Lats
    // Ribs
    for (int r = 0; r < 3; ++r) {
        const float ry = 1.62f - r * 0.07f;
        d = smin(d, sd_capsule(mp, {0.08f, ry, 0.22f}, {0.30f, ry - 0.02f, 0.05f}, 0.028f), 0.02f);
    }

    SculptSample res{d, SKIN};

    // Gill slits on neck/chest sides
    for (int g = 0; g < 3; ++g) {
        const float gy = 2.04f - g * 0.055f;
        const float dg = sd_capsule(mp, {0.34f, gy, 0.14f}, {0.38f, gy - 0.02f, 0.02f}, 0.013f);
        res = op_subtract(res, dg, DARKSKIN, 0.005f);
    }

    if (!is_deepone) {
        // Domed head 0.31 at y=2.4 growing to 0.40 at y=2.2 without any neck
        float dh = sd_ellipsoid(p, {0.0f, 2.38f, 0.08f}, {0.31f, 0.22f, 0.30f});
        dh = smin(dh, sd_ellipsoid(p, {0.0f, 2.20f, 0.10f}, {0.40f, 0.24f, 0.30f}), 0.06f);
        res = op_smooth_union(res, {dh, SKIN}, 0.07f);

        // Dark mask band between the two big round eyes
        const float mask_area = sd_rect2(p.x, p.y - 2.30f, 0.25f, 0.07f, 0.04f);
        const float d_mask = sd_laid_on(res.dist, std::max(mask_area, 0.15f - p.z), 0.012f, 0.008f);
        res = op_union(res, {d_mask, DARKSKIN});

        // Two big black round eyes
        res = op_union(res, {sd_sphere(mp, {0.16f, 2.31f, 0.34f}, 0.068f), GLASS});

        // Wide dark mouth with pale teeth
        const float d_mouth = sd_ellipsoid(p, {0.0f, 2.13f, 0.37f}, {0.22f, 0.048f, 0.06f});
        res = op_subtract(res, d_mouth, DARKSKIN, 0.008f);
        for (int t = -3; t <= 3; ++t) {
            const float tx = t * 0.048f;
            res = op_union(res, {sd_round_cone(p, {tx, 2.165f, 0.37f}, {tx, 2.125f, 0.38f}, 0.013f, 0.004f), CLAW});
        }
    }
    return res;
}

static SculptSample gillman_arm_common(const Vector3 &p_in, bool is_left, bool forearm, bool is_deepone) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    const float y_off = is_deepone ? -0.15f : 0.0f;
    const Vector3 sh(0.55f, 1.80f + y_off, 0.02f);
    const Vector3 el(0.76f, 1.38f + y_off, 0.00f);
    const Vector3 wr(0.76f, 1.06f + y_off, 0.10f);
    const Vector3 pm(0.68f, 0.95f + y_off, 0.14f);

    if (!forearm) {
        float d = sd_sphere(p, sh, 0.14f);
        d = smin(d, sd_round_cone(p, sh, el, 0.145f, 0.115f), 0.04f);
        d = smin(d, sd_ellipsoid(p, (sh + el) * 0.5f + Vector3(0.03f, 0.02f, 0.04f), {0.09f, 0.13f, 0.09f}), 0.03f); // Bicep
        d = smin(d, sd_sphere(p, el, 0.11f), 0.03f);
        return {d, SKIN};
    }

    float d = sd_sphere(p, el, 0.11f);
    d = smin(d, sd_round_cone(p, el, wr, 0.115f, 0.088f), 0.03f);
    d = smin(d, sd_curled_hand(p, wr, pm, false), 0.02f);
    SculptSample res{d, SKIN};

    // Webbed membrane + pale claws on fingertips
    const float d_web = sd_ellipsoid(p, pm + Vector3(-0.02f, -0.02f, 0.02f), {0.02f, 0.05f, 0.07f});
    res = op_smooth_union(res, {d_web, DARKSKIN}, 0.01f);
    for (int i = 0; i < 4; ++i) {
        const float off_z = (static_cast<float>(i) - 1.5f) * 0.036f;
        const Vector3 c0 = pm + Vector3(-0.055f, -0.02f, off_z + 0.015f);
        const Vector3 c1 = c0 + Vector3(-0.04f, -0.02f, 0.01f);
        res = op_union(res, {sd_round_cone(p, c0, c1, 0.014f, 0.004f), CLAW});
    }
    return res;
}

static SculptSample gillman_leg_common(const Vector3 &p_in, bool is_left, bool is_deepone) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    const float y_off = is_deepone ? -0.10f : 0.0f;
    const Vector3 hip(0.24f, 1.20f + y_off, 0.02f);
    const Vector3 kn(0.35f,  0.66f + y_off * 0.5f, 0.08f);
    const Vector3 an(0.38f,  0.22f, -0.04f);
    const Vector3 ball(0.48f, 0.05f, 0.16f);

    float d = sd_sphere(p, hip, 0.17f);
    d = smin(d, sd_round_cone(p, hip, kn, 0.175f, 0.135f), 0.04f);
    d = smin(d, sd_round_cone(p, kn, an, 0.135f, 0.105f), 0.035f);
    d = smin(d, sd_round_cone(p, an, ball, 0.095f, 0.085f), 0.025f);
    d = std::max(d, -p.y);
    SculptSample res{d, SKIN};

    // Webbed foot with 3 toes reaching x=0.31..0.75 + pale claws
    static constexpr float TOES[3][2] = { {0.34f, 0.30f}, {0.53f, 0.34f}, {0.72f, 0.28f} };
    for (int t = 0; t < 3; ++t) {
        const Vector3 mid(mixf(ball.x, TOES[t][0], 0.72f), 0.04f, mixf(ball.z, TOES[t][1], 0.72f));
        const Vector3 tip(TOES[t][0], 0.022f, TOES[t][1]);
        res = op_smooth_union(res, {std::max(sd_round_cone(p, ball, mid, 0.042f, 0.028f), -p.y), SKIN}, 0.015f);
        res = op_union(res, {std::max(sd_round_cone(p, mid, tip, 0.024f, 0.006f), -p.y), CLAW});
    }
    const float d_web = std::max(sd_ellipsoid(p, {0.52f, 0.02f, 0.21f}, {0.19f, 0.018f, 0.10f}), -p.y);
    res = op_smooth_union(res, {d_web, DARKSKIN}, 0.012f);
    return res;
}

} // namespace

SculptSample sculpt_gillman(UnitPart part, const Vector3 &p) {
    switch (part) {
        case UnitPart::Torso:        return gillman_body_base(p, false);
        case UnitPart::LeftArm:      return gillman_arm_common(p, true,  false, false);
        case UnitPart::RightArm:     return gillman_arm_common(p, false, false, false);
        case UnitPart::LeftForearm:  return gillman_arm_common(p, true,  true,  false);
        case UnitPart::RightForearm: return gillman_arm_common(p, false, true,  false);
        case UnitPart::LeftLeg:      return gillman_leg_common(p, true,  false);
        case UnitPart::RightLeg:     return gillman_leg_common(p, false, false);
    }
    return {10.0f, SKIN};
}

const UnitShape &shape_gillman() {
    static const UnitShape s = {
        2.55f,
        {0.55f, 1.80f, 0.02f}, {0.76f, 1.38f, 0.00f}, {0.68f, 0.95f, 0.14f},
        {0.24f, 1.20f, 0.02f}, {0.16f, 1.48f, 0.38f},
        {
            make_box({-0.64f, 0.98f, -0.32f}, { 0.64f, 2.64f, 0.46f}),
            make_box({-0.92f, 1.24f, -0.18f}, {-0.38f, 1.98f, 0.20f}),
            make_box({ 0.38f, 1.24f, -0.18f}, { 0.92f, 1.98f, 0.20f}),
            make_box({-0.92f, 0.84f, -0.16f}, {-0.52f, 1.52f, 0.28f}),
            make_box({ 0.52f, 0.84f, -0.16f}, { 0.92f, 1.52f, 0.28f}),
            make_box({-0.78f, -0.04f, -0.18f}, {-0.04f, 1.40f, 0.40f}),
            make_box({ 0.04f, -0.04f, -0.18f}, { 0.78f, 1.40f, 0.40f})
        },
        {0.18f, 0.24f, 0.12f}, {0.20f, 0.30f, 0.14f}, {0.06f, 0.10f, 0.14f}, {0.35f, 0.40f, 0.42f},
        {0.01f, 0.01f, 0.02f}, {0.90f, 0.45f, 0.05f},
        {0.42f, 0.62f, 0.22f}, {0.12f, 0.28f, 0.10f}, {0.04f, 0.12f, 0.24f}, {0.82f, 0.80f, 0.62f}
    };
    return s;
}

// ============================================================================
// 2. DEEPONE (2.25 m tall)
// ============================================================================

SculptSample sculpt_deepone(UnitPart part, const Vector3 &p_in) {
    if (part == UnitPart::Torso) {
        const Vector3 &p = p_in;
        const Vector3 mp(std::abs(p.x), p.y, p.z);

        // Same hunched ape-like body as Gillman, shifted down 0.15m
        SculptSample res = gillman_body_base(p + Vector3(0.0f, 0.15f, 0.0f), true);

        // Extra anatomical detail: visible ribs, shoulder blades, spine bumps
        float d_anat = res.dist;
        for (int r = 0; r < 4; ++r) {
            const float ry = 1.54f - r * 0.068f;
            d_anat = smin(d_anat, sd_capsule(mp, {0.06f, ry, 0.22f}, {0.31f, ry - 0.025f, 0.04f}, 0.025f), 0.018f);
        }
        d_anat = smin(d_anat, sd_ellipsoid(mp, {0.20f, 1.78f, -0.18f}, {0.13f, 0.16f, 0.065f}), 0.03f);
        for (int s = 0; s < 6; ++s) {
            const float sy = 1.82f - s * 0.11f;
            const float sz = -0.22f + std::abs(s - 2) * 0.012f;
            d_anat = smin(d_anat, sd_sphere(p, {0.0f, sy, sz}, 0.036f), 0.018f);
        }
        res.dist = d_anat;

        // Hunched dome 0.22 wide sunk between the shoulders
        const float d_head = sd_ellipsoid(p, {0.0f, 2.02f, 0.16f}, {0.22f, 0.20f, 0.23f});
        res = op_smooth_union(res, {d_head, SKIN}, 0.06f);

        // One large folded brain strictly symmetric around x = 0 (uses mp.x)
        float d_brain = sd_ellipsoid(p, {0.0f, 2.08f, -0.02f}, {0.20f, 0.145f, 0.165f});
        const float gyri = std::sin(mp.x * 38.0f + std::sin(p.y * 28.0f) * 1.6f) *
                           std::cos(p.y * 34.0f + std::sin(p.z * 26.0f) * 1.5f);
        const float fissure = std::exp(-(mp.x * mp.x) / 0.00045f) * 0.014f;
        d_brain += 0.010f * gyri + fissure;
        res = op_smooth_union(res, {d_brain, HARD}, 0.015f);

        // Small orange glowing eyes in sunken sockets
        res = op_subtract(res, sd_ellipsoid(mp, {0.095f, 2.04f, 0.36f}, {0.052f, 0.038f, 0.045f}), DARKSKIN, 0.008f);
        res = op_union(res, {sd_sphere(mp, {0.095f, 2.04f, 0.368f}, 0.034f), LAMP});

        // S-curved tentacles of varied length with curled tips
        static constexpr float TENT[4][4] = {
            // root_x, root_z, end_y, sway
            {0.035f, 0.37f, 1.38f, 0.065f},
            {0.095f, 0.35f, 1.44f, 0.075f},
            {0.150f, 0.31f, 1.50f, 0.070f},
            {0.195f, 0.25f, 1.58f, 0.060f}
        };
        for (int i = 0; i < 4; ++i) {
            const float rx = TENT[i][0], rz = TENT[i][1], ey = TENT[i][2], sw = TENT[i][3];
            const float dir = (i % 2 == 0) ? 1.0f : -1.0f;
            const Vector3 p0(rx,                     1.92f,                 rz);
            const Vector3 p1(rx + sw * 0.85f * dir,  mixf(1.92f, ey, 0.28f), rz + 0.075f);
            const Vector3 p2(rx - sw * 0.45f * dir,  mixf(1.92f, ey, 0.60f), rz + 0.015f);
            const Vector3 p3(rx + sw * 0.70f * dir,  mixf(1.92f, ey, 0.88f), rz + 0.055f);
            const Vector3 p4(rx + sw * 0.25f * dir,  ey + 0.035f,           rz - 0.015f); // Curled tip
            float dt = sd_round_cone(mp, p0, p1, 0.032f, 0.025f);
            dt = smin(dt, sd_round_cone(mp, p1, p2, 0.025f, 0.019f), 0.016f);
            dt = smin(dt, sd_round_cone(mp, p2, p3, 0.019f, 0.013f), 0.014f);
            dt = smin(dt, sd_round_cone(mp, p3, p4, 0.013f, 0.006f), 0.012f);
            res = op_smooth_union(res, {dt, HARD}, 0.012f);
        }
        return res;
    }

    const bool is_left = (part == UnitPart::LeftArm || part == UnitPart::LeftForearm || part == UnitPart::LeftLeg);
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);

    if (part == UnitPart::LeftArm || part == UnitPart::RightArm) {
        SculptSample res = gillman_arm_common(p_in, is_left, false, true);
        const Vector3 sh(0.55f, 1.65f, 0.02f);
        const Vector3 el(0.76f, 1.23f, 0.00f);
        res.dist = smin(res.dist, sd_capsule(p, sh + Vector3(0.05f, -0.04f, 0.05f), el + Vector3(0.03f, 0.04f, 0.04f), 0.028f), 0.015f);
        return res;
    }
    if (part == UnitPart::LeftForearm || part == UnitPart::RightForearm) {
        SculptSample res = gillman_arm_common(p_in, is_left, true, true);
        const Vector3 el(0.76f, 1.23f, 0.00f);
        const Vector3 wr(0.76f, 0.91f, 0.10f);
        res.dist = smin(res.dist, sd_capsule(p, el + Vector3(0.04f, -0.02f, 0.03f), wr + Vector3(0.02f, 0.02f, 0.02f), 0.022f), 0.012f);
        return res;
    }
    if (part == UnitPart::LeftLeg || part == UnitPart::RightLeg) {
        return gillman_leg_common(p_in, is_left, true);
    }
    return {10.0f, SKIN};
}

const UnitShape &shape_deepone() {
    static const UnitShape s = {
        2.25f,
        {0.55f, 1.65f, 0.02f}, {0.76f, 1.23f, 0.00f}, {0.68f, 0.80f, 0.14f},
        {0.24f, 1.10f, 0.02f}, {0.16f, 1.35f, 0.38f},
        {
            make_box({-0.64f, 0.86f, -0.32f}, { 0.64f, 2.30f, 0.48f}),
            make_box({-0.92f, 1.08f, -0.18f}, {-0.38f, 1.84f, 0.20f}),
            make_box({ 0.38f, 1.08f, -0.18f}, { 0.92f, 1.84f, 0.20f}),
            make_box({-0.92f, 0.68f, -0.16f}, {-0.52f, 1.38f, 0.28f}),
            make_box({ 0.52f, 0.68f, -0.16f}, { 0.92f, 1.38f, 0.28f}),
            make_box({-0.78f, -0.04f, -0.18f}, {-0.04f, 1.30f, 0.40f}),
            make_box({ 0.04f, -0.04f, -0.18f}, { 0.78f, 1.30f, 0.40f})
        },
        {0.34f, 0.40f, 0.38f}, {0.76f, 0.30f, 0.42f}, {0.12f, 0.24f, 0.26f}, {0.38f, 0.42f, 0.44f},
        {0.02f, 0.04f, 0.05f}, {0.98f, 0.42f, 0.04f},
        {0.42f, 0.50f, 0.47f}, {0.14f, 0.27f, 0.28f}, {0.08f, 0.22f, 0.24f}, {0.78f, 0.76f, 0.64f}
    };
    return s;
}

// ============================================================================
// 3. TASOTH (2.65 m tall)
// ============================================================================

SculptSample sculpt_tasoth(UnitPart part, const Vector3 &p_in) {
    if (part == UnitPart::Torso) {
        const Vector3 &p = p_in;
        const Vector3 mp(std::abs(p.x), p.y, p.z);

        // Lean reptilian body: shoulders 0.49, waist 0.31
        float d = sd_ellipsoid(p, {0.0f, 1.72f, 0.02f}, {0.42f, 0.30f, 0.24f});
        d = smin(d, sd_ellipsoid(p, {0.0f, 1.40f, 0.00f}, {0.30f, 0.22f, 0.20f}), 0.06f);
        d = smin(d, sd_ellipsoid(p, {0.0f, 1.14f, -0.02f}, {0.32f, 0.18f, 0.22f}), 0.05f);
        d = smin(d, sd_ellipsoid(mp, {0.18f, 1.76f, 0.16f}, {0.18f, 0.12f, 0.11f}), 0.04f);
        d = smin(d, sd_round_cone(p, {0.0f, 1.92f, -0.02f}, {0.0f, 2.18f, 0.08f}, 0.18f, 0.155f), 0.05f);

        // Skull + long flat crocodile upper snout to z=0.75 + separate lower jaw
        d = smin(d, sd_ellipsoid(p, {0.0f, 2.22f, 0.10f}, {0.20f, 0.18f, 0.25f}), 0.05f);
        Vector3 p_uj(p.x, (p.y - 2.06f) * 1.65f + 2.06f, p.z);
        float d_upper = sd_round_cone(p_uj, {0.0f, 2.07f, 0.18f}, {0.0f, 2.04f, 0.74f}, 0.165f, 0.085f) / 1.65f;
        d_upper = smax(d_upper, 2.005f - p.y, 0.012f);
        Vector3 p_lj(p.x, (p.y - 1.96f) * 1.75f + 1.96f, p.z);
        float d_lower = sd_round_cone(p_lj, {0.0f, 1.97f, 0.16f}, {0.0f, 1.95f, 0.70f}, 0.145f, 0.072f) / 1.75f;
        d_lower = smax(d_lower, p.y - 1.990f, 0.010f);
        d = smin(d, std::min(d_upper, d_lower), 0.035f);

        d = smin(d, sd_capsule(mp, {0.06f, 2.24f, 0.25f}, {0.185f, 2.22f, 0.17f}, 0.036f), 0.015f);
        d = smin(d, sd_sphere(mp, {0.038f, 2.075f, 0.70f}, 0.022f), 0.008f);

        // Long tail curving down along centre line (0,1.08,-0.16) -> (0,0.65,-0.48) -> (0,0.22,-0.78) -> (0,0.06,-1.00)
        const Vector3 t0(0.0f, 1.08f, -0.16f);
        const Vector3 t1(0.0f, 0.65f, -0.48f);
        const Vector3 t2(0.0f, 0.22f, -0.78f);
        const Vector3 t3(0.0f, 0.06f, -1.00f);
        float d_tail = sd_round_cone(p, t0, t1, 0.16f, 0.11f);
        d_tail = smin(d_tail, sd_round_cone(p, t1, t2, 0.11f, 0.065f), 0.05f);
        d_tail = smin(d_tail, sd_round_cone(p, t2, t3, 0.065f, 0.022f), 0.04f);
        d = smin(d, std::max(d_tail, -p.y), 0.06f);

        SculptSample res{d, SKIN};

        // Mouth line & nostril holes
        res = op_subtract(res, sd_capsule(mp, {0.14f, 1.998f, 0.22f}, {0.065f, 1.995f, 0.71f}, 0.014f), DARKSKIN, 0.005f);
        res = op_subtract(res, sd_sphere(mp, {0.038f, 2.085f, 0.715f}, 0.013f), DARKSKIN, 0.003f);

        // Subtle overlapping belly scales (<= 0.006m high, full belly width, curved lower edges)
        for (int s = 0; s < 6; ++s) {
            const float sy = 1.66f - s * 0.092f;
            const float half_w = 0.29f - std::abs(s - 2.0f) * 0.012f;
            const float curve_y = p.y - (sy - 0.22f * p.x * p.x);
            const float area = sd_rect2(p.x, curve_y, half_w, 0.038f, 0.022f);
            res = op_union(res, {sd_laid_on(d, std::max(area, 0.06f - p.z), 0.0055f, 0.004f), DARKSKIN});
        }

        // Black eyes + teeth
        res = op_union(res, {sd_sphere(mp, {0.15f, 2.18f, 0.23f}, 0.042f), GLASS});
        for (int t = 0; t < 5; ++t) {
            const float tz = 0.30f + t * 0.090f;
            const float tx = 0.115f - t * 0.013f;
            res = op_union(res, {sd_round_cone(mp, {tx, 2.012f, tz}, {tx, 1.975f, tz}, 0.011f, 0.003f), CLAW});
        }

        // Continuous thin orange spiny crest: head, neck, back, and full tail centre line
        // Tail crest outer edge sits 0.06..0.10 beyond the tail surface so it never breaks into slivers.
        // Entry: {base_z, base_y, tip_z, tip_y}
        static constexpr float FIN[16][4] = {
            { 0.14f, 2.22f,  0.24f, 2.30f}, // 0: forehead
            { 0.05f, 2.28f,  0.10f, 2.52f}, // 1
            {-0.05f, 2.28f, -0.05f, 2.62f}, // 2: crown peak
            {-0.15f, 2.24f, -0.24f, 2.58f}, // 3
            {-0.22f, 2.18f, -0.44f, 2.48f}, // 4
            {-0.20f, 2.10f, -0.60f, 2.35f}, // 5: rear crest tip
            {-0.16f, 1.98f, -0.46f, 2.12f}, // 6: nape
            {-0.18f, 1.82f, -0.40f, 1.88f}, // 7: upper back
            {-0.18f, 1.64f, -0.36f, 1.66f}, // 8
            {-0.17f, 1.46f, -0.33f, 1.46f}, // 9
            {-0.16f, 1.28f, -0.30f, 1.30f}, // 10: lower back
            {-0.16f, 1.08f, -0.36f, 1.22f}, // 11: tail root (t0 + 0.10 past r=0.16)
            {-0.32f, 0.86f, -0.48f, 1.02f}, // 12: mid t0..t1
            {-0.48f, 0.65f, -0.62f, 0.80f}, // 13: t1 + 0.09 past r=0.11
            {-0.78f, 0.22f, -0.88f, 0.36f}, // 14: t2 + 0.08 past r=0.065
            {-1.00f, 0.06f, -1.04f, 0.15f}  // 15: t3 + 0.06 past r=0.022
        };
        float d_fin = 10.0f;
        for (int i = 0; i < 16; ++i) {
            const Vector3 base(0.0f, FIN[i][1], FIN[i][0]);
            const Vector3 tip(0.0f, FIN[i][3], FIN[i][2]);
            d_fin = smin(d_fin, sd_round_cone(p, base, tip, 0.024f, 0.008f), 0.012f);

            if (i + 1 < 16) {
                const Vector3 base_n(0.0f, FIN[i + 1][1], FIN[i + 1][0]);
                const Vector3 tip_n(0.0f, FIN[i + 1][3], FIN[i + 1][2]);
                // Continuous spine-to-spine web ribbon (x half-width 0.015)
                const Vector3 mid_b = (base + base_n) * 0.5f;
                const Vector3 mid_t = (tip + tip_n) * 0.5f;
                const Vector3 web_edge = mid_b + (mid_t - mid_b) * 0.82f;
                const float web_r = (i >= 11) ? 0.016f : 0.014f;
                // Bridge along base, mid, and outer-web lines so tail fin stays completely solid
                float d_web = sd_capsule(p, base, base_n, web_r);
                d_web = smin(d_web, sd_capsule(p, mid_b, web_edge, web_r), 0.012f);
                d_web = smin(d_web, sd_capsule(p, base + (tip - base) * 0.72f, base_n + (tip_n - base_n) * 0.72f, web_r), 0.012f);
                d_fin = smin(d_fin, d_web, 0.010f);
            }
        }
        d_fin += 0.003f * creases(p, 32.0f);
        res = op_smooth_union(res, {d_fin, HARD}, 0.018f);
        return res;
    }

    const bool is_left = (part == UnitPart::LeftArm || part == UnitPart::LeftForearm || part == UnitPart::LeftLeg);
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);

    if (part == UnitPart::LeftArm || part == UnitPart::RightArm) {
        const Vector3 sh(0.47f, 1.76f, 0.02f);
        const Vector3 el(0.68f, 1.38f, 0.00f);
        float d = sd_sphere(p, sh, 0.115f);
        d = smin(d, sd_round_cone(p, sh, el, 0.11f, 0.088f), 0.035f);
        d = smin(d, sd_sphere(p, el, 0.088f), 0.025f);
        return {d, SKIN};
    }
    if (part == UnitPart::LeftForearm || part == UnitPart::RightForearm) {
        const Vector3 el(0.68f, 1.38f, 0.00f);
        const Vector3 wr(0.69f, 1.12f, 0.09f);
        const Vector3 pm(0.62f, 1.02f, 0.13f);
        float d = sd_sphere(p, el, 0.088f);
        d = smin(d, sd_round_cone(p, el, wr, 0.088f, 0.068f), 0.025f);
        d = smin(d, sd_curled_hand(p, wr, pm, true), 0.015f);
        SculptSample res{d, SKIN};
        for (int i = 0; i < 3; ++i) {
            const float oz = (i - 1) * 0.036f;
            const Vector3 c0 = pm + Vector3(-0.05f, -0.02f, oz + 0.015f);
            res = op_union(res, {sd_round_cone(p, c0, c0 + Vector3(-0.045f, -0.02f, 0.01f), 0.013f, 0.003f), CLAW});
        }
        return res;
    }

    const Vector3 hip(0.22f, 1.14f, 0.00f);
    const Vector3 kn(0.32f,  0.64f, 0.08f);
    const Vector3 an(0.34f,  0.22f, -0.06f);
    const Vector3 ball(0.44f, 0.05f, 0.16f);
    float d = sd_sphere(p, hip, 0.145f);
    d = smin(d, sd_round_cone(p, hip, kn, 0.15f, 0.11f), 0.04f);
    d = smin(d, sd_round_cone(p, kn, an, 0.11f, 0.085f), 0.03f);
    d = smin(d, sd_round_cone(p, an, ball, 0.08f, 0.075f), 0.025f);
    SculptSample res{std::max(d, -p.y), SKIN};
    static constexpr float TTOES[3][2] = { {0.32f, 0.30f}, {0.52f, 0.35f}, {0.72f, 0.28f} };
    for (int t = 0; t < 3; ++t) {
        const Vector3 mid(mixf(ball.x, TTOES[t][0], 0.7f), 0.035f, mixf(ball.z, TTOES[t][1], 0.7f));
        const Vector3 tip(TTOES[t][0], 0.02f, TTOES[t][1]);
        res = op_smooth_union(res, {std::max(sd_round_cone(p, ball, mid, 0.036f, 0.022f), -p.y), SKIN}, 0.012f);
        res = op_union(res, {std::max(sd_round_cone(p, mid, tip, 0.022f, 0.005f), -p.y), CLAW});
    }
    return res;
}

const UnitShape &shape_tasoth() {
    static const UnitShape s = {
        2.65f,
        {0.47f, 1.76f, 0.02f}, {0.68f, 1.38f, 0.00f}, {0.62f, 1.02f, 0.13f},
        {0.22f, 1.14f, 0.00f}, {0.16f, 1.42f, 0.36f},
        {
            make_box({-0.52f, 0.00f, -1.10f}, { 0.52f, 2.74f, 0.80f}),
            make_box({-0.82f, 1.26f, -0.16f}, {-0.34f, 1.92f, 0.18f}),
            make_box({ 0.34f, 1.26f, -0.16f}, { 0.82f, 1.92f, 0.18f}),
            make_box({-0.80f, 0.90f, -0.14f}, {-0.46f, 1.50f, 0.26f}),
            make_box({ 0.46f, 0.90f, -0.14f}, { 0.80f, 1.50f, 0.26f}),
            make_box({-0.78f, -0.04f, -0.18f}, {-0.04f, 1.32f, 0.40f}),
            make_box({ 0.04f, -0.04f, -0.18f}, { 0.78f, 1.32f, 0.40f})
        },
        {0.24f, 0.30f, 0.12f}, {0.92f, 0.34f, 0.04f}, {0.10f, 0.16f, 0.08f}, {0.38f, 0.40f, 0.36f},
        {0.01f, 0.01f, 0.02f}, {0.95f, 0.45f, 0.05f},
        // darkskin is now a slightly lighter/warmer belly scale tone instead of dark green
        {0.46f, 0.54f, 0.16f}, {0.14f, 0.28f, 0.08f}, {0.56f, 0.60f, 0.28f}, {0.84f, 0.82f, 0.64f}
    };
    return s;
}

// ============================================================================
// 4. LOBSTERMAN (2.65 m tall)
// ============================================================================

SculptSample sculpt_lobsterman(UnitPart part, const Vector3 &p_in) {
    if (part == UnitPart::Torso) {
        const Vector3 &p = p_in;
        const Vector3 mp(std::abs(p.x), p.y, p.z);

        // 1. Back shell: 6 overlapping curved plates with raised rims, small bumps & central ridge
        const float d_shell_base = sd_ellipsoid(p, {0.0f, 1.98f, -0.14f}, {0.48f, 0.62f, 0.40f});
        float d_shell = smax(d_shell_base, p.z - 0.06f, 0.03f);
        for (int i = 0; i < 6; ++i) {
            const float py = 2.48f - i * 0.19f;
            const float plate_area = std::max(std::abs(p.y - py) - 0.085f, p.z - 0.04f);
            d_shell = smin(d_shell, sd_laid_on(d_shell_base, plate_area, 0.022f, 0.008f), 0.010f);
            const float rim_area = std::max(std::abs(p.y - (py - 0.075f)) - 0.016f, p.z - 0.04f);
            d_shell = std::min(d_shell, sd_laid_on(d_shell_base, rim_area, 0.032f, 0.006f));
        }
        d_shell = smin(d_shell, sd_capsule(p, {0.0f, 2.52f, -0.32f}, {0.0f, 1.44f, -0.48f}, 0.055f), 0.025f);
        d_shell += 0.005f * std::sin(p.x * 26.0f) * std::sin(p.y * 26.0f);
        SculptSample res{d_shell, HARD};

        // 2. Flatter plated chest (z radius <= 0.16) with centre ridge, 2 bevelled chest plates & 3 rib plates/side
        const float d_chest_core = sd_ellipsoid(p, {0.0f, 1.92f, 0.12f}, {0.36f, 0.25f, 0.155f});
        res = op_union(res, {d_chest_core, DARKSKIN});

        // Two bevelled chest plates + crisp centre ridge
        const float cp_area = std::max(sd_rect2(mp.x - 0.165f, p.y - 1.98f, 0.135f, 0.105f, 0.022f), 0.04f - p.z);
        float d_cplates = sd_laid_on(d_chest_core, cp_area, 0.022f, 0.009f);
        d_cplates = std::min(d_cplates, sd_round_cone(p, {0.0f, 2.10f, 0.24f}, {0.0f, 1.66f, 0.26f}, 0.034f, 0.024f));
        res = op_union(res, {d_cplates, HARD});

        // Three rib plates per side transitioning into the belly rings
        for (int r = 0; r < 3; ++r) {
            const float ry = 1.85f - r * 0.072f;
            const float r_area = std::max(sd_rect2(mp.x - 0.19f, p.y - ry, 0.145f - r * 0.01f, 0.026f, 0.012f), 0.04f - p.z);
            res = op_union(res, {sd_laid_on(d_chest_core, r_area, 0.020f, 0.007f), HARD});
        }

        // 5 segmented belly rings narrowing to hips
        for (int b = 0; b < 5; ++b) {
            const float by = 1.64f - b * 0.105f;
            const float rx = 0.34f - b * 0.026f;
            const float rz = 0.20f - b * 0.012f;
            res = op_union(res, {sd_ellipsoid(p, {0.0f, by, 0.06f}, {rx, 0.056f, rz}), HARD});
            if (b < 4) {
                res = op_union(res, {sd_ellipsoid(p, {0.0f, by - 0.052f, 0.05f}, {rx * 0.86f, 0.032f, rz * 0.86f}), DARKSKIN});
            }
        }

        // 3. Small green segmented face at y=2.40 + mouth parts + smoothly curved 5-segment antennae
        const float d_face = sd_ellipsoid(p, {0.0f, 2.38f, 0.22f}, {0.175f, 0.155f, 0.18f});
        res = op_smooth_union(res, {d_face, SKIN}, 0.03f);
        res = op_union(res, {sd_sphere(mp, {0.095f, 2.43f, 0.37f}, 0.036f), GLASS});
        res = op_union(res, {sd_round_cone(mp, {0.08f, 2.30f, 0.35f}, {0.025f, 2.22f, 0.41f}, 0.026f, 0.010f), DARKSKIN});
        res = op_union(res, {sd_round_cone(mp, {0.04f, 2.29f, 0.37f}, {0.015f, 2.24f, 0.42f}, 0.018f, 0.008f), SKIN});

        // Smoothly arched antennae (5 short round cones, tapering cleanly to tip)
        static constexpr float ANT[6][4] = {
            {0.07f, 2.48f,  0.34f, 0.016f},
            {0.11f, 2.60f,  0.31f, 0.014f},
            {0.17f, 2.70f,  0.22f, 0.012f},
            {0.23f, 2.75f,  0.08f, 0.010f},
            {0.28f, 2.74f, -0.07f, 0.008f},
            {0.32f, 2.69f, -0.20f, 0.005f}
        };
        float d_ant = 10.0f;
        for (int i = 0; i < 5; ++i) {
            const Vector3 a(ANT[i][0], ANT[i][1], ANT[i][2]);
            const Vector3 b(ANT[i + 1][0], ANT[i + 1][1], ANT[i + 1][2]);
            d_ant = smin(d_ant, sd_round_cone(mp, a, b, ANT[i][3], ANT[i + 1][3]), 0.008f);
        }
        res = op_union(res, {d_ant, DARKSKIN});

        // 4. TWO big raised claws
        const Vector3 c_sh(0.45f, 1.95f, 0.04f);
        const Vector3 c_el(0.76f, 2.02f, 0.10f);
        const Vector3 c_palm(0.96f, 2.18f, 0.16f);

        float d_cu = sd_round_cone(mp, c_sh, c_el, 0.125f, 0.105f);
        d_cu = std::min(d_cu, sd_round_cone(mp, {0.60f, 2.06f, 0.07f}, {0.62f, 2.16f, 0.07f}, 0.025f, 0.006f));
        d_cu = std::min(d_cu, sd_round_cone(mp, {0.72f, 2.10f, 0.10f}, {0.75f, 2.19f, 0.10f}, 0.024f, 0.006f));
        res = op_union(res, {d_cu, HARD});
        res = op_union(res, {sd_sphere(mp, c_el, 0.095f), DARKSKIN});

        float d_palm = smin(sd_round_cone(mp, c_el, c_palm, 0.10f, 0.155f),
                            sd_ellipsoid(mp, c_palm, {0.135f, 0.155f, 0.125f}), 0.03f);
        res = op_union(res, {d_palm, HARD});

        const Vector3 p_out_mid(1.16f, 2.34f, 0.19f);
        const Vector3 p_out_tip(1.26f, 2.55f, 0.23f);
        float d_pout = smin(sd_round_cone(mp, c_palm + Vector3(0.06f, 0.04f, 0.0f), p_out_mid, 0.095f, 0.068f),
                            sd_round_cone(mp, p_out_mid, p_out_tip, 0.068f, 0.020f), 0.02f);
        res = op_union(res, {d_pout, HARD});

        const Vector3 p_in_mid(0.98f, 2.38f, 0.23f);
        const Vector3 p_in_tip(1.06f, 2.54f, 0.27f);
        float d_pin = smin(sd_round_cone(mp, c_palm + Vector3(-0.04f, 0.08f, 0.04f), p_in_mid, 0.068f, 0.048f),
                           sd_round_cone(mp, p_in_mid, p_in_tip, 0.048f, 0.016f), 0.02f);
        res = op_union(res, {d_pin, DARKSKIN});

        for (int t = 0; t < 3; ++t) {
            const float f = 0.25f + t * 0.28f;
            const Vector3 t_out = p_out_mid.lerp(p_out_tip, f);
            const Vector3 t_in  = p_in_mid.lerp(p_in_tip, f);
            res = op_union(res, {sd_sphere(mp, t_out + Vector3(-0.045f, 0.01f, 0.01f), 0.018f), CLAW});
            res = op_union(res, {sd_sphere(mp, t_in  + Vector3( 0.038f, -0.01f, -0.01f), 0.016f), CLAW});
        }
        return res;
    }

    const bool is_left = (part == UnitPart::LeftArm || part == UnitPart::LeftForearm || part == UnitPart::LeftLeg);
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);

    if (part == UnitPart::LeftArm || part == UnitPart::RightArm) {
        const Vector3 sh(0.50f, 1.60f, 0.04f);
        const Vector3 el(0.80f, 1.45f, 0.06f);
        SculptSample res{sd_sphere(p, sh, 0.085f), DARKSKIN};
        res = op_union(res, {sd_round_cone(p, sh + Vector3(0.04f, -0.02f, 0.0f), el - Vector3(0.04f, -0.02f, 0.0f), 0.092f, 0.078f), HARD});
        res = op_union(res, {sd_sphere(p, el, 0.072f), DARKSKIN});
        return res;
    }
    if (part == UnitPart::LeftForearm || part == UnitPart::RightForearm) {
        const Vector3 el(0.80f, 1.45f, 0.06f);
        const Vector3 wr(0.77f, 1.20f, 0.10f);
        const Vector3 pm(0.75f, 1.10f, 0.14f);
        SculptSample res{sd_sphere(p, el, 0.072f), DARKSKIN};
        res = op_union(res, {sd_round_cone(p, el + Vector3(-0.01f, -0.04f, 0.01f), wr, 0.078f, 0.062f), HARD});
        res = op_smooth_union(res, {sd_curled_hand(p, wr, pm, true), DARKSKIN}, 0.015f);
        return res;
    }

    const Vector3 hip(0.22f, 1.16f, 0.00f);
    const Vector3 kn(0.32f,  0.66f, 0.06f);
    const Vector3 an(0.36f,  0.22f, -0.04f);
    const Vector3 ball(0.46f, 0.05f, 0.18f);

    SculptSample res{sd_sphere(p, hip, 0.105f), DARKSKIN};
    res = op_union(res, {sd_round_cone(p, hip + Vector3(0.02f, -0.06f, 0.01f), kn + Vector3(-0.02f, 0.06f, -0.01f), 0.125f, 0.095f), HARD});
    res = op_union(res, {sd_sphere(p, kn, 0.088f), DARKSKIN});
    res = op_union(res, {sd_round_cone(p, kn + Vector3(0.01f, -0.06f, -0.01f), an + Vector3(-0.01f, 0.05f, 0.01f), 0.095f, 0.074f), HARD});
    res = op_union(res, {sd_sphere(p, an, 0.066f), DARKSKIN});
    res = op_union(res, {std::max(sd_round_cone(p, an, ball, 0.065f, 0.06f), -p.y), HARD});
    static constexpr float LTOES[3][2] = { {0.34f, 0.34f}, {0.56f, 0.38f}, {0.78f, 0.30f} };
    for (int t = 0; t < 3; ++t) {
        const Vector3 tip(LTOES[t][0], 0.025f, LTOES[t][1]);
        res = op_smooth_union(res, {std::max(sd_round_cone(p, ball, tip, 0.032f, 0.010f), -p.y), DARKSKIN}, 0.012f);
    }
    return res;
}

const UnitShape &shape_lobsterman() {
    static const UnitShape s = {
        2.65f,
        {0.50f, 1.60f, 0.04f}, {0.80f, 1.45f, 0.06f}, {0.75f, 1.10f, 0.14f},
        {0.22f, 1.16f, 0.00f}, {0.16f, 1.44f, 0.38f},
        {
            // Enlarged Torso AABB (y up to 2.86) so curved antennae are never clipped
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

// ============================================================================
// 5. CALCINITE (2.75 m tall)
// ============================================================================

SculptSample sculpt_calcinite(UnitPart part, const Vector3 &p_in) {
    if (part == UnitPart::Torso) {
        const Vector3 &p = p_in;
        const Vector3 mp(std::abs(p.x), p.y, p.z);

        // Old brass diving helmet r=0.36 at y=2.4
        const float d_helm = sd_sphere(p, {0.0f, 2.40f, 0.0f}, 0.36f);
        SculptSample res{d_helm, METAL};

        // Round cyan front window recessed + raised frame + grille bars + faint green jelly glow behind
        const float win_r = std::sqrt(p.x * p.x + (p.y - 2.40f) * (p.y - 2.40f)) - 0.145f;
        const float win_cut = std::max(win_r, 0.20f - p.z);
        if (win_cut < 0.02f) {
            const float recessed = std::max(d_helm, -win_cut);
            const float glass_d = std::max(sd_sphere(p, {0.0f, 2.40f, 0.0f}, 0.335f), win_cut);
            res = (glass_d < recessed) ? SculptSample{glass_d, GLASS} : SculptSample{recessed, METAL};
        }
        // Raised frame + cross grille bars
        const float frame_area = std::max(std::abs(win_r - 0.012f) - 0.022f, 0.20f - p.z);
        res = op_union(res, {sd_laid_on(d_helm, frame_area, 0.024f, 0.008f), METAL});
        res = op_union(res, {sd_capsule(p, {-0.14f, 2.40f, 0.365f}, {0.14f, 2.40f, 0.365f}, 0.011f), METAL});
        res = op_union(res, {sd_capsule(p, {0.0f, 2.26f, 0.365f}, {0.0f, 2.54f, 0.365f}, 0.011f), METAL});
        // Faint green jelly glow behind front glass
        res = op_union(res, {sd_sphere(p, {0.0f, 2.40f, 0.29f}, 0.08f), LAMP});

        // Side windows + frames
        const float swin_r = std::sqrt(p.z * p.z + (p.y - 2.40f) * (p.y - 2.40f)) - 0.095f;
        const float swin_area = std::max(std::abs(swin_r - 0.01f) - 0.018f, 0.20f - mp.x);
        res = op_union(res, {sd_laid_on(d_helm, swin_area, 0.020f, 0.006f), METAL});
        res = op_union(res, {std::max(sd_sphere(p, {0.0f, 2.40f, 0.0f}, 0.345f), std::max(swin_r, 0.20f - mp.x)), GLASS});

        // Brass breastplate collar with bolts at y=2.1
        const float d_corselet = sd_ellipsoid(p, {0.0f, 2.08f, 0.0f}, {0.42f, 0.14f, 0.32f});
        res = op_union(res, {d_corselet, METAL});
        for (int b = 0; b < 4; ++b) {
            const float ang = 0.35f + b * 0.72f;
            res = op_union(res, {sd_sphere(mp, {0.39f * std::sin(ang), 2.02f, 0.29f * std::cos(ang)}, 0.018f), METAL});
        }

        // Baggy olive canvas suit with strong folds (shoulders 0.62)
        float d_suit = sd_ellipsoid(p, {0.0f, 1.78f, 0.0f}, {0.48f, 0.34f, 0.30f});
        d_suit = smin(d_suit, sd_ellipsoid(p, {0.0f, 1.42f, 0.0f}, {0.40f, 0.28f, 0.28f}), 0.07f);
        d_suit = smin(d_suit, sd_sphere(mp, {0.50f, 1.88f, -0.02f}, 0.17f), 0.06f);
        d_suit += 0.004f * creases(p, 16.0f) * 2.2f;
        res = op_union(res, {d_suit, CLOTH});

        // Weighted leather belt
        const float belt_area = std::abs(p.y - 1.42f) - 0.055f;
        res = op_union(res, {sd_laid_on(d_suit, belt_area, 0.024f, 0.008f), RUBBER});
        return res;
    }

    const bool is_left = (part == UnitPart::LeftArm || part == UnitPart::LeftForearm || part == UnitPart::LeftLeg);
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);

    if (part == UnitPart::LeftArm || part == UnitPart::RightArm) {
        const Vector3 sh(0.60f, 1.88f, -0.02f);
        const Vector3 el(0.82f, 1.46f, -0.02f);
        float d = smin(sd_sphere(p, sh, 0.145f), sd_round_cone(p, sh, el, 0.15f, 0.135f), 0.04f);
        d = smin(d, sd_sphere(p, el, 0.13f), 0.03f);
        d += 0.004f * creases(p, 18.0f) * 2.0f;
        return {d, CLOTH};
    }
    if (part == UnitPart::LeftForearm || part == UnitPart::RightForearm) {
        const Vector3 el(0.82f, 1.46f, -0.02f);
        const Vector3 wr(0.82f, 1.14f,  0.08f);
        const Vector3 pm(0.74f, 1.02f,  0.12f);
        float d_sl = smin(sd_sphere(p, el, 0.13f), sd_round_cone(p, el, wr, 0.13f, 0.11f), 0.03f);
        d_sl += 0.004f * creases(p, 18.0f) * 1.8f;
        SculptSample res{d_sl, CLOTH};
        // Orange rubber cuff + glove
        res = op_union(res, {sd_torus_y(p, wr, 0.105f, 0.024f), RUBBER});
        res = op_union(res, {sd_curled_hand(p, wr, pm, false), RUBBER});
        return res;
    }

    // Baggy legs 0.13..0.62 + heavy lead boots
    const Vector3 hip(0.26f, 1.30f, 0.00f);
    const Vector3 kn(0.40f,  0.74f, 0.04f);
    const Vector3 an(0.46f,  0.28f, -0.02f);
    float d = smin(sd_sphere(p, hip, 0.19f), sd_round_cone(p, hip, kn, 0.20f, 0.165f), 0.05f);
    d = smin(d, sd_round_cone(p, kn, an, 0.165f, 0.145f), 0.04f);
    d += 0.004f * creases(p, 16.0f) * 2.2f;
    SculptSample res{d, CLOTH};

    float d_boot = smin(sd_cylinder_y(p, {0.46f, 0.18f, -0.01f}, 0.155f, 0.18f, 0.02f),
                        sd_box(p, {0.50f, 0.08f, 0.10f}, {0.14f, 0.08f, 0.22f}, 0.03f), 0.02f);
    res = op_union(res, {std::max(d_boot, -p.y), METAL});
    return res;
}

const UnitShape &shape_calcinite() {
    static const UnitShape s = {
        2.75f,
        {0.60f, 1.88f, -0.02f}, {0.82f, 1.46f, -0.02f}, {0.74f, 1.02f, 0.12f},
        {0.26f, 1.30f,  0.00f}, {0.18f, 1.54f,  0.38f},
        {
            make_box({-0.68f, 1.12f, -0.40f}, { 0.68f, 2.80f, 0.42f}),
            make_box({-0.98f, 1.30f, -0.20f}, {-0.42f, 2.06f, 0.18f}),
            make_box({ 0.42f, 1.30f, -0.20f}, { 0.98f, 2.06f, 0.18f}),
            make_box({-0.98f, 0.90f, -0.18f}, {-0.58f, 1.62f, 0.26f}),
            make_box({ 0.58f, 0.90f, -0.18f}, { 0.98f, 1.62f, 0.26f}),
            make_box({-0.68f, -0.04f, -0.20f}, {-0.04f, 1.52f, 0.36f}),
            make_box({ 0.04f, -0.04f, -0.20f}, { 0.68f, 1.52f, 0.36f})
        },
        {0.24f, 0.28f, 0.14f}, {0.42f, 0.24f, 0.08f}, {0.82f, 0.32f, 0.06f}, {0.62f, 0.34f, 0.12f},
        {0.08f, 0.48f, 0.52f}, {0.18f, 0.85f, 0.35f},
        {0.22f, 0.50f, 0.26f}, {0.12f, 0.30f, 0.16f}, {0.06f, 0.16f, 0.10f}, {0.72f, 0.70f, 0.58f}
    };
    return s;
}

} // namespace tftd
