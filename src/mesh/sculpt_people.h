#pragma once

#include "mesh/sculpt_ops.h"

#include <algorithm>
#include <cmath>

namespace tftd {

// Smooth union (k = 0.015) of `n` spindle-shaped cloth fold ridges from a[i] to b[i].
// Each fold tapers smoothly to near-zero at both ends and is thickest in the middle (r);
// place a/b slightly below the cloth surface so only 0.004..0.006 protrudes.
inline float fold_ridges(
    const godot::Vector3 &p,
    const godot::Vector3 *a,
    const godot::Vector3 *b,
    int n,
    float r
) {
    float d = 10.0f;
    for (int i = 0; i < n; ++i) {
        const godot::Vector3 ab = b[i] - a[i];
        const float l2 = ab.length_squared();
        const float t = (l2 > 1e-6f) ? clampf((p - a[i]).dot(ab) / l2, 0.0f, 1.0f) : 0.0f;
        const godot::Vector3 closest = a[i] + ab * t;
        const float s = std::sin(t * 3.14159265f);
        const float rad = r * (0.05f + 0.95f * s * s);
        d = smin(d, (p - closest).length() - rad, 0.015f);
    }
    return d;
}

// Detailed human head & neck (chin y = 2.21, crown y = 2.60, upright forehead at z = 0.140).
// Ears include helix rim, hollow concha, and rounded lobe. All skin ends cleanly at y = 2.02.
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

    // Upright flat forehead & face front plane at z = 0.140
    if (p.y > 2.22f && p.y < 2.55f && p.z > 0.06f) {
        d = smax(d, p.z - 0.140f, 0.020f);
    }

    // Subtle cheekbone swelling (<= 0.006) & soft chin knob
    d = smin(d, sd_ellipsoid(mp, {0.068f, 2.345f, 0.092f}, {0.034f, 0.022f, 0.026f}), 0.028f);
    d = smin(d, sd_ellipsoid(p,  {0.0f,   2.228f, 0.120f}, {0.025f, 0.018f, 0.020f}), 0.015f);

    // Nose: starts at eye line (y=2.382), rounder tip 0.024 in front of face (z=0.164), wings 0.022 wide
    float d_nose = sd_round_cone(p, {0.0f, 2.382f, 0.136f}, {0.0f, 2.334f, 0.158f}, 0.011f, 0.014f);
    d_nose = smin(d_nose, sd_sphere(p, {0.0f, 2.334f, 0.151f}, 0.013f), 0.008f);
    d_nose = smin(d_nose, sd_ellipsoid(mp, {0.014f, 2.328f, 0.148f}, {0.011f, 0.009f, 0.010f}), 0.008f);
    d = smin(d, d_nose, 0.012f);

    // Closed mouth (0.052 wide): upper & lower lips as flat ellipsoids + philtrum hollow
    const float d_ulip = sd_ellipsoid(p, {0.0f, 2.286f, 0.138f}, {0.026f, 0.008f, 0.011f});
    const float d_llip = sd_ellipsoid(p, {0.0f, 2.272f, 0.136f}, {0.024f, 0.009f, 0.011f});
    d = smin(d, std::min(d_ulip, d_llip), 0.008f);
    d = smax(d, -sd_capsule(p, {0.0f, 2.316f, 0.143f}, {0.0f, 2.294f, 0.143f}, 0.007f), 0.006f);

    // Ears with distinct helix outer rim, hollow concha, and rounded lobe
    const Vector3 ear_c(0.128f, 2.368f, -0.015f);
    float d_ear = sd_ellipsoid(mp, ear_c, {0.017f, 0.036f, 0.023f});
    // Raised outer helix rim curving over top and back of ear
    const float d_helix = sd_ring(mp, ear_c + Vector3(0.004f, 0.003f, -0.002f), {1.0f, 0.0f, 0.0f}, 0.024f, 0.007f);
    d_ear = smin(d_ear, smax(d_helix, ear_c.z - 0.002f + (mp.z - ear_c.z) * 0.2f - 0.015f, 0.005f), 0.006f);
    // Rounded ear lobe at bottom
    d_ear = smin(d_ear, sd_sphere(mp, ear_c + Vector3(0.001f, -0.032f, 0.002f), 0.012f), 0.006f);
    // Concha hollow
    d_ear = smax(d_ear, -sd_ellipsoid(mp, ear_c + Vector3(0.012f, -0.002f, 0.003f), {0.012f, 0.020f, 0.013f}), 0.006f);
    d = smin(d, d_ear, 0.010f);

    // Clean neck (radius 0.062) ending at y = 2.04 with subtle tendons contained inside the neck
    float d_neck = sd_round_cone(p, {0.0f, 2.25f, -0.015f}, {0.0f, 2.04f, -0.015f}, 0.060f, 0.062f);
    d_neck = smin(d_neck, sd_capsule(mp, {0.046f, 2.23f, 0.004f}, {0.024f, 2.07f, 0.034f}, 0.011f), 0.014f);
    d_neck = smax(d_neck, 2.02f - p.y, 0.012f);
    d = smin(d, d_neck, 0.025f);

    SculptSample res{d, SKIN};

    // Mouth line & tiny nostril hollows
    if (sd_sphere(p, {0.0f, 2.31f, 0.145f}, 0.09f) < res.dist + 0.03f) {
        const float d_mline = sd_ellipsoid(p, {0.0f, 2.279f, 0.144f}, {0.026f, 0.003f, 0.008f});
        res = op_subtract(res, d_mline, SKIN, 0.003f);
        res = op_subtract(res, sd_sphere(mp, {0.010f, 2.322f, 0.154f}, 0.006f), SKIN, 0.003f);
    }

    // Eyes: 0.012 deep socket, CLAW white eyeball r=0.0165, GLASS iris r=0.0075, SKIN lids, RUBBER brows
    const Vector3 eye_c(0.034f, 2.385f, 0.118f);
    if (sd_sphere(mp, eye_c, 0.075f) < res.dist + 0.03f) {
        const float d_sock = sd_ellipsoid(mp, eye_c + Vector3(0.0f, 0.0f, 0.018f), {0.024f, 0.016f, 0.018f});
        res = op_subtract(res, d_sock, SKIN, 0.006f);

        res = op_union(res, {sd_sphere(mp, eye_c, 0.0165f), CLAW});
        res = op_union(res, {sd_sphere(mp, eye_c + Vector3(0.0f, 0.0f, 0.0125f), 0.0075f), GLASS});

        const float d_ulid = sd_capsule(mp, eye_c + Vector3(-0.018f,  0.007f, 0.012f),
                                            eye_c + Vector3( 0.018f,  0.006f, 0.009f), 0.0055f);
        const float d_llid = sd_capsule(mp, eye_c + Vector3(-0.017f, -0.009f, 0.011f),
                                            eye_c + Vector3( 0.017f, -0.009f, 0.008f), 0.0050f);
        res = op_smooth_union(res, {std::min(d_ulid, d_llid), SKIN}, 0.005f);

        const float d_brow = sd_box(mp, {0.038f, 2.412f, 0.135f}, {0.024f, 0.0045f, 0.006f}, 0.003f);
        res = op_smooth_union(res, {d_brow, RUBBER}, 0.004f);
    }

    return res;
}

// Relaxed 5-fingered human hand with knuckles, palm crease, and flat CLAW fingernails (0.002 raised)
inline SculptSample person_hand(
    const godot::Vector3 &p,
    const godot::Vector3 &wrist,
    const godot::Vector3 &palm
) {
    using godot::Vector3;
    float d = sd_ellipsoid(p, (wrist + palm) * 0.5f, {0.036f, 0.052f, 0.042f});
    // Palm crease on inner (-X) side of palm
    d = smax(d, -sd_capsule(p, palm + Vector3(-0.034f, 0.012f, -0.028f), palm + Vector3(-0.034f, 0.002f, 0.028f), 0.006f), 0.005f);

    float d_nails = 10.0f;
    if (sd_sphere(p, palm, 0.16f) < d + 0.05f) {
        static constexpr float FLEN[4] = {0.088f, 0.098f, 0.092f, 0.074f};
        for (int i = 0; i < 4; ++i) {
            const float oz = (static_cast<float>(i) - 1.5f) * 0.024f;
            const Vector3 k = palm + Vector3(0.004f,  0.008f, oz);
            const Vector3 m = k + Vector3(-0.012f, -FLEN[i] * 0.55f, 0.010f);
            const Vector3 t = m + Vector3(-0.018f, -FLEN[i] * 0.45f, 0.005f);
            // Knuckle bump on dorsal (+X) side
            d = smin(d, sd_sphere(p, k + Vector3(0.010f, 0.004f, 0.0f), 0.012f), 0.007f);
            d = smin(d, smin(sd_capsule(p, k, m, 0.011f), sd_capsule(p, m, t, 0.0095f), 0.006f), 0.008f);
            // Flat fingernail (CLAW, ~0.002 proud of dorsal fingertip)
            d_nails = std::min(d_nails, sd_ellipsoid(p, t + Vector3(0.0085f, 0.004f, 0.0f), {0.003f, 0.007f, 0.0065f}));
        }
        const Vector3 th0 = palm + Vector3(-0.010f, 0.028f, 0.036f);
        const Vector3 th1 = palm + Vector3(-0.036f, -0.025f, 0.058f);
        d = smin(d, sd_capsule(p, th0, th1, 0.0125f), 0.008f);
        d_nails = std::min(d_nails, sd_ellipsoid(p, th1 + Vector3(0.007f, 0.004f, 0.008f), {0.004f, 0.007f, 0.006f}));
    }

    SculptSample res{d, SKIN};
    if (d_nails < 1.0f) {
        res = op_union(res, {d_nails, CLAW});
    }
    return res;
}

} // namespace tftd
