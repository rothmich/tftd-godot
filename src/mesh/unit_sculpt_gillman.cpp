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

    // 1. HOOD & SKULL: Thick skin hood (~0.05 thick) framing the head from crown down sides over collar bones
    float d_hood = sd_ellipsoid(p, {0.0f, 2.24f, 0.04f}, {0.37f, 0.25f, 0.29f});
    // Sweep hood sides down over neck/collar onto upper chest
    d_hood = smin(d_hood, sd_round_cone(mp, {0.26f, 2.24f, 0.02f}, {0.34f, 1.90f, 0.08f}, 0.135f, 0.125f), 0.055f);
    d_hood = smin(d_hood, sd_round_cone(mp, {0.14f, 2.04f, 0.14f}, {0.28f, 1.92f, 0.18f}, 0.085f, 0.075f), 0.045f);
    // Carve an opening on the front of the hood so the face sits ~0.05 deep inside the hood frame
    const float face_cut = sd_ellipsoid(p, {0.0f, 2.23f, 0.26f}, {0.23f, 0.155f, 0.14f});
    d_hood = smax(d_hood, -face_cut, 0.030f);

    // Three rounded crest lobes on top of crown, middle one larger and pointing back
    float d_crest = sd_round_cone(p, {0.0f, 2.40f, 0.12f}, {0.0f, 2.53f, -0.16f}, 0.080f, 0.045f); // Middle lobe
    d_crest = smin(d_crest, sd_round_cone(mp, {0.13f, 2.36f, 0.10f}, {0.18f, 2.45f, -0.12f}, 0.062f, 0.036f), 0.035f);
    d_crest = smin(d_crest, sd_ellipsoid(p, {0.0f, 2.45f, 0.08f}, {0.15f, 0.055f, 0.12f}), 0.040f);
    d_hood = smin(d_hood, d_crest, 0.045f);

    // 2. BROAD CHEST & HUGE ROUND SHOULDERS: 2 separated squarish pecs with spiral scale relief, narrow waist
    float d_body = sd_ellipsoid(p, {0.0f, 1.84f, 0.04f}, {0.46f, 0.28f, 0.24f});
    // Huge round shoulders
    float d_sh = sd_ellipsoid(mp, {0.50f, 1.86f, 0.02f}, {0.195f, 0.185f, 0.205f});
    d_sh = smin(d_sh, sd_round_cone(mp, {0.16f, 2.04f, -0.02f}, {0.50f, 1.86f, 0.02f}, 0.15f, 0.15f), 0.060f);
    d_body = smin(d_body, d_sh, 0.060f);

    // Two clearly separated squarish breast muscles
    const Vector3 pec_c(0.185f, 1.84f, 0.21f);
    float d_pec = sd_ellipsoid(mp, pec_c, {0.165f, 0.135f, 0.105f});
    d_body = smin(d_body, d_pec, 0.035f);
    // Mid-chest vertical groove separating left and right pecs
    d_body = smax(d_body, -sd_ellipsoid(p, {0.0f, 1.84f, 0.27f}, {0.035f, 0.16f, 0.055f}), 0.045f);

    // Narrow waist + lower torso
    d_body = smin(d_body, sd_ellipsoid(p, {0.0f, 1.52f, 0.03f}, {0.28f, 0.18f, 0.21f}), 0.065f);
    d_body = smin(d_body, sd_ellipsoid(p, {0.0f, 1.20f, 0.02f}, {0.36f, 0.20f, 0.23f}), 0.055f);
    // Back lats & spine ridge
    d_body = smin(d_body, sd_ellipsoid(mp, {0.24f, 1.80f, -0.14f}, {0.20f, 0.19f, 0.12f}), 0.050f);
    d_body = smin(d_body, sd_round_cone(p, {0.0f, 2.02f, -0.20f}, {0.0f, 1.25f, -0.20f}, 0.035f, 0.028f), 0.030f);

    float d_all = smin(d_hood, d_body, 0.060f);
    SculptSample res{d_all, SKIN};

    // 3. FACE: Dark (DARKSKIN) face inside hood, heavy frowning brow, narrow horizontal LAMP eye slits,
    //    broad flat nose ridge, wide closed fish mouth with thick downturned lips (no open grin, no teeth)
    if (sd_sphere(p, {0.0f, 2.22f, 0.22f}, 0.32f) < res.dist + 0.06f) {
        const float d_face_plate = sd_ellipsoid(p, {0.0f, 2.22f, 0.19f}, {0.21f, 0.145f, 0.14f});
        res = op_smooth_union(res, {d_face_plate, DARKSKIN}, 0.030f);

        // Heavy frowning brow ridge
        const float d_brow = sd_round_cone(mp, {0.02f, 2.265f, 0.31f}, {0.145f, 2.300f, 0.262f}, 0.034f, 0.028f);
        res = op_smooth_union(res, {d_brow, DARKSKIN}, 0.025f);

        // Broad flat nose ridge
        const float d_nose = sd_ellipsoid(p, {0.0f, 2.225f, 0.305f}, {0.048f, 0.055f, 0.045f});
        res = op_smooth_union(res, {d_nose, DARKSKIN}, 0.022f);

        // Narrow horizontal LAMP eye slits (0.075 wide -> half-width 0.0375, 0.018 high -> half-height 0.009)
        const float d_eye_slit = sd_ellipsoid(mp, {0.105f, 2.245f, 0.295f}, {0.0375f, 0.009f, 0.020f});
        res = op_union(res, {d_eye_slit, LAMP});

        // Wide closed fish mouth with two thick downturned lips (0.17 wide -> half-width 0.085, corners turned DOWN)
        const float lip_curve = -0.026f * clampf((mp.x / 0.085f), 0.0f, 1.0f);
        const float d_ulip = sd_ellipsoid(p, {0.0f, 2.152f + lip_curve, 0.298f}, {0.100f, 0.018f, 0.024f});
        const float d_llip = sd_ellipsoid(p, {0.0f, 2.126f + lip_curve, 0.295f}, {0.095f, 0.018f, 0.024f});
        res = op_smooth_union(res, {std::min(d_ulip, d_llip), DARKSKIN}, 0.014f);
    }

    // 4. TURTLE-LIKE BELLY PLATES: 8 overlapping horizontal plates in HARD from y=1.45 down to groin,
    //    narrower at waist, widening into a shield below
    if (sd_box(p, {0.0f, 1.24f, 0.18f}, {0.34f, 0.28f, 0.16f}, 0.0f) < res.dist + 0.05f) {
        for (int i = 0; i < 8; ++i) {
            const float t = static_cast<float>(i) / 7.0f; // 0 at y=1.45, 1 at groin y=1.03
            const float py = mixf(1.45f, 1.03f, t);
            // Waist pinch around t=0.25, wider shield toward lower belly
            const float half_w = (t < 0.35f) ? mixf(0.22f, 0.17f, t / 0.35f)
                                             : mixf(0.17f, 0.26f, (t - 0.35f) / 0.65f);
            const float arch_y = p.y - (py - 0.18f * p.x * p.x);
            const float plate_h = 0.032f; // ~0.06 total height per plate
            const float step_out = 0.010f + 0.008f * clampf((plate_h - arch_y) / (2.0f * plate_h), 0.0f, 1.0f);
            const float area = std::max(std::abs(arch_y) - plate_h, 0.08f - p.z);
            float d_pl = smax(d_all - step_out, area, 0.010f);
            d_pl = smax(d_pl, mp.x - half_w, 0.012f);
            res = op_smooth_union(res, {d_pl, HARD}, 0.012f);
        }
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
            make_box({-0.66f,  0.98f, -0.32f}, { 0.66f, 2.64f, 0.46f}),
            make_box({-0.92f,  1.24f, -0.18f}, {-0.38f, 1.98f, 0.20f}),
            make_box({ 0.38f,  1.24f, -0.18f}, { 0.92f, 1.98f, 0.20f}),
            make_box({-0.92f,  0.84f, -0.16f}, {-0.52f, 1.52f, 0.28f}),
            make_box({ 0.52f,  0.84f, -0.16f}, { 0.92f, 1.52f, 0.28f}),
            make_box({-0.78f, -0.04f, -0.18f}, {-0.04f, 1.40f, 0.40f}),
            make_box({ 0.04f, -0.04f, -0.18f}, { 0.78f, 1.40f, 0.40f})
        },
        /* cloth */       {0.18f, 0.24f, 0.12f},
        /* hard */        {0.36f, 0.20f, 0.13f},
        /* rubber */      {0.06f, 0.10f, 0.14f},
        /* metal */       {0.35f, 0.40f, 0.42f},
        /* glass */       {0.01f, 0.01f, 0.02f},
        /* lamp */        {0.75f, 0.70f, 0.25f},
        /* skin */        {0.27f, 0.44f, 0.16f},
        /* skin_dark */   {0.07f, 0.19f, 0.09f},
        /* darkskin */    {0.05f, 0.11f, 0.09f},
        /* claw */        {0.82f, 0.80f, 0.62f},
        /* skin_scales */  0.45f
    };
    return s;
}

} // namespace tftd
