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

static SculptSample sculpt_gillman_torso(const Vector3 &p) {
    const Vector3 mp(std::abs(p.x), p.y, p.z);

    // 1. BIG ANATOMY: Broad Creature-from-the-Black-Lagoon skull without neck, powerful chest/back
    float d_head = sd_ellipsoid(p, {0.0f, 2.36f, 0.08f}, {0.32f, 0.22f, 0.30f});
    d_head = smin(d_head, sd_ellipsoid(p, {0.0f, 2.18f, 0.11f}, {0.41f, 0.23f, 0.31f}), 0.06f);
    d_head = smin(d_head, sd_ellipsoid(p, {0.0f, 2.18f, 0.27f}, {0.28f, 0.13f, 0.16f}), 0.045f);
    d_head = smin(d_head, sd_capsule(mp, {0.04f, 2.38f, 0.32f}, {0.24f, 2.36f, 0.26f}, 0.052f), 0.03f);

    float d_body = sd_ellipsoid(p, {0.0f, 1.84f, 0.05f}, {0.49f, 0.34f, 0.27f});
    d_body = smin(d_body, sd_round_cone(mp, {0.16f, 2.12f, -0.02f}, {0.54f, 1.84f, 0.02f}, 0.18f, 0.165f), 0.06f);
    d_body = smin(d_body, sd_ellipsoid(mp, {0.22f, 1.82f, 0.22f}, {0.21f, 0.135f, 0.13f}), 0.045f);
    d_body = smin(d_body, sd_ellipsoid(mp, {0.26f, 1.82f, -0.15f}, {0.23f, 0.22f, 0.14f}), 0.05f);
    d_body = smin(d_body, sd_ellipsoid(p, {0.0f, 1.50f, 0.04f}, {0.31f, 0.24f, 0.24f}), 0.06f);
    d_body = smin(d_body, sd_ellipsoid(p, {0.0f, 1.22f, 0.02f}, {0.39f, 0.22f, 0.25f}), 0.055f);

    float d_all = smin(d_head, d_body, 0.06f);

    // Three overlapping curved gill flaps on each side of the head and neck
    for (int g = 0; g < 3; ++g) {
        const float gy = 2.26f - g * 0.105f;
        const float gx = 0.36f + g * 0.025f;
        const float gz = 0.06f - g * 0.035f;
        // Curved swept flap (flattened ellipsoid swept backward and slightly downward)
        float d_flap = sd_ellipsoid(mp, {gx + 0.03f, gy, gz}, {0.085f, 0.072f, 0.032f});
        d_flap = smin(d_flap, sd_ellipsoid(mp, {gx + 0.065f, gy - 0.025f, gz - 0.045f}, {0.055f, 0.060f, 0.024f}), 0.022f);
        d_all = smin(d_all, d_flap, 0.022f);
    }

    // Dorsal spine fin: 0.10m high with wavy outer edge and embedded spines
    static constexpr float GFIN[7][4] = {
        {2.36f, -0.18f, 2.44f, -0.28f},
        {2.20f, -0.22f, 2.26f, -0.33f},
        {2.02f, -0.24f, 2.06f, -0.35f},
        {1.84f, -0.23f, 1.86f, -0.34f},
        {1.66f, -0.22f, 1.67f, -0.32f},
        {1.48f, -0.21f, 1.48f, -0.30f},
        {1.32f, -0.19f, 1.32f, -0.26f}
    };
    float d_fin = 10.0f;
    for (int i = 0; i < 7; ++i) {
        const Vector3 b0(0.0f, GFIN[i][0], GFIN[i][1]);
        const Vector3 t0(0.0f, GFIN[i][2], GFIN[i][3]);
        d_fin = smin(d_fin, sd_round_cone(p, b0, t0, 0.022f, 0.012f), 0.012f);
        if (i + 1 < 7) {
            const Vector3 b1(0.0f, GFIN[i + 1][0], GFIN[i + 1][1]);
            const Vector3 t1(0.0f, GFIN[i + 1][2], GFIN[i + 1][3]);
            for (int s = 1; s <= 3; ++s) {
                const float f = static_cast<float>(s) * 0.25f;
                const float wave = 1.0f - 0.22f * std::sin(f * 3.14159265f);
                const Vector3 mb = b0.lerp(b1, f);
                const Vector3 mt = t0.lerp(t1, f);
                d_fin = smin(d_fin, sd_capsule(p, mb, mb.lerp(mt, wave), 0.014f), 0.012f);
            }
            d_fin = smin(d_fin, sd_capsule(p, b0, b1, 0.015f), 0.012f);
        }
    }
    d_all = smin(d_all, d_fin, 0.020f);

    SculptSample res{d_all, SKIN};

    // 2. MID FORMS: Big eyes in fleshy lids, wide lipped mouth + teeth, gill grooves
    const float d_sock = sd_ellipsoid(mp, {0.165f, 2.31f, 0.34f}, {0.082f, 0.068f, 0.065f});
    res = op_subtract(res, d_sock, DARKSKIN, 0.014f);
    const float d_ulid = sd_capsule(mp, {0.095f, 2.355f, 0.355f}, {0.230f, 2.345f, 0.315f}, 0.022f);
    const float d_llid = sd_capsule(mp, {0.105f, 2.260f, 0.355f}, {0.225f, 2.265f, 0.315f}, 0.020f);
    res = op_smooth_union(res, {std::min(d_ulid, d_llid), SKIN}, 0.012f);
    res = op_union(res, {sd_sphere(mp, {0.165f, 2.31f, 0.342f}, 0.056f), GLASS});

    const float d_ulip = sd_capsule(p, {-0.21f, 2.155f, 0.375f}, {0.21f, 2.155f, 0.375f}, 0.024f);
    const float d_llip = sd_capsule(p, {-0.19f, 2.100f, 0.365f}, {0.19f, 2.100f, 0.365f}, 0.024f);
    res = op_smooth_union(res, {std::min(d_ulip, d_llip), SKIN}, 0.014f);
    res = op_subtract(res, sd_ellipsoid(p, {0.0f, 2.128f, 0.385f}, {0.21f, 0.036f, 0.055f}), DARKSKIN, 0.009f);
    for (int t = -3; t <= 3; ++t) {
        const float tx = t * 0.050f;
        res = op_smooth_union(res, {sd_round_cone(p, {tx, 2.158f, 0.375f}, {tx, 2.118f, 0.382f}, 0.014f, 0.011f), CLAW}, 0.008f);
    }

    // Dark grooves tucked under the 3 gill flaps
    for (int g = 0; g < 3; ++g) {
        const float gy = 2.21f - g * 0.105f;
        const float gx = 0.35f + g * 0.025f;
        const float gz = 0.04f - g * 0.035f;
        res = op_subtract(res, sd_capsule(mp, {gx, gy, gz + 0.04f}, {gx + 0.07f, gy - 0.03f, gz - 0.06f}, 0.015f), DARKSKIN, 0.009f);
    }

    // Curved belly plates following the belly contour and overlapping by 0.012m
    for (int b = 0; b < 5; ++b) {
        const float by = 1.72f - b * 0.112f;
        const float hw = 0.30f - std::abs(b - 1.5f) * 0.025f;
        // Curved lower edge dipping down at centre
        const float curve_y = p.y - (by - 0.28f * p.x * p.x);
        const float area = sd_rect2(p.x, curve_y, hw, 0.050f, 0.032f);
        // Step thicker toward the lower edge so each plate clearly overlaps the one below by ~0.012
        const float overlap_h = 0.014f + 0.012f * clampf((0.05f - curve_y) / 0.10f, 0.0f, 1.0f);
        res = op_smooth_union(res, {sd_laid_on(d_all, std::max(area, 0.04f - p.z), overlap_h, 0.009f), SKIN}, 0.010f);
    }

    return res;
}

static SculptSample sculpt_gillman_arm(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    const Vector3 sh(0.55f, 1.80f, 0.02f);
    const Vector3 el(0.76f, 1.38f, 0.00f);

    // 7 joined volumes: deltoid flowing into torso, lateral head, bicep, tricep, brachialis, elbow ball, bony point
    float d = sd_ellipsoid(p, sh + Vector3(-0.02f, 0.02f, 0.0f), {0.155f, 0.145f, 0.145f});
    d = smin(d, sd_round_cone(p, sh, sh.lerp(el, 0.50f), 0.145f, 0.115f), 0.045f);
    d = smin(d, sd_ellipsoid(p, sh.lerp(el, 0.50f) + Vector3(0.02f, 0.01f, 0.055f), {0.088f, 0.14f, 0.088f}), 0.035f); // Bicep
    d = smin(d, sd_ellipsoid(p, sh.lerp(el, 0.48f) + Vector3(0.03f, 0.01f, -0.055f), {0.090f, 0.145f, 0.085f}), 0.035f); // Tricep
    d = smin(d, sd_round_cone(p, sh.lerp(el, 0.45f), el, 0.115f, 0.105f), 0.035f);
    d = smin(d, sd_sphere(p, el, 0.110f), 0.025f);
    d = smin(d, sd_sphere(p, el + Vector3(0.035f, -0.015f, -0.045f), 0.045f), 0.02f); // Elbow point
    return {d, SKIN};
}

static SculptSample sculpt_gillman_forearm(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    const Vector3 el(0.76f, 1.38f, 0.00f);
    const Vector3 wr(0.76f, 1.06f, 0.10f);
    const Vector3 pm(0.68f, 0.95f, 0.14f);

    // 7 joined volumes: elbow, brachioradialis, flexor, extensor, outer forearm fin, wrist, palm
    float d = sd_sphere(p, el, 0.110f);
    d = smin(d, sd_ellipsoid(p, el.lerp(wr, 0.30f) + Vector3(0.035f, 0.0f, 0.03f), {0.095f, 0.125f, 0.092f}), 0.03f);
    d = smin(d, sd_ellipsoid(p, el.lerp(wr, 0.35f) + Vector3(-0.025f, 0.0f, -0.025f), {0.085f, 0.12f, 0.082f}), 0.03f);
    d = smin(d, sd_round_cone(p, el, wr, 0.108f, 0.082f), 0.03f);
    // Forearm fin along outer/rear edge
    const float d_fin = sd_round_cone(p, el + Vector3(0.09f, -0.04f, -0.05f), wr + Vector3(0.07f, 0.05f, -0.02f), 0.028f, 0.016f);
    d = smin(d, d_fin, 0.022f);
    d = smin(d, sd_ellipsoid(p, (wr + pm) * 0.5f, {0.062f, 0.072f, 0.054f}), 0.02f);

    SculptSample res{d, SKIN};

    // Four curled fingers with knuckles, real webbing between fingers, pale claws
    Vector3 mid_pts[4];
    for (int i = 0; i < 4; ++i) {
        const float oz = (static_cast<float>(i) - 1.5f) * 0.038f;
        const Vector3 kn = pm + Vector3( 0.02f,  0.02f, oz);
        const Vector3 md = pm + Vector3(-0.022f, -0.042f, oz + 0.025f);
        const Vector3 tp = pm + Vector3(-0.060f, -0.022f, oz + 0.016f);
        mid_pts[i] = md;
        float df = sd_sphere(p, kn, 0.023f);
        df = smin(df, sd_capsule(p, kn, md, 0.021f), 0.010f);
        df = smin(df, sd_capsule(p, md, tp, 0.019f), 0.009f);
        res = op_smooth_union(res, {df, SKIN}, 0.010f);
        res = op_smooth_union(res, {sd_round_cone(p, tp, tp + Vector3(-0.032f, -0.012f, 0.008f), 0.015f, 0.011f), CLAW}, 0.008f);
    }
    for (int i = 0; i < 3; ++i) {
        res = op_smooth_union(res, {sd_capsule(p, mid_pts[i], mid_pts[i + 1], 0.013f), DARKSKIN}, 0.010f);
    }
    res = op_smooth_union(res, {sd_capsule(p, pm + Vector3(-0.02f, 0.045f, 0.05f), pm + Vector3(-0.065f, 0.0f, 0.08f), 0.022f), SKIN}, 0.010f);
    return res;
}

static SculptSample sculpt_gillman_leg(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    const Vector3 hip(0.24f, 1.20f,  0.02f);
    const Vector3 kn(0.35f,  0.66f,  0.08f);
    const Vector3 an(0.38f,  0.22f, -0.04f);
    const Vector3 heel(0.39f, 0.06f, -0.05f);
    const Vector3 ball(0.49f, 0.055f, 0.15f);

    // 8 joined muscle/bone volumes: hip, quad, hamstring, knee cap, shin, calf + calf fin, ankle bones, foot arch
    float d = sd_sphere(p, hip, 0.17f);
    d = smin(d, sd_round_cone(p, hip, kn, 0.175f, 0.130f), 0.045f);
    d = smin(d, sd_ellipsoid(p, hip.lerp(kn, 0.45f) + Vector3(0.02f, 0.0f, 0.055f), {0.125f, 0.19f, 0.115f}), 0.04f); // Quad
    d = smin(d, sd_ellipsoid(p, hip.lerp(kn, 0.48f) + Vector3(0.0f, 0.0f, -0.050f), {0.115f, 0.18f, 0.105f}), 0.04f); // Hamstring
    d = smin(d, sd_ellipsoid(p, kn + Vector3(0.01f, 0.01f, 0.085f), {0.075f, 0.082f, 0.055f}), 0.025f);                 // Knee cap
    d = smin(d, sd_round_cone(p, kn, an, 0.125f, 0.095f), 0.035f);
    d = smin(d, sd_ellipsoid(p, kn.lerp(an, 0.38f) + Vector3(0.015f, 0.0f, -0.065f), {0.105f, 0.16f, 0.10f}), 0.035f); // Calf
    // Calf fin on outer/rear side
    const float d_cfin = sd_round_cone(p, kn + Vector3(0.11f, -0.08f, -0.06f), an + Vector3(0.09f, 0.08f, -0.05f), 0.032f, 0.018f);
    d = smin(d, d_cfin, 0.022f);
    // Ankle bones & foot arch standing firmly on y = 0
    d = smin(d, sd_sphere(p, an + Vector3( 0.065f, 0.0f, 0.01f), 0.040f), 0.02f);
    d = smin(d, sd_sphere(p, an + Vector3(-0.060f, 0.01f, 0.01f), 0.038f), 0.02f);
    d = smin(d, sd_round_cone(p, an, heel, 0.092f, 0.082f), 0.025f);
    d = smin(d, sd_round_cone(p, heel, ball, 0.082f, 0.095f), 0.03f);
    d = smax(d, -p.y, 0.012f);

    SculptSample res{d, SKIN};

    // Three thick clawed toes standing on y = 0 with real webbing bridges (no blue disc)
    static constexpr float TOES[3][2] = { {0.34f, 0.30f}, {0.53f, 0.34f}, {0.72f, 0.28f} };
    Vector3 toe_mid[3];
    for (int t = 0; t < 3; ++t) {
        const Vector3 mid(mixf(ball.x, TOES[t][0], 0.68f), 0.044f, mixf(ball.z, TOES[t][1], 0.68f));
        const Vector3 tip(TOES[t][0], 0.028f, TOES[t][1]);
        toe_mid[t] = mid;
        const float dt = smax(sd_round_cone(p, ball, mid, 0.044f, 0.032f), -p.y, 0.010f);
        const float dc = smax(sd_round_cone(p, mid, tip, 0.028f, 0.012f), -p.y, 0.008f);
        res = op_smooth_union(res, {dt, SKIN}, 0.016f);
        res = op_smooth_union(res, {dc, CLAW}, 0.009f);
    }
    // Webbing membranes stretching between adjacent toes only
    for (int w = 0; w < 2; ++w) {
        const Vector3 a = ball.lerp(toe_mid[w], 0.72f);
        const Vector3 b = ball.lerp(toe_mid[w + 1], 0.72f);
        const float d_web = smax(sd_capsule(p, a, b, 0.020f), -p.y, 0.009f);
        res = op_smooth_union(res, {d_web, DARKSKIN}, 0.014f);
    }
    return res;
}

} // namespace

SculptSample sculpt_gillman(UnitPart part, const Vector3 &p) {
    switch (part) {
        case UnitPart::Torso:        return sculpt_gillman_torso(p);
        case UnitPart::LeftArm:      return sculpt_gillman_arm(p, true);
        case UnitPart::RightArm:     return sculpt_gillman_arm(p, false);
        case UnitPart::LeftForearm:  return sculpt_gillman_forearm(p, true);
        case UnitPart::RightForearm: return sculpt_gillman_forearm(p, false);
        case UnitPart::LeftLeg:      return sculpt_gillman_leg(p, true);
        case UnitPart::RightLeg:     return sculpt_gillman_leg(p, false);
    }
    return {10.0f, SKIN};
}

const UnitShape &shape_gillman() {
    static const UnitShape s = {
        2.55f,
        {0.55f, 1.80f, 0.02f}, {0.76f, 1.38f, 0.00f}, {0.68f, 0.95f, 0.14f},
        {0.24f, 1.20f, 0.02f}, {0.16f, 1.48f, 0.38f},
        {
            make_box({-0.64f,  0.98f, -0.32f}, { 0.64f, 2.64f, 0.46f}),
            make_box({-0.92f,  1.24f, -0.18f}, {-0.38f, 1.98f, 0.20f}),
            make_box({ 0.38f,  1.24f, -0.18f}, { 0.92f, 1.98f, 0.20f}),
            make_box({-0.92f,  0.84f, -0.16f}, {-0.52f, 1.52f, 0.28f}),
            make_box({ 0.52f,  0.84f, -0.16f}, { 0.92f, 1.52f, 0.28f}),
            make_box({-0.78f, -0.04f, -0.18f}, {-0.04f, 1.40f, 0.40f}),
            make_box({ 0.04f, -0.04f, -0.18f}, { 0.78f, 1.40f, 0.40f})
        },
        {0.18f, 0.24f, 0.12f}, {0.20f, 0.30f, 0.14f}, {0.06f, 0.10f, 0.14f}, {0.35f, 0.40f, 0.42f},
        {0.01f, 0.01f, 0.02f}, {0.90f, 0.45f, 0.05f},
        {0.42f, 0.62f, 0.22f}, {0.12f, 0.28f, 0.10f}, {0.04f, 0.12f, 0.24f}, {0.82f, 0.80f, 0.62f},
        0.45f
    };
    return s;
}

} // namespace tftd
