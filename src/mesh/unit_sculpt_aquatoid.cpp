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

    // 1. BIG ANATOMY: Egg cranium (r~0.42 wide at y=2.05) + flat, narrow grey-alien lower face (chin z <= 0.24)
    float d_head = sd_ellipsoid(p, {0.0f, 2.06f, -0.02f}, {0.42f, 0.35f, 0.38f});
    // Tapered cheekbones and flat narrow lower face
    d_head = smin(d_head, sd_ellipsoid(p, {0.0f, 1.92f, 0.08f}, {0.22f, 0.16f, 0.19f}), 0.05f);
    d_head = smin(d_head, sd_round_cone(p, {0.0f, 1.88f, 0.10f}, {0.0f, 1.72f, 0.16f}, 0.145f, 0.068f), 0.04f);
    // Flatten front of lower face so chin stays at z <= 0.24 and never forms a snout
    d_head = smax(d_head, p.z - (0.24f + std::max(0.0f, (p.y - 1.90f) * 0.9f)), 0.035f);
    // Cheekbones & heavy angry V-shaped brow ridge
    d_head = smin(d_head, sd_ellipsoid(mp, {0.19f, 1.88f, 0.20f}, {0.085f, 0.050f, 0.075f}), 0.03f);
    d_head = smin(d_head, sd_round_cone(mp, {0.02f, 1.97f, 0.36f}, {0.25f, 2.05f, 0.29f}, 0.046f, 0.052f), 0.028f);
    // Soft brain folds & veins on upper cranium
    if (p.y > 2.02f) {
        const float crown_mask = clampf((p.y - 2.02f) / 0.22f, 0.0f, 1.0f);
        const float fold = std::sin(mp.x * 26.0f + std::sin(p.z * 20.0f)) * std::cos(p.z * 22.0f);
        d_head -= 0.009f * fold * crown_mask;
    }

    // Thin neck with tendons
    float d_neck = sd_round_cone(p, {0.0f, 1.76f, -0.02f}, {0.0f, 1.46f, -0.03f}, 0.145f, 0.175f);
    d_neck = smin(d_neck, sd_capsule(mp, {0.10f, 1.74f, 0.04f}, {0.045f, 1.46f, 0.13f}, 0.034f), 0.022f);
    d_neck = smin(d_neck, sd_capsule(mp, {0.08f, 1.78f, -0.10f}, {0.16f, 1.46f, -0.14f}, 0.055f), 0.03f);

    // Narrow chest, collar bones, shoulder cap covering arm root, ribs, pot belly, pelvis
    float d_body = sd_ellipsoid(p, {0.0f, 1.32f, 0.00f}, {0.34f, 0.23f, 0.22f});
    d_body = smin(d_body, sd_round_cone(mp, {0.14f, 1.46f, -0.03f}, {0.46f, 1.36f, -0.04f}, 0.14f, 0.115f), 0.05f);
    d_body = smin(d_body, sd_ellipsoid(mp, {0.16f, 1.35f, 0.15f}, {0.16f, 0.10f, 0.10f}), 0.04f);
    d_body = smin(d_body, sd_capsule(mp, {0.04f, 1.45f, 0.15f}, {0.34f, 1.42f, 0.06f}, 0.028f), 0.018f);
    d_body = smin(d_body, sd_ellipsoid(mp, {0.17f, 1.34f, -0.17f}, {0.11f, 0.14f, 0.055f}), 0.03f);
    for (int r = 0; r < 4; ++r) {
        const float ry = 1.28f - r * 0.055f;
        const float rw = 0.27f - r * 0.018f;
        d_body = smin(d_body, sd_capsule(mp, {0.06f, ry, 0.18f}, {rw, ry - 0.02f, 0.03f}, 0.022f), 0.018f);
    }
    d_body = smin(d_body, sd_ellipsoid(p, {0.0f, 1.04f, 0.00f}, {0.20f, 0.18f, 0.16f}), 0.05f);
    d_body = smin(d_body, sd_ellipsoid(p, {0.0f, 0.99f, 0.11f}, {0.185f, 0.125f, 0.145f}), 0.045f);
    d_body = smin(d_body, sd_ellipsoid(p, {0.0f, 0.86f, 0.00f}, {0.24f, 0.14f, 0.18f}), 0.045f);
    d_body = smin(d_body, sd_ellipsoid(mp, {0.14f, 0.85f, -0.11f}, {0.11f, 0.11f, 0.10f}), 0.035f);

    float d_all = smin(smin(d_head, d_neck, 0.045f), d_body, 0.05f);
    SculptSample res{d_all, SKIN};

    // 2. MID FORMS: Deep eye sockets, glowing eyes with lids, small nostrils, clearly visible thin mouth
    const float d_socket = sd_ellipsoid(mp, {0.135f, 1.93f, 0.34f}, {0.088f, 0.058f, 0.075f});
    res = op_subtract(res, d_socket, DARKSKIN, 0.015f);
    const float d_ulid = sd_capsule(mp, {0.065f, 1.965f, 0.345f}, {0.205f, 1.975f, 0.315f}, 0.020f);
    const float d_llid = sd_capsule(mp, {0.075f, 1.895f, 0.340f}, {0.195f, 1.900f, 0.310f}, 0.018f);
    res = op_smooth_union(res, {std::min(d_ulid, d_llid), SKIN}, 0.010f);
    res = op_union(res, {sd_sphere(mp, {0.135f, 1.93f, 0.325f}, 0.042f), LAMP});

    // Small nostril slits clearly above the mouth
    const float d_nos = sd_capsule(mp, {0.018f, 1.845f, 0.245f}, {0.034f, 1.835f, 0.240f}, 0.013f);
    res = op_subtract(res, d_nos, DARKSKIN, 0.008f);

    // Thin mouth with raised lips clearly visible from the front at y=1.775, z~0.23
    const float d_lips = smin(
        sd_capsule(p, {-0.068f, 1.786f, 0.228f}, {0.068f, 1.786f, 0.228f}, 0.015f),
        sd_capsule(p, {-0.060f, 1.762f, 0.226f}, {0.060f, 1.762f, 0.226f}, 0.014f),
        0.008f
    );
    res = op_smooth_union(res, {d_lips, SKIN}, 0.012f);
    res = op_subtract(res, sd_capsule(p, {-0.066f, 1.774f, 0.240f}, {0.066f, 1.774f, 0.240f}, 0.014f), DARKSKIN, 0.008f);

    // Gill slits on neck
    for (int g = 0; g < 3; ++g) {
        const float gy = 1.63f - g * 0.052f;
        const float d_gill = sd_capsule(mp, {0.145f, gy, 0.05f}, {0.175f, gy - 0.018f, -0.05f}, 0.014f);
        res = op_subtract(res, d_gill, DARKSKIN, 0.008f);
    }

    // Upright pointed bony spine plates (0.10m high, leaning back) growing from raised skin rims
    // {base_y, base_z, tip_y, tip_z}
    static constexpr float PLATES[9][4] = {
        {2.25f,  0.26f, 2.34f,  0.20f}, // 0: forehead
        {2.36f,  0.11f, 2.46f,  0.03f}, // 1: front crown
        {2.39f, -0.05f, 2.49f, -0.13f}, // 2: crown
        {2.32f, -0.21f, 2.40f, -0.31f}, // 3: rear crown
        {2.16f, -0.33f, 2.22f, -0.43f}, // 4: occiput
        {1.95f, -0.32f, 1.99f, -0.42f}, // 5: upper nape
        {1.67f, -0.19f, 1.70f, -0.29f}, // 6: lower neck
        {1.36f, -0.21f, 1.38f, -0.31f}, // 7: upper back
        {1.06f, -0.16f, 1.07f, -0.26f}  // 8: lower spine
    };
    for (int i = 0; i < 9; ++i) {
        const Vector3 base(0.0f, PLATES[i][0], PLATES[i][1]);
        const Vector3 tip(0.0f,  PLATES[i][2], PLATES[i][3]);
        // Raised skin rim around root
        res = op_smooth_union(res, {sd_ellipsoid(p, base, {0.044f, 0.045f, 0.045f}), SKIN}, 0.016f);
        // Upright pointed plate (flattened in X, 0.10m tall, leaning back)
        const Vector3 p_flat(p.x * 1.8f, p.y, p.z);
        const float d_plate = sd_round_cone(p_flat, base, tip, 0.038f, 0.013f) / 1.8f;
        res = op_smooth_union(res, {d_plate, CLAW}, 0.009f);
    }

    return res;
}

static SculptSample sculpt_aquatoid_arm(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    const Vector3 sh(0.45f, 1.35f, -0.04f);
    const Vector3 el(0.60f, 0.98f, -0.02f);

    // 6+ joined muscle/bone volumes: deltoid flowing into torso, bicep, tricep, brachialis, humerus shaft, bony elbow
    float d = sd_ellipsoid(p, sh + Vector3(-0.02f, 0.01f, 0.0f), {0.11f, 0.11f, 0.10f}); // Deltoid cap
    d = smin(d, sd_round_cone(p, sh, sh.lerp(el, 0.45f), 0.095f, 0.068f), 0.035f);       // Deltoid taper
    d = smin(d, sd_ellipsoid(p, sh.lerp(el, 0.52f) + Vector3(0.01f, 0.0f, 0.028f), {0.055f, 0.11f, 0.058f}), 0.025f); // Bicep
    d = smin(d, sd_ellipsoid(p, sh.lerp(el, 0.48f) + Vector3(0.02f, 0.01f, -0.028f), {0.058f, 0.11f, 0.055f}), 0.025f); // Tricep
    d = smin(d, sd_round_cone(p, sh.lerp(el, 0.45f), el, 0.066f, 0.060f), 0.03f);         // Lower humerus
    d = smin(d, sd_sphere(p, el, 0.068f), 0.02f);                                         // Elbow joint ball
    d = smin(d, sd_sphere(p, el + Vector3(0.022f, -0.01f, -0.035f), 0.036f), 0.018f);     // Bony olecranon point
    return {d, SKIN};
}

static SculptSample sculpt_aquatoid_forearm(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    const Vector3 el(0.60f, 0.98f, -0.02f);
    const Vector3 wr(0.59f, 0.66f,  0.06f);
    const Vector3 pm(0.565f, 0.56f, 0.09f);

    // 7 joined volumes: elbow ball, brachioradialis, extensor, flexor, ulna ridge, wrist bones, palm
    float d = sd_sphere(p, el, 0.068f);
    d = smin(d, sd_ellipsoid(p, el.lerp(wr, 0.30f) + Vector3(0.022f, 0.0f, 0.022f), {0.058f, 0.105f, 0.058f}), 0.025f);
    d = smin(d, sd_ellipsoid(p, el.lerp(wr, 0.35f) + Vector3(-0.018f, 0.0f, -0.018f), {0.052f, 0.10f, 0.052f}), 0.025f);
    d = smin(d, sd_round_cone(p, el, wr, 0.064f, 0.046f), 0.025f);
    d = smin(d, sd_capsule(p, el + Vector3(0.03f, -0.02f, -0.02f), wr + Vector3(0.02f, 0.02f, -0.01f), 0.022f), 0.016f); // Ulna tendon
    d = smin(d, sd_ellipsoid(p, wr, {0.048f, 0.034f, 0.042f}), 0.016f); // Wrist bones
    d = smin(d, sd_ellipsoid(p, (wr + pm) * 0.5f, {0.050f, 0.065f, 0.044f}), 0.018f); // Palm

    SculptSample res{d, SKIN};

    // Four long fingers with knuckles curled as a fist around a grip + thumb + pale claws
    for (int i = 0; i < 4; ++i) {
        const float oz = (static_cast<float>(i) - 1.5f) * 0.032f;
        const Vector3 kn = pm + Vector3( 0.018f,  0.022f, oz);
        const Vector3 md = pm + Vector3(-0.025f, -0.042f, oz + 0.025f);
        const Vector3 tp = pm + Vector3(-0.060f, -0.022f, oz + 0.016f);
        float df = sd_sphere(p, kn, 0.020f); // Knuckle
        df = smin(df, sd_capsule(p, kn, md, 0.017f), 0.009f);
        df = smin(df, sd_sphere(p, md, 0.018f), 0.008f); // Mid knuckle
        df = smin(df, sd_capsule(p, md, tp, 0.015f), 0.008f);
        res = op_smooth_union(res, {df, SKIN}, 0.009f);
        res = op_smooth_union(res, {sd_round_cone(p, tp, tp + Vector3(-0.024f, 0.012f, -0.008f), 0.013f, 0.006f), CLAW}, 0.008f);
    }
    const Vector3 th0 = pm + Vector3(-0.018f, 0.042f, 0.042f);
    const Vector3 th1 = pm + Vector3(-0.060f, 0.002f, 0.068f);
    res = op_smooth_union(res, {sd_capsule(p, th0, th1, 0.018f), SKIN}, 0.010f);
    return res;
}

static SculptSample sculpt_aquatoid_leg(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    const Vector3 hip(0.17f, 0.85f,  0.00f);
    const Vector3 kn(0.18f,  0.58f,  0.04f);
    const Vector3 an(0.17f,  0.20f, -0.08f);
    const Vector3 heel(0.18f, 0.055f, -0.08f);
    const Vector3 ball(0.26f, 0.048f,  0.10f);

    // 8 joined muscle/bone volumes: hip, quad, hamstring, bony knee cap, shin/tibia, gastrocnemius calf, Achilles, ankle bones
    float d = sd_sphere(p, hip, 0.098f);
    d = smin(d, sd_round_cone(p, hip, kn, 0.098f, 0.076f), 0.03f);
    d = smin(d, sd_ellipsoid(p, hip.lerp(kn, 0.45f) + Vector3(0.012f, 0.0f, 0.032f), {0.075f, 0.13f, 0.070f}), 0.03f); // Quad
    d = smin(d, sd_ellipsoid(p, hip.lerp(kn, 0.48f) + Vector3(0.0f, 0.0f, -0.028f), {0.068f, 0.12f, 0.062f}), 0.03f);   // Hamstring
    d = smin(d, sd_ellipsoid(p, kn + Vector3(0.0f, 0.01f, 0.055f), {0.052f, 0.058f, 0.042f}), 0.02f);                   // Bony knee cap
    d = smin(d, sd_round_cone(p, kn, an, 0.078f, 0.056f), 0.025f);                                                      // Shin
    d = smin(d, sd_ellipsoid(p, kn.lerp(an, 0.36f) + Vector3(0.01f, 0.0f, -0.042f), {0.068f, 0.115f, 0.068f}), 0.028f); // Calf muscle
    d = smin(d, sd_capsule(p, kn.lerp(an, 0.55f) + Vector3(0.0f, 0.0f, -0.035f), heel + Vector3(0.0f, 0.02f, -0.02f), 0.024f), 0.018f); // Achilles
    // Ankle malleoli bones
    d = smin(d, sd_sphere(p, an + Vector3( 0.042f, 0.0f, 0.01f), 0.030f), 0.015f);
    d = smin(d, sd_sphere(p, an + Vector3(-0.040f, 0.01f, 0.01f), 0.028f), 0.015f);
    // Foot arch
    d = smin(d, sd_round_cone(p, an, heel, 0.058f, 0.058f), 0.02f);
    d = smin(d, sd_round_cone(p, heel, ball, 0.058f, 0.072f), 0.025f);
    d = smax(d, -p.y, 0.012f);

    SculptSample res{d, SKIN};

    // Three-toed feet with claws + real recessed webbing between toes
    static constexpr float TOES[3][2] = { {0.16f, 0.25f}, {0.27f, 0.28f}, {0.37f, 0.24f} };
    for (int t = 0; t < 3; ++t) {
        const Vector3 mid(mixf(ball.x, TOES[t][0], 0.70f), 0.038f, mixf(ball.z, TOES[t][1], 0.70f));
        const Vector3 tip(TOES[t][0], 0.024f, TOES[t][1]);
        const float dt = smax(sd_round_cone(p, ball, mid, 0.032f, 0.022f), -p.y, 0.010f);
        const float dc = smax(sd_round_cone(p, mid, tip, 0.020f, 0.011f), -p.y, 0.008f);
        res = op_smooth_union(res, {dt, SKIN}, 0.014f);
        res = op_smooth_union(res, {dc, CLAW}, 0.009f);
    }
    // Webbing bridges between toes (0-1 and 1-2)
    for (int w = 0; w < 2; ++w) {
        const Vector3 a(mixf(ball.x, TOES[w][0], 0.55f), 0.024f, mixf(ball.z, TOES[w][1], 0.55f));
        const Vector3 b(mixf(ball.x, TOES[w + 1][0], 0.55f), 0.024f, mixf(ball.z, TOES[w + 1][1], 0.55f));
        res = op_smooth_union(res, {smax(sd_capsule(p, a, b, 0.015f), -p.y, 0.008f), DARKSKIN}, 0.012f);
    }
    return res;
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
        2.45f,
        {0.45f, 1.35f, -0.04f}, {0.60f, 0.98f, -0.02f}, {0.565f, 0.56f, 0.09f},
        {0.17f, 0.85f,  0.00f}, {0.22f, 1.06f,  0.32f},
        {
            make_box({-0.54f,  0.72f, -0.48f}, { 0.54f, 2.52f, 0.46f}),
            make_box({-0.74f,  0.40f, -0.18f}, {-0.34f, 1.48f, 0.20f}),
            make_box({ 0.34f,  0.40f, -0.18f}, { 0.74f, 1.48f, 0.20f}),
            make_box({-0.74f,  0.40f, -0.18f}, {-0.46f, 1.10f, 0.22f}),
            make_box({ 0.46f,  0.40f, -0.18f}, { 0.74f, 1.10f, 0.22f}),
            make_box({-0.44f, -0.04f, -0.20f}, {-0.04f, 0.98f, 0.32f}),
            make_box({ 0.04f, -0.04f, -0.20f}, { 0.44f, 0.98f, 0.32f})
        },
        {0.025f, 0.56f, 0.42f}, {0.025f, 0.56f, 0.42f}, {0.02f, 0.14f, 0.14f}, {0.35f, 0.40f, 0.42f},
        {0.02f, 0.10f, 0.12f},  {0.95f, 0.28f, 0.02f},
        {0.025f, 0.56f, 0.42f}, {0.006f, 0.20f, 0.26f}, {0.02f, 0.14f, 0.14f}, {0.76f, 0.74f, 0.58f}
    };
    return s;
}

} // namespace tftd
