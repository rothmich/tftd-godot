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

// Closed, wavy-edged sail fin in the YZ plane (x half-width >= 0.014, total thickness >= 0.028)
// with 13 thicker spines embedded inside the membrane.

static inline float smoothstepf(float e0, float e1, float x) {
    const float t = clampf((x - e0) / (e1 - e0), 0.0f, 1.0f);
    return t * t * (3.0f - 2.0f * t);
}

// Single continuous 2D plate in (z, y) from forehead over crown, back, and tail,
// with outer height h(t) = envelope * (0.72 + 0.28 * |cos(pi * 13 * t)|),
// half-thickness 0.013 in X, and spine ridges (0.020 thick, +0.028 tip) at cosine peaks.
static float sd_tasoth_sail_fin(const Vector3 &p) {
    static constexpr int NPTS = 14;
    static constexpr float PTS[NPTS][2] = {
        { 0.10f, 2.28f}, // 0: forehead
        { 0.01f, 2.31f}, // 1: front crown
        {-0.08f, 2.29f}, // 2: crown
        {-0.16f, 2.22f}, // 3: rear skull
        {-0.18f, 2.10f}, // 4: occiput
        {-0.16f, 1.94f}, // 5: nape
        {-0.17f, 1.74f}, // 6: upper back
        {-0.17f, 1.50f}, // 7: mid back
        {-0.16f, 1.26f}, // 8: lower back
        {-0.18f, 1.04f}, // 9: tail root
        {-0.36f, 0.80f}, // 10: upper tail
        {-0.56f, 0.52f}, // 11: mid tail
        {-0.78f, 0.22f}, // 12: lower tail
        {-0.99f, 0.06f}  // 13: tail tip
    };

    // Precomputed cumulative arc lengths for exact normalized parameter t in [0, 1]
    static float cum_len[NPTS];
    static bool init = false;
    if (!init) {
        cum_len[0] = 0.0f;
        for (int i = 1; i < NPTS; ++i) {
            const float dz = PTS[i][0] - PTS[i - 1][0];
            const float dy = PTS[i][1] - PTS[i - 1][1];
            cum_len[i] = cum_len[i - 1] + std::sqrt(dz * dz + dy * dy);
        }
        init = true;
    }
    const float total_len = cum_len[NPTS - 1];

    float best_d2 = 1e9f;
    float best_t = 0.0f;
    float best_side = 1.0f;

    for (int i = 0; i < NPTS - 1; ++i) {
        const float az = PTS[i][0],     ay = PTS[i][1];
        const float bz = PTS[i + 1][0], by = PTS[i + 1][1];
        const float dz = bz - az,       dy = by - ay;
        const float l2 = dz * dz + dy * dy;
        const float u = clampf(((p.z - az) * dz + (p.y - ay) * dy) / std::max(l2, 1e-6f), 0.0f, 1.0f);
        const float qz = p.z - (az + dz * u);
        const float qy = p.y - (ay + dy * u);
        const float d2 = qz * qz + qy * qy;
        if (d2 < best_d2) {
            best_d2 = d2;
            best_t = mixf(cum_len[i], cum_len[i + 1], u) / total_len;
            // Outer normal in (z, y) pointing up/back: (dy, -dz)
            best_side = qz * dy - qy * dz;
        }
    }

    const float dist_line = std::sqrt(best_d2);
    // Signed distance on the outer side (negative inside the body)
    const float d = (best_side >= 0.0f) ? dist_line : -dist_line;

    // Smooth envelope: rises from 0 at t=0 to 0.24 at t=0.18, then falls smoothly to 0.07 at t=1
    float env = 0.0f;
    if (best_t < 0.18f) {
        const float u = best_t / 0.18f;
        env = 0.24f * (u * u * (3.0f - 2.0f * u));
    } else {
        const float u = (best_t - 0.18f) / 0.82f;
        env = mixf(0.24f, 0.07f, u * u * (3.0f - 2.0f * u));
    }

    const float c = std::abs(std::cos(13.0f * 3.14159265f * best_t));
    const float h = 0.05f + env * (0.75f + 0.25f * c);

    // Smooth spine thickness bump: 0.013 membrane + 0.009 at the 13 spine peaks
    const float spine = c * c * c * c;
    const float thickness = 0.013f + 0.009f * spine;

    // Keep fin bounded on the inner side too (-0.06 - d) so it doesn't poke through the chest/belly
    const float d_2d = std::max(d - h, -0.06f - d);
    return std::max(d_2d, std::abs(p.x) - thickness) * 0.7f;
}

static SculptSample sculpt_tasoth_torso(const Vector3 &p) {
    const Vector3 mp(std::abs(p.x), p.y, p.z);

    // 1. BIG ANATOMY: Lean sinewy reptile torso, shoulder cap covering arm root, ribs, hip bones
    float d = sd_ellipsoid(p, {0.0f, 1.72f, 0.02f}, {0.39f, 0.29f, 0.23f});
    d = smin(d, sd_round_cone(mp, {0.14f, 1.88f, -0.02f}, {0.48f, 1.76f, 0.02f}, 0.145f, 0.125f), 0.055f);
    d = smin(d, sd_ellipsoid(mp, {0.17f, 1.76f, 0.16f}, {0.175f, 0.115f, 0.105f}), 0.04f);
    d = smin(d, sd_ellipsoid(mp, {0.20f, 1.74f, -0.14f}, {0.16f, 0.18f, 0.10f}), 0.045f);
    d = smin(d, sd_ellipsoid(p, {0.0f, 1.40f, 0.00f}, {0.29f, 0.22f, 0.195f}), 0.055f);
    d = smin(d, sd_ellipsoid(p, {0.0f, 1.14f, -0.02f}, {0.31f, 0.17f, 0.21f}), 0.05f);
    d = smin(d, sd_capsule(mp, {0.14f, 1.24f, 0.14f}, {0.31f, 1.22f, -0.04f}, 0.036f), 0.025f);

    if (sd_box(mp, {0.18f, 1.52f, 0.10f}, {0.18f, 0.18f, 0.16f}, 0.0f) < d + 0.05f) {
        for (int r = 0; r < 4; ++r) {
            const float ry = 1.62f - r * 0.062f;
            const float rw = 0.30f - r * 0.015f;
            d = smin(d, sd_capsule(mp, {0.08f, ry, 0.19f}, {rw, ry - 0.02f, 0.02f}, 0.025f), 0.020f);
        }
    }

    // Neck with strong tendons & throat skin folds
    float d_neck = sd_round_cone(p, {0.0f, 1.92f, -0.02f}, {0.0f, 2.18f, 0.08f}, 0.175f, 0.155f);
    d_neck = smin(d_neck, sd_capsule(mp, {0.12f, 2.16f, 0.06f}, {0.06f, 1.90f, 0.16f}, 0.038f), 0.025f);
    d_neck = smin(d_neck, sd_capsule(mp, {0.09f, 2.18f, -0.08f}, {0.20f, 1.90f, -0.13f}, 0.058f), 0.035f);
    if (sd_sphere(p, {0.0f, 1.92f, 0.17f}, 0.16f) < d_neck + 0.05f) {
        for (int f = 0; f < 3; ++f) {
            const float fy = 1.96f - f * 0.045f;
            d_neck = smin(d_neck, sd_ellipsoid(p, {0.0f, fy, 0.18f - f * 0.015f}, {0.105f, 0.022f, 0.065f}), 0.016f);
        }
    }
    d = smin(d, d_neck, 0.045f);

    // Crocodile head
    if (sd_sphere(p, {0.0f, 2.12f, 0.36f}, 0.50f) < d + 0.08f) {
        float d_head = sd_ellipsoid(p, {0.0f, 2.22f, 0.08f}, {0.20f, 0.175f, 0.24f});
        d_head = smin(d_head, sd_ellipsoid(mp, {0.185f, 2.10f, 0.18f}, {0.085f, 0.070f, 0.11f}), 0.03f);
        Vector3 p_uj(p.x, (p.y - 2.07f) * 1.55f + 2.07f, p.z);
        float d_upper = sd_round_cone(p_uj, {0.0f, 2.08f, 0.18f}, {0.0f, 2.05f, 0.74f}, 0.165f, 0.085f) / 1.55f;
        d_upper = smax(d_upper, 2.008f - p.y, 0.012f);
        d_upper = smin(d_upper, sd_capsule(mp, {0.145f, 2.025f, 0.22f}, {0.072f, 2.018f, 0.72f}, 0.022f), 0.012f);
        Vector3 p_lj(p.x, (p.y - 1.95f) * 1.65f + 1.95f, p.z);
        float d_lower = sd_round_cone(p_lj, {0.0f, 1.96f, 0.16f}, {0.0f, 1.94f, 0.71f}, 0.145f, 0.070f) / 1.65f;
        d_lower = smax(d_lower, p.y - 1.988f, 0.010f);
        d_head = smin(d_head, std::min(d_upper, d_lower), 0.032f);
        d_head = smin(d_head, sd_capsule(mp, {0.055f, 2.25f, 0.25f}, {0.195f, 2.22f, 0.16f}, 0.038f), 0.018f);
        d_head = smin(d_head, sd_sphere(mp, {0.042f, 2.085f, 0.705f}, 0.026f), 0.012f);
        d = smin(d, d_head, 0.04f);
    }

    // Thick tail at root (r=0.165) curving to (0, 0.06, -1.00) with rings
    if (sd_capsule(p, {0.0f, 1.08f, -0.16f}, {0.0f, 0.06f, -1.00f}, 0.22f) < d + 0.08f) {
        const Vector3 t0(0.0f, 1.08f, -0.16f);
        const Vector3 t1(0.0f, 0.65f, -0.48f);
        const Vector3 t2(0.0f, 0.22f, -0.78f);
        const Vector3 t3(0.0f, 0.06f, -1.00f);
        float d_tail = sd_round_cone(p, t0, t1, 0.165f, 0.115f);
        d_tail = smin(d_tail, sd_round_cone(p, t1, t2, 0.115f, 0.070f), 0.05f);
        d_tail = smin(d_tail, sd_round_cone(p, t2, t3, 0.070f, 0.028f), 0.04f);
        if (p.z < -0.22f && p.y < 1.15f) {
            d_tail -= 0.008f * std::sin((p.y * 1.1f - p.z * 1.4f) * 28.0f);
        }
        d = smin(d, smax(d_tail, -p.y, 0.012f), 0.055f);
    }

    // Shoulder scales (bounded)
    if (sd_box(mp, {0.34f, 1.85f, -0.02f}, {0.16f, 0.12f, 0.08f}, 0.0f) < d + 0.05f) {
        for (int sc = 0; sc < 4; ++sc) {
            const float sx = 0.24f + sc * 0.065f;
            const float sy = 1.90f - sc * 0.035f;
            d = smin(d, sd_ellipsoid(mp, {sx, sy, -0.02f}, {0.035f, 0.024f, 0.042f}), 0.012f);
        }
    }

    // Belly scale bands in SKIN material: curved downward in the middle, smoothstepped to 0 over 0.08 at sides
    if (sd_box(p, {0.0f, 1.44f, 0.18f}, {0.34f, 0.34f, 0.14f}, 0.0f) < d + 0.05f) {
        for (int b = 0; b < 9; ++b) {
            const float by = 1.72f - b * 0.068f;
            const float hw = 0.26f - std::abs(b - 3.5f) * 0.016f;
            // Curve lower edge downward in the middle
            const float dip = 0.028f * (1.0f - clampf((mp.x * mp.x) / (hw * hw), 0.0f, 1.0f));
            const float band_y = p.y - (by - dip);
            const float side_fade = 1.0f - smoothstepf(hw - 0.08f, hw, mp.x);
            if (side_fade > 0.01f) {
                const float area = std::max(std::abs(band_y) - 0.024f, 0.06f - p.z);
                const float step_h = (0.008f + 0.006f * clampf((0.024f - band_y) / 0.048f, 0.0f, 1.0f)) * side_fade;
                d = smin(d, sd_laid_on(d, area, step_h, 0.008f), 0.009f);
            }
        }
    }

    SculptSample res{d, SKIN};

    // Eyes, mouth groove, nostrils, teeth (bounded to head)
    if (sd_sphere(p, {0.0f, 2.08f, 0.42f}, 0.42f) < res.dist + 0.06f) {
        res = op_subtract(res, sd_ellipsoid(mp, {0.155f, 2.185f, 0.235f}, {0.062f, 0.042f, 0.058f}), DARKSKIN, 0.010f);
        const float d_ulid = sd_capsule(mp, {0.115f, 2.212f, 0.265f}, {0.185f, 2.208f, 0.205f}, 0.018f);
        const float d_llid = sd_capsule(mp, {0.118f, 2.158f, 0.260f}, {0.182f, 2.160f, 0.205f}, 0.016f);
        res = op_smooth_union(res, {std::min(d_ulid, d_llid), SKIN}, 0.010f);
        res = op_union(res, {sd_ellipsoid(mp, {0.155f, 2.185f, 0.240f}, {0.036f, 0.022f, 0.038f}), GLASS});

        res = op_subtract(res, sd_capsule(mp, {0.145f, 1.998f, 0.22f}, {0.065f, 1.995f, 0.72f}, 0.014f), DARKSKIN, 0.008f);
        res = op_subtract(res, sd_sphere(mp, {0.042f, 2.095f, 0.720f}, 0.014f), DARKSKIN, 0.006f);

        static constexpr float TOOTH_LEN[6] = {0.042f, 0.030f, 0.046f, 0.032f, 0.044f, 0.034f};
        for (int t = 0; t < 6; ++t) {
            const float tz = 0.26f + t * 0.082f;
            const float tx = 0.130f - t * 0.011f;
            res = op_smooth_union(res, {sd_round_cone(mp, {tx, 2.018f, tz}, {tx, 2.018f - TOOTH_LEN[t], tz}, 0.013f, 0.011f), CLAW}, 0.008f);
        }
    }

    // Continuous 2D sail fin plate (bounded to central X slab)
    if (sd_box(p, {0.0f, 1.38f, -0.42f}, {0.06f, 1.38f, 0.72f}, 0.0f) < res.dist + 0.05f) {
        res = op_smooth_union(res, {sd_tasoth_sail_fin(p), HARD}, 0.016f);
    }
    return res;
}

static SculptSample sculpt_tasoth_arm(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    const Vector3 sh(0.47f, 1.76f, 0.02f);
    const Vector3 el(0.68f, 1.38f, 0.00f);

    // 7 muscle/bone volumes: deltoid flowing into torso, bicep, tricep, brachialis, humerus, elbow point, shoulder scale row
    float d = sd_ellipsoid(p, sh + Vector3(-0.02f, 0.01f, 0.0f), {0.125f, 0.125f, 0.115f});
    d = smin(d, sd_round_cone(p, sh, sh.lerp(el, 0.48f), 0.115f, 0.085f), 0.04f);
    d = smin(d, sd_ellipsoid(p, sh.lerp(el, 0.50f) + Vector3(0.015f, 0.0f, 0.040f), {0.068f, 0.125f, 0.068f}), 0.03f); // Bicep
    d = smin(d, sd_ellipsoid(p, sh.lerp(el, 0.48f) + Vector3(0.025f, 0.01f, -0.040f), {0.070f, 0.125f, 0.065f}), 0.03f); // Tricep
    d = smin(d, sd_round_cone(p, sh.lerp(el, 0.45f), el, 0.085f, 0.078f), 0.03f);
    d = smin(d, sd_sphere(p, el, 0.088f), 0.022f);
    d = smin(d, sd_sphere(p, el + Vector3(0.030f, -0.015f, -0.040f), 0.040f), 0.018f); // Elbow point
    return {d, SKIN};
}

static SculptSample sculpt_tasoth_forearm(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    const Vector3 el(0.68f, 1.38f, 0.00f);
    const Vector3 wr(0.69f, 1.12f, 0.09f);
    const Vector3 pm(0.62f, 1.02f, 0.13f);

    // 7 volumes: elbow, brachioradialis, flexor, extensor, ulna tendon, wrist bones, palm
    float d = sd_sphere(p, el, 0.088f);
    d = smin(d, sd_ellipsoid(p, el.lerp(wr, 0.32f) + Vector3(0.028f, 0.0f, 0.028f), {0.072f, 0.105f, 0.070f}), 0.028f);
    d = smin(d, sd_ellipsoid(p, el.lerp(wr, 0.36f) + Vector3(-0.022f, 0.0f, -0.022f), {0.065f, 0.10f, 0.062f}), 0.028f);
    d = smin(d, sd_round_cone(p, el, wr, 0.082f, 0.062f), 0.025f);
    d = smin(d, sd_capsule(p, el + Vector3(0.038f, -0.02f, -0.025f), wr + Vector3(0.025f, 0.02f, -0.015f), 0.024f), 0.016f);
    d = smin(d, sd_ellipsoid(p, wr, {0.060f, 0.040f, 0.052f}), 0.018f);
    d = smin(d, sd_ellipsoid(p, (wr + pm) * 0.5f, {0.056f, 0.068f, 0.048f}), 0.018f);
    SculptSample res{d, SKIN};

    // 3 clawed fingers with knuckles + thumb
    for (int i = 0; i < 3; ++i) {
        const float oz = (i - 1) * 0.040f;
        const Vector3 kn = pm + Vector3( 0.020f,  0.020f, oz);
        const Vector3 md = pm + Vector3(-0.024f, -0.044f, oz + 0.025f);
        const Vector3 tp = pm + Vector3(-0.060f, -0.022f, oz + 0.016f);
        float df = smin(sd_sphere(p, kn, 0.022f), sd_capsule(p, kn, md, 0.020f), 0.009f);
        df = smin(df, smin(sd_sphere(p, md, 0.020f), sd_capsule(p, md, tp, 0.018f), 0.009f), 0.009f);
        res = op_smooth_union(res, {df, SKIN}, 0.010f);
        res = op_smooth_union(res, {sd_round_cone(p, tp, tp + Vector3(-0.040f, -0.015f, 0.010f), 0.015f, 0.011f), CLAW}, 0.008f);
    }
    res = op_smooth_union(res, {sd_capsule(p, pm + Vector3(-0.02f, 0.042f, 0.048f), pm + Vector3(-0.062f, 0.0f, 0.075f), 0.020f), SKIN}, 0.010f);
    return res;
}

static SculptSample sculpt_tasoth_leg(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    const Vector3 hip(0.22f, 1.14f,  0.00f);
    const Vector3 kn(0.32f,  0.64f,  0.08f);
    const Vector3 an(0.34f,  0.22f, -0.06f);
    const Vector3 heel(0.35f, 0.06f, -0.09f);
    const Vector3 ball(0.45f, 0.052f, 0.15f);

    // 8+ volumes: hip, powerful quad, hamstring, thigh scales, knee cap, shin bone, calf, heel, ankle bones
    float d = sd_sphere(p, hip, 0.150f);
    d = smin(d, sd_round_cone(p, hip, kn, 0.155f, 0.112f), 0.04f);
    d = smin(d, sd_ellipsoid(p, hip.lerp(kn, 0.42f) + Vector3(0.022f, 0.0f, 0.055f), {0.115f, 0.185f, 0.105f}), 0.04f); // Quad
    d = smin(d, sd_ellipsoid(p, hip.lerp(kn, 0.46f) + Vector3(0.0f, 0.0f, -0.048f), {0.105f, 0.17f, 0.095f}), 0.04f);   // Hamstring
    // Row of larger scales along outer thigh
    for (int sc = 0; sc < 4; ++sc) {
        const Vector3 sp = hip.lerp(kn, 0.22f + sc * 0.18f) + Vector3(0.115f - sc * 0.008f, 0.0f, 0.01f);
        d = smin(d, sd_ellipsoid(p, sp, {0.025f, 0.036f, 0.040f}), 0.012f);
    }
    d = smin(d, sd_ellipsoid(p, kn + Vector3(0.01f, 0.01f, 0.075f), {0.065f, 0.072f, 0.050f}), 0.022f); // Knee cap
    d = smin(d, sd_round_cone(p, kn, an, 0.105f, 0.078f), 0.03f);
    d = smin(d, sd_capsule(p, kn + Vector3(0.0f, -0.04f, 0.055f), an + Vector3(0.0f, 0.04f, 0.040f), 0.028f), 0.02f); // Shin bone
    d = smin(d, sd_ellipsoid(p, kn.lerp(an, 0.36f) + Vector3(0.01f, 0.0f, -0.055f), {0.088f, 0.145f, 0.085f}), 0.032f); // Calf
    d = smin(d, sd_sphere(p, an + Vector3( 0.055f, 0.0f, 0.01f), 0.034f), 0.018f);
    d = smin(d, sd_sphere(p, an + Vector3(-0.050f, 0.01f, 0.01f), 0.032f), 0.018f);
    d = smin(d, sd_round_cone(p, an, heel, 0.078f, 0.072f), 0.025f);
    d = smin(d, sd_round_cone(p, heel, ball, 0.072f, 0.082f), 0.028f);
    d = smax(d, -p.y, 0.012f);

    SculptSample res{d, SKIN};
    static constexpr float TTOES[3][2] = { {0.32f, 0.30f}, {0.52f, 0.36f}, {0.72f, 0.28f} };
    for (int t = 0; t < 3; ++t) {
        const Vector3 mid(mixf(ball.x, TTOES[t][0], 0.70f), 0.038f, mixf(ball.z, TTOES[t][1], 0.70f));
        const Vector3 tip(TTOES[t][0], 0.024f, TTOES[t][1]);
        res = op_smooth_union(res, {smax(sd_round_cone(p, ball, mid, 0.038f, 0.026f), -p.y, 0.010f), SKIN}, 0.014f);
        res = op_smooth_union(res, {smax(sd_round_cone(p, mid, tip, 0.024f, 0.011f), -p.y, 0.008f), CLAW}, 0.009f);
    }
    return res;
}

} // namespace

SculptSample sculpt_tasoth(UnitPart part, const Vector3 &p) {
    switch (part) {
        case UnitPart::Torso:        return sculpt_tasoth_torso(p);
        case UnitPart::LeftArm:      return sculpt_tasoth_arm(p, true);
        case UnitPart::RightArm:     return sculpt_tasoth_arm(p, false);
        case UnitPart::LeftForearm:  return sculpt_tasoth_forearm(p, true);
        case UnitPart::RightForearm: return sculpt_tasoth_forearm(p, false);
        case UnitPart::LeftLeg:      return sculpt_tasoth_leg(p, true);
        case UnitPart::RightLeg:     return sculpt_tasoth_leg(p, false);
    }
    return {10.0f, SKIN};
}

const UnitShape &shape_tasoth() {
    static const UnitShape s = {
        2.65f,
        {0.47f, 1.76f, 0.02f}, {0.68f, 1.38f, 0.00f}, {0.62f, 1.02f, 0.13f},
        {0.22f, 1.14f, 0.00f}, {0.16f, 1.42f, 0.36f},
        {
            make_box({-0.54f,  0.00f, -1.10f}, { 0.54f, 2.74f, 0.80f}),
            make_box({-0.84f,  1.26f, -0.18f}, {-0.34f, 1.94f, 0.20f}),
            make_box({ 0.34f,  1.26f, -0.18f}, { 0.84f, 1.94f, 0.20f}),
            make_box({-0.82f,  0.90f, -0.16f}, {-0.46f, 1.52f, 0.26f}),
            make_box({ 0.46f,  0.90f, -0.16f}, { 0.82f, 1.52f, 0.26f}),
            make_box({-0.78f, -0.04f, -0.18f}, {-0.04f, 1.32f, 0.42f}),
            make_box({ 0.04f, -0.04f, -0.18f}, { 0.78f, 1.32f, 0.42f})
        },
        {0.24f, 0.30f, 0.12f}, {0.92f, 0.34f, 0.04f}, {0.10f, 0.16f, 0.08f}, {0.38f, 0.40f, 0.36f},
        {0.01f, 0.01f, 0.02f}, {0.95f, 0.45f, 0.05f},
        {0.46f, 0.54f, 0.16f}, {0.14f, 0.28f, 0.08f}, {0.56f, 0.60f, 0.28f}, {0.84f, 0.82f, 0.64f},
        0.85f
    };
    return s;
}

} // namespace tftd
