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

// 4 clear curled fingers + thumb (~0.04m thick) for rifle-holding armoured hands
static float sd_armour_hand(const Vector3 &p, const Vector3 &wrist, const Vector3 &palm) {
    float d = sd_ellipsoid(p, (wrist + palm) * 0.5f, {0.058f, 0.068f, 0.050f});
    for (int i = 0; i < 4; ++i) {
        const float oz = (static_cast<float>(i) - 1.5f) * 0.038f;
        const Vector3 kn = palm + Vector3(0.02f,  0.02f, oz);
        const Vector3 md = palm + Vector3(-0.025f, -0.045f, oz + 0.025f);
        const Vector3 tp = palm + Vector3(-0.065f, -0.02f, oz + 0.015f);
        d = smin(d, smin(sd_capsule(p, kn, md, 0.021f), sd_capsule(p, md, tp, 0.019f), 0.008f), 0.009f);
    }
    d = smin(d, sd_capsule(p, palm + Vector3(-0.02f, 0.04f, 0.048f), palm + Vector3(-0.065f, 0.0f, 0.078f), 0.021f), 0.009f);
    return d;
}

} // namespace

// ============================================================================
// 1. AQUAPLASTIC (TDXCOM_1, 2.60 m tall)
// ============================================================================

SculptSample sculpt_aquaplastic(UnitPart part, const Vector3 &p_in) {
    if (part == UnitPart::Torso) {
        const Vector3 &p = p_in;
        const Vector3 mp(std::abs(p.x), p.y, p.z);

        // Shiny cyan round helmet r=0.36 at y=2.25 with recessed glossy visor in raised metal frame
        const float d_helm = sd_sphere(p, {0.0f, 2.25f, 0.0f}, 0.36f);
        SculptSample res{d_helm, HARD};

        const float vis_area = sd_rect2(p.x, p.y - 2.28f, 0.21f, 0.13f, 0.07f);
        const float vis_cut = std::max(vis_area, 0.16f - p.z);
        if (vis_cut < 0.02f) {
            const float recessed = std::max(d_helm, -vis_cut);
            const float glass_d = std::max(sd_sphere(p, {0.0f, 2.25f, 0.0f}, 0.34f), vis_cut);
            res = (glass_d < recessed) ? SculptSample{glass_d, GLASS} : SculptSample{recessed, HARD};
        }
        const float frame_area = std::max(std::abs(vis_area - 0.012f) - 0.018f, 0.16f - p.z);
        res = op_union(res, {sd_laid_on(d_helm, frame_area, 0.020f, 0.007f), METAL});

        // Hoses running from helmet sides back to backpack
        const float h1 = sd_capsule(mp, {0.26f, 2.12f, 0.10f}, {0.28f, 1.98f, -0.14f}, 0.028f);
        const float h2 = sd_capsule(mp, {0.28f, 1.98f, -0.14f}, {0.16f, 1.84f, -0.28f}, 0.028f);
        res = op_union(res, {smin(h1, h2, 0.02f), RUBBER});

        // Cyan suit torso with subtle cloth folds
        float d_torso = sd_ellipsoid(p, {0.0f, 1.72f, 0.0f}, {0.38f, 0.28f, 0.26f});
        d_torso = smin(d_torso, sd_ellipsoid(p, {0.0f, 1.40f, 0.0f}, {0.31f, 0.22f, 0.22f}), 0.05f);
        d_torso = smin(d_torso, sd_ellipsoid(p, {0.0f, 1.24f, 0.0f}, {0.31f, 0.16f, 0.21f}), 0.04f);
        d_torso += 0.004f * creases(p, 20.0f);
        res = op_union(res, {d_torso, CLOTH});

        // Curved shoulder yoke collar following the shoulders + rounded shoulder caps over the arms
        float d_collar = sd_torus_y(p, {0.0f, 1.95f, 0.0f}, 0.28f, 0.055f);
        const float d_arch = sd_round_cone(mp, {0.20f, 1.98f, 0.0f}, {0.50f, 1.93f, -0.02f}, 0.095f, 0.085f);
        // Rounded shoulder cap cut cleanly at the bottom
        const float d_cap = smax(sd_sphere(mp, {0.52f, 1.92f, -0.02f}, 0.145f), 1.84f - p.y, 0.018f);
        res = op_union(res, {smin(smin(d_collar, d_arch, 0.03f), d_cap, 0.02f), METAL});

        // Yellow round chest light in a metal ring at y=1.72
        res = op_union(res, {sd_capsule(p, {0.0f, 1.72f, 0.22f}, {0.0f, 1.72f, 0.278f}, 0.075f), METAL});
        res = op_union(res, {sd_sphere(p, {0.0f, 1.72f, 0.290f}, 0.056f), LAMP});

        // Layered belly plate (3 overlapping curved plates laid onto torso)
        for (int b = 0; b < 3; ++b) {
            const float by = 1.56f - b * 0.075f;
            const float area = std::max(sd_rect2(p.x, p.y - by, 0.21f - b * 0.015f, 0.032f, 0.016f), 0.08f - p.z);
            res = op_union(res, {sd_laid_on(d_torso, area, 0.022f, 0.007f), METAL});
        }

        // Belt with buckle and side pouches at y=1.34
        res = op_union(res, {sd_laid_on(d_torso, std::abs(p.y - 1.34f) - 0.045f, 0.024f, 0.008f), RUBBER});
        res = op_union(res, {sd_box(p, {0.0f, 1.34f, 0.24f}, {0.055f, 0.048f, 0.025f}, 0.008f), METAL});
        res = op_union(res, {sd_box(mp, {0.26f, 1.34f, 0.12f}, {0.06f, 0.068f, 0.05f}, 0.014f), METAL});

        // Compact contoured backpack
        float d_pack = smax(sd_ellipsoid(p, {0.0f, 1.72f, -0.29f}, {0.23f, 0.27f, 0.13f}), -0.39f - p.z, 0.025f);
        res = op_union(res, {d_pack, METAL});
        return res;
    }

    const bool is_left = (part == UnitPart::LeftArm || part == UnitPart::LeftForearm || part == UnitPart::LeftLeg);
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);

    if (part == UnitPart::LeftArm || part == UnitPart::RightArm) {
        const Vector3 sh(0.54f, 1.92f, -0.02f);
        const Vector3 el(0.70f, 1.52f, -0.02f);
        float d = smin(sd_sphere(p, sh, 0.115f), sd_round_cone(p, sh, el, 0.115f, 0.10f), 0.03f);
        d = smin(d, sd_sphere(p, el, 0.10f), 0.025f);
        d += 0.004f * creases(p, 22.0f);
        return {d, CLOTH};
    }
    if (part == UnitPart::LeftForearm || part == UnitPart::RightForearm) {
        const Vector3 el(0.70f, 1.52f, -0.02f);
        const Vector3 wr(0.70f, 1.20f,  0.09f);
        const Vector3 pm(0.62f, 1.08f,  0.13f);
        // Grey gauntlet with crisp plate edges + rubber cuff + 4-fingered glove
        float d_g = smin(sd_sphere(p, el, 0.10f), sd_round_cone(p, el, wr, 0.112f, 0.098f), 0.02f);
        const float plate_edge = sd_laid_on(d_g, sd_rect2(p.z - 0.04f, p.y - 1.36f, 0.035f, 0.12f, 0.012f), 0.016f, 0.006f);
        SculptSample res{std::min(d_g, plate_edge), METAL};
        res = op_union(res, {sd_torus_y(p, el + Vector3(0.0f, -0.02f, 0.0f), 0.105f, 0.018f), RUBBER});
        res = op_union(res, {sd_armour_hand(p, wr, pm), RUBBER});
        return res;
    }

    // Leg: cyan thigh with seam, knee cap, grey shin armour, strapped boots with grooved sole
    const Vector3 hip(0.20f, 1.28f, 0.00f);
    const Vector3 kn(0.32f,  0.74f, 0.04f);
    const Vector3 an(0.38f,  0.26f, -0.02f);
    float d_th = smin(sd_sphere(p, hip, 0.165f), sd_round_cone(p, hip, kn, 0.165f, 0.13f), 0.04f);
    // Vertical seam on outer thigh
    const float seam = std::max(std::abs(p.z - 0.01f) - 0.006f, 0.30f - p.x);
    d_th = std::max(d_th, -std::max(seam, std::abs(d_th) - 0.007f));
    SculptSample res{d_th, CLOTH};

    // Rounded knee cap + grey shin armour
    res = op_union(res, {sd_ellipsoid(p, kn + Vector3(0.01f, 0.01f, 0.105f), {0.105f, 0.115f, 0.065f}), METAL});
    res = op_union(res, {sd_round_cone(p, kn, an, 0.138f, 0.122f), METAL});

    // Strapped rubber boot with 0.04m sole
    float d_boot = smin(sd_cylinder_y(p, {0.38f, 0.18f, 0.00f}, 0.138f, 0.18f, 0.02f),
                        sd_round_cone(p, {0.38f, 0.09f, -0.04f}, {0.46f, 0.08f, 0.22f}, 0.115f, 0.092f), 0.025f);
    d_boot = std::min(d_boot, sd_torus_y(p, {0.38f, 0.34f, 0.00f}, 0.136f, 0.016f));
    d_boot = std::min(d_boot, sd_torus_y(p, {0.38f, 0.20f, 0.00f}, 0.136f, 0.015f));
    float d_sole = std::max({sd_round_cone(p, {0.38f, 0.02f, -0.05f}, {0.47f, 0.02f, 0.24f}, 0.122f, 0.098f), -p.y, p.y - 0.04f});
    res = op_union(res, {std::max(std::min(d_boot, d_sole), -p.y), RUBBER});
    return res;
}

const UnitShape &shape_aquaplastic() {
    static const UnitShape s = {
        2.60f,
        {0.54f, 1.92f, -0.02f}, {0.70f, 1.52f, -0.02f}, {0.62f, 1.08f, 0.13f},
        {0.20f, 1.28f,  0.00f}, {0.16f, 1.48f,  0.36f},
        {
            make_box({-0.68f, 1.06f, -0.44f}, { 0.68f, 2.66f, 0.40f}),
            make_box({-0.84f, 1.38f, -0.18f}, {-0.38f, 2.08f, 0.16f}),
            make_box({ 0.38f, 1.38f, -0.18f}, { 0.84f, 2.08f, 0.16f}),
            make_box({-0.84f, 0.96f, -0.16f}, {-0.48f, 1.66f, 0.26f}),
            make_box({ 0.48f, 0.96f, -0.16f}, { 0.84f, 1.66f, 0.26f}),
            make_box({-0.60f, -0.04f, -0.18f}, {-0.02f, 1.48f, 0.36f}),
            make_box({ 0.02f, -0.04f, -0.18f}, { 0.60f, 1.48f, 0.36f})
        },
        {0.02f, 0.28f, 0.38f}, {0.04f, 0.44f, 0.54f}, {0.05f, 0.08f, 0.11f}, {0.56f, 0.60f, 0.64f},
        {0.02f, 0.12f, 0.18f}, {0.98f, 0.84f, 0.12f},
        {0.40f, 0.30f, 0.24f}, {0.30f, 0.22f, 0.18f}, {0.04f, 0.08f, 0.12f}, {0.75f, 0.75f, 0.72f}
    };
    return s;
}

// ============================================================================
// 2. IONARMOUR (TDXCOM_2, 2.70 m tall)
// ============================================================================

SculptSample sculpt_ionarmour(UnitPart part, const Vector3 &p_in) {
    if (part == UnitPart::Torso) {
        const Vector3 &p = p_in;
        const Vector3 mp(std::abs(p.x), p.y, p.z);

        // Rounded helmet dome + recessed cyan visor across front y=2.20..2.65
        const float d_helm = sd_ellipsoid(p, {0.0f, 2.40f, 0.0f}, {0.34f, 0.32f, 0.35f});
        SculptSample res{d_helm, HARD};

        const float vis_area = sd_rect2(p.x, p.y - 2.42f, 0.25f, 0.20f, 0.08f);
        const float vis_cut = std::max(vis_area, 0.14f - p.z);
        if (vis_cut < 0.02f) {
            const float recessed = std::max(d_helm, -vis_cut);
            const float glass_d = std::max(sd_ellipsoid(p, {0.0f, 2.40f, 0.0f}, {0.32f, 0.30f, 0.33f}), vis_cut);
            res = (glass_d < recessed) ? SculptSample{glass_d, GLASS} : SculptSample{recessed, HARD};
        }
        const float frame_area = std::max(std::abs(vis_area - 0.012f) - 0.020f, 0.14f - p.z);
        res = op_union(res, {sd_laid_on(d_helm, frame_area, 0.020f, 0.008f), HARD});

        // Collar guard curving around the base of the helmet (ellipsoid cut by planes)
        float d_collar = sd_ellipsoid(p, {0.0f, 2.08f, -0.02f}, {0.42f, 0.18f, 0.36f});
        d_collar = smax(d_collar, p.y - 2.18f, 0.022f);
        d_collar = smax(d_collar, 1.98f - p.y, 0.022f);
        d_collar = std::max(d_collar, -sd_cylinder_y(p, {0.0f, 2.12f, 0.0f}, 0.27f, 0.20f, 0.01f));
        res = op_union(res, {d_collar, HARD});

        // Dark blue under-suit core visible in armour gaps
        float d_under = sd_ellipsoid(p, {0.0f, 1.72f, 0.0f}, {0.40f, 0.42f, 0.28f});
        d_under = smin(d_under, sd_cylinder_y(p, {0.0f, 1.42f, 0.0f}, 0.30f, 0.18f, 0.02f), 0.04f);
        res = op_union(res, {d_under, RUBBER});

        // Rounded chest armour shell cut by planes (bevel 0.03) + centre ridge + 0.006 panel lines
        float d_chest = sd_ellipsoid(p, {0.0f, 1.84f, 0.03f}, {0.49f, 0.32f, 0.34f});
        d_chest = smax(d_chest, 1.60f - p.y, 0.03f);
        d_chest = smax(d_chest, p.y - 2.06f, 0.03f);
        // Centre ridge
        d_chest = smin(d_chest, sd_round_cone(p, {0.0f, 2.02f, 0.28f}, {0.0f, 1.64f, 0.32f}, 0.055f, 0.045f), 0.02f);
        // Panel line grooves 0.006 deep
        const float pline = std::min(std::abs(mp.x - 0.20f), std::abs(p.y - 1.82f));
        if (pline < 0.006f && std::abs(d_chest) < 0.008f) d_chest += 0.006f;
        res = op_union(res, {d_chest, HARD});

        // Domed shoulder pauldrons in 2 overlapping rounded layers (out to x=0.84 at y=1.90)
        float d_sh1 = sd_ellipsoid(mp, {0.62f, 1.92f, 0.0f}, {0.22f, 0.22f, 0.26f});
        d_sh1 = smax(d_sh1, 1.78f - p.y, 0.025f);
        float d_sh2 = sd_ellipsoid(mp, {0.68f, 1.80f, 0.0f}, {0.18f, 0.16f, 0.22f});
        d_sh2 = smax(d_sh2, 1.68f - p.y, 0.022f);
        res = op_union(res, {std::min(d_sh1, d_sh2), HARD});

        // 3 segmented rounded belly plates with visible dark blue gaps
        for (int b = 0; b < 3; ++b) {
            const float by = 1.53f - b * 0.088f;
            float d_bp = sd_ellipsoid(p, {0.0f, by, 0.03f}, {0.35f - b * 0.01f, 0.046f, 0.27f});
            d_bp = smax(d_bp, std::abs(p.y - by) - 0.034f, 0.015f);
            res = op_union(res, {d_bp, HARD});
        }

        // Rounded armoured pelvis + side hip skirts
        float d_pelv = smax(sd_ellipsoid(p, {0.0f, 1.24f, 0.02f}, {0.36f, 0.16f, 0.27f}), 1.14f - p.y, 0.025f);
        float d_skirt = smax(sd_ellipsoid(mp, {0.35f, 1.18f, 0.0f}, {0.14f, 0.18f, 0.22f}), 1.06f - p.y, 0.02f);
        res = op_union(res, {std::min(d_pelv, d_skirt), HARD});

        // Contoured power pack on back with metal vents + glowing ion core
        float d_pack = smax(sd_ellipsoid(p, {0.0f, 1.82f, -0.35f}, {0.32f, 0.34f, 0.19f}), -0.50f - p.z, 0.03f);
        d_pack = smax(d_pack, 1.52f - p.y, 0.025f);
        res = op_union(res, {d_pack, HARD});
        res = op_union(res, {sd_cylinder_y(mp, {0.16f, 1.86f, -0.47f}, 0.075f, 0.24f, 0.02f), METAL});
        for (int v = 0; v < 3; ++v) {
            const float vy = 1.98f - v * 0.075f;
            res = op_subtract(res, sd_capsule(p, {-0.08f, vy, -0.50f}, {0.08f, vy, -0.50f}, 0.014f), METAL, 0.004f);
        }
        res = op_union(res, {sd_sphere(p, {0.0f, 1.72f, -0.50f}, 0.068f), LAMP});
        return res;
    }

    const bool is_left = (part == UnitPart::LeftArm || part == UnitPart::LeftForearm || part == UnitPart::LeftLeg);
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);

    // Upper arm shell + dark blue shoulder & elbow joints
    if (part == UnitPart::LeftArm || part == UnitPart::RightArm) {
        const Vector3 sh(0.64f, 1.86f, -0.02f);
        const Vector3 el(0.82f, 1.46f, -0.02f);
        SculptSample res{sd_sphere(p, sh, 0.135f), RUBBER};
        res = op_union(res, {sd_sphere(p, el, 0.118f), RUBBER});
        float d_ua = sd_round_cone(p, sh + Vector3(0.03f, -0.09f, 0.0f), el + Vector3(-0.02f, 0.08f, 0.0f), 0.158f, 0.142f);
        res = op_union(res, {d_ua, HARD});
        return res;
    }
    // Elbow cap + contoured forearm shell + 4-fingered armoured hand
    if (part == UnitPart::LeftForearm || part == UnitPart::RightForearm) {
        const Vector3 el(0.82f, 1.46f, -0.02f);
        const Vector3 wr(0.80f, 1.14f,  0.10f);
        const Vector3 pm(0.72f, 1.02f,  0.14f);
        SculptSample res{sd_sphere(p, el, 0.118f), RUBBER};
        // Elbow cap
        res = op_union(res, {sd_ellipsoid(p, el + Vector3(0.05f, 0.0f, -0.06f), {0.095f, 0.105f, 0.095f}), HARD});
        // Forearm shell
        float d_fa = sd_round_cone(p, el + Vector3(0.0f, -0.06f, 0.02f), wr, 0.148f, 0.125f);
        res = op_union(res, {d_fa, HARD});
        res = op_union(res, {sd_armour_hand(p, wr, pm), RUBBER});
        return res;
    }

    // Thigh shell, knee cap, greave, armoured boot with toe cap, dark blue joints
    const Vector3 hip(0.24f, 1.26f, 0.00f);
    const Vector3 kn(0.38f,  0.72f, 0.04f);
    const Vector3 an(0.46f,  0.26f, -0.02f);
    SculptSample res{sd_sphere(p, hip, 0.155f), RUBBER};
    res = op_union(res, {sd_sphere(p, kn, 0.135f), RUBBER});

    // Rounded thigh shell with bevelled top/bottom cuts
    float d_th = sd_round_cone(p, hip + Vector3(0.02f, -0.08f, 0.01f), kn + Vector3(-0.02f, 0.09f, -0.01f), 0.195f, 0.165f);
    res = op_union(res, {d_th, HARD});

    // Domed knee cap
    res = op_union(res, {sd_ellipsoid(p, kn + Vector3(0.02f, 0.01f, 0.115f), {0.115f, 0.125f, 0.085f}), HARD});

    // Greave (shin shell)
    float d_gr = sd_round_cone(p, kn + Vector3(0.01f, -0.08f, 0.0f), an + Vector3(0.0f, 0.04f, 0.0f), 0.162f, 0.152f);
    res = op_union(res, {d_gr, HARD});

    // Armoured boot with rounded toe cap + dark blue sole
    float d_boot = smin(sd_round_cone(p, {0.46f, 0.24f, -0.02f}, {0.46f, 0.09f, -0.02f}, 0.155f, 0.155f),
                        sd_ellipsoid(p, {0.50f, 0.10f, 0.12f}, {0.155f, 0.105f, 0.22f}), 0.03f);
    res = op_union(res, {std::max(d_boot, -p.y), HARD});
    // Metal toe cap
    const float d_toe = std::max({sd_ellipsoid(p, {0.51f, 0.09f, 0.24f}, {0.135f, 0.085f, 0.11f}), -p.y, 0.18f - p.z});
    res = op_union(res, {d_toe, METAL});
    // Sole
    const float d_sole = std::max({sd_round_cone(p, {0.46f, 0.02f, -0.08f}, {0.52f, 0.02f, 0.26f}, 0.16f, 0.145f), -p.y, p.y - 0.04f});
    res = op_union(res, {d_sole, RUBBER});
    return res;
}

const UnitShape &shape_ionarmour() {
    static const UnitShape s = {
        2.70f,
        {0.64f, 1.86f, -0.02f}, {0.82f, 1.46f, -0.02f}, {0.72f, 1.02f, 0.14f},
        {0.24f, 1.26f,  0.00f}, {0.18f, 1.52f,  0.40f},
        {
            make_box({-0.90f, 1.02f, -0.58f}, { 0.90f, 2.76f, 0.42f}),
            make_box({-0.98f, 1.32f, -0.22f}, {-0.46f, 2.04f, 0.20f}),
            make_box({ 0.46f, 1.32f, -0.22f}, { 0.98f, 2.04f, 0.20f}),
            make_box({-0.98f, 0.90f, -0.18f}, {-0.56f, 1.62f, 0.28f}),
            make_box({ 0.56f, 0.90f, -0.18f}, { 0.98f, 1.62f, 0.28f}),
            make_box({-0.70f, -0.04f, -0.20f}, {-0.04f, 1.46f, 0.38f}),
            make_box({ 0.04f, -0.04f, -0.20f}, { 0.70f, 1.46f, 0.38f})
        },
        {0.04f, 0.08f, 0.22f}, {0.62f, 0.42f, 0.03f}, {0.03f, 0.07f, 0.20f}, {0.46f, 0.50f, 0.54f},
        {0.04f, 0.58f, 0.72f}, {0.15f, 0.85f, 0.98f},
        {0.40f, 0.30f, 0.24f}, {0.30f, 0.22f, 0.18f}, {0.03f, 0.07f, 0.18f}, {0.78f, 0.76f, 0.65f}
    };
    return s;
}

} // namespace tftd
