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

static SculptSample sculpt_triscene_torso(const Vector3 &p) {
    const Vector3 mp(std::abs(p.x), p.y, p.z);

    // 1. TRUNK: pelvis (0,1.35,-0.65) r=0.42 -> belly (0,1.28,0) r=0.50 -> chest (0,1.40,0.60) r=0.46
    float d_trunk = sd_round_cone(p, {0.0f, 1.35f, -0.65f}, {0.0f, 1.28f, 0.00f}, 0.42f, 0.50f);
    d_trunk = smin(d_trunk, sd_round_cone(p, {0.0f, 1.28f, 0.00f}, {0.0f, 1.40f, 0.60f}, 0.50f, 0.46f), 0.12f);
    d_trunk = smin(d_trunk, sd_ellipsoid(mp, {0.36f, 1.38f, 0.58f}, {0.24f, 0.28f, 0.28f}), 0.08f);
    d_trunk = smin(d_trunk, sd_ellipsoid(mp, {0.34f, 1.34f, -0.60f}, {0.26f, 0.30f, 0.32f}), 0.08f);

    // Shoulder blade & pelvis as sharp bony edges
    d_trunk = smin(d_trunk, sd_round_cone(mp, {0.16f, 1.72f, 0.56f}, {0.42f, 1.48f, 0.62f}, 0.055f, 0.045f), 0.035f);
    d_trunk = smin(d_trunk, sd_round_cone(mp, {0.18f, 1.66f, -0.58f}, {0.40f, 1.42f, -0.62f}, 0.055f, 0.045f), 0.035f);

    // 7 ribs per side sloping backwards (0.02 high) under flank skin
    if (sd_box(mp, {0.38f, 1.30f, 0.05f}, {0.24f, 0.38f, 0.64f}, 0.0f) < d_trunk + 0.06f) {
        for (int r = 0; r < 7; ++r) {
            const float rz = 0.44f - r * 0.135f;
            d_trunk = smin(d_trunk, sd_capsule(mp, {0.36f, 1.52f, rz + 0.05f}, {0.44f, 1.08f, rz - 0.10f}, 0.026f), 0.022f);
        }
    }

    // 2. NECK: (0,1.50,0.80) r=0.30 -> (0,1.95,1.05) r=0.25 + 2 long tendons + 6 cross wrinkles + 5 hanging throat folds
    float d_neck = sd_round_cone(p, {0.0f, 1.50f, 0.80f}, {0.0f, 1.95f, 1.05f}, 0.30f, 0.25f);
    d_neck = smin(d_neck, sd_capsule(mp, {0.14f, 1.92f, 1.04f}, {0.20f, 1.46f, 0.78f}, 0.052f), 0.032f);
    d_neck = smin(d_neck, sd_capsule(mp, {0.18f, 1.88f, 0.94f}, {0.26f, 1.48f, 0.68f}, 0.048f), 0.032f);
    if (sd_box(p, {0.0f, 1.72f, 0.96f}, {0.32f, 0.34f, 0.32f}, 0.0f) < d_neck + 0.06f) {
        // 6 cross wrinkles on neck
        d_neck -= 0.014f * std::sin((p.y * 1.2f + p.z * 0.6f) * 44.0f) * clampf((p.y - 1.48f) / 0.15f, 0.0f, 1.0f);
        // 5 hanging throat folds
        for (int f = 0; f < 5; ++f) {
            const float fy = 1.78f - f * 0.072f;
            const float fz = 1.12f - f * 0.048f;
            d_neck = smin(d_neck, sd_ellipsoid(p, {0.0f, fy, fz}, {0.14f - f * 0.01f, 0.032f, 0.075f}), 0.024f);
        }
    }
    float d_body = smin(d_trunk, d_neck, 0.09f);

    // 3. TAIL: 9 round cones curving down & sideways to x=1.2 (z > -1.75)
    static constexpr float TAIL[10][4] = {
        {0.00f, 1.32f, -0.70f, 0.32f},
        {0.02f, 1.16f, -1.04f, 0.28f},
        {0.08f, 0.92f, -1.34f, 0.24f},
        {0.18f, 0.64f, -1.56f, 0.20f},
        {0.34f, 0.38f, -1.66f, 0.17f},
        {0.54f, 0.20f, -1.66f, 0.14f},
        {0.74f, 0.13f, -1.58f, 0.11f},
        {0.92f, 0.10f, -1.46f, 0.085f},
        {1.08f, 0.08f, -1.32f, 0.065f},
        {1.22f, 0.07f, -1.18f, 0.050f}
    };
    if (sd_box(p, {0.55f, 0.72f, -1.22f}, {0.82f, 0.82f, 0.66f}, 0.0f) < d_body + 0.12f) {
        float d_tail = 10.0f;
        for (int i = 0; i < 9; ++i) {
            const Vector3 a(TAIL[i][0], TAIL[i][1], TAIL[i][2]);
            const Vector3 b(TAIL[i + 1][0], TAIL[i + 1][1], TAIL[i + 1][2]);
            d_tail = smin(d_tail, sd_round_cone(p, a, b, TAIL[i][3], TAIL[i + 1][3]), 0.035f);
        }
        d_body = smin(d_body, smax(d_tail, -p.y, 0.02f), 0.08f);
    }

    // 4. LONG LEAN FLAT REPTILE SKULL (hard edges):
    //    width 0.42 at eyes (hw 0.21), 0.20 at snout (hw 0.10), snout 0.62 long, flat top,
    //    2 ridges from nostrils to brows, angry brows pulled down/forward, cheek bulge, lip hem
    if (sd_box(p, {0.0f, 1.92f, 1.34f}, {0.36f, 0.40f, 0.56f}, 0.0f) < d_body + 0.10f) {
        const float u_sn = clampf((p.z - 1.06f) / 0.62f, 0.0f, 1.0f);
        const float hw = mixf(0.21f, 0.10f, u_sn);
        const float top_y = mixf(2.14f, 1.96f, u_sn);
        const float bot_y = mixf(1.94f, 1.84f, u_sn);
        float d_skull = sd_box(p, {0.0f, 0.5f * (top_y + bot_y), 1.37f}, {hw, 0.5f * (top_y - bot_y), 0.34f}, 0.038f);
        // Flat top & slanted sides
        d_skull = smax(d_skull, p.y - top_y, 0.022f);
        // Two ridges from nostrils to brows
        d_skull = smin(d_skull, sd_round_cone(mp, {0.14f, 2.13f, 1.14f}, {0.055f, 1.98f, 1.66f}, 0.032f, 0.024f), 0.018f);
        // Angry brows pulled down and forward over side-set eyes
        d_skull = smin(d_skull, sd_round_cone(mp, {0.19f, 2.15f, 1.06f}, {0.16f, 2.09f, 1.28f}, 0.040f, 0.032f), 0.018f);
        // Cheek bulge at jaw joint + lip hem along upper mouth edge
        d_skull = smin(d_skull, sd_ellipsoid(mp, {0.20f, 1.96f, 1.06f}, {0.075f, 0.068f, 0.095f}), 0.025f);
        d_skull = smin(d_skull, sd_capsule(mp, {0.18f, 1.93f, 1.08f}, {0.095f, 1.85f, 1.66f}, 0.028f), 0.016f);
        d_body = smin(d_body, d_skull, 0.05f);
    }

    // Belly & underside of tail in pale DARKSKIN with 0.06-wide cross bands
    uint8_t body_mat = SKIN;
    if (p.y < 1.12f && mp.x < 0.36f && p.z > -0.80f && p.z < 0.72f) {
        body_mat = DARKSKIN;
        d_body -= 0.010f * std::cos(p.z * (3.14159265f / 0.06f));
    }
    SculptSample res{d_body, body_mat};

    // 5. 18 SMALL POINTED SPINE PLATES (CLAW) running from neck over back & tail
    if (sd_box(p, {0.32f, 1.10f, -0.45f}, {0.95f, 1.05f, 1.45f}, 0.0f) < res.dist + 0.08f) {
        for (int k = 0; k < 18; ++k) {
            Vector3 base;
            if (k < 10) {
                const float f = static_cast<float>(k) / 9.0f;
                const float kz = mixf(0.84f, -0.68f, f);
                const float ky = 1.74f + 0.09f * std::sin(f * 3.14159f) + (kz > 0.55f ? (kz - 0.55f) * 0.35f : 0.0f);
                base = {0.0f, ky, kz};
            } else {
                const int ti = k - 9; // 1..8 along TAIL
                base = {TAIL[ti][0], TAIL[ti][1] + TAIL[ti][3] * 0.85f, TAIL[ti][2]};
            }
            res = op_smooth_union(res, {sd_round_cone(p, base - Vector3(0.0f, 0.02f, 0.0f), base + Vector3(0.0f, 0.085f, -0.02f), 0.032f, 0.012f), CLAW}, 0.016f);
        }
    }

    // 6. SLIM LOWER JAW (0.055 tip -> 0.11 joint, flat top, opened 18 deg, tip slightly raised),
    //    TEETH (unequal 0.05..0.11, curved back), SIDE-SET RED EYES, NOSTRILS
    if (sd_box(p, {0.0f, 1.84f, 1.36f}, {0.34f, 0.40f, 0.52f}, 0.0f) < res.dist + 0.10f) {
        const Vector3 lj_a(0.0f, 1.88f, 1.04f);
        const Vector3 lj_b(0.0f, 1.62f, 1.62f);
        float d_lj = sd_round_cone(p, lj_a, lj_b, 0.11f, 0.055f);
        // Slightly raised chin tip + flat upper surface
        d_lj = smin(d_lj, sd_sphere(p, {0.0f, 1.655f, 1.65f}, 0.052f), 0.022f);
        d_lj = smax(d_lj, (p.y - 1.88f) + (p.z - 1.04f) * 0.42f, 0.015f);
        res = op_smooth_union(res, {d_lj, DARKSKIN}, 0.024f);

        // Nostrils
        res = op_subtract(res, sd_sphere(mp, {0.055f, 1.95f, 1.66f}, 0.024f), HARD, 0.008f);

        // Small red eyes on the SIDE of the head under the angry brow
        const Vector3 eye_c(0.165f, 2.045f, 1.18f);
        res = op_subtract(res, sd_ellipsoid(mp, eye_c + Vector3(0.03f, 0.0f, 0.0f), {0.050f, 0.042f, 0.058f}), HARD, 0.012f);
        res = op_union(res, {sd_sphere(mp, eye_c, 0.038f), LAMP});
        res = op_union(res, {sd_ellipsoid(mp, eye_c + Vector3(0.035f, 0.0f, 0.006f), {0.010f, 0.028f, 0.010f}), GLASS});

        // 9 upper pointed teeth per side (unequal 0.05..0.11, curved slightly back, rooted in lip hem)
        static constexpr float U_LEN[9] = {0.06f, 0.105f, 0.075f, 0.11f, 0.065f, 0.095f, 0.06f, 0.075f, 0.05f};
        for (int t = 0; t < 9; ++t) {
            const float f = static_cast<float>(t) / 8.0f;
            const float tz = mixf(1.64f, 1.12f, f);
            const float tx = mixf(0.088f, 0.168f, f);
            const float ty = mixf(1.85f, 1.93f, f);
            res = op_union(res, {sd_round_cone(mp, {tx, ty + 0.02f, tz}, {tx, ty - U_LEN[t], tz - 0.022f}, 0.020f, 0.008f), CLAW});
        }
        // 8 lower teeth
        for (int t = 0; t < 8; ++t) {
            const float f = (static_cast<float>(t) + 0.5f) / 8.0f;
            const float tz = mixf(1.60f, 1.12f, f);
            const float tx = mixf(0.068f, 0.135f, f);
            const float ty = mixf(1.65f, 1.85f, f);
            const float len = 0.05f + 0.035f * std::abs(std::sin(f * 5.0f));
            res = op_union(res, {sd_round_cone(mp, {tx, ty - 0.01f, tz}, {tx, ty + len, tz - 0.015f}, 0.018f, 0.008f), CLAW});
        }
    }

    // 7. HARNESS & SONIC GUNS: open muzzles with deep bore + glowing LAMP ring (no ball)
    if (sd_box(p, {0.0f, 1.62f, 0.22f}, {0.68f, 0.72f, 0.72f}, 0.0f) < res.dist + 0.10f) {
        const float band1 = sd_laid_on(d_trunk, std::abs(p.z - 0.42f) - 0.06f, 0.032f, 0.012f);
        const float band2 = sd_laid_on(d_trunk, std::abs(p.z + 0.12f) - 0.06f, 0.032f, 0.012f);
        const float saddle = sd_laid_on(d_trunk, std::max(sd_rect2(p.x, p.z - 0.10f, 0.44f, 0.35f, 0.06f), 1.48f - p.y), 0.042f, 0.016f);
        res = op_union(res, {std::min({band1, band2, saddle}), METAL});

        res = op_union(res, {sd_capsule(mp, {0.34f, 1.78f, 0.18f}, {0.42f, 1.96f, 0.22f}, 0.048f), METAL});
        float d_gun = sd_round_cone(mp, {0.42f, 1.98f, 0.00f}, {0.42f, 1.98f, 0.74f}, 0.125f, 0.090f);
        for (int r = 0; r < 4; ++r) {
            const float rz = 0.24f + r * 0.12f;
            d_gun = std::min(d_gun, sd_ring(mp, {0.42f, 1.98f, rz}, {0.0f, 0.0f, 1.0f}, 0.112f, 0.024f));
        }
        res = op_union(res, {d_gun, HARD});
        // Open muzzle: glowing LAMP torus ring at z=0.75 + deep hollow bore subtracted down the barrel
        res = op_union(res, {sd_ring(mp, {0.42f, 1.98f, 0.75f}, {0.0f, 0.0f, 1.0f}, 0.078f, 0.022f), LAMP});
        res = op_subtract(res, sd_capsule(mp, {0.42f, 1.98f, 0.46f}, {0.42f, 1.98f, 0.84f}, 0.056f), RUBBER, 0.010f);

        res = op_union(res, {sd_capsule(mp, {0.42f, 1.94f, -0.02f}, {0.26f, 1.80f, -0.18f}, 0.036f), RUBBER});
    }

    return res;
}

// Front leg (RightArm, p.x > 0): shoulder (0.48, 1.35, 0.62) -> elbow (0.66, 0.85, 0.45) -> wrist (0.62, 0.28, 0.80)
static SculptSample sculpt_triscene_front_leg(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    const Vector3 sh(0.48f, 1.35f, 0.62f);
    const Vector3 el(0.66f, 0.85f, 0.45f);
    const Vector3 wr(0.62f, 0.28f, 0.80f);
    const Vector3 palm(0.62f, 0.11f, 0.92f);

    float d = sd_sphere(p, sh, 0.26f);
    d = smin(d, sd_round_cone(p, sh, el, 0.25f, 0.17f), 0.05f);
    d = smin(d, sd_ellipsoid(p, sh.lerp(el, 0.45f) + Vector3(0.06f, 0.0f, 0.06f), {0.16f, 0.24f, 0.16f}), 0.045f);
    d = smin(d, sd_round_cone(p, el, wr, 0.175f, 0.125f), 0.04f);
    d = smin(d, sd_round_cone(p, wr, palm, 0.125f, 0.135f), 0.035f);
    d = smax(d, -p.y, 0.018f);
    SculptSample res{d, SKIN};

    // Broad hand with 4 fingers + big curved claws (CLAW, 0.12 long)
    if (sd_box(p, {0.62f, 0.12f, 1.05f}, {0.32f, 0.18f, 0.30f}, 0.0f) < res.dist + 0.08f) {
        for (int i = 0; i < 4; ++i) {
            const float ox = (static_cast<float>(i) - 1.5f) * 0.095f;
            const Vector3 f0 = palm + Vector3(ox, -0.02f, 0.06f);
            const Vector3 f1 = f0 + Vector3(ox * 0.25f, -0.03f, 0.12f);
            const Vector3 tip = f1 + Vector3(ox * 0.15f, -0.03f, 0.12f);
            res = op_smooth_union(res, {smax(sd_round_cone(p, f0, f1, 0.048f, 0.038f), -p.y, 0.012f), SKIN}, 0.020f);
            res = op_smooth_union(res, {smax(sd_round_cone(p, f1, tip, 0.036f, 0.016f), -p.y, 0.010f), CLAW}, 0.012f);
        }
    }
    return res;
}

// Hind leg (RightLeg, p.x > 0): hip (0.46, 1.30, -0.62) -> knee (0.72, 0.85, -0.25) -> ankle (0.66, 0.32, -0.75)
static SculptSample sculpt_triscene_hind_leg(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    const Vector3 hip(0.46f, 1.30f, -0.62f);
    const Vector3 kn(0.72f,  0.85f, -0.25f);
    const Vector3 an(0.66f,  0.32f, -0.75f);
    const Vector3 foot(0.68f, 0.10f, -0.42f);

    float d = sd_sphere(p, hip, 0.34f);
    d = smin(d, sd_round_cone(p, hip, kn, 0.35f, 0.21f), 0.06f);
    d = smin(d, sd_ellipsoid(p, hip.lerp(kn, 0.42f) + Vector3(0.08f, 0.02f, 0.08f), {0.24f, 0.30f, 0.26f}), 0.05f);
    d = smin(d, sd_round_cone(p, kn, an, 0.21f, 0.135f), 0.045f);
    d = smin(d, sd_round_cone(p, an, foot, 0.135f, 0.140f), 0.04f);
    d = smax(d, -p.y, 0.018f);
    SculptSample res{d, SKIN};

    // Long foot forward with 3 clawed toes
    if (sd_box(p, {0.68f, 0.10f, -0.22f}, {0.32f, 0.16f, 0.38f}, 0.0f) < res.dist + 0.08f) {
        for (int t = 0; t < 3; ++t) {
            const float ox = (static_cast<float>(t) - 1.0f) * 0.125f;
            const Vector3 t0 = foot + Vector3(ox, -0.02f, 0.06f);
            const Vector3 t1 = t0 + Vector3(ox * 0.2f, -0.03f, 0.16f);
            const Vector3 tip = t1 + Vector3(ox * 0.1f, -0.02f, 0.14f);
            res = op_smooth_union(res, {smax(sd_round_cone(p, t0, t1, 0.056f, 0.042f), -p.y, 0.012f), SKIN}, 0.022f);
            res = op_smooth_union(res, {smax(sd_round_cone(p, t1, tip, 0.040f, 0.016f), -p.y, 0.010f), CLAW}, 0.014f);
        }
    }
    return res;
}

} // namespace

SculptSample sculpt_triscene(UnitPart part, const Vector3 &p) {
    switch (part) {
        case UnitPart::Torso:    return sculpt_triscene_torso(p);
        case UnitPart::LeftArm:  return sculpt_triscene_front_leg(p, true);
        case UnitPart::RightArm: return sculpt_triscene_front_leg(p, false);
        case UnitPart::LeftLeg:  return sculpt_triscene_hind_leg(p, true);
        case UnitPart::RightLeg: return sculpt_triscene_hind_leg(p, false);
        default:                 return {10.0f, SKIN};
    }
}

const UnitShape &shape_triscene() {
    static const UnitShape s = {
        2.55f,
        {0.48f, 1.35f,  0.62f}, {0.66f, 0.85f,  0.45f}, {0.62f, 0.28f,  0.80f},
        {0.46f, 1.30f, -0.62f}, {0.42f, 1.98f,  0.78f},
        {
            /* 0 Torso */        make_box({-0.78f,  0.00f, -1.78f}, { 1.36f, 2.38f, 1.80f}),
            /* 1 LeftArm */      make_box({-1.06f, -0.04f,  0.18f}, {-0.18f, 1.68f, 1.36f}),
            /* 2 RightArm */     make_box({ 0.18f, -0.04f,  0.18f}, { 1.06f, 1.68f, 1.36f}),
            /* 3 LeftForearm */  empty_box(),
            /* 4 RightForearm */ empty_box(),
            /* 5 LeftLeg */      make_box({-1.10f, -0.04f, -1.04f}, {-0.10f, 1.72f, 0.18f}),
            /* 6 RightLeg */     make_box({ 0.10f, -0.04f, -1.04f}, { 1.10f, 1.72f, 0.18f})
        },
        /* cloth */       {0.62f, 0.20f, 0.04f},
        /* hard */        {0.06f, 0.12f, 0.20f},
        /* rubber */      {0.04f, 0.05f, 0.07f},
        /* metal */       {0.10f, 0.30f, 0.48f},
        /* glass */       {0.02f, 0.02f, 0.03f},
        /* lamp */        {1.00f, 0.10f, 0.03f},
        /* skin */        {0.62f, 0.20f, 0.04f},
        /* skin_dark */   {0.28f, 0.07f, 0.02f},
        /* darkskin */    {0.70f, 0.45f, 0.28f},
        /* claw */        {0.75f, 0.70f, 0.52f},
        /* skin_scales */  0.55f
    };
    return s;
}

} // namespace tftd
