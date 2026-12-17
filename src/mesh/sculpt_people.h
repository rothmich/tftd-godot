#pragma once

#include "mesh/sculpt_ops.h"

#include <algorithm>
#include <cmath>

namespace tftd {

// Smooth union (k = 0.015) of `n` spindle-shaped cloth fold ridges from a[i] to b[i].
// Each fold tapers to near-zero at both ends and is thickest in the middle (r).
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

// Realistic adult male head & neck (chin y = 2.24, crown y = 2.60, cheekbone width 0.25).
// Built from one smooth skull + jaw volume (smin k = 0.05) with shallow carved features.
// No beard geometry: stubble is tinted in the shader by position.
inline SculptSample human_head(
    const godot::Vector3 &p,
    float jaw_width = 1.0f,
    bool weathered = true
) {
    using godot::Vector3;
    const Vector3 mp(std::abs(p.x), p.y, p.z);

    // 1. ONE SMOOTH BASE HEAD: skull ellipsoid + tapered jaw block blended with k = 0.05
    float d_skull = sd_ellipsoid(p, {0.0f, 2.445f, -0.018f}, {0.118f, 0.155f, 0.148f});
    const float jw = jaw_width;
    float d_jaw = sd_box(p, {0.0f, 2.315f, 0.038f}, {0.092f * jw, 0.075f, 0.088f}, 0.036f);
    // Taper lower jaw gently toward the chin
    d_jaw = smax(d_jaw, (mp.x - (0.042f + 0.068f * clampf((p.y - 2.24f) / 0.14f, 0.0f, 1.0f))) * 0.85f, 0.025f);
    float d = smin(d_skull, d_jaw, 0.050f);

    // Keep the front of the face within 0.015 of one smooth curved plane
    if (p.y > 2.24f && p.y < 2.55f && p.z > 0.05f) {
        const float curve_z = 0.136f - 0.014f * clampf((mp.x / 0.11f) * (mp.x / 0.11f), 0.0f, 1.0f);
        d = smax(d, p.z - curve_z, 0.022f);
    }

    // 2. BROAD, SHALLOW PLANES (<= 0.005 proud, 0.06 wide) — read as planes, never balls
    // Subtle brow plane & cheekbone plane
    if (p.z > 0.06f && p.y > 2.32f && p.y < 2.46f) {
        const float brow_w = std::exp(-std::pow((p.y - 2.426f) / 0.014f, 2.0f)) *
                             clampf(1.0f - std::pow(mp.x / 0.085f, 2.0f), 0.0f, 1.0f);
        const float cheek_w = std::exp(-std::pow((p.y - 2.365f) / 0.022f, 2.0f)) *
                              std::exp(-std::pow((mp.x - 0.075f) / 0.035f, 2.0f));
        d -= 0.0045f * brow_w + 0.0045f * cheek_w;
    }
    // Gentle inward hollow under cheekbones
    d = smax(d, -sd_ellipsoid(mp, {0.092f, 2.305f, 0.078f}, {0.024f, 0.028f, 0.032f}), 0.018f);

    // 3. SHALLOW CARVED CREASES (weathered 40yo face): forehead line & 0.002 nasolabial grooves
    if (weathered && p.z > 0.09f) {
        const float fh_d = sd_capsule(p, {-0.055f, 2.470f, 0.136f}, {0.055f, 2.470f, 0.136f}, 0.0025f);
        const float nl_d = sd_capsule(mp, {0.022f, 2.338f, 0.135f}, {0.036f, 2.295f, 0.130f}, 0.0022f);
        d = smax(d, -fh_d, 0.004f);
        d = smax(d, -nl_d, 0.004f);
    }

    // 4. NOSE: the only feature standing out (bridge from eye line, rounded tip, two wings)
    float d_nose = sd_round_cone(p, {0.0f, 2.398f, 0.132f}, {0.0f, 2.348f, 0.156f}, 0.0105f, 0.0125f);
    d_nose = smin(d_nose, sd_sphere(p, {0.0f, 2.346f, 0.149f}, 0.0120f), 0.007f);
    d_nose = smin(d_nose, sd_ellipsoid(mp, {0.0135f, 2.342f, 0.142f}, {0.010f, 0.008f, 0.009f}), 0.007f);
    d = smin(d, d_nose, 0.010f);

    // 5. LIPS: shallow (0.006 proud), defined cupid's bow upper lip + fuller lower lip + philtrum
    const float bow_y = 2.302f - 0.0025f * std::exp(-(p.x * p.x) / (0.007f * 0.007f));
    const float d_ulip = sd_ellipsoid(p, {0.0f, bow_y, 0.134f}, {0.026f, 0.0065f, 0.0075f});
    const float d_llip = sd_ellipsoid(p, {0.0f, 2.288f, 0.133f}, {0.024f, 0.0080f, 0.0080f});
    d = smin(d, std::min(d_ulip, d_llip), 0.006f);
    d = smax(d, -sd_capsule(p, {0.0f, 2.332f, 0.138f}, {0.0f, 2.309f, 0.138f}, 0.005f), 0.004f);

    // 6. EARS: helix, antihelix, concha hollow, and lobe
    const Vector3 ear_c(0.118f, 2.382f, -0.015f);
    float d_ear = sd_ellipsoid(mp, ear_c, {0.015f, 0.035f, 0.021f});
    const float d_helix = sd_ring(mp, ear_c + Vector3(0.004f, 0.003f, -0.002f), {1.0f, 0.0f, 0.0f}, 0.023f, 0.006f);
    const float d_anti  = sd_ring(mp, ear_c + Vector3(0.005f, 0.001f,  0.001f), {1.0f, 0.0f, 0.0f}, 0.013f, 0.004f);
    d_ear = smin(d_ear, smax(d_helix, ear_c.z - 0.014f + (mp.z - ear_c.z) * 0.15f, 0.005f), 0.005f);
    d_ear = smin(d_ear, d_anti, 0.005f);
    d_ear = smin(d_ear, sd_sphere(mp, ear_c + Vector3(0.001f, -0.030f, 0.002f), 0.010f), 0.005f);
    d_ear = smax(d_ear, -sd_ellipsoid(mp, ear_c + Vector3(0.011f, -0.002f, 0.003f), {0.010f, 0.015f, 0.010f}), 0.005f);
    d = smin(d, d_ear, 0.009f);

    // 7. STRONG NECK (r=0.072) running cleanly from jaw down to y=2.06 (0.05+ visible above open collar)
    float d_neck = sd_round_cone(p, {0.0f, 2.28f, -0.015f}, {0.0f, 2.06f, -0.015f}, 0.070f, 0.074f);
    d_neck = smin(d_neck, sd_capsule(mp, {0.052f, 2.26f, 0.004f}, {0.028f, 2.09f, 0.038f}, 0.012f), 0.014f);
    d_neck = smax(d_neck, 2.04f - p.y, 0.012f);
    d = smin(d, d_neck, 0.025f);

    SculptSample res{d, SKIN};

    // Mouth line & nostril pits
    if (sd_sphere(p, {0.0f, 2.32f, 0.140f}, 0.085f) < res.dist + 0.03f) {
        res = op_subtract(res, sd_ellipsoid(p, {0.0f, 2.295f, 0.138f}, {0.026f, 0.0025f, 0.007f}), SKIN, 0.003f);
        res = op_subtract(res, sd_sphere(mp, {0.010f, 2.336f, 0.148f}, 0.005f), SKIN, 0.003f);
    }

    // 8. CARVED EYE SOCKETS (0.010 deep) WITH EYES SEATED INSIDE
    const Vector3 eye_c(0.035f, 2.398f, 0.115f);
    if (sd_sphere(mp, eye_c, 0.070f) < res.dist + 0.03f) {
        const float d_sock = sd_ellipsoid(mp, eye_c + Vector3(0.0f, 0.0f, 0.018f), {0.023f, 0.015f, 0.015f});
        res = op_subtract(res, d_sock, SKIN, 0.006f);

        res = op_union(res, {sd_sphere(mp, eye_c, 0.0155f), CLAW});
        res = op_union(res, {sd_sphere(mp, eye_c + Vector3(0.0f, 0.0f, 0.0115f), 0.0072f), GLASS});

        const float d_ulid = sd_capsule(mp, eye_c + Vector3(-0.018f,  0.007f, 0.011f),
                                            eye_c + Vector3( 0.018f,  0.006f, 0.008f), 0.0048f);
        const float d_llid = sd_capsule(mp, eye_c + Vector3(-0.017f, -0.0085f, 0.010f),
                                            eye_c + Vector3( 0.017f, -0.0085f, 0.007f), 0.0042f);
        res = op_smooth_union(res, {std::min(d_ulid, d_llid), SKIN}, 0.004f);

        const float d_brow = sd_box(mp, {0.038f, 2.424f, 0.132f}, {0.024f, 0.0042f, 0.005f}, 0.003f);
        res = op_smooth_union(res, {d_brow, RUBBER}, 0.004f);
    }

    return res;
}

// Adult male hand (~0.19 m long) with knuckles, palm crease, and flat CLAW fingernails
inline SculptSample person_hand(
    const godot::Vector3 &p,
    const godot::Vector3 &wrist,
    const godot::Vector3 &palm
) {
    using godot::Vector3;
    float d = sd_ellipsoid(p, (wrist + palm) * 0.5f, {0.036f, 0.056f, 0.046f});
    d = smax(d, -sd_capsule(p, palm + Vector3(-0.034f, 0.010f, -0.030f), palm + Vector3(-0.034f, 0.000f, 0.030f), 0.006f), 0.005f);

    float d_nails = 10.0f;
    if (sd_sphere(p, palm - Vector3(0.0f, 0.04f, 0.0f), 0.19f) < d + 0.05f) {
        static constexpr float FLEN[4] = {0.096f, 0.108f, 0.100f, 0.080f};
        for (int i = 0; i < 4; ++i) {
            const float oz = (static_cast<float>(i) - 1.5f) * 0.025f;
            const Vector3 k = palm + Vector3(0.004f,  0.004f, oz);
            const Vector3 m = k + Vector3(-0.012f, -FLEN[i] * 0.54f, 0.010f);
            const Vector3 t = m + Vector3(-0.018f, -FLEN[i] * 0.46f, 0.005f);
            d = smin(d, sd_sphere(p, k + Vector3(0.010f, 0.004f, 0.0f), 0.012f), 0.007f);
            d = smin(d, smin(sd_capsule(p, k, m, 0.0115f), sd_capsule(p, m, t, 0.0095f), 0.006f), 0.008f);
            d_nails = std::min(d_nails, sd_ellipsoid(p, t + Vector3(0.0085f, 0.004f, 0.0f), {0.003f, 0.007f, 0.0065f}));
        }
        const Vector3 th0 = palm + Vector3(-0.010f, 0.028f, 0.038f);
        const Vector3 th1 = palm + Vector3(-0.038f, -0.028f, 0.062f);
        d = smin(d, sd_capsule(p, th0, th1, 0.013f), 0.008f);
        d_nails = std::min(d_nails, sd_ellipsoid(p, th1 + Vector3(0.007f, 0.004f, 0.008f), {0.004f, 0.007f, 0.006f}));
    }

    SculptSample res{d, SKIN};
    if (d_nails < 1.0f) {
        res = op_union(res, {d_nails, CLAW});
    }
    return res;
}

// Neck under the ready-made head (src/mesh/mesh_head.cpp). The mesh ends at y 2.215, where its neck has a half width of
// 0.112 and runs from z -0.133 to 0.053; at y 2.232 half width 0.098, z -0.124..0.060. This neck is 2 mm wider at that
// edge so that the edge is buried, narrower above so that it stays inside the mesh, and widens below into the collar.
inline float mesh_head_neck(const godot::Vector3 &p) {
    float hw, hd, cz;
    if (p.y >= 2.217f) {
        hw = 0.112f; hd = 0.093f; cz = -0.040f; // the mesh is bent onto this oval, 2 mm inside
    } else {
        const float s = clampf((2.217f - p.y) / 0.10f, 0.0f, 1.0f);
        hw = mixf(0.112f, 0.125f, s); hd = mixf(0.093f, 0.100f, s); cz = mixf(-0.040f, -0.0455f, s);
    }
    const float ex = p.x / hw, ez = (p.z - cz) / hd;
    float d = (std::sqrt(ex * ex + ez * ez) - 1.0f) * std::min(hw, hd);
    d = smax(d, p.y - 2.236f, 0.004f); // ends inside the mesh, where the mesh is still on the oval
    return smax(d, 2.04f - p.y, 0.010f);
}

} // namespace tftd
