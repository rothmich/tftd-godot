#pragma once

#include "mesh/sculpt_ops.h"

#include <algorithm>
#include <cmath>

namespace tftd {

// Smooth union (k = 0.015) of `n` oblique, tapering cloth fold ridges from a[i] (r) to b[i] (0.3*r).
// Join the returned distance to the cloth surface with smin(d_cloth, d_folds, 0.02f).
inline float fold_ridges(
    const godot::Vector3 &p,
    const godot::Vector3 *a,
    const godot::Vector3 *b,
    int n,
    float r
) {
    float d = 10.0f;
    const float r_end = 0.3f * r;
    for (int i = 0; i < n; ++i) {
        d = smin(d, sd_round_cone(p, a[i], b[i], r, r_end), 0.015f);
    }
    return d;
}

// Detailed human head & neck (chin y = 2.21, crown y = 2.60, front face z = 0.135..0.145).
// `jaw_width` scales the jaw/lower-face width (1.0 = standard).
inline SculptSample human_head(const godot::Vector3 &p, float jaw_width = 1.0f) {
    using godot::Vector3;
    const Vector3 mp(std::abs(p.x), p.y, p.z);

    // 1. Skull ellipsoid + jaw rami + lower face fill
    float d = sd_ellipsoid(p, {0.0f, 2.43f, -0.02f}, {0.125f, 0.165f, 0.160f});
    const float jw = jaw_width;
    const Vector3 ear_pt(0.098f * jw, 2.36f, -0.01f);
    const Vector3 chin_pt(0.034f * jw, 2.225f, 0.105f);
    float d_jaw = sd_round_cone(mp, ear_pt, chin_pt, 0.030f, 0.026f);
    d_jaw = smin(d_jaw, sd_ellipsoid(p, {0.0f, 2.31f, 0.045f}, {0.098f * jw, 0.115f, 0.098f}), 0.028f);
    d = smin(d, d_jaw, 0.025f);

    // Upright flat forehead & face front plane around z = 0.138..0.144
    if (p.y > 2.22f && p.y < 2.54f && p.z > 0.06f) {
        const float face_z = 0.142f - 0.008f * clampf((p.y - 2.40f) / 0.14f, 0.0f, 1.0f);
        d = smax(d, p.z - face_z, 0.022f);
    }

    // Soft cheekbone swelling (0.008) & soft chin knob
    d = smin(d, sd_ellipsoid(mp, {0.072f, 2.345f, 0.108f}, {0.040f, 0.026f, 0.036f}), 0.022f);
    d = smin(d, sd_ellipsoid(p,  {0.0f,   2.228f, 0.122f}, {0.026f, 0.018f, 0.022f}), 0.015f);

    // Nose: narrow bridge (0.012), tip at z = 0.178, wings 0.022 wide
    float d_nose = sd_round_cone(p, {0.0f, 2.395f, 0.140f}, {0.0f, 2.332f, 0.174f}, 0.012f, 0.013f);
    d_nose = smin(d_nose, sd_ellipsoid(mp, {0.015f, 2.326f, 0.156f}, {0.011f, 0.009f, 0.011f}), 0.008f);
    d = smin(d, d_nose, 0.012f);

    // Closed mouth (0.052 wide): upper & lower lips as flat ellipsoids + philtrum dimple
    const float d_ulip = sd_ellipsoid(p, {0.0f, 2.286f, 0.138f}, {0.026f, 0.008f, 0.012f});
    const float d_llip = sd_ellipsoid(p, {0.0f, 2.272f, 0.136f}, {0.024f, 0.009f, 0.012f});
    d = smin(d, std::min(d_ulip, d_llip), 0.008f);
    // Philtrum hollow between nose and upper lip
    d = smax(d, -sd_capsule(p, {0.0f, 2.318f, 0.144f}, {0.0f, 2.294f, 0.144f}, 0.007f), 0.006f);

    // Ears with outer rim and hollow
    const Vector3 ear_c(0.128f, 2.365f, -0.015f);
    float d_ear = sd_ellipsoid(mp, ear_c, {0.018f, 0.036f, 0.024f});
    d_ear = smax(d_ear, -sd_ellipsoid(mp, ear_c + Vector3(0.012f, 0.0f, 0.004f), {0.012f, 0.022f, 0.014f}), 0.006f);
    d = smin(d, d_ear, 0.010f);

    // Neck (radius 0.062) with two sternocleidomastoid tendons & collarbone hint
    float d_neck = sd_round_cone(p, {0.0f, 2.25f, -0.015f}, {0.0f, 2.02f, -0.015f}, 0.060f, 0.066f);
    d_neck = smin(d_neck, sd_capsule(mp, {0.052f, 2.24f, 0.005f}, {0.026f, 2.04f, 0.055f}, 0.016f), 0.014f);
    d_neck = smin(d_neck, sd_capsule(mp, {0.025f, 2.04f, 0.058f}, {0.165f, 2.02f, 0.025f}, 0.015f), 0.014f);
    d = smin(d, d_neck, 0.025f);

    SculptSample res{d, SKIN};

    // Mouth line (0.004 high) & tiny nostril hollows
    if (sd_sphere(p, {0.0f, 2.31f, 0.145f}, 0.09f) < res.dist + 0.03f) {
        const float d_mline = sd_ellipsoid(p, {0.0f, 2.279f, 0.145f}, {0.026f, 0.003f, 0.008f});
        res = op_subtract(res, d_mline, SKIN, 0.003f);
        res = op_subtract(res, sd_sphere(mp, {0.010f, 2.320f, 0.162f}, 0.006f), SKIN, 0.003f);
    }

    // Eyes: 0.012 deep socket, CLAW white eyeball r=0.0165 at (0.034, 2.385, 0.118),
    // GLASS iris r=0.0075 on front, thin SKIN upper/lower eyelids (r=0.005), thin RUBBER eyebrows
    const Vector3 eye_c(0.034f, 2.385f, 0.118f);
    if (sd_sphere(mp, eye_c, 0.075f) < res.dist + 0.03f) {
        const float d_sock = sd_ellipsoid(mp, eye_c + Vector3(0.0f, 0.0f, 0.018f), {0.024f, 0.016f, 0.018f});
        res = op_subtract(res, d_sock, SKIN, 0.006f);

        res = op_union(res, {sd_sphere(mp, eye_c, 0.0165f), CLAW});
        res = op_union(res, {sd_sphere(mp, eye_c + Vector3(0.0f, 0.0f, 0.0125f), 0.0075f), GLASS});

        // Upper lid covering upper third of eyeball + lower lid
        const float d_ulid = sd_capsule(mp, eye_c + Vector3(-0.018f,  0.007f, 0.012f),
                                            eye_c + Vector3( 0.018f,  0.006f, 0.009f), 0.0055f);
        const float d_llid = sd_capsule(mp, eye_c + Vector3(-0.017f, -0.009f, 0.011f),
                                            eye_c + Vector3( 0.017f, -0.009f, 0.008f), 0.0050f);
        res = op_smooth_union(res, {std::min(d_ulid, d_llid), SKIN}, 0.005f);

        // Thin flat eyebrow strip (RUBBER)
        const float d_brow = sd_box(mp, {0.038f, 2.412f, 0.136f}, {0.024f, 0.0045f, 0.006f}, 0.003f);
        res = op_smooth_union(res, {d_brow, RUBBER}, 0.004f);
    }

    return res;
}

// Relaxed 5-fingered human hand
inline SculptSample person_hand(
    const godot::Vector3 &p,
    const godot::Vector3 &wrist,
    const godot::Vector3 &palm
) {
    using godot::Vector3;
    float d = sd_ellipsoid(p, (wrist + palm) * 0.5f, {0.036f, 0.052f, 0.042f});
    if (sd_sphere(p, palm, 0.16f) < d + 0.05f) {
        static constexpr float FLEN[4] = {0.088f, 0.098f, 0.092f, 0.074f};
        for (int i = 0; i < 4; ++i) {
            const float oz = (static_cast<float>(i) - 1.5f) * 0.024f;
            const Vector3 k = palm + Vector3(0.004f,  0.008f, oz);
            const Vector3 m = k + Vector3(-0.012f, -FLEN[i] * 0.55f, 0.010f);
            const Vector3 t = m + Vector3(-0.018f, -FLEN[i] * 0.45f, 0.005f);
            d = smin(d, smin(sd_capsule(p, k, m, 0.011f), sd_capsule(p, m, t, 0.0095f), 0.006f), 0.008f);
        }
        const Vector3 th0 = palm + Vector3(-0.010f, 0.028f, 0.036f);
        const Vector3 th1 = palm + Vector3(-0.036f, -0.025f, 0.058f);
        d = smin(d, sd_capsule(p, th0, th1, 0.0125f), 0.008f);
    }
    return {d, SKIN};
}

} // namespace tftd
