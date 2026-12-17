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

inline AABB empty_box() {
    return make_box({0.0f, 0.0f, 0.0f}, {0.01f, 0.01f, 0.01f});
}

static SculptSample sculpt_biodrone_torso(const Vector3 &p) {
    const float r_xz = std::sqrt(p.x * p.x + p.z * p.z);
    const float ang = std::atan2(p.x, p.z);

    // 1. POLISHED STEEL SAUCER (METAL): centre y=1.02, radius 0.74, lens 0.30 high in middle
    float d_lens = sd_ellipsoid(p, {0.0f, 1.02f, 0.0f}, {0.74f, 0.15f, 0.74f});
    // Vertical outer rim band 0.07 high with 24 small grooves
    float d_rim = sd_cylinder_y(p, {0.0f, 1.02f, 0.0f}, 0.74f, 0.035f, 0.008f);
    if (r_xz > 0.68f && std::abs(p.y - 1.02f) < 0.045f) {
        const float groove = std::max(0.0f, std::cos(ang * 24.0f));
        d_rim += 0.010f * groove * groove;
    }
    float d_saucer = smin(d_lens, d_rim, 0.014f);

    // Two raised steps on the top of the saucer + radial panel seams
    const float d_step1 = sd_cylinder_y(p, {0.0f, 1.13f, 0.0f}, 0.60f, 0.028f, 0.010f);
    const float d_step2 = sd_cylinder_y(p, {0.0f, 1.17f, 0.0f}, 0.51f, 0.024f, 0.010f);
    d_saucer = smin(d_saucer, std::min(d_step1, d_step2), 0.010f);

    // Radial panel seams (8 seams across upper slope)
    if (p.y > 1.03f && r_xz > 0.44f && r_xz < 0.73f) {
        const float seam_w = std::abs(std::sin(ang * 4.0f)) * r_xz;
        if (seam_w < 0.012f && std::abs(d_saucer) < 0.012f) {
            d_saucer += 0.008f * (1.0f - seam_w / 0.012f);
        }
    }

    // Steel socket ring on top (radius 0.46)
    const float d_sock = sd_torus_y(p, {0.0f, 1.20f, 0.0f}, 0.46f, 0.038f);
    d_saucer = smin(d_saucer, d_sock, 0.012f);
    SculptSample res{d_saucer, METAL};

    // 8 small amber LAMP lights on the upper slope
    if (p.y > 1.04f && p.y < 1.24f && r_xz > 0.50f && r_xz < 0.74f) {
        for (int i = 0; i < 8; ++i) {
            const float a = static_cast<float>(i) * (6.2831853f / 8.0f) + 0.3927f;
            const Vector3 lc(0.62f * std::sin(a), 1.115f, 0.62f * std::cos(a));
            res = op_union(res, {sd_sphere(p, lc, 0.028f), LAMP});
        }
    }

    // 2. UNDERNEATH: dark emitter ring (HARD), 3 short nozzles with glowing LAMP openings,
    //    and a ball joint with two steel spheres radius 0.09
    if (p.y < 1.00f) {
        res = op_union(res, {sd_torus_y(p, {0.0f, 0.88f, 0.0f}, 0.34f, 0.045f), HARD});
        res = op_union(res, {sd_cylinder_y(p, {0.0f, 0.86f, 0.0f}, 0.30f, 0.035f, 0.010f), HARD});

        for (int n = 0; n < 3; ++n) {
            const float a = static_cast<float>(n) * (6.2831853f / 3.0f);
            const Vector3 n_top(0.24f * std::sin(a), 0.87f, 0.24f * std::cos(a));
            const Vector3 n_bot(0.26f * std::sin(a), 0.77f, 0.26f * std::cos(a));
            res = op_union(res, {sd_round_cone(p, n_top, n_bot, 0.052f, 0.042f), METAL});
            res = op_union(res, {sd_sphere(p, n_bot, 0.032f), LAMP});
        }

        // Central ball joint with two steel spheres r=0.09
        res = op_union(res, {sd_sphere(p, {0.0f, 0.76f, 0.0f}, 0.09f), METAL});
        res = op_union(res, {sd_sphere(p, {0.0f, 0.62f, 0.0f}, 0.09f), METAL});
    }

    // 3. BRAIN ON TOP (SKIN): centre (0, 1.44, 0), radii (0.34, 0.28, 0.32), 0.06 wide folds,
    //    sitting in a green fleshy collar (DARKSKIN) + front stepped steel contact block with 2 RUBBER cables
    if (sd_sphere(p, {0.0f, 1.42f, 0.0f}, 0.48f) < res.dist + 0.06f) {
        // Green fleshy collar around base of brain
        const float d_collar = sd_torus_y(p, {0.0f, 1.24f, 0.0f}, 0.33f, 0.055f);
        res = op_smooth_union(res, {d_collar, DARKSKIN}, 0.020f);

        float d_brain = sd_ellipsoid(p, {0.0f, 1.44f, 0.0f}, {0.34f, 0.28f, 0.32f});
        const float cleft = 0.032f * std::exp(-(p.x * p.x) / (0.018f * 0.018f));
        d_brain += cleft;
        if (d_brain < 0.08f) d_brain -= 0.030f * brain_folds(p.x < 0.0f ? p + Vector3(3.17f, 1.43f, 2.29f) : p, 0.11f);
        res = op_smooth_union(res, {d_brain, SKIN}, 0.016f);

        // Stepped steel contact block in front of brain + 2 rubber cables going into brain
        const float d_blk1 = sd_box(p, {0.0f, 1.24f, 0.37f}, {0.095f, 0.045f, 0.055f}, 0.010f);
        const float d_blk2 = sd_box(p, {0.0f, 1.29f, 0.35f}, {0.065f, 0.032f, 0.040f}, 0.008f);
        res = op_union(res, {std::min(d_blk1, d_blk2), METAL});

        const Vector3 mp(std::abs(p.x), p.y, p.z);
        const float d_cab = smin(
            sd_round_cone(mp, {0.038f, 1.31f, 0.35f}, {0.065f, 1.38f, 0.32f}, 0.015f, 0.013f),
            sd_round_cone(mp, {0.065f, 1.38f, 0.32f}, {0.085f, 1.41f, 0.25f}, 0.013f, 0.013f),
            0.012f
        );
        res = op_union(res, {d_cab, RUBBER});
    }

    return res;
}

// LeftForearm = closed solid glass dome, cut flat at y=1.20
static SculptSample sculpt_biodrone_dome(const Vector3 &p) {
    float d = sd_ellipsoid(p, {0.0f, 1.36f, 0.0f}, {0.47f, 0.50f, 0.47f});
    d = smax(d, 1.20f - p.y, 0.015f);
    return {d, GLASS};
}

} // namespace

SculptSample sculpt_biodrone(UnitPart part, const Vector3 &p) {
    switch (part) {
        case UnitPart::Torso:       return sculpt_biodrone_torso(p);
        case UnitPart::LeftForearm: return sculpt_biodrone_dome(p);
        default:                    return {10.0f, SKIN};
    }
}

const UnitShape &shape_biodrone() {
    static const UnitShape s = {
        2.00f,
        {0.0f, 1.0f, 0.0f}, {0.0f, 1.0f, 0.0f}, {0.0f, 1.0f, 0.0f},
        {0.0f, 1.0f, 0.0f}, {0.0f, 1.0f, 0.0f},
        {
            /* 0 Torso */        make_box({-0.78f, 0.50f, -0.78f}, { 0.78f, 1.78f, 0.78f}),
            /* 1 LeftArm */      empty_box(),
            /* 2 RightArm */     empty_box(),
            /* 3 LeftForearm */  make_box({-0.50f, 1.18f, -0.50f}, { 0.50f, 1.90f, 0.50f}),
            /* 4 RightForearm */ empty_box(),
            /* 5 LeftLeg */      empty_box(),
            /* 6 RightLeg */     empty_box()
        },
        /* cloth */       {0.30f, 0.42f, 0.50f},
        /* hard */        {0.05f, 0.07f, 0.10f},
        /* rubber */      {0.06f, 0.07f, 0.09f},
        /* metal */       {0.30f, 0.42f, 0.50f},
        /* glass */       {0.45f, 0.72f, 0.85f},
        /* lamp */        {1.00f, 0.55f, 0.05f},
        /* skin */        {0.55f, 0.30f, 0.27f},
        /* skin_dark */   {0.30f, 0.13f, 0.12f},
        /* darkskin */    {0.10f, 0.28f, 0.12f},
        /* claw */        {0.78f, 0.76f, 0.64f},
        /* skin_scales */  0.0f
    };
    return s;
}

} // namespace tftd
