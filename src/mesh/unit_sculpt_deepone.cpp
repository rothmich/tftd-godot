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

// Evaluates one smooth 9-segment tentacle sampled from a sine/spiral curve (no corners),
// root radius 0.0225 (0.045 thick) tapering to 0.008..0.011 at the curled tip, with inner suckers.

// Smooth 12-segment tentacle: gradual curl over the last 40% (t > 0.60), no sideways kinks,
// 0.045 thick at root (r=0.0225) tapering to 0.016 at tip (r=0.008), small inner suckers.
static float sd_smooth_tentacle(
    const Vector3 &p,
    const Vector3 &root,
    float length,
    float sway_x,
    float sway_z,
    float phase
) {
    constexpr int SEGS = 12;
    auto curve_pt = [&](float t) -> Vector3 {
        // Gradual curl growing smoothly over the last 40% (t in [0.60, 1.0])
        const float u = clampf((t - 0.60f) / 0.40f, 0.0f, 1.0f);
        const float curl = u * u * (3.0f - 2.0f * u);
        const float ang = curl * 2.35f;
        const float x = root.x + sway_x * std::sin(t * 3.8f + phase) * t;
        const float y = root.y - length * t + 0.055f * (1.0f - std::cos(ang)) * 0.6f;
        const float z = root.z + sway_z * std::sin(t * 2.8f) * (1.0f - curl * 0.4f) - 0.060f * (1.0f - std::cos(ang));
        return {x, y, z};
    };

    float d = 10.0f;
    Vector3 prev = curve_pt(0.0f);
    for (int s = 1; s <= SEGS; ++s) {
        const float t0 = static_cast<float>(s - 1) / static_cast<float>(SEGS);
        const float t1 = static_cast<float>(s) / static_cast<float>(SEGS);
        const Vector3 cur = curve_pt(t1);
        const float r0 = mixf(0.0225f, 0.0085f, t0);
        const float r1 = mixf(0.0225f, 0.0085f, t1);
        d = smin(d, sd_round_cone(p, prev, cur, r0, r1), 0.009f);

        if (s >= 3 && s <= SEGS - 2 && (s % 2 == 1)) {
            const Vector3 mid = (prev + cur) * 0.5f + Vector3(0.0f, 0.0f, -r1 * 0.85f);
            d = smin(d, sd_sphere(p, mid, 0.0115f), 0.008f);
        }
        prev = cur;
    }
    return d;
}

static SculptSample sculpt_deepone_torso(const Vector3 &p) {
    const Vector3 mp(std::abs(p.x), p.y, p.z);

    // 1. BIG ANATOMY: Gaunt, muscular, hunched drowned body
    float d = sd_ellipsoid(p, {0.0f, 1.66f, 0.04f}, {0.42f, 0.28f, 0.24f});
    d = smin(d, sd_round_cone(mp, {0.14f, 1.84f, -0.04f}, {0.53f, 1.66f, 0.02f}, 0.155f, 0.140f), 0.055f);
    d = smin(d, sd_ellipsoid(mp, {0.20f, 1.66f, 0.19f}, {0.18f, 0.115f, 0.11f}), 0.04f);
    d = smin(d, sd_ellipsoid(p, {0.0f, 1.36f, 0.02f}, {0.25f, 0.22f, 0.18f}), 0.055f);
    d = smin(d, sd_ellipsoid(p, {0.0f, 1.12f, 0.02f}, {0.33f, 0.18f, 0.22f}), 0.05f);

    // Collar bones, neck tendons, shoulder blades
    d = smin(d, sd_capsule(mp, {0.04f, 1.82f, 0.18f}, {0.38f, 1.76f, 0.08f}, 0.028f), 0.018f);
    d = smin(d, sd_capsule(mp, {0.11f, 1.94f, 0.12f}, {0.05f, 1.78f, 0.20f}, 0.032f), 0.020f);
    d = smin(d, sd_ellipsoid(mp, {0.20f, 1.68f, -0.17f}, {0.13f, 0.16f, 0.065f}), 0.03f);

    // Ribs (bounded)
    if (sd_box(mp, {0.18f, 1.46f, 0.11f}, {0.18f, 0.16f, 0.14f}, 0.0f) < d + 0.05f) {
        for (int r = 0; r < 4; ++r) {
            const float ry = 1.56f - r * 0.065f;
            const float rw = 0.30f - r * 0.018f;
            d = smin(d, sd_capsule(mp, {0.06f, ry, 0.20f}, {rw, ry - 0.022f, 0.03f}, 0.024f), 0.018f);
        }
    }

    // Lower, longer spine ridges joined smoothly with smin 0.04 (bounded)
    if (sd_capsule(p, {0.0f, 1.82f, -0.20f}, {0.0f, 1.20f, -0.18f}, 0.08f) < d + 0.05f) {
        for (int s = 0; s < 6; ++s) {
            const float sy = 1.78f - s * 0.11f;
            const float sz = -0.20f + std::abs(s - 2) * 0.010f;
            d = smin(d, sd_ellipsoid(p, {0.0f, sy, sz}, {0.028f, 0.062f, 0.026f}), 0.04f);
        }
    }

    // Bulging hunched head with flat wrinkled cheek folds (no walrus balls)
    float d_head = sd_ellipsoid(p, {0.0f, 2.02f, 0.16f}, {0.24f, 0.21f, 0.25f});
    d_head = smin(d_head, sd_capsule(mp, {0.03f, 2.09f, 0.37f}, {0.18f, 2.07f, 0.31f}, 0.040f), 0.022f);
    if (p.z > 0.24f && p.y > 1.82f && p.y < 2.04f) {
        d_head -= 0.007f * std::sin(mp.x * 36.0f + p.y * 28.0f);
    }
    d = smin(d, d_head, 0.055f);

    SculptSample res{d, SKIN};

    // Sunken glowing eyes in wrinkled sockets (bounded)
    if (sd_sphere(mp, {0.10f, 2.04f, 0.37f}, 0.12f) < res.dist + 0.05f) {
        res = op_subtract(res, sd_ellipsoid(mp, {0.098f, 2.04f, 0.37f}, {0.058f, 0.042f, 0.052f}), DARKSKIN, 0.010f);
        res = op_smooth_union(res, {sd_capsule(mp, {0.055f, 2.005f, 0.382f}, {0.145f, 2.012f, 0.355f}, 0.016f), SKIN}, 0.009f);
        res = op_union(res, {sd_sphere(mp, {0.098f, 2.04f, 0.378f}, 0.035f), LAMP});
    }

    // Big exposed brain with domain-warped abs(sin) winding folds (0.03 wide, 0.015 deep) + torn skin rim (bounded)
    if (sd_sphere(p, {0.0f, 2.13f, 0.02f}, 0.29f) < res.dist + 0.05f) {
        float d_brain = sd_ellipsoid(p, {0.0f, 2.13f, 0.02f}, {0.23f, 0.175f, 0.21f});
        // Domain-warped coordinates for winding cerebral gyri (~0.03 m wide)
        const float wx = mp.x + 0.022f * std::sin(p.y * 28.0f + p.z * 22.0f);
        const float wy = p.y  + 0.022f * std::cos(mp.x * 26.0f - p.z * 24.0f);
        const float wz = p.z  + 0.022f * std::sin(mp.x * 24.0f + p.y * 26.0f);
        // abs(sin) profile: narrow grooves, round puffed folds, 0.015 deep
        const float g1 = std::abs(std::sin((wx * 1.1f + wz * 0.7f) * 105.0f));
        const float g2 = std::abs(std::sin((wy * 1.1f - wz * 0.8f) * 105.0f));
        const float sulci = 1.0f - std::min(g1, g2);
        const float fissure = std::exp(-(mp.x * mp.x) / 0.0006f) * 0.016f;
        d_brain += 0.015f * sulci + fissure;

        const float rim_ring = std::abs(sd_ellipsoid(p, {0.0f, 2.04f, 0.12f}, {0.235f, 0.15f, 0.22f})) - 0.018f;
        const float d_rim = smax(rim_ring, std::abs(d_brain) - 0.026f, 0.010f);
        res = op_smooth_union(res, {d_rim, SKIN}, 0.014f);
        res = op_smooth_union(res, {d_brain, HARD}, 0.014f);
    }

    // 9 smooth 12-segment tentacles (bounded by a single capsule around all tentacles)
    if (sd_capsule(p, {0.0f, 1.94f, 0.36f}, {0.0f, 1.32f, 0.36f}, 0.32f) < res.dist + 0.05f) {
        float d_tents = sd_smooth_tentacle(p, {0.0f, 1.92f, 0.39f}, 0.50f, 0.025f, 0.045f, 0.3f);
        static constexpr float TENT_PARAMS[4][5] = {
            {0.048f, 0.38f, 0.56f,  0.045f, 0.9f},
            {0.098f, 0.36f, 0.48f, -0.040f, 1.8f},
            {0.148f, 0.32f, 0.44f,  0.048f, 2.6f},
            {0.192f, 0.26f, 0.38f, -0.038f, 3.4f}
        };
        for (int i = 0; i < 4; ++i) {
            const Vector3 r(TENT_PARAMS[i][0], 1.91f - i * 0.012f, TENT_PARAMS[i][1]);
            d_tents = smin(d_tents, sd_smooth_tentacle(mp, r, TENT_PARAMS[i][2], TENT_PARAMS[i][3], 0.042f, TENT_PARAMS[i][4]), 0.010f);
        }
        res = op_smooth_union(res, {d_tents, HARD}, 0.014f);
    }

    return res;
}

static SculptSample sculpt_deepone_arm(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    const Vector3 sh(0.55f, 1.65f, 0.02f);
    const Vector3 el(0.76f, 1.23f, 0.00f);

    // 7 gaunt muscular volumes: deltoid flowing into torso, bicep, tricep, tendon, humerus, elbow ball & point
    float d = sd_ellipsoid(p, sh + Vector3(-0.02f, 0.01f, 0.0f), {0.14f, 0.135f, 0.13f});
    d = smin(d, sd_round_cone(p, sh, sh.lerp(el, 0.48f), 0.130f, 0.098f), 0.04f);
    d = smin(d, sd_ellipsoid(p, sh.lerp(el, 0.50f) + Vector3(0.018f, 0.0f, 0.048f), {0.078f, 0.135f, 0.075f}), 0.03f);
    d = smin(d, sd_ellipsoid(p, sh.lerp(el, 0.48f) + Vector3(0.025f, 0.01f, -0.045f), {0.080f, 0.135f, 0.075f}), 0.03f);
    d = smin(d, sd_capsule(p, sh + Vector3(0.04f, -0.04f, 0.05f), el + Vector3(0.03f, 0.04f, 0.035f), 0.024f), 0.016f); // Vein/tendon
    d = smin(d, sd_round_cone(p, sh.lerp(el, 0.45f), el, 0.098f, 0.092f), 0.03f);
    d = smin(d, sd_sphere(p, el, 0.102f), 0.022f);
    d = smin(d, sd_sphere(p, el + Vector3(0.032f, -0.015f, -0.042f), 0.042f), 0.018f);
    return {d, SKIN};
}

static SculptSample sculpt_deepone_forearm(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    const Vector3 el(0.76f, 1.23f, 0.00f);
    const Vector3 wr(0.76f, 0.91f, 0.10f);
    const Vector3 pm(0.68f, 0.80f, 0.14f);

    // 7 volumes: elbow, brachioradialis, flexor, extensor, forearm tendon, wrist bones, long palm
    float d = sd_sphere(p, el, 0.102f);
    d = smin(d, sd_ellipsoid(p, el.lerp(wr, 0.32f) + Vector3(0.032f, 0.0f, 0.028f), {0.082f, 0.115f, 0.080f}), 0.028f);
    d = smin(d, sd_ellipsoid(p, el.lerp(wr, 0.36f) + Vector3(-0.024f, 0.0f, -0.024f), {0.075f, 0.11f, 0.072f}), 0.028f);
    d = smin(d, sd_round_cone(p, el, wr, 0.096f, 0.074f), 0.028f);
    d = smin(d, sd_capsule(p, el + Vector3(0.042f, -0.02f, 0.02f), wr + Vector3(0.025f, 0.02f, 0.018f), 0.022f), 0.016f); // Tendon
    d = smin(d, sd_ellipsoid(p, wr, {0.068f, 0.044f, 0.058f}), 0.018f);
    d = smin(d, sd_ellipsoid(p, (wr + pm) * 0.5f, {0.060f, 0.076f, 0.052f}), 0.020f);
    SculptSample res{d, SKIN};

    // Long clawed hands with knuckles & webbing between fingers
    Vector3 mid_pts[4];
    for (int i = 0; i < 4; ++i) {
        const float oz = (static_cast<float>(i) - 1.5f) * 0.038f;
        const Vector3 kn = pm + Vector3( 0.020f,  0.020f, oz);
        const Vector3 md = pm + Vector3(-0.024f, -0.046f, oz + 0.026f);
        const Vector3 tp = pm + Vector3(-0.062f, -0.024f, oz + 0.018f);
        mid_pts[i] = md;
        float df = smin(sd_sphere(p, kn, 0.022f), sd_capsule(p, kn, md, 0.019f), 0.009f);
        df = smin(df, smin(sd_sphere(p, md, 0.020f), sd_capsule(p, md, tp, 0.017f), 0.009f), 0.009f);
        res = op_smooth_union(res, {df, SKIN}, 0.010f);
        res = op_smooth_union(res, {sd_round_cone(p, tp, tp + Vector3(-0.036f, -0.014f, 0.008f), 0.015f, 0.011f), CLAW}, 0.008f);
    }
    for (int i = 0; i < 3; ++i) {
        res = op_smooth_union(res, {sd_capsule(p, mid_pts[i], mid_pts[i + 1], 0.013f), DARKSKIN}, 0.010f);
    }
    res = op_smooth_union(res, {sd_capsule(p, pm + Vector3(-0.02f, 0.044f, 0.050f), pm + Vector3(-0.065f, 0.0f, 0.078f), 0.021f), SKIN}, 0.010f);
    return res;
}

static SculptSample sculpt_deepone_leg(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    const Vector3 hip(0.24f, 1.10f,  0.02f);
    const Vector3 kn(0.35f,  0.61f,  0.08f);
    const Vector3 an(0.38f,  0.22f, -0.04f);
    const Vector3 heel(0.39f, 0.06f, -0.05f);
    const Vector3 ball(0.49f, 0.055f, 0.15f);

    // 8 joined volumes: hip, quad, hamstring, bony knee cap, shin, calf muscle, ankle bones, foot arch
    float d = sd_sphere(p, hip, 0.155f);
    d = smin(d, sd_round_cone(p, hip, kn, 0.160f, 0.120f), 0.04f);
    d = smin(d, sd_ellipsoid(p, hip.lerp(kn, 0.45f) + Vector3(0.02f, 0.0f, 0.052f), {0.115f, 0.175f, 0.105f}), 0.038f);
    d = smin(d, sd_ellipsoid(p, hip.lerp(kn, 0.48f) + Vector3(0.0f, 0.0f, -0.046f), {0.105f, 0.165f, 0.095f}), 0.038f);
    d = smin(d, sd_ellipsoid(p, kn + Vector3(0.01f, 0.01f, 0.082f), {0.072f, 0.078f, 0.055f}), 0.022f); // Knee bone
    d = smin(d, sd_round_cone(p, kn, an, 0.115f, 0.088f), 0.032f);
    d = smin(d, sd_ellipsoid(p, kn.lerp(an, 0.36f) + Vector3(0.015f, 0.0f, -0.060f), {0.098f, 0.15f, 0.092f}), 0.032f); // Calf
    d = smin(d, sd_sphere(p, an + Vector3( 0.060f, 0.0f, 0.01f), 0.038f), 0.018f);
    d = smin(d, sd_sphere(p, an + Vector3(-0.056f, 0.01f, 0.01f), 0.036f), 0.018f);
    d = smin(d, sd_round_cone(p, an, heel, 0.086f, 0.080f), 0.025f);
    d = smin(d, sd_round_cone(p, heel, ball, 0.080f, 0.092f), 0.028f);
    d = smax(d, -p.y, 0.012f);

    SculptSample res{d, SKIN};

    // Broad feet with 3 real toes standing on y=0 and webbing bridges between them (no flat disc)
    static constexpr float TOES[3][2] = { {0.34f, 0.30f}, {0.53f, 0.34f}, {0.72f, 0.28f} };
    Vector3 toe_mid[3];
    for (int t = 0; t < 3; ++t) {
        const Vector3 mid(mixf(ball.x, TOES[t][0], 0.68f), 0.044f, mixf(ball.z, TOES[t][1], 0.68f));
        const Vector3 tip(TOES[t][0], 0.028f, TOES[t][1]);
        toe_mid[t] = mid;
        res = op_smooth_union(res, {smax(sd_round_cone(p, ball, mid, 0.044f, 0.032f), -p.y, 0.010f), SKIN}, 0.015f);
        res = op_smooth_union(res, {smax(sd_round_cone(p, mid, tip, 0.028f, 0.012f), -p.y, 0.008f), CLAW}, 0.009f);
    }
    for (int w = 0; w < 2; ++w) {
        const Vector3 a = ball.lerp(toe_mid[w], 0.72f);
        const Vector3 b = ball.lerp(toe_mid[w + 1], 0.72f);
        res = op_smooth_union(res, {smax(sd_capsule(p, a, b, 0.020f), -p.y, 0.009f), DARKSKIN}, 0.014f);
    }
    return res;
}

} // namespace

SculptSample sculpt_deepone(UnitPart part, const Vector3 &p) {
    switch (part) {
        case UnitPart::Torso:        return sculpt_deepone_torso(p);
        case UnitPart::LeftArm:      return sculpt_deepone_arm(p, true);
        case UnitPart::RightArm:     return sculpt_deepone_arm(p, false);
        case UnitPart::LeftForearm:  return sculpt_deepone_forearm(p, true);
        case UnitPart::RightForearm: return sculpt_deepone_forearm(p, false);
        case UnitPart::LeftLeg:      return sculpt_deepone_leg(p, true);
        case UnitPart::RightLeg:     return sculpt_deepone_leg(p, false);
    }
    return {10.0f, SKIN};
}

const UnitShape &shape_deepone() {
    static const UnitShape s = {
        2.25f,
        {0.55f, 1.65f, 0.02f}, {0.76f, 1.23f, 0.00f}, {0.68f, 0.80f, 0.14f},
        {0.24f, 1.10f, 0.02f}, {0.16f, 1.35f, 0.38f},
        {
            make_box({-0.64f,  0.86f, -0.32f}, { 0.64f, 2.36f, 0.54f}),
            make_box({-0.92f,  1.08f, -0.18f}, {-0.38f, 1.84f, 0.20f}),
            make_box({ 0.38f,  1.08f, -0.18f}, { 0.92f, 1.84f, 0.20f}),
            make_box({-0.92f,  0.68f, -0.16f}, {-0.52f, 1.38f, 0.28f}),
            make_box({ 0.52f,  0.68f, -0.16f}, { 0.92f, 1.38f, 0.28f}),
            make_box({-0.78f, -0.04f, -0.18f}, {-0.04f, 1.30f, 0.40f}),
            make_box({ 0.04f, -0.04f, -0.18f}, { 0.78f, 1.30f, 0.40f})
        },
        {0.34f, 0.40f, 0.38f}, {0.76f, 0.30f, 0.42f}, {0.12f, 0.24f, 0.26f}, {0.38f, 0.42f, 0.44f},
        {0.02f, 0.04f, 0.05f}, {0.98f, 0.42f, 0.04f},
        {0.42f, 0.50f, 0.47f}, {0.14f, 0.27f, 0.28f}, {0.08f, 0.22f, 0.24f}, {0.78f, 0.76f, 0.64f}
    };
    return s;
}

} // namespace tftd
