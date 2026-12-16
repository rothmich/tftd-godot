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

    // 1. BIG ANATOMY: No neck; head sunk low between huge hunched shoulders pushed forward,
    //    shoulders rising up to eye height, strong muscles, visible ribs, gaunt waist & hips
    float d = sd_ellipsoid(p, {0.0f, 1.66f, 0.06f}, {0.43f, 0.29f, 0.25f});
    // Huge hunched shoulders rising up to eye height (~2.02) and pushed forward
    float d_sh = sd_round_cone(mp, {0.14f, 2.02f, 0.04f}, {0.55f, 1.72f, 0.08f}, 0.185f, 0.155f);
    d_sh = smin(d_sh, sd_ellipsoid(mp, {0.42f, 1.92f, 0.10f}, {0.21f, 0.18f, 0.21f}), 0.06f);
    d = smin(d, d_sh, 0.065f);

    d = smin(d, sd_ellipsoid(mp, {0.20f, 1.66f, 0.21f}, {0.19f, 0.12f, 0.12f}), 0.045f); // Pecs
    d = smin(d, sd_ellipsoid(p,  {0.0f, 1.36f, 0.03f}, {0.25f, 0.22f, 0.18f}), 0.055f); // Gaunt waist
    d = smin(d, sd_ellipsoid(p,  {0.0f, 1.12f, 0.02f}, {0.33f, 0.18f, 0.22f}), 0.050f); // Hips

    // Collar bones, shoulder blades, spine ridges, and ribs
    d = smin(d, sd_capsule(mp, {0.04f, 1.84f, 0.20f}, {0.38f, 1.80f, 0.12f}, 0.028f), 0.018f);
    d = smin(d, sd_ellipsoid(mp, {0.20f, 1.70f, -0.16f}, {0.135f, 0.165f, 0.068f}), 0.032f);
    if (sd_box(mp, {0.18f, 1.46f, 0.12f}, {0.18f, 0.16f, 0.14f}, 0.0f) < d + 0.05f) {
        for (int r = 0; r < 4; ++r) {
            const float ry = 1.56f - r * 0.065f;
            const float rw = 0.30f - r * 0.018f;
            d = smin(d, sd_capsule(mp, {0.06f, ry, 0.22f}, {rw, ry - 0.022f, 0.04f}, 0.024f), 0.018f);
        }
    }
    if (sd_capsule(p, {0.0f, 1.84f, -0.18f}, {0.0f, 1.20f, -0.18f}, 0.08f) < d + 0.05f) {
        for (int s = 0; s < 6; ++s) {
            const float sy = 1.80f - s * 0.11f;
            d = smin(d, sd_ellipsoid(p, {0.0f, sy, -0.19f}, {0.028f, 0.062f, 0.026f}), 0.040f);
        }
    }

    // Skull dome centred at (0, 1.98, 0.14), no beard of tentacles
    float d_head = sd_ellipsoid(p, {0.0f, 1.98f, 0.14f}, {0.23f, 0.20f, 0.24f});
    // Bony brow ridge above eye visor band
    d_head = smin(d_head, sd_capsule(mp, {0.02f, 2.065f, 0.36f}, {0.18f, 2.055f, 0.30f}, 0.036f), 0.022f);
    d = smin(d, d_head, 0.060f);

    // 9-10 ragged skin strands hanging from shoulders & upper back (0.12..0.20 long, >= 0.024 thick)
    if (sd_box(mp, {0.36f, 1.72f, -0.04f}, {0.34f, 0.26f, 0.24f}, 0.0f) < d + 0.06f) {
        static constexpr float FLAPS[7][4] = {
            // x, y_top, z, len
            {0.46f, 1.82f,  0.14f, 0.16f},
            {0.56f, 1.78f,  0.06f, 0.19f},
            {0.62f, 1.72f, -0.04f, 0.15f},
            {0.54f, 1.68f, -0.14f, 0.18f},
            {0.48f, 1.62f,  0.12f, 0.15f},
            {0.58f, 1.58f,  0.02f, 0.18f},
            {0.38f, 1.62f, -0.18f, 0.16f}
        };
        for (int i = 0; i < 7; ++i) {
            const Vector3 top_f(FLAPS[i][0], FLAPS[i][1], FLAPS[i][2]);
            const Vector3 bot_f(FLAPS[i][0] + 0.025f, FLAPS[i][1] - FLAPS[i][3], FLAPS[i][2] - 0.02f);
            d = smin(d, sd_round_cone(mp, top_f, bot_f, 0.026f, 0.013f), 0.016f);
        }
    }

    SculptSample res{d, SKIN};

    // Row of small yellow bony knobs (CLAW) down middle of forehead
    if (sd_sphere(p, {0.0f, 2.09f, 0.32f}, 0.18f) < res.dist + 0.05f) {
        for (int k = 0; k < 4; ++k) {
            const float ky = 2.16f - k * 0.026f;
            const float kz = 0.25f + k * 0.032f;
            res = op_smooth_union(res, {sd_ellipsoid(p, {0.0f, ky, kz}, {0.018f, 0.016f, 0.020f}), CLAW}, 0.008f);
        }
    }

    // Dark horizontal visor-like eye band (0.07 high) across face with two glowing red LAMP eyes inside
    if (sd_box(p, {0.0f, 2.01f, 0.34f}, {0.22f, 0.08f, 0.10f}, 0.0f) < res.dist + 0.05f) {
        const float d_band = std::max({
            std::abs(p.y - 2.01f) - 0.035f,
            mp.x - 0.17f,
            0.24f - p.z
        });
        res = op_subtract(res, d_band, DARKSKIN, 0.008f);
        res = op_union(res, {sd_sphere(mp, {0.085f, 2.01f, 0.285f}, 0.036f), LAMP});
    }

    // Big pink brain on top & back of head framed by a bone (CLAW) rim
    if (sd_sphere(p, {0.0f, 2.08f, 0.04f}, 0.30f) < res.dist + 0.05f) {
        float d_brain = sd_ellipsoid(p, {0.0f, 2.08f, 0.04f}, {0.22f, 0.17f, 0.21f});
        const float warped = mp.x + 0.035f * std::sin(p.y * 14.0f + p.z * 14.0f)
                                  + 0.035f * std::cos(p.z * 14.0f - mp.x * 14.0f);
        const float u = 70.0f * warped;
        const float fissure = std::exp(-(mp.x * mp.x) / 0.0007f) * 0.020f;
        d_brain = d_brain - 0.020f * std::sqrt(std::abs(std::sin(u))) + fissure;

        // Bone-coloured rim framing the brain opening
        const float rim_ring = std::abs(sd_ellipsoid(p, {0.0f, 2.02f, 0.10f}, {0.225f, 0.16f, 0.22f})) - 0.015f;
        const float d_rim = smax(smax(rim_ring, std::abs(d_brain) - 0.024f, 0.009f), 2.085f - p.y, 0.009f);
        res = op_smooth_union(res, {d_rim, CLAW}, 0.010f);
        res = op_smooth_union(res, {d_brain, HARD}, 0.012f);
    }

    // Single thick pink breathing trunk below eye band: ribbed collar at face, curves forward & down
    // to (0.05, 1.45, 0.42), ringed like a hose (spacing 0.045, depth 0.010), r=0.085->0.062,
    // ending in a wider open funnel mouth (r=0.09, dark inside)
    if (sd_capsule(p, {0.0f, 1.92f, 0.35f}, {0.05f, 1.45f, 0.42f}, 0.22f) < res.dist + 0.06f) {
        const Vector3 tr0(0.00f, 1.92f, 0.34f);
        const Vector3 tr1(0.02f, 1.76f, 0.44f);
        const Vector3 tr2(0.04f, 1.58f, 0.46f);
        const Vector3 tr3(0.05f, 1.45f, 0.42f);

        float d_tr = sd_round_cone(p, tr0, tr1, 0.085f, 0.076f);
        d_tr = smin(d_tr, sd_round_cone(p, tr1, tr2, 0.076f, 0.068f), 0.025f);
        d_tr = smin(d_tr, sd_round_cone(p, tr2, tr3, 0.068f, 0.062f), 0.025f);

        // Ribbed collar at face attachment
        d_tr = smin(d_tr, sd_ellipsoid(p, tr0 + Vector3(0.0f, 0.01f, 0.01f), {0.105f, 0.042f, 0.095f}), 0.018f);

        // Hose rings (spacing ~0.045, depth 0.010) along trunk length
        const float prog = clampf((1.92f - p.y) / 0.47f, 0.0f, 1.0f);
        const float ring_wave = std::cos((prog * 0.47f / 0.045f) * 6.2831853f);
        d_tr += 0.010f * std::max(0.0f, ring_wave);

        // The end turns forward and flares into an open funnel, dark inside
        const Vector3 axis = Vector3(0.25f, -0.62f, 0.74f).normalized();
        float d_funnel = sd_round_cone(p, tr3, tr3 + axis * 0.12f, 0.060f, 0.112f);
        d_funnel = smax(d_funnel, (p - tr3).dot(axis) - 0.100f, 0.012f);
        d_tr = smin(d_tr, d_funnel, 0.020f);
        res = op_smooth_union(res, {d_tr, HARD}, 0.014f);

        const float d_bore = sd_round_cone(p, tr3 + axis * 0.02f, tr3 + axis * 0.13f, 0.034f, 0.092f);
        res = op_subtract(res, d_bore, DARKSKIN, 0.008f);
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
            make_box({-0.68f,  0.86f, -0.32f}, { 0.68f, 2.36f, 0.56f}),
            make_box({-0.92f,  1.08f, -0.18f}, {-0.38f, 1.84f, 0.20f}),
            make_box({ 0.38f,  1.08f, -0.18f}, { 0.92f, 1.84f, 0.20f}),
            make_box({-0.92f,  0.68f, -0.16f}, {-0.52f, 1.38f, 0.28f}),
            make_box({ 0.52f,  0.68f, -0.16f}, { 0.92f, 1.38f, 0.28f}),
            make_box({-0.78f, -0.04f, -0.18f}, {-0.04f, 1.30f, 0.40f}),
            make_box({ 0.04f, -0.04f, -0.18f}, { 0.78f, 1.30f, 0.40f})
        },
        /* cloth */      {0.34f, 0.40f, 0.38f},
        /* hard */       {0.76f, 0.30f, 0.42f},
        /* rubber */     {0.12f, 0.24f, 0.26f},
        /* metal */      {0.38f, 0.42f, 0.44f},
        /* glass */      {0.02f, 0.04f, 0.05f},
        /* lamp */       {0.95f, 0.10f, 0.08f},
        /* skin */       {0.42f, 0.50f, 0.47f},
        /* skin_dark */  {0.14f, 0.27f, 0.28f},
        /* darkskin */   {0.08f, 0.22f, 0.24f},
        /* claw */       {0.78f, 0.76f, 0.64f},
        /* skin_scales */ 0.0f
    };
    return s;
}

} // namespace tftd
