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
static float sd_tasoth_sail_fin(const Vector3 &p) {
    // {base_z, base_y (inside skull/spine/tail), tip_z, tip_y}
    static constexpr float FIN[13][4] = {
        { 0.14f, 2.22f,  0.22f, 2.34f}, // 0: forehead
        { 0.04f, 2.28f,  0.08f, 2.56f}, // 1: front crown
        {-0.06f, 2.28f, -0.06f, 2.66f}, // 2: highest peak behind head
        {-0.16f, 2.23f, -0.26f, 2.62f}, // 3: rear crown
        {-0.22f, 2.16f, -0.46f, 2.50f}, // 4: upper crest
        {-0.20f, 2.04f, -0.58f, 2.32f}, // 5: rear crest tip
        {-0.17f, 1.88f, -0.44f, 2.00f}, // 6: nape
        {-0.18f, 1.66f, -0.38f, 1.72f}, // 7: upper back
        {-0.17f, 1.42f, -0.34f, 1.44f}, // 8: mid back
        {-0.16f, 1.12f, -0.36f, 1.24f}, // 9: tail root
        {-0.38f, 0.78f, -0.54f, 0.94f}, // 10: upper tail
        {-0.66f, 0.38f, -0.78f, 0.50f}, // 11: mid tail
        {-0.94f, 0.10f, -1.02f, 0.20f}  // 12: lower tail
    };

    float d_sail = 10.0f;
    for (int i = 0; i < 13; ++i) {
        const Vector3 b0(0.0f, FIN[i][1], FIN[i][0]);
        const Vector3 t0(0.0f, FIN[i][3], FIN[i][2]);
        // Thick spine ray (radius 0.022 -> 0.012)
        d_sail = smin(d_sail, sd_round_cone(p, b0, t0, 0.022f, 0.012f), 0.012f);

        if (i + 1 < 13) {
            const Vector3 b1(0.0f, FIN[i + 1][1], FIN[i + 1][0]);
            const Vector3 t1(0.0f, FIN[i + 1][3], FIN[i + 1][2]);
            // Closed membrane between spines: 4 overlapping slabs with a scalloped (wavy) outer edge
            for (int s = 1; s <= 3; ++s) {
                const float f = static_cast<float>(s) * 0.25f;
                const float scallop = 1.0f - 0.18f * std::sin(f * 3.14159265f);
                const Vector3 mb = b0.lerp(b1, f);
                const Vector3 mt = t0.lerp(t1, f);
                const Vector3 edge = mb.lerp(mt, scallop);
                d_sail = smin(d_sail, sd_capsule(p, mb, edge, 0.015f), 0.012f);
            }
            // Continuous root bridge so the sail never separates along the tail
            d_sail = smin(d_sail, sd_capsule(p, b0, b1, 0.016f), 0.012f);
        }
    }
    return d_sail;
}

static SculptSample sculpt_tasoth_torso(const Vector3 &p) {
    const Vector3 mp(std::abs(p.x), p.y, p.z);

    // 1. BIG ANATOMY: Lean sinewy reptile torso, shoulder muscle cap covering arm root, ribs, hip bones
    float d = sd_ellipsoid(p, {0.0f, 1.72f, 0.02f}, {0.39f, 0.29f, 0.23f});
    d = smin(d, sd_round_cone(mp, {0.14f, 1.88f, -0.02f}, {0.48f, 1.76f, 0.02f}, 0.145f, 0.125f), 0.055f); // Shoulder cap
    d = smin(d, sd_ellipsoid(mp, {0.17f, 1.76f, 0.16f}, {0.175f, 0.115f, 0.105f}), 0.04f);                  // Pecs
    d = smin(d, sd_ellipsoid(mp, {0.20f, 1.74f, -0.14f}, {0.16f, 0.18f, 0.10f}), 0.045f);                   // Lats
    d = smin(d, sd_ellipsoid(p, {0.0f, 1.40f, 0.00f}, {0.29f, 0.22f, 0.195f}), 0.055f);                     // Lean waist
    d = smin(d, sd_ellipsoid(p, {0.0f, 1.14f, -0.02f}, {0.31f, 0.17f, 0.21f}), 0.05f);                      // Pelvis
    // Prominent hip bones (iliac crests) & ribs
    d = smin(d, sd_capsule(mp, {0.14f, 1.24f, 0.14f}, {0.31f, 1.22f, -0.04f}, 0.036f), 0.025f);
    for (int r = 0; r < 4; ++r) {
        const float ry = 1.62f - r * 0.062f;
        const float rw = 0.30f - r * 0.015f;
        d = smin(d, sd_capsule(mp, {0.08f, ry, 0.19f}, {rw, ry - 0.02f, 0.02f}, 0.025f), 0.020f);
    }

    // Neck with strong sternocleidomastoid tendons & throat skin folds
    float d_neck = sd_round_cone(p, {0.0f, 1.92f, -0.02f}, {0.0f, 2.18f, 0.08f}, 0.175f, 0.155f);
    d_neck = smin(d_neck, sd_capsule(mp, {0.12f, 2.16f, 0.06f}, {0.06f, 1.90f, 0.16f}, 0.038f), 0.025f); // Neck tendon
    d_neck = smin(d_neck, sd_capsule(mp, {0.09f, 2.18f, -0.08f}, {0.20f, 1.90f, -0.13f}, 0.058f), 0.035f); // Nape muscle
    // Throat skin folds under jaw
    for (int f = 0; f < 3; ++f) {
        const float fy = 1.96f - f * 0.045f;
        d_neck = smin(d_neck, sd_ellipsoid(p, {0.0f, fy, 0.18f - f * 0.015f}, {0.105f, 0.022f, 0.065f}), 0.016f);
    }
    d = smin(d, d_neck, 0.045f);

    // Crocodile head: cranium, cheek bones, jaw muscles (masseters), flat snout to z=0.75, separate lower jaw
    float d_head = sd_ellipsoid(p, {0.0f, 2.22f, 0.08f}, {0.20f, 0.175f, 0.24f});
    d_head = smin(d_head, sd_ellipsoid(mp, {0.185f, 2.10f, 0.18f}, {0.085f, 0.070f, 0.11f}), 0.03f); // Cheek / jaw muscle
    // Flattened upper snout with central bridge
    Vector3 p_uj(p.x, (p.y - 2.07f) * 1.55f + 2.07f, p.z);
    float d_upper = sd_round_cone(p_uj, {0.0f, 2.08f, 0.18f}, {0.0f, 2.05f, 0.74f}, 0.165f, 0.085f) / 1.55f;
    d_upper = smax(d_upper, 2.008f - p.y, 0.012f);
    // Gum ridge along upper jaw
    d_upper = smin(d_upper, sd_capsule(mp, {0.145f, 2.025f, 0.22f}, {0.072f, 2.018f, 0.72f}, 0.022f), 0.012f);
    // Separate lower jaw
    Vector3 p_lj(p.x, (p.y - 1.95f) * 1.65f + 1.95f, p.z);
    float d_lower = sd_round_cone(p_lj, {0.0f, 1.96f, 0.16f}, {0.0f, 1.94f, 0.71f}, 0.145f, 0.070f) / 1.65f;
    d_lower = smax(d_lower, p.y - 1.988f, 0.010f);
    d_head = smin(d_head, std::min(d_upper, d_lower), 0.032f);

    // Heavy brow ridges & nostril bumps at snout tip
    d_head = smin(d_head, sd_capsule(mp, {0.055f, 2.25f, 0.25f}, {0.195f, 2.22f, 0.16f}, 0.038f), 0.018f);
    d_head = smin(d_head, sd_sphere(mp, {0.042f, 2.085f, 0.705f}, 0.026f), 0.012f);
    d = smin(d, d_head, 0.04f);

    // Thick tail at root (r=0.16) curving to (0, 0.06, -1.00) with segmented rings
    const Vector3 t0(0.0f, 1.08f, -0.16f);
    const Vector3 t1(0.0f, 0.65f, -0.48f);
    const Vector3 t2(0.0f, 0.22f, -0.78f);
    const Vector3 t3(0.0f, 0.06f, -1.00f);
    float d_tail = sd_round_cone(p, t0, t1, 0.165f, 0.115f);
    d_tail = smin(d_tail, sd_round_cone(p, t1, t2, 0.115f, 0.070f), 0.05f);
    d_tail = smin(d_tail, sd_round_cone(p, t2, t3, 0.070f, 0.028f), 0.04f);
    // Tail rings (0.012 high ridges spaced along tail)
    if (p.z < -0.22f && p.y < 1.15f) {
        const float ring = std::sin((p.y * 1.1f - p.z * 1.4f) * 28.0f);
        d_tail -= 0.008f * ring;
    }
    d = smin(d, smax(d_tail, -p.y, 0.012f), 0.055f);

    // 3. SMALL FORMS: Rows of larger scales on shoulders & tail flanks
    for (int sc = 0; sc < 4; ++sc) {
        const float sx = 0.24f + sc * 0.065f;
        const float sy = 1.90f - sc * 0.035f;
        d = smin(d, sd_ellipsoid(mp, {sx, sy, -0.02f}, {0.035f, 0.024f, 0.042f}), 0.012f);
    }

    SculptSample res{d, SKIN};

    // 2. MID FORMS: Bony eye sockets with lids, slit eyes, mouth groove, uneven teeth, nostril holes
    res = op_subtract(res, sd_ellipsoid(mp, {0.155f, 2.185f, 0.235f}, {0.062f, 0.042f, 0.058f}), DARKSKIN, 0.010f);
    const float d_ulid = sd_capsule(mp, {0.115f, 2.212f, 0.265f}, {0.185f, 2.208f, 0.205f}, 0.018f);
    const float d_llid = sd_capsule(mp, {0.118f, 2.158f, 0.260f}, {0.182f, 2.160f, 0.205f}, 0.016f);
    res = op_smooth_union(res, {std::min(d_ulid, d_llid), SKIN}, 0.010f);
    res = op_union(res, {sd_ellipsoid(mp, {0.155f, 2.185f, 0.240f}, {0.036f, 0.022f, 0.038f}), GLASS});

    res = op_subtract(res, sd_capsule(mp, {0.145f, 1.998f, 0.22f}, {0.065f, 1.995f, 0.72f}, 0.014f), DARKSKIN, 0.008f);
    res = op_subtract(res, sd_sphere(mp, {0.042f, 2.095f, 0.720f}, 0.014f), DARKSKIN, 0.006f);

    // Uneven teeth growing from gum ridges along the whole jaw
    static constexpr float TOOTH_LEN[6] = {0.042f, 0.030f, 0.046f, 0.032f, 0.044f, 0.034f};
    for (int t = 0; t < 6; ++t) {
        const float tz = 0.26f + t * 0.082f;
        const float tx = 0.130f - t * 0.011f;
        res = op_smooth_union(res, {sd_round_cone(mp, {tx, 2.018f, tz}, {tx, 2.018f - TOOTH_LEN[t], tz}, 0.013f, 0.011f), CLAW}, 0.008f);
    }

    // 9 curved overlapping belly scale bands following the belly & fading out at sides
    for (int b = 0; b < 9; ++b) {
        const float by = 1.72f - b * 0.068f;
        const float hw = 0.28f - std::abs(b - 3.5f) * 0.018f;
        const float arch_y = p.y - (by - 0.24f * p.x * p.x);
        const float area = sd_rect2(p.x, arch_y, hw, 0.026f, 0.016f);
        const float side_fade = clampf(1.0f - (mp.x / std::max(hw, 0.1f)), 0.0f, 1.0f);
        if (side_fade > 0.05f) {
            res = op_smooth_union(res, {sd_laid_on(d, std::max(area, 0.05f - p.z), 0.009f * side_fade, 0.008f), DARKSKIN}, 0.009f);
        }
    }

    // Real sail fin (orange HARD)
    const float d_fin = sd_tasoth_sail_fin(p);
    res = op_smooth_union(res, {d_fin, HARD}, 0.018f);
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
