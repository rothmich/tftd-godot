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

inline float cut_plane(float d, const Vector3 &p, const Vector3 &pt, const Vector3 &n_unit, float bevel) {
    return smax(d, (p - pt).dot(n_unit), bevel);
}

// Tapered shell along segment a->b with a rounded-rectangular (superellipse p=4) cross-section.
// Half-widths interpolate linearly from (rx0, rz0) at a to (rx1, rz1) at b.
static float sd_tapered_shell(
    const Vector3 &p,
    const Vector3 &a,
    const Vector3 &b,
    float rx0, float rz0,
    float rx1, float rz1,
    float cap_bevel = 0.016f
) {
    const Vector3 ab = b - a;
    const float len = ab.length();
    if (len < 1e-5f) return 10.0f;
    const Vector3 dir = ab / len;

    // Build orthonormal frame around segment axis
    Vector3 ref = (std::abs(dir.z) < 0.9f) ? Vector3(0.0f, 0.0f, 1.0f) : Vector3(1.0f, 0.0f, 0.0f);
    Vector3 right = dir.cross(ref).normalized();
    Vector3 fwd   = right.cross(dir).normalized();

    const Vector3 rel = p - a;
    const float h = rel.dot(dir);
    const float t = clampf(h / len, 0.0f, 1.0f);

    const float u = rel.dot(right);
    const float v = rel.dot(fwd);
    const float rx = mixf(rx0, rx1, t);
    const float rz = mixf(rz0, rz1, t);

    // Superellipse (|u/rx|^4 + |v/rz|^4)^(1/4) scaled back to approximate metres
    const float nx = std::abs(u) / std::max(rx, 0.01f);
    const float nz = std::abs(v) / std::max(rz, 0.01f);
    const float n4 = nx * nx * nx * nx + nz * nz * nz * nz;
    const float r_norm = std::pow(n4, 0.25f);
    const float d_rad = (r_norm - 1.0f) * std::min(rx, rz);

    const float d_end = std::max(-h, h - len);
    return smax(d_rad, d_end, cap_bevel);
}

static SculptSample sd_ion_hand(const Vector3 &p, const Vector3 &wrist, const Vector3 &palm) {
    float d = sd_box(p, (wrist + palm) * 0.5f, {0.055f, 0.064f, 0.048f}, 0.022f);
    if (sd_sphere(p, palm, 0.16f) < d + 0.05f) {
        for (int i = 0; i < 4; ++i) {
            const float oz = (static_cast<float>(i) - 1.5f) * 0.038f;
            const Vector3 kn = palm + Vector3( 0.020f,  0.020f, oz);
            const Vector3 md = palm + Vector3(-0.024f, -0.045f, oz + 0.025f);
            const Vector3 tp = palm + Vector3(-0.064f, -0.020f, oz + 0.015f);
            d = smin(d, smin(sd_capsule(p, kn, md, 0.021f), sd_capsule(p, md, tp, 0.019f), 0.008f), 0.009f);
        }
        d = smin(d, sd_capsule(p, palm + Vector3(-0.02f, 0.042f, 0.048f), palm + Vector3(-0.064f, 0.0f, 0.078f), 0.021f), 0.009f);
    }
    SculptSample res{d, RUBBER};
    res = op_union(res, {sd_box(p, palm + Vector3(0.040f, 0.022f, 0.0f), {0.018f, 0.030f, 0.070f}, 0.009f), HARD});
    return res;
}

static SculptSample sculpt_ionarmour_torso(const Vector3 &p) {
    const Vector3 mp(std::abs(p.x), p.y, p.z);

    // 1. HELMET: rounded dome with flat brow plate, cheek guards & recessed cyan visor
    float d_helm = sd_ellipsoid(p, {0.0f, 2.40f, 0.0f}, {0.33f, 0.31f, 0.35f});
    SculptSample res{d_helm, HARD};

    if (sd_sphere(p, {0.0f, 2.40f, 0.0f}, 0.42f) < res.dist + 0.05f) {
        const float vis_area = sd_rect2(p.x, p.y - 2.42f, 0.21f, 0.125f, 0.045f);
        const float vis_cut = std::max(vis_area, 0.14f - p.z);
        if (vis_cut < 0.02f) {
            const float recessed = smax(d_helm, -vis_cut, 0.009f);
            const float glass_d = std::max(sd_ellipsoid(p, {0.0f, 2.40f, 0.0f}, {0.31f, 0.29f, 0.33f}), vis_cut);
            res = (glass_d < recessed) ? SculptSample{glass_d, GLASS} : SculptSample{recessed, HARD};
        }
        // Flat angled brow plate, cheek guards, and chin/jaw guard
        float d_brow = sd_box(p, {0.0f, 2.57f, 0.22f}, {0.23f, 0.038f, 0.11f}, 0.014f);
        d_brow = cut_plane(d_brow, p, {0.0f, 2.60f, 0.28f}, Vector3(0.0f, 0.6f, 0.8f), 0.012f);
        res = op_union(res, {d_brow, HARD});
        res = op_union(res, {sd_box(mp, {0.235f, 2.33f, 0.14f}, {0.048f, 0.105f, 0.135f}, 0.018f), HARD});
        res = op_union(res, {sd_box(p, {0.0f, 2.23f, 0.26f}, {0.16f, 0.058f, 0.090f}, 0.020f), METAL});
    }

    // Raised protective collar ring around helmet base
    float d_collar = sd_cylinder_y(p, {0.0f, 2.10f, -0.02f}, 0.37f, 0.090f, 0.020f);
    d_collar = smax(d_collar, -sd_cylinder_y(p, {0.0f, 2.12f, -0.02f}, 0.26f, 0.16f, 0.012f), 0.012f);
    d_collar = cut_plane(d_collar, p, {0.0f, 2.15f, 0.26f}, Vector3(0.0f, 0.55f, 0.835f), 0.016f);
    res = op_union(res, {d_collar, HARD});

    // 2. CONTINUOUS DARK RIBBED UNDER-SUIT CORE (narrower waist, flows into hips & shoulders)
    float d_under = sd_ellipsoid(p, {0.0f, 1.78f, 0.0f}, {0.36f, 0.28f, 0.25f});
    d_under = smin(d_under, sd_cylinder_y(p, {0.0f, 1.44f, 0.0f}, 0.255f, 0.20f, 0.02f), 0.04f);
    d_under = smin(d_under, sd_ellipsoid(p, {0.0f, 1.24f, 0.0f}, {0.30f, 0.16f, 0.22f}), 0.04f);
    d_under = smin(d_under, sd_capsule(mp, {0.30f, 1.88f, -0.02f}, {0.62f, 1.86f, -0.02f}, 0.125f), 0.04f);
    if (p.y > 1.28f && p.y < 1.62f) {
        d_under -= 0.008f * std::sin(p.y * 120.0f);
    }
    res = op_union(res, {d_under, RUBBER});

    // 3. CHEST ARMOUR: slanted planes meeting in a crisp centre ridge + 0.025 seams + 0.016 bolts
    float d_chest = sd_tapered_shell(p, {0.0f, 2.04f, 0.02f}, {0.0f, 1.62f, 0.02f}, 0.43f, 0.29f, 0.34f, 0.24f, 0.020f);
    // Slanted left/right front planes meeting at x=0 centre ridge
    d_chest = cut_plane(d_chest, mp, {0.0f, 1.84f, 0.33f}, Vector3(0.38f, 0.0f, 0.925f), 0.016f);
    d_chest = cut_plane(d_chest, p,  {0.0f, 2.02f, 0.29f}, Vector3(0.0f, 0.55f, 0.835f), 0.016f);
    d_chest = cut_plane(d_chest, p,  {0.0f, 1.64f, 0.28f}, Vector3(0.0f, -0.45f, 0.893f), 0.016f);
    res = op_union(res, {d_chest, HARD});

    // Plate seams (0.025 wide) and 0.016 radius bolts on chest
    res = op_subtract(res, sd_capsule(mp, {0.19f, 2.02f, 0.27f}, {0.17f, 1.66f, 0.25f}, 0.0125f), RUBBER, 0.006f);
    res = op_union(res, {sd_sphere(mp, {0.28f, 1.94f, 0.245f}, 0.016f), METAL});
    res = op_union(res, {sd_sphere(mp, {0.26f, 1.72f, 0.235f}, 0.016f), METAL});

    // Chest Ion Core: bright LAMP protruding cleanly from a recessed METAL bezel ring
    const float d_ring = smax(
        sd_capsule(p, {0.0f, 1.82f, 0.25f}, {0.0f, 1.82f, 0.325f}, 0.082f),
        -sd_capsule(p, {0.0f, 1.82f, 0.26f}, {0.0f, 1.82f, 0.36f}, 0.056f),
        0.008f
    );
    res = op_union(res, {d_ring, METAL});
    res = op_union(res, {sd_sphere(p, {0.0f, 1.82f, 0.332f}, 0.058f), LAMP});

    // 4. CURVED SHELL PAULDRONS (sloping down outward, width <= 0.30, second layer below)
    // Upper pauldron: curved ellipsoid shell sloping outward
    const Vector3 p_rot(mp.x - 0.56f, p.y - 1.94f, p.z);
    // Tilt outward ~25 deg
    const float cs = 0.906f, sn = 0.423f;
    const Vector3 pt(p_rot.x * cs - p_rot.y * sn, p_rot.x * sn + p_rot.y * cs, p_rot.z);
    float d_p1 = sd_ellipsoid(pt, {0.0f, 0.0f, 0.0f}, {0.15f, 0.11f, 0.20f});
    d_p1 = smax(d_p1, -0.02f - pt.y, 0.016f); // Curved shell cap
    // Second smaller shell layer below
    float d_p2 = sd_ellipsoid(pt, {0.04f, -0.10f, 0.0f}, {0.135f, 0.075f, 0.175f});
    d_p2 = smax(d_p2, -0.13f - pt.y, 0.014f);
    res = op_union(res, {std::min(d_p1, d_p2), HARD});
    res = op_union(res, {sd_sphere(mp, {0.64f, 1.94f, 0.15f}, 0.016f), METAL});

    // 5. NARROWER SEGMENTED WAIST + PELVIS + HIP PLATES
    if (sd_box(p, {0.0f, 1.44f, 0.02f}, {0.36f, 0.18f, 0.30f}, 0.0f) < res.dist + 0.05f) {
        for (int b = 0; b < 3; ++b) {
            const float by = 1.54f - b * 0.090f;
            float d_bp = sd_tapered_shell(p, {0.0f, by + 0.030f, 0.02f}, {0.0f, by - 0.030f, 0.02f},
                                          0.30f - b * 0.01f, 0.24f, 0.29f - b * 0.01f, 0.23f, 0.012f);
            res = op_union(res, {d_bp, HARD});
        }
    }
    float d_pelv = sd_tapered_shell(p, {0.0f, 1.32f, 0.02f}, {0.0f, 1.14f, 0.02f}, 0.32f, 0.24f, 0.24f, 0.20f, 0.018f);
    float d_hip_pl = sd_box(mp, {0.36f, 1.20f, 0.0f}, {0.070f, 0.135f, 0.185f}, 0.028f);
    res = op_union(res, {std::min(d_pelv, d_hip_pl), HARD});

    // 6. BACKPACK: contoured housing + second panel level + 2 thrusters + cooling fins + glowing core
    if (sd_box(p, {0.0f, 1.80f, -0.42f}, {0.36f, 0.36f, 0.22f}, 0.0f) < res.dist + 0.05f) {
        float d_pack = sd_box(p, {0.0f, 1.84f, -0.36f}, {0.26f, 0.27f, 0.12f}, 0.036f);
        // Second raised panel level on back
        const float d_bpan = sd_box(p, {0.0f, 1.88f, -0.45f}, {0.18f, 0.16f, 0.04f}, 0.016f);
        res = op_union(res, {std::min(d_pack, d_bpan), HARD});
        res = op_union(res, {sd_sphere(mp, {0.15f, 2.00f, -0.485f}, 0.016f), METAL});
        res = op_union(res, {sd_cylinder_y(mp, {0.16f, 1.72f, -0.45f}, 0.070f, 0.17f, 0.016f), METAL});
        res = op_union(res, {sd_round_cone(mp, {0.16f, 1.55f, -0.45f}, {0.16f, 1.45f, -0.45f}, 0.065f, 0.090f), METAL});
        for (int f = 0; f < 3; ++f) {
            const float fy = 1.98f - f * 0.055f;
            res = op_union(res, {sd_box(p, {0.0f, fy, -0.49f}, {0.085f, 0.014f, 0.035f}, 0.006f), METAL});
        }
        res = op_union(res, {sd_sphere(p, {0.0f, 1.72f, -0.495f}, 0.062f), LAMP});
    }
    return res;
}

static SculptSample sculpt_ionarmour_arm(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    const Vector3 sh(0.64f, 1.86f, -0.02f);
    const Vector3 el(0.82f, 1.46f, -0.02f);

    // Continuous dark ribbed under-suit running from shoulder through elbow
    float d_suit = sd_round_cone(p, sh, el, 0.118f, 0.102f);
    d_suit = smin(d_suit, sd_sphere(p, sh, 0.122f), 0.02f);
    d_suit = smin(d_suit, sd_sphere(p, el, 0.108f), 0.02f);
    d_suit -= 0.007f * std::sin(p.y * 125.0f);
    SculptSample res{d_suit, RUBBER};

    // Tapered superellipse upper-arm shell (wide at top 0.145, narrow at elbow 0.115)
    const Vector3 p0 = sh.lerp(el, 0.16f);
    const Vector3 p1 = sh.lerp(el, 0.84f);
    float d_ua = sd_tapered_shell(p, p0, p1, 0.145f, 0.140f, 0.115f, 0.112f, 0.016f);
    res = op_union(res, {d_ua, HARD});
    res = op_union(res, {sd_sphere(p, p0.lerp(p1, 0.5f) + Vector3(0.13f, 0.0f, 0.0f), 0.016f), METAL});
    res = op_union(res, {sd_capsule(p, sh + Vector3(0.11f, -0.10f, -0.07f), el + Vector3(0.08f, 0.06f, -0.07f), 0.018f), METAL});
    return res;
}

static SculptSample sculpt_ionarmour_forearm(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    const Vector3 el(0.82f, 1.46f, -0.02f);
    const Vector3 wr(0.80f, 1.14f,  0.10f);
    const Vector3 pm(0.72f, 1.02f,  0.14f);

    // Continuous dark ribbed under-suit from elbow to wrist
    float d_suit = smin(sd_sphere(p, el, 0.108f), sd_round_cone(p, el, wr, 0.102f, 0.086f), 0.02f);
    d_suit -= 0.006f * std::sin(p.y * 125.0f);
    SculptSample res{d_suit, RUBBER};

    // Contoured elbow guard + tapered forearm shell + outer weapon rail
    res = op_union(res, {sd_ellipsoid(p, el + Vector3(0.05f, 0.0f, -0.07f), {0.075f, 0.085f, 0.075f}), HARD});
    float d_fa = sd_tapered_shell(p, el.lerp(wr, 0.14f), wr, 0.138f, 0.132f, 0.108f, 0.105f, 0.016f);
    res = op_union(res, {d_fa, HARD});
    res = op_union(res, {sd_box(p, el.lerp(wr, 0.52f) + Vector3(0.132f, 0.0f, 0.02f), {0.020f, 0.125f, 0.030f}, 0.008f), METAL});
    res = op_union(res, sd_ion_hand(p, wr, pm));
    return res;
}

static SculptSample sculpt_ionarmour_leg(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    const Vector3 hip(0.24f, 1.26f,  0.00f);
    const Vector3 kn(0.38f,  0.72f,  0.04f);
    const Vector3 calf(0.42f, 0.50f,  0.01f);
    const Vector3 an(0.46f,  0.22f, -0.02f);
    const Vector3 foot_c(0.48f, 0.12f, 0.06f);

    // 1. CONTINUOUS DARK RIBBED UNDER-SUIT running through hip -> knee -> ankle -> boot (zero gap!)
    float d_suit = sd_sphere(p, hip, 0.145f);
    d_suit = smin(d_suit, sd_round_cone(p, hip, kn, 0.140f, 0.115f), 0.03f);
    d_suit = smin(d_suit, sd_sphere(p, kn, 0.118f), 0.02f);
    d_suit = smin(d_suit, sd_round_cone(p, kn, an, 0.115f, 0.095f), 0.03f);
    d_suit = smin(d_suit, sd_round_cone(p, an, foot_c, 0.095f, 0.100f), 0.02f);
    d_suit -= 0.007f * std::sin(p.y * 125.0f);
    SculptSample res{d_suit, RUBBER};

    // 2. TAPERED THIGH SHELL (0.19 at top -> 0.14 at knee) + second panel level + seam + bolts
    const Vector3 th0 = hip.lerp(kn, 0.12f);
    const Vector3 th1 = hip.lerp(kn, 0.86f);
    float d_th = sd_tapered_shell(p, th0, th1, 0.190f, 0.180f, 0.140f, 0.135f, 0.018f);
    res = op_union(res, {d_th, HARD});
    // Second small raised panel on outer thigh + seam + bolts
    const float th_pan = sd_laid_on(d_th, std::max(sd_rect2(p.z, p.y - 1.00f, 0.085f, 0.11f, 0.022f), 0.30f - p.x), 0.018f, 0.008f);
    res = op_union(res, {th_pan, HARD});
    res = op_subtract(res, sd_capsule(p, th0 + Vector3(0.0f, -0.02f, 0.16f), th1 + Vector3(0.0f, 0.02f, 0.13f), 0.0125f), RUBBER, 0.006f);
    res = op_union(res, {sd_sphere(p, th0.lerp(th1, 0.30f) + Vector3(0.18f, 0.0f, 0.05f), 0.016f), METAL});
    res = op_union(res, {sd_sphere(p, th0.lerp(th1, 0.72f) + Vector3(0.16f, 0.0f, 0.05f), 0.016f), METAL});

    // External knee piston rod
    res = op_union(res, {sd_capsule(p, hip.lerp(kn, 0.62f) + Vector3(0.14f, 0.0f, -0.05f), kn.lerp(an, 0.35f) + Vector3(0.14f, 0.0f, -0.05f), 0.018f), METAL});

    // 3. KNEE GUARD WITH SPIKE EDGE
    float d_kg = sd_box(p, kn + Vector3(0.01f, 0.02f, 0.125f), {0.098f, 0.105f, 0.058f}, 0.026f);
    d_kg = cut_plane(d_kg, p, kn + Vector3(0.01f, 0.11f, 0.165f), Vector3(0.0f, 0.55f, 0.835f), 0.014f);
    res = op_union(res, {d_kg, HARD});

    // 4. TAPERED SHIN GREAVE: 0.12 at knee -> 0.15 at calf -> 0.10 at ankle (reaches y=0.22 cleanly into boot)
    float d_sh_u = sd_tapered_shell(p, kn.lerp(calf, 0.25f), calf, 0.120f, 0.125f, 0.150f, 0.150f, 0.016f);
    float d_sh_l = sd_tapered_shell(p, calf, an,                   0.150f, 0.150f, 0.105f, 0.110f, 0.016f);
    float d_gr = smin(d_sh_u, d_sh_l, 0.022f);
    res = op_union(res, {d_gr, HARD});
    // Second small raised panel on front shin + calf vents + bolts
    const float sh_pan = sd_laid_on(d_gr, std::max(sd_rect2(p.x - 0.42f, p.y - 0.48f, 0.065f, 0.10f, 0.018f), 0.04f - p.z), 0.016f, 0.008f);
    res = op_union(res, {sh_pan, HARD});
    res = op_union(res, {sd_sphere(p, calf + Vector3(0.145f, 0.02f, 0.02f), 0.016f), METAL});
    res = op_subtract(res, sd_box(p, calf + Vector3(0.0f, 0.02f, -0.145f), {0.065f, 0.015f, 0.024f}, 0.006f), METAL, 0.006f);
    res = op_subtract(res, sd_box(p, calf + Vector3(0.0f, -0.03f, -0.145f), {0.065f, 0.015f, 0.024f}, 0.006f), METAL, 0.006f);

    // 5. BIG ARMOURED BOOT overlapping ankle cleanly + toe plate + heel + thick dark sole
    float d_boot = sd_tapered_shell(p, {0.46f, 0.25f, -0.01f}, {0.47f, 0.08f, 0.01f}, 0.122f, 0.125f, 0.148f, 0.155f, 0.016f);
    float d_vamp = sd_box(p, {0.48f, 0.11f, 0.10f}, {0.152f, 0.075f, 0.19f}, 0.038f);
    d_vamp = cut_plane(d_vamp, p, {0.48f, 0.18f, 0.23f}, Vector3(0.0f, 0.65f, 0.76f), 0.016f);
    res = op_union(res, {smax(smin(d_boot, d_vamp, 0.02f), 0.042f - p.y, 0.010f), HARD});

    res = op_union(res, {smax(sd_box(p, {0.49f, 0.088f, 0.24f}, {0.135f, 0.055f, 0.090f}, 0.022f), 0.042f - p.y, 0.010f), METAL});
    const float d_sole = smax(sd_box(p, {0.48f, 0.022f, 0.09f}, {0.160f, 0.022f, 0.23f}, 0.014f), -p.y, 0.008f);
    const float d_heel = smax(sd_box(p, {0.46f, 0.030f, -0.07f}, {0.150f, 0.030f, 0.080f}, 0.014f), -p.y, 0.008f);
    res = op_union(res, {std::min(d_sole, d_heel), RUBBER});
    return res;
}

} // namespace

SculptSample sculpt_ionarmour(UnitPart part, const Vector3 &p) {
    switch (part) {
        case UnitPart::Torso:        return sculpt_ionarmour_torso(p);
        case UnitPart::LeftArm:      return sculpt_ionarmour_arm(p, true);
        case UnitPart::RightArm:     return sculpt_ionarmour_arm(p, false);
        case UnitPart::LeftForearm:  return sculpt_ionarmour_forearm(p, true);
        case UnitPart::RightForearm: return sculpt_ionarmour_forearm(p, false);
        case UnitPart::LeftLeg:      return sculpt_ionarmour_leg(p, true);
        case UnitPart::RightLeg:     return sculpt_ionarmour_leg(p, false);
    }
    return {10.0f, HARD};
}

const UnitShape &shape_ionarmour() {
    static const UnitShape s = {
        2.70f,
        {0.64f, 1.86f, -0.02f}, {0.82f, 1.46f, -0.02f}, {0.72f, 1.02f, 0.14f},
        {0.24f, 1.26f,  0.00f}, {0.18f, 1.52f,  0.40f},
        {
            make_box({-0.90f, 1.02f, -0.58f}, { 0.90f, 2.76f, 0.42f}),
            make_box({-1.00f, 1.32f, -0.22f}, {-0.46f, 2.04f, 0.20f}),
            make_box({ 0.46f, 1.32f, -0.22f}, { 1.00f, 2.04f, 0.20f}),
            make_box({-1.02f, 0.90f, -0.18f}, {-0.56f, 1.62f, 0.28f}),
            make_box({ 0.56f, 0.90f, -0.18f}, { 1.02f, 1.62f, 0.28f}),
            make_box({-0.70f, -0.04f, -0.22f}, {-0.04f, 1.46f, 0.38f}),
            make_box({ 0.04f, -0.04f, -0.22f}, { 0.70f, 1.46f, 0.38f})
        },
        {0.03f, 0.05f, 0.10f}, {0.55f, 0.36f, 0.03f}, {0.03f, 0.05f, 0.10f}, {0.30f, 0.33f, 0.36f},
        {0.04f, 0.58f, 0.72f}, {0.15f, 0.85f, 0.98f},
        {0.40f, 0.30f, 0.24f}, {0.30f, 0.22f, 0.18f}, {0.03f, 0.05f, 0.10f}, {0.78f, 0.76f, 0.65f}
    };
    return s;
}

} // namespace tftd
