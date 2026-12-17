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

// Walnut-like blocky brain hull: wider, flatter on top with two humps left & right of cleft
static float sd_tentaculat_hull(const Vector3 &p) {
    const Vector3 mp(std::abs(p.x), p.y, p.z);
    const float t_y = clampf((p.y - 0.96f) / 1.32f, 0.0f, 1.0f);
    const float taper = mixf(0.56f, 1.04f, std::pow(t_y, 0.50f));
    const Vector3 q(p.x / taper, p.y - 1.62f, p.z / taper);

    // Blocky walnut core (rounded box + ellipsoid blend)
    float d = smin(
        sd_ellipsoid(q, {0.0f, 0.0f, 0.0f}, {0.56f, 0.64f, 0.50f}),
        sd_box(q, {0.0f, 0.06f, 0.0f}, {0.50f, 0.54f, 0.43f}, 0.36f),
        0.08f
    ) * std::min(1.0f, taper);

    // Flatten the very top and add two rounded hemisphere humps left and right of the cleft
    d = smax(d, p.y - 2.26f, 0.08f);
    d = smin(d, sd_ellipsoid(mp, {0.25f, 2.08f, -0.02f}, {0.28f, 0.22f, 0.42f}), 0.08f);
    return d;
}

// Sphere-traces from z = 0.80 toward -z onto the smooth hull surface (without folds)
static float front_z(float x, float y) {
    float z = 0.80f;
    for (int i = 0; i < 8; ++i) {
        const float d = sd_tentaculat_hull({x, y, z});
        z -= d;
        if (std::abs(d) < 0.002f) break;
    }
    return z;
}

static SculptSample sculpt_tentaculat_torso(const Vector3 &p) {
    const Vector3 mp(std::abs(p.x), p.y, p.z);

    // 1. WALNUT BRAIN HULL + DEEP CLEFT + WORLEY BRAIN FOLDS (depth 0.045, asymmetric left/right)
    float d_brain = sd_tentaculat_hull(p);
    const float cleft = 0.052f * std::exp(-(p.x * p.x) / (0.028f * 0.028f));

    if (d_brain < 0.08f) {
        // Offset left hemisphere so folds differ left vs right
        const Vector3 p_fold = (p.x < 0.0f) ? (p + Vector3(3.17f, 1.43f, 2.29f)) : p;
        const float bf = brain_folds(p_fold, 0.15f);
        d_brain = d_brain - 0.045f * bf + cleft;
    } else {
        d_brain += cleft;
    }
    SculptSample res{d_brain, SKIN};

    // 2. 14 BONY VERTEBRAE (CLAW, 0.06 wide, touching each other, half sunk into cleft from rear crown to eye)
    if (sd_box(p, {0.0f, 1.92f, 0.12f}, {0.10f, 0.48f, 0.56f}, 0.0f) < res.dist + 0.06f) {
        for (int i = 0; i < 14; ++i) {
            const float f = static_cast<float>(i) / 13.0f;
            const float ang = mixf(-0.45f, 1.12f, f); // Rear crown -> just above eye
            Vector3 c(0.0f, 1.62f + 0.64f * std::cos(ang), 0.50f * std::sin(ang));
            // Project onto hull surface so each vertebra sits half-sunk in the cleft
            const float dh = sd_tentaculat_hull(c);
            const Vector3 n_approx = Vector3(0.0f, std::cos(ang), std::sin(ang)).normalized();
            c -= n_approx * (dh + 0.012f);
            const float d_v = sd_ellipsoid(p, c, {0.032f, 0.028f, 0.032f});
            res = op_smooth_union(res, {d_v, CLAW}, 0.010f);
        }
    }

    // 3. EYE AT (0, 1.42, front_z): 0.04 deep socket, two thick DARKSKIN eyelids (almond 0.24 x 0.15),
    //    LAMP eyeball protruding only 0.03 from surface, GLASS slit on eyeball
    const float eye_fz = front_z(0.0f, 1.42f);
    const Vector3 eye_surf(0.0f, 1.42f, eye_fz);
    if (sd_sphere(p, eye_surf, 0.24f) < res.dist + 0.06f) {
        // 0.04 deep oval socket
        const float d_sock = sd_ellipsoid(p, {0.0f, 1.42f, eye_fz + 0.01f}, {0.155f, 0.088f, 0.060f});
        res = op_subtract(res, d_sock, DARKSKIN, 0.012f);

        // Two thick almond-shaped eyelids (upper & lower curved arcs, 0.24 wide x 0.15 high)
        const float ex = clampf(p.x / 0.165f, -1.0f, 1.0f);
        const float arch = 0.095f * (1.0f - ex * ex);
        const float upper_y = 1.42f + arch;
        const float lower_y = 1.42f - arch;
        const float lid_x = clampf(p.x, -0.165f, 0.165f);
        const float d_ulid = sd_ellipsoid(p, {lid_x, upper_y, front_z(lid_x, upper_y) + 0.028f}, {0.028f, 0.024f, 0.026f});
        const float d_llid = sd_ellipsoid(p, {lid_x, lower_y, front_z(lid_x, lower_y) + 0.028f}, {0.028f, 0.022f, 0.026f});
        res = op_smooth_union(res, {std::min(d_ulid, d_llid), DARKSKIN}, 0.012f);

        // Eyeball r=0.075 placed so its front protrudes only 0.03 past eye_fz
        const Vector3 eb_c(0.0f, 1.42f, eye_fz + 0.050f - 0.110f);
        res = op_union(res, {sd_sphere(p, eb_c, 0.110f), LAMP});
        // Vertical GLASS slit pupil on front of eyeball
        res = op_union(res, {sd_ellipsoid(p, {0.0f, 1.42f, eye_fz + 0.049f}, {0.015f, 0.072f, 0.012f}), GLASS});
    }

    // 4. SMALL HOOKED BEAK (0.10, CLAW) rooted directly in front_z below the eye
    const float beak_fz = front_z(0.0f, 1.24f);
    if (sd_sphere(p, {0.0f, 1.22f, beak_fz}, 0.18f) < res.dist + 0.05f) {
        const Vector3 b0(0.0f, 1.28f, beak_fz);
        const Vector3 b1(0.0f, 1.23f, beak_fz + 0.090f);
        const Vector3 b2(0.0f, 1.16f, beak_fz + 0.060f);
        float d_beak = smin(sd_round_cone(p, b0, b1, 0.048f, 0.028f),
                            sd_round_cone(p, b1, b2, 0.028f, 0.009f), 0.014f);
        res = op_smooth_union(res, {d_beak, CLAW}, 0.012f);
    }

    // 5. 10 BRANCHING SURFACE VEINS (HARD, r=0.012) spreading below & beside the eye on front_z
    if (sd_box(p, {0.0f, 1.32f, 0.34f}, {0.48f, 0.38f, 0.28f}, 0.0f) < res.dist + 0.04f) {
        static constexpr float VEIN_DIR[5][2] = {
            // dx, dy (mirrored for 10 total veins)
            {0.96f,  0.22f},
            {0.92f, -0.20f},
            {0.76f, -0.55f},
            {0.48f, -0.82f},
            {0.18f, -0.95f}
        };
        for (int v = 0; v < 5; ++v) {
            const float dx = VEIN_DIR[v][0];
            const float dy = VEIN_DIR[v][1];
            Vector3 prev(dx * 0.08f, 1.38f + dy * 0.06f, front_z(dx * 0.08f, 1.38f + dy * 0.06f) + 0.040f);
            for (int s = 1; s <= 6; ++s) {
                const float f = static_cast<float>(s) / 6.0f;
                const float dist = 0.10f + f * 0.36f;
                const float wig = 0.024f * std::sin(f * 6.28318f + static_cast<float>(v) * 1.3f);
                const float vx = clampf(dx * dist - dy * wig, 0.01f, 0.44f);
                const float vy = clampf(1.38f + dy * dist + dx * wig, 1.02f, 1.72f);
                const Vector3 cur(vx, vy, front_z(vx, vy) + 0.046f);
                res = op_smooth_union(res, {sd_round_cone(mp, prev, cur, 0.012f, 0.010f), HARD}, 0.008f);

                // Single branch off segment 3
                if (s == 3) {
                    const float bx = clampf(vx + (-dy * 0.08f + dx * 0.06f), 0.02f, 0.44f);
                    const float by = clampf(vy + ( dx * 0.08f + dy * 0.06f), 1.02f, 1.72f);
                    const Vector3 br(bx, by, front_z(bx, by) + 0.046f);
                    res = op_smooth_union(res, {sd_round_cone(mp, cur, br, 0.010f, 0.008f), HARD}, 0.008f);
                }
                prev = cur;
            }
        }
    }

    return res;
}

// 7 swaying tentacles per side (LeftLeg = p.x < 0, RightLeg = p.x > 0),
// rooted inside brain base at y=1.06 (0.04+ inside body), hanging to y=0.12 in soft S curves
static SculptSample sculpt_tentaculat_tentacles(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    if (sd_box(p, {0.26f, 0.58f, -0.14f}, {0.36f, 0.54f, 0.46f}, 0.0f) > 0.12f) {
        return {10.0f, DARKSKIN};
    }

    // {root_x, root_z, end_x, end_y, end_z, phase}
    static constexpr float TENTS[7][6] = {
        {0.05f,  0.14f, 0.16f, 0.14f, -0.06f, 0.2f},
        {0.12f,  0.10f, 0.30f, 0.16f, -0.12f, 1.1f},
        {0.18f,  0.02f, 0.42f, 0.20f, -0.22f, 2.0f},
        {0.16f, -0.08f, 0.38f, 0.14f, -0.34f, 2.9f},
        {0.10f, -0.14f, 0.26f, 0.12f, -0.44f, 3.8f},
        {0.04f, -0.16f, 0.12f, 0.18f, -0.48f, 4.7f},
        {0.09f,  0.00f, 0.22f, 0.24f, -0.26f, 5.5f}
    };

    float d = 10.0f;
    constexpr int SEGS = 7;
    for (int i = 0; i < 7; ++i) {
        const Vector3 r0(TENTS[i][0], 1.08f, TENTS[i][1]); // Rooted >= 0.06 inside brain
        const Vector3 r1(TENTS[i][2], TENTS[i][3], TENTS[i][4]);
        const float ph = TENTS[i][5];

        if (sd_capsule(p, r0, r1, 0.14f) > d + 0.05f) continue;

        Vector3 prev = r0;
        for (int s = 1; s <= SEGS; ++s) {
            const float t0 = static_cast<float>(s - 1) / static_cast<float>(SEGS);
            const float t1 = static_cast<float>(s) / static_cast<float>(SEGS);
            Vector3 cur = r0.lerp(r1, t1);
            // Soft S-curve trailing outward and backward
            cur.x += 0.055f * std::sin(t1 * 5.2f + ph) * t1;
            cur.z -= 0.065f * std::sin(t1 * 3.14159f);
            const float rad0 = mixf(0.040f, 0.012f, t0);
            const float rad1 = mixf(0.040f, 0.012f, t1);
            d = smin(d, sd_round_cone(p, prev, cur, rad0, rad1), 0.020f);
            prev = cur;
        }
    }
    return {d, DARKSKIN};
}

} // namespace

SculptSample sculpt_tentaculat(UnitPart part, const Vector3 &p) {
    switch (part) {
        case UnitPart::Torso:    return sculpt_tentaculat_torso(p);
        case UnitPart::LeftLeg:  return sculpt_tentaculat_tentacles(p, true);
        case UnitPart::RightLeg: return sculpt_tentaculat_tentacles(p, false);
        default:                 return {10.0f, SKIN};
    }
}

const UnitShape &shape_tentaculat() {
    static const UnitShape s = {
        2.35f,
        {0.0f, 1.0f, 0.0f}, {0.0f, 1.0f, 0.0f}, {0.0f, 1.0f, 0.0f},
        {0.08f, 1.02f, 0.0f}, {0.0f, 1.0f, 0.0f},
        {
            /* 0 Torso */        make_box({-0.68f, 0.88f, -0.64f}, { 0.68f, 2.42f, 0.64f}),
            /* 1 LeftArm */      empty_box(),
            /* 2 RightArm */     empty_box(),
            /* 3 LeftForearm */  empty_box(),
            /* 4 RightForearm */ empty_box(),
            /* 5 LeftLeg */      make_box({-0.56f, 0.06f, -0.58f}, { 0.04f, 1.14f, 0.24f}),
            /* 6 RightLeg */     make_box({-0.04f, 0.06f, -0.58f}, { 0.56f, 1.14f, 0.24f})
        },
        /* cloth */       {0.52f, 0.30f, 0.25f},
        /* hard */        {0.45f, 0.02f, 0.02f},
        /* rubber */      {0.06f, 0.24f, 0.20f},
        /* metal */       {0.35f, 0.38f, 0.40f},
        /* glass */       {0.01f, 0.02f, 0.02f},
        /* lamp */        {0.45f, 0.65f, 0.08f},
        /* skin */        {0.52f, 0.30f, 0.25f},
        /* skin_dark */   {0.26f, 0.12f, 0.11f},
        /* darkskin */    {0.06f, 0.24f, 0.20f},
        /* claw */        {0.72f, 0.68f, 0.45f},
        /* skin_scales */  0.0f
    };
    return s;
}

} // namespace tftd
