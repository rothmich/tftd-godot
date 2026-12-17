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

static SculptSample sculpt_aquatoid_torso(const Vector3 &p) {
    const Vector3 mp(std::abs(p.x), p.y, p.z);

    // 1. BIG BULBOUS CRANIUM (0.34 wide -> r=0.17, 0.36 deep -> r=0.18, bulging back & up),
    //    hunched forward over thin neck; narrow pointed chin, heavy angry brow, no spikes/horns
    float d_head = sd_ellipsoid(p, {0.0f, 1.88f, 0.12f}, {0.170f, 0.165f, 0.180f});
    // Rear cranium bulge (backwards & upward)
    d_head = smin(d_head, sd_ellipsoid(p, {0.0f, 1.94f, 0.02f}, {0.155f, 0.145f, 0.155f}), 0.050f);
    // Narrow lower face tapering to pointed chin
    d_head = smin(d_head, sd_round_cone(p, {0.0f, 1.79f, 0.20f}, {0.0f, 1.63f, 0.28f}, 0.105f, 0.038f), 0.035f);
    // Heavy angry brow slanting down toward centre
    d_head = smin(d_head, sd_round_cone(mp, {0.015f, 1.805f, 0.300f}, {0.125f, 1.845f, 0.245f}, 0.026f, 0.028f), 0.022f);

    // Thin neck leaning forward from hunched upper back
    const float d_neck = sd_round_cone(p, {0.0f, 1.69f, 0.17f}, {0.0f, 1.48f, 0.06f}, 0.056f, 0.068f);

    // Slim, hunched forward torso: narrow sloping shoulders, faint ribs, small pot belly, NO pecs/six-pack
    float d_body = sd_round_cone(p, {0.0f, 1.48f, 0.05f}, {0.0f, 1.18f, 0.02f}, 0.155f, 0.125f);
    d_body = smin(d_body, sd_round_cone(mp, {0.08f, 1.48f, 0.04f}, {0.26f, 1.40f, 0.04f}, 0.075f, 0.056f), 0.040f); // Narrow sloping shoulders
    d_body = smin(d_body, sd_ellipsoid(p, {0.0f, 1.06f, 0.06f}, {0.135f, 0.115f, 0.125f}), 0.045f); // Small pot belly
    d_body = smin(d_body, sd_ellipsoid(p, {0.0f, 0.90f, 0.00f}, {0.145f, 0.105f, 0.115f}), 0.040f); // Narrow pelvis

    // Faintly visible ribs
    if (sd_box(mp, {0.10f, 1.32f, 0.08f}, {0.12f, 0.14f, 0.12f}, 0.0f) < d_body + 0.04f) {
        for (int r = 0; r < 4; ++r) {
            const float ry = 1.40f - r * 0.046f;
            d_body = smin(d_body, sd_capsule(mp, {0.04f, ry, 0.16f}, {0.145f, ry - 0.015f, 0.04f}, 0.014f), 0.015f);
        }
    }

    const float d_all = smin(smin(d_head, d_neck, 0.032f), d_body, 0.045f);
    // Lighter yellow-green highlight patches on top of head & shoulders (HARD), else dark olive SKIN
    // The painting's lighter head and shoulders are light, not paint: a material border here showed as square patches.
    SculptSample res{d_all, SKIN};

    // 2. FACE: small deep-set eyes slanting down toward centre, 2 small nostril slits, small mouth slit with hard lip edge
    if (sd_sphere(p, {0.0f, 1.78f, 0.24f}, 0.24f) < res.dist + 0.05f) {
        // Slanted deep eye sockets + dark glossy eyes
        const float d_sock = sd_capsule(mp, {0.040f, 1.778f, 0.292f}, {0.095f, 1.808f, 0.262f}, 0.024f);
        res = op_subtract(res, d_sock, DARKSKIN, 0.009f);
        res = op_union(res, {sd_ellipsoid(mp, {0.068f, 1.792f, 0.270f}, {0.024f, 0.016f, 0.020f}), GLASS});

        // Two small nostril slits (no nose)
        res = op_subtract(res, sd_capsule(mp, {0.012f, 1.735f, 0.285f}, {0.022f, 1.725f, 0.280f}, 0.007f), DARKSKIN, 0.005f);

        // Small mouth slit with thin hard lip edge
        const float d_lip = sd_capsule(p, {-0.038f, 1.682f, 0.276f}, {0.038f, 1.682f, 0.276f}, 0.010f);
        res = op_smooth_union(res, {d_lip, SKIN}, 0.008f);
        res = op_subtract(res, sd_capsule(p, {-0.036f, 1.682f, 0.284f}, {0.036f, 1.682f, 0.284f}, 0.007f), DARKSKIN, 0.005f);
    }

    // 3. LOW CENTRAL RIDGE OF 3 SMALL ROUND KNOBS from forehead over crown (paler CLAW tinted green)
    if (sd_box(p, {0.0f, 2.02f, 0.12f}, {0.06f, 0.16f, 0.22f}, 0.0f) < res.dist + 0.05f) {
        static constexpr float KNOBS[3][2] = {
            {1.97f,  0.24f}, // forehead
            {2.04f,  0.14f}, // front crown
            {2.06f,  0.02f}  // mid crown
        };
        for (int k = 0; k < 3; ++k) {
            res = op_smooth_union(res, {sd_ellipsoid(p, {0.0f, KNOBS[k][0], KNOBS[k][1]}, {0.018f, 0.020f, 0.024f}), CLAW}, 0.012f);
        }
    }

    return res;
}

static SculptSample sculpt_aquatoid_arm(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    const Vector3 sh(0.26f, 1.40f,  0.04f);
    const Vector3 el(0.38f, 1.04f, -0.02f);

    // Long thin upper arm (r=0.040) + knobby elbow
    float d = sd_round_cone(p, sh, el, 0.042f, 0.038f);
    d = smin(d, sd_sphere(p, el, 0.048f), 0.015f); // Knobby elbow
    return {d, SKIN};
}

static SculptSample sculpt_aquatoid_forearm(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    const Vector3 el(0.38f, 1.04f, -0.02f);
    const Vector3 wr(0.36f, 0.68f,  0.10f);
    const Vector3 pm(0.34f, 0.60f,  0.14f);

    // Long thin forearm (r=0.035) + hand with 3 long thin fingers and a thumb
    float d = smin(sd_sphere(p, el, 0.046f), sd_round_cone(p, el, wr, 0.036f, 0.028f), 0.015f);
    d = smin(d, sd_ellipsoid(p, (wr + pm) * 0.5f, {0.028f, 0.042f, 0.032f}), 0.012f);

    if (sd_sphere(p, pm, 0.18f) < d + 0.04f) {
        for (int i = 0; i < 3; ++i) {
            const float oz = (static_cast<float>(i) - 1.0f) * 0.026f;
            const Vector3 k = pm + Vector3(0.004f, 0.002f, oz);
            const Vector3 m = k + Vector3(-0.014f, -0.062f, 0.018f);
            const Vector3 t = m + Vector3(-0.022f, -0.056f, 0.010f);
            d = smin(d, smin(sd_capsule(p, k, m, 0.010f), sd_capsule(p, m, t, 0.008f), 0.006f), 0.008f);
        }
        d = smin(d, sd_capsule(p, pm + Vector3(-0.010f, 0.022f, 0.032f), pm + Vector3(-0.042f, -0.026f, 0.058f), 0.010f), 0.008f);
    }
    return {d, SKIN};
}

static SculptSample sculpt_aquatoid_leg(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    const Vector3 hip(0.11f, 0.88f,  0.00f);
    const Vector3 kn(0.15f,  0.48f, -0.06f); // Backward-bent look at the knee
    const Vector3 an(0.16f,  0.12f, -0.02f);
    const Vector3 ball(0.17f, 0.035f, 0.12f);

    float d = smin(sd_sphere(p, hip, 0.062f), sd_round_cone(p, hip, kn, 0.060f, 0.042f), 0.022f);
    d = smin(d, sd_sphere(p, kn, 0.046f), 0.015f);
    d = smin(d, sd_round_cone(p, kn, an, 0.042f, 0.030f), 0.020f);
    d = smin(d, sd_round_cone(p, an, ball, 0.032f, 0.038f), 0.015f);

    // Long foot with 3 webbed toes
    if (sd_box(p, {0.17f, 0.03f, 0.18f}, {0.14f, 0.06f, 0.14f}, 0.0f) < d + 0.04f) {
        const Vector3 t0(0.11f, 0.018f, 0.25f);
        const Vector3 t1(0.17f, 0.018f, 0.27f);
        const Vector3 t2(0.23f, 0.018f, 0.24f);
        d = smin(d, sd_round_cone(p, ball, t0, 0.018f, 0.010f), 0.010f);
        d = smin(d, sd_round_cone(p, ball, t1, 0.018f, 0.010f), 0.010f);
        d = smin(d, sd_round_cone(p, ball, t2, 0.018f, 0.010f), 0.010f);
        // Thin webbing between the 3 toes
        const float web = smax(sd_ellipsoid(p, {0.17f, 0.016f, 0.19f}, {0.065f, 0.008f, 0.065f}), -p.y, 0.005f);
        d = smin(d, web, 0.012f);
    }

    return {smax(d, -p.y, 0.008f), SKIN};
}

} // namespace

SculptSample sculpt_aquatoid(UnitPart part, const Vector3 &p) {
    switch (part) {
        case UnitPart::Torso:        return sculpt_aquatoid_torso(p);
        case UnitPart::LeftArm:      return sculpt_aquatoid_arm(p, true);
        case UnitPart::RightArm:     return sculpt_aquatoid_arm(p, false);
        case UnitPart::LeftForearm:  return sculpt_aquatoid_forearm(p, true);
        case UnitPart::RightForearm: return sculpt_aquatoid_forearm(p, false);
        case UnitPart::LeftLeg:      return sculpt_aquatoid_leg(p, true);
        case UnitPart::RightLeg:     return sculpt_aquatoid_leg(p, false);
    }
    return {10.0f, SKIN};
}

const UnitShape &shape_aquatoid() {
    static const UnitShape s = {
        2.10f,
        {0.26f, 1.40f,  0.04f}, {0.38f, 1.04f, -0.02f}, {0.34f, 0.60f,  0.14f},
        {0.11f, 0.88f,  0.00f}, {0.14f, 1.10f,  0.34f},
        {
            make_box({-0.36f, 0.78f, -0.22f}, { 0.36f, 2.16f, 0.36f}),
            make_box({-0.46f, 0.96f, -0.12f}, {-0.18f, 1.50f, 0.14f}),
            make_box({ 0.18f, 0.96f, -0.12f}, { 0.46f, 1.50f, 0.14f}),
            make_box({-0.46f, 0.44f, -0.10f}, {-0.24f, 1.12f, 0.26f}),
            make_box({ 0.24f, 0.44f, -0.10f}, { 0.46f, 1.12f, 0.26f}),
            make_box({-0.28f, -0.04f, -0.16f}, {-0.02f, 0.98f, 0.32f}),
            make_box({ 0.02f, -0.04f, -0.16f}, { 0.28f, 0.98f, 0.32f})
        },
        /* cloth */       {0.04f, 0.10f, 0.03f},
        /* hard */        {0.12f, 0.22f, 0.05f},
        /* rubber */      {0.02f, 0.05f, 0.02f},
        /* metal */       {0.35f, 0.38f, 0.34f},
        /* glass */       {0.01f, 0.02f, 0.01f},
        /* lamp */        {0.75f, 0.85f, 0.20f},
        /* skin */        {0.07f, 0.15f, 0.045f},
        /* skin_dark */   {0.02f, 0.05f, 0.02f},
        /* darkskin */    {0.015f, 0.035f, 0.015f},
        /* claw */        {0.14f, 0.26f, 0.06f},
        /* skin_scales */  0.0f
    };
    return s;
}

} // namespace tftd
