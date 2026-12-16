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

// Plane-cut helper: keeps side where dot(p - pt, n) <= 0 with smooth bevel
inline float cut_plane(float d, const Vector3 &p, const Vector3 &pt, const Vector3 &n_unit, float bevel) {
    return smax(d, (p - pt).dot(n_unit), bevel);
}

static SculptSample sd_ion_hand(const Vector3 &p, const Vector3 &wrist, const Vector3 &palm) {
    float d = sd_box(p, (wrist + palm) * 0.5f, {0.055f, 0.064f, 0.048f}, 0.016f);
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

    // 1. HELMET: faceted machined dome + brow plate + cheek plates + jaw guard + recessed cyan visor
    float d_helm = sd_box(p, {0.0f, 2.40f, 0.0f}, {0.30f, 0.28f, 0.32f}, 0.14f);
    d_helm = cut_plane(d_helm, p, {0.0f, 2.58f, 0.24f}, Vector3(0.0f, 0.6f, 0.8f).normalized(), 0.018f);
    SculptSample res{d_helm, HARD};

    if (sd_sphere(p, {0.0f, 2.40f, 0.0f}, 0.42f) < res.dist + 0.05f) {
        const float vis_area = sd_rect2(p.x, p.y - 2.43f, 0.22f, 0.13f, 0.035f);
        const float vis_cut = std::max(vis_area, 0.14f - p.z);
        if (vis_cut < 0.02f) {
            const float recessed = smax(d_helm, -vis_cut, 0.009f);
            const float glass_d = std::max(sd_box(p, {0.0f, 2.40f, 0.0f}, {0.28f, 0.26f, 0.30f}, 0.12f), vis_cut);
            res = (glass_d < recessed) ? SculptSample{glass_d, GLASS} : SculptSample{recessed, HARD};
        }
        // Brow plate, cheek plates, jaw guard
        res = op_union(res, {sd_box(p, {0.0f, 2.58f, 0.23f}, {0.24f, 0.042f, 0.11f}, 0.014f), HARD});
        res = op_union(res, {sd_box(mp, {0.24f, 2.34f, 0.14f}, {0.055f, 0.11f, 0.14f}, 0.016f), HARD});
        res = op_union(res, {sd_box(p, {0.0f, 2.24f, 0.26f}, {0.17f, 0.065f, 0.095f}, 0.018f), METAL});
    }

    // Raised collar ring protecting the helmet
    float d_collar = sd_cylinder_y(p, {0.0f, 2.11f, -0.02f}, 0.38f, 0.095f, 0.018f);
    d_collar = smax(d_collar, -sd_cylinder_y(p, {0.0f, 2.12f, -0.02f}, 0.27f, 0.16f, 0.012f), 0.012f);
    d_collar = cut_plane(d_collar, p, {0.0f, 2.16f, 0.26f}, Vector3(0.0f, 0.55f, 0.835f), 0.016f);
    res = op_union(res, {d_collar, HARD});

    // 2. DARK RIBBED UNDER-SUIT CORE
    float d_under = sd_cylinder_y(p, {0.0f, 1.62f, 0.0f}, 0.29f, 0.38f, 0.02f);
    if (p.y > 1.30f && p.y < 1.64f) d_under -= 0.009f * std::sin(p.y * 115.0f);
    res = op_union(res, {d_under, RUBBER});

    // 3. MACHINED CHEST PLATE: angled flat faces, bevels 0.016, recessed panels, vents, bolts, ion core
    float d_chest = sd_box(p, {0.0f, 1.84f, 0.03f}, {0.44f, 0.24f, 0.30f}, 0.018f);
    // Chamfer front-upper and front-side faces for heavy angular silhouette
    d_chest = cut_plane(d_chest, mp, {0.40f, 1.84f, 0.26f}, Vector3(0.65f, 0.0f, 0.76f), 0.018f);
    d_chest = cut_plane(d_chest, p,  {0.0f, 2.04f, 0.26f},  Vector3(0.0f, 0.60f, 0.80f), 0.018f);
    d_chest = cut_plane(d_chest, p,  {0.0f, 1.62f, 0.26f},  Vector3(0.0f, -0.50f, 0.866f), 0.016f);
    res = op_union(res, {d_chest, HARD});

    // Recessed chest panels + vents with slats + bolts + ion core light in metal ring
    res = op_subtract(res, sd_box(mp, {0.22f, 1.90f, 0.32f}, {0.095f, 0.065f, 0.025f}, 0.008f), METAL, 0.008f);
    res = op_union(res, {sd_box(mp, {0.22f, 1.92f, 0.315f}, {0.085f, 0.012f, 0.014f}, 0.005f), METAL});
    res = op_union(res, {sd_box(mp, {0.22f, 1.88f, 0.315f}, {0.085f, 0.012f, 0.014f}, 0.005f), METAL});
    res = op_union(res, {sd_sphere(mp, {0.32f, 1.96f, 0.29f}, 0.015f), METAL});
    res = op_union(res, {sd_sphere(mp, {0.32f, 1.72f, 0.29f}, 0.015f), METAL});

    // Ion core light in metal bezel ring at chest centre
    res = op_union(res, {sd_capsule(p, {0.0f, 1.82f, 0.28f}, {0.0f, 1.82f, 0.345f}, 0.082f), METAL});
    res = op_union(res, {sd_sphere(p, {0.0f, 1.82f, 0.355f}, 0.058f), LAMP});

    // 4. LARGE TWO-LAYER PAULDRONS (machined box/cylinder cut by planes, rim & panel)
    float d_p1 = sd_box(mp, {0.64f, 1.94f, 0.0f}, {0.22f, 0.14f, 0.24f}, 0.022f);
    d_p1 = cut_plane(d_p1, mp, {0.82f, 2.04f, 0.0f}, Vector3(0.55f, 0.835f, 0.0f), 0.018f);
    const float p1_rim = sd_box(mp, {0.65f, 1.82f, 0.0f}, {0.23f, 0.022f, 0.25f}, 0.010f);
    const float p1_pan = sd_box(mp, {0.72f, 1.94f, 0.0f}, {0.16f, 0.065f, 0.13f}, 0.012f);
    float d_p2 = sd_box(mp, {0.69f, 1.72f, 0.0f}, {0.16f, 0.065f, 0.19f}, 0.018f);
    res = op_union(res, {std::min({d_p1, p1_rim, p1_pan, d_p2}), HARD});

    // 5. SEGMENTED WAIST + PELVIS + HIP PLATES ON BOTH SIDES
    if (sd_box(p, {0.0f, 1.44f, 0.02f}, {0.40f, 0.18f, 0.32f}, 0.0f) < res.dist + 0.05f) {
        for (int b = 0; b < 3; ++b) {
            const float by = 1.54f - b * 0.092f;
            float d_bp = sd_box(p, {0.0f, by, 0.02f}, {0.33f - b * 0.01f, 0.032f, 0.26f}, 0.014f);
            res = op_union(res, {d_bp, HARD});
        }
    }
    float d_pelv = sd_box(p, {0.0f, 1.24f, 0.02f}, {0.33f, 0.11f, 0.25f}, 0.020f);
    float d_hip_pl = sd_box(mp, {0.38f, 1.18f, 0.0f}, {0.085f, 0.15f, 0.20f}, 0.018f);
    d_hip_pl = cut_plane(d_hip_pl, mp, {0.46f, 1.06f, 0.0f}, Vector3(0.4f, -0.916f, 0.0f), 0.014f);
    res = op_union(res, {std::min(d_pelv, d_hip_pl), HARD});

    // 6. BACKPACK: machined housing, 2 thrusters, cooling fins, glowing ion core
    if (sd_box(p, {0.0f, 1.80f, -0.44f}, {0.36f, 0.36f, 0.22f}, 0.0f) < res.dist + 0.05f) {
        float d_pack = sd_box(p, {0.0f, 1.84f, -0.38f}, {0.28f, 0.28f, 0.13f}, 0.020f);
        d_pack = cut_plane(d_pack, p, {0.0f, 2.08f, -0.48f}, Vector3(0.0f, 0.6f, -0.8f), 0.016f);
        res = op_union(res, {d_pack, HARD});

        // Two thruster nozzles
        res = op_union(res, {sd_cylinder_y(mp, {0.17f, 1.72f, -0.46f}, 0.075f, 0.18f, 0.016f), METAL});
        res = op_union(res, {sd_round_cone(mp, {0.17f, 1.54f, -0.46f}, {0.17f, 1.44f, -0.46f}, 0.068f, 0.095f), METAL});
        // Cooling fins across centre
        for (int f = 0; f < 4; ++f) {
            const float fy = 2.02f - f * 0.055f;
            res = op_union(res, {sd_box(p, {0.0f, fy, -0.50f}, {0.095f, 0.014f, 0.042f}, 0.006f), METAL});
        }
        // Glowing rear ion core
        res = op_union(res, {sd_sphere(p, {0.0f, 1.72f, -0.51f}, 0.066f), LAMP});
    }
    return res;
}

static SculptSample sculpt_ionarmour_arm(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    const Vector3 sh(0.64f, 1.86f, -0.02f);
    const Vector3 el(0.82f, 1.46f, -0.02f);

    // Dark ribbed shoulder & elbow joints
    float d_j = std::min(sd_sphere(p, sh, 0.125f), sd_sphere(p, el, 0.112f));
    d_j -= 0.007f * std::sin(p.y * 125.0f);
    SculptSample res{d_j, RUBBER};

    // Machined upper arm shell (chamfered cylinder/box)
    float d_ua = sd_box(p, sh.lerp(el, 0.50f), {0.135f, 0.155f, 0.135f}, 0.022f);
    d_ua = cut_plane(d_ua, p, sh.lerp(el, 0.50f) + Vector3(0.11f, 0.0f, 0.11f), Vector3(0.707f, 0.0f, 0.707f), 0.016f);
    res = op_union(res, {d_ua, HARD});

    // External hydraulic piston rod running into elbow
    res = op_union(res, {sd_capsule(p, sh + Vector3(0.12f, -0.10f, -0.08f), el + Vector3(0.08f, 0.06f, -0.08f), 0.018f), METAL});
    return res;
}

static SculptSample sculpt_ionarmour_forearm(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    const Vector3 el(0.82f, 1.46f, -0.02f);
    const Vector3 wr(0.80f, 1.14f,  0.10f);
    const Vector3 pm(0.72f, 1.02f,  0.14f);

    SculptSample res{sd_sphere(p, el, 0.110f), RUBBER};

    // Angular elbow guard
    res = op_union(res, {sd_box(p, el + Vector3(0.06f, 0.0f, -0.08f), {0.075f, 0.085f, 0.075f}, 0.016f), HARD});

    // Massive machined forearm shell + outer weapon rail
    float d_fa = sd_box(p, el.lerp(wr, 0.52f), {0.135f, 0.165f, 0.130f}, 0.020f);
    d_fa = cut_plane(d_fa, p, wr + Vector3(0.10f, 0.04f, 0.0f), Vector3(0.6f, -0.8f, 0.0f), 0.016f);
    res = op_union(res, {d_fa, HARD});

    // Metal weapon rail along outer forearm
    res = op_union(res, {sd_box(p, el.lerp(wr, 0.52f) + Vector3(0.145f, 0.0f, 0.02f), {0.022f, 0.135f, 0.032f}, 0.008f), METAL});

    res = op_union(res, sd_ion_hand(p, wr, pm));
    return res;
}

static SculptSample sculpt_ionarmour_leg(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    const Vector3 hip(0.24f, 1.26f,  0.00f);
    const Vector3 kn(0.38f,  0.72f,  0.04f);
    const Vector3 an(0.46f,  0.26f, -0.02f);

    // Dark ribbed hip & knee joints
    float d_j = std::min(sd_sphere(p, hip, 0.145f), sd_sphere(p, kn, 0.125f));
    d_j -= 0.007f * std::sin(p.y * 125.0f);
    SculptSample res{d_j, RUBBER};

    // Faceted thigh armour shell
    float d_th = sd_box(p, hip.lerp(kn, 0.50f), {0.170f, 0.215f, 0.175f}, 0.024f);
    d_th = cut_plane(d_th, p, hip.lerp(kn, 0.50f) + Vector3(0.14f, 0.0f, 0.14f), Vector3(0.707f, 0.0f, 0.707f), 0.018f);
    res = op_union(res, {d_th, HARD});

    // External knee piston rod on outer side
    res = op_union(res, {sd_capsule(p, hip.lerp(kn, 0.60f) + Vector3(0.15f, 0.0f, -0.05f), kn.lerp(an, 0.35f) + Vector3(0.15f, 0.0f, -0.05f), 0.020f), METAL});

    // Angular knee guard with top spike edge
    float d_kg = sd_box(p, kn + Vector3(0.01f, 0.02f, 0.135f), {0.105f, 0.115f, 0.065f}, 0.016f);
    d_kg = cut_plane(d_kg, p, kn + Vector3(0.01f, 0.12f, 0.18f), Vector3(0.0f, 0.55f, 0.835f), 0.014f);
    res = op_union(res, {d_kg, HARD});

    // Machined greave (shin armour) with calf vents on rear
    float d_gr = sd_box(p, kn.lerp(an, 0.50f), {0.155f, 0.205f, 0.155f}, 0.022f);
    res = op_union(res, {d_gr, HARD});
    res = op_subtract(res, sd_box(p, kn.lerp(an, 0.45f) + Vector3(0.0f, 0.03f, -0.155f), {0.075f, 0.016f, 0.025f}, 0.006f), METAL, 0.006f);
    res = op_subtract(res, sd_box(p, kn.lerp(an, 0.45f) + Vector3(0.0f, -0.03f, -0.155f), {0.075f, 0.016f, 0.025f}, 0.006f), METAL, 0.006f);

    // Big armoured boot with angled toe plate, heel, and thick dark sole
    float d_boot = sd_box(p, {0.48f, 0.12f, 0.08f}, {0.165f, 0.095f, 0.22f}, 0.020f);
    d_boot = cut_plane(d_boot, p, {0.48f, 0.20f, 0.24f}, Vector3(0.0f, 0.65f, 0.76f), 0.016f);
    res = op_union(res, {smax(d_boot, 0.045f - p.y, 0.010f), HARD});

    // Metal toe plate
    res = op_union(res, {smax(sd_box(p, {0.49f, 0.09f, 0.25f}, {0.145f, 0.060f, 0.095f}, 0.016f), 0.045f - p.y, 0.010f), METAL});

    // Thick sole & heel block
    const float d_sole = smax(sd_box(p, {0.48f, 0.024f, 0.09f}, {0.170f, 0.024f, 0.24f}, 0.010f), -p.y, 0.008f);
    const float d_heel = smax(sd_box(p, {0.46f, 0.032f, -0.08f}, {0.160f, 0.032f, 0.085f}, 0.012f), -p.y, 0.008f);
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
