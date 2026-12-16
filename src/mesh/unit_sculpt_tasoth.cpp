#include "mesh/unit_sculpt_more.h"
#include "mesh/sculpt_ops.h"

#include <algorithm>
#include <array>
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
// 0.013 thick to each side, with a ridge and a point at each of the 13 spines.
static float sd_tasoth_sail_fin(const Vector3 &p) {
    static constexpr int NPTS = 14;
    static constexpr float PTS[NPTS][2] = {
        { 0.02f, 2.225f}, // skull top
        {-0.06f, 2.200f},
        {-0.11f, 2.130f},
        {-0.16f, 2.030f}, // neck
        {-0.22f, 1.930f},
        {-0.25f, 1.820f}, // nape
        {-0.24f, 1.680f},
        {-0.20f, 1.500f}, // back
        {-0.17f, 1.320f},
        {-0.25f, 1.150f}, // tail root
        {-0.40f, 0.920f},
        {-0.54f, 0.695f},
        {-0.81f, 0.245f},
        {-1.00f, 0.070f}  // tail tip
    };

    // Precomputed cumulative arc lengths for exact normalized parameter t in [0, 1]
    static const std::array<float, NPTS> cum_len = [] {
        std::array<float, NPTS> len{};
        for (int i = 1; i < NPTS; ++i) {
            len[i] = len[i - 1] + std::hypot(PTS[i][0] - PTS[i - 1][0], PTS[i][1] - PTS[i - 1][1]);
        }
        return len;
    }();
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

    // Crest: rises behind the brow, highest over the neck (t = 0.20), then falls along the back.
    float env;
    if (best_t < 0.20f) {
        const float u = best_t / 0.20f;
        env = 0.32f * (u * u * (3.0f - 2.0f * u));
    } else {
        const float u = (best_t - 0.20f) / 0.80f;
        env = mixf(0.32f, 0.10f, std::sqrt(u));
    }
    const float c = std::abs(std::cos(13.0f * 3.14159265f * best_t));
    // Swept-back spikes: the edge climbs toward the tail, then drops over the last fifth.
    const float saw = 13.0f * best_t - std::floor(13.0f * best_t);
    const float point = saw < 0.8f ? saw / 0.8f : (1.0f - saw) / 0.2f;
    const float h = 0.05f + env * (0.55f + 0.45f * point);

    // Smooth spine thickness bump: 0.013 membrane + 0.009 at the 13 spine peaks
    const float spine = c * c * c * c;
    const float thickness = 0.013f + 0.009f * spine;

    // Keep fin bounded on the inner side too (-0.06 - d) so it doesn't poke through the chest/belly
    const float d_2d = std::max(d - h, -0.06f - d);
    return std::max(d_2d, std::abs(p.x) - thickness) * 0.7f;
}

static SculptSample sculpt_tasoth_torso(const Vector3 &p) {
    const Vector3 mp(std::abs(p.x), p.y, p.z);

    // 1. BIG ANATOMY: Lean sinewy theropod torso, shoulder cap covering arm root, ribs, hip bones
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

    // Thick theropod neck: round cone (0, 1.84, -0.08) r=0.22 -> (0, 2.12, 0.02) r=0.175, smin 0.07,
    // 3 long muscle strands per side (r=0.045 -> 0.03, smin 0.03) + slack throat skin folds
    float d_neck = sd_round_cone(p, {0.0f, 1.84f, -0.08f}, {0.0f, 2.12f, 0.02f}, 0.22f, 0.175f);
    for (int m = 0; m < 3; ++m) {
        const float f = static_cast<float>(m) / 2.0f;
        const Vector3 top_pt(mixf(0.10f, 0.16f, f), mixf(2.06f, 2.02f, f), mixf(0.08f, -0.04f, f));
        const Vector3 bot_pt(mixf(0.16f, 0.34f, f), mixf(1.78f, 1.80f, f), mixf(0.12f, -0.08f, f));
        d_neck = smin(d_neck, sd_round_cone(mp, top_pt, bot_pt, 0.045f, 0.030f), 0.030f);
    }
    if (sd_sphere(p, {0.0f, 1.92f, 0.14f}, 0.18f) < d_neck + 0.05f) {
        for (int s = 0; s < 3; ++s) {
            const float sy = 2.00f - s * 0.045f;
            const float sz = 0.14f - s * 0.025f;
            d_neck = smin(d_neck, sd_ellipsoid(p, {0.0f, sy, sz}, {0.135f, 0.024f, 0.075f}), 0.024f);
        }
    }
    // Small throat frill fold behind jaw corner
    d_neck = smin(d_neck, sd_ellipsoid(mp, {0.165f, 1.93f, 0.02f}, {0.045f, 0.038f, 0.075f}), 0.020f);
    d = smin(d, d_neck, 0.070f);

    // Theropod head: skull (0, 2.15, 0.08) radii (0.165, 0.135, 0.21), deep blunt muzzle (squeezed x by 0.82)
    // from (0, 2.125, 0.20) r=0.135 to (0, 2.095, 0.47) r=0.092, strong lower jaw (squeezed x by 0.85)
    if (sd_sphere(p, {0.0f, 2.11f, 0.24f}, 0.48f) < d + 0.08f) {
        float d_skull = sd_ellipsoid(p, {0.0f, 2.15f, 0.08f}, {0.165f, 0.135f, 0.21f});

        // Muzzle with x squeezed by 0.82 and gentle pre-orbital hollow
        const Vector3 p_muz((p.x) / 0.82f, p.y, p.z);
        float d_muz = sd_round_cone(p_muz, {0.0f, 2.125f, 0.20f}, {0.0f, 2.095f, 0.47f}, 0.135f, 0.092f) * 0.82f;
        const float hollow = 0.012f * std::exp(-std::pow((p.z - 0.30f) / 0.055f, 2.0f));
        d_muz += hollow;

        // Strong lower jaw from (0, 2.00, 0.08) r=0.115 to (0, 1.965, 0.44) r=0.066, squeezed x by 0.85
        const Vector3 p_jaw((p.x) / 0.85f, p.y, p.z);
        float d_jaw = sd_round_cone(p_jaw, {0.0f, 2.00f, 0.08f}, {0.0f, 1.965f, 0.44f}, 0.115f, 0.066f) * 0.85f;

        // Hard angular jaw corner at (0.135, 2.00, 0.06) + big cheek muscle above it
        const float d_jcorner = sd_box(mp, {0.135f, 2.00f, 0.06f}, {0.042f, 0.036f, 0.048f}, 0.010f);
        const float d_cheek = sd_ellipsoid(mp, {0.155f, 2.075f, 0.11f}, {0.058f, 0.062f, 0.085f});

        // Soft bony brow arch over each socket, modelled INTO skull with smin 0.03, front 0.03 lower than back
        const float dy_brow = (0.235f - p.z) * 0.15f; // +0.015 at front (z=0.135), -0.015 at back (z=0.335) -> 0.03 drop front-to-back
        const float d_brow = sd_ellipsoid(mp, {0.108f, 2.218f + dy_brow, 0.215f}, {0.048f, 0.026f, 0.078f});

        // Two low bumps on the nose
        const float d_nbump = sd_ellipsoid(mp, {0.042f, 2.165f, 0.43f}, {0.028f, 0.018f, 0.036f});

        float d_head = smin(d_skull, d_muz, 0.045f);
        d_head = smin(d_head, d_jaw, 0.035f);
        d_head = smin(d_head, d_jcorner, 0.015f);
        d_head = smin(d_head, d_cheek, 0.035f);
        d_head = smin(d_head, d_brow, 0.045f);
        d_head = smin(d_head, d_nbump, 0.022f);

        d = smin(d, d_head, 0.070f);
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

    // Belly scale bands in SKIN material
    if (sd_box(p, {0.0f, 1.44f, 0.18f}, {0.34f, 0.34f, 0.14f}, 0.0f) < d + 0.05f) {
        for (int b = 0; b < 9; ++b) {
            const float by = 1.72f - b * 0.068f;
            const float hw = 0.26f - std::abs(b - 3.5f) * 0.016f;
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

    // Deep side-set sockets, recessed LAMP eyeballs with GLASS slit pupil, mouth wedge, nostrils & needle teeth
    if (sd_sphere(p, {0.0f, 2.11f, 0.28f}, 0.46f) < res.dist + 0.06f) {
        // Oval socket in DARKSKIN at (0.150, 2.175, 0.235) radii (0.045, 0.040, 0.060), smax 0.015
        const float d_sock = sd_ellipsoid(mp, {0.150f, 2.175f, 0.235f}, {0.045f, 0.040f, 0.060f});
        res = op_subtract(res, d_sock, DARKSKIN, 0.015f);

        // Eyeball r=0.027 in LAMP at (0.118, 2.175, 0.240) recessed inside socket + 0.010-wide vertical GLASS slit
        const Vector3 eye_c(0.118f, 2.175f, 0.240f);
        res = op_union(res, {sd_sphere(mp, eye_c, 0.027f), LAMP});
        res = op_union(res, {sd_ellipsoid(mp, eye_c + Vector3(0.021f, 0.0f, 0.006f), {0.010f, 0.022f, 0.008f}), GLASS});

        // Open mouth: a wedge cut right through the jaws, from the corner at z = 0.11 out past the nose
        if (p.z > 0.06f) {
            const float u = clampf((p.z - 0.11f) / 0.38f, 0.0f, 1.0f);
            const float d_cavity = smax(std::abs(p.y - 2.018f) - mixf(0.008f, 0.042f, u), 0.11f - p.z, 0.012f);
            res = op_subtract(res, d_cavity * 0.9f, DARKSKIN, 0.008f);
        }

        // Slanted nostril at (0.055, 2.130, 0.520)
        res = op_subtract(res, sd_capsule(mp, {0.052f, 2.142f, 0.515f}, {0.062f, 2.118f, 0.528f}, 0.010f), DARKSKIN, 0.005f);

        // Needle teeth along the lip, seven on the side and two around the nose, the lower ones in the gaps
        static constexpr float LIP[9][2] = {{0.084f, 0.165f}, {0.079f, 0.212f}, {0.074f, 0.259f}, {0.068f, 0.306f},
                                            {0.062f, 0.353f}, {0.055f, 0.400f}, {0.048f, 0.445f}, {0.036f, 0.484f},
                                            {0.012f, 0.503f}};
        const auto half_gap = [](float z) { return mixf(0.008f, 0.042f, clampf((z - 0.11f) / 0.38f, 0.0f, 1.0f)); };
        for (int i = 0; i < 9; ++i) {
            const float x = LIP[i][0], z = LIP[i][1], top = 2.018f + half_gap(z);
            const float room = 2.0f * half_gap(z);
            const float len = std::min((i % 3 == 0) ? 0.050f : 0.036f, room);
            res = op_union(res, {sd_round_cone(mp, {x, top + 0.018f, z}, {x, top - len, z - 0.008f}, 0.014f, 0.006f), CLAW});
            if (i < 8) {
                const float lx = 0.5f * (x + LIP[i + 1][0]) - 0.006f, lz = 0.5f * (z + LIP[i + 1][1]) - 0.008f;
                const float low = 2.018f - half_gap(lz);
                res = op_union(res, {sd_round_cone(mp, {lx, low - 0.018f, lz}, {lx, low + std::min(0.034f, 1.4f * half_gap(lz)), lz - 0.006f}, 0.013f, 0.006f), CLAW});
            }
        }
    }

    // Continuous sail fin plate (bounded to central X slab)
    if (sd_box(p, {0.0f, 1.38f, -0.44f}, {0.06f, 1.38f, 0.72f}, 0.0f) < res.dist + 0.05f) {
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
        /* cloth */      {0.20f, 0.24f, 0.09f},
        /* hard */       {0.58f, 0.20f, 0.17f},
        /* rubber */     {0.08f, 0.11f, 0.06f},
        /* metal */      {0.36f, 0.38f, 0.34f},
        /* glass */      {0.02f, 0.03f, 0.05f},
        /* lamp */      {0.60f, 0.20f, 0.02f},
        /* skin */       {0.36f, 0.41f, 0.21f},
        /* skin_dark */  {0.13f, 0.18f, 0.09f},
        /* darkskin */   {0.045f, 0.06f, 0.045f},
        /* claw */       {0.80f, 0.77f, 0.62f},
        /* skin_scales */ 0.85f
    };
    return s;
}

} // namespace tftd
