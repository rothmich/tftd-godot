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

inline float cut_plane(float d, const Vector3 &p, const Vector3 &pt, const Vector3 &n_unit, float bevel) {
    return smax(d, (p - pt).dot(n_unit), bevel);
}

static SculptSample sculpt_coelacanth_torso(const Vector3 &p) {
    const Vector3 mp(std::abs(p.x), p.y, p.z);

    // 1. NARROWER YELLOW HULL (CLOTH) with rounded shoulders instead of flat plates
    float d_hull = sd_box(p, {0.0f, 0.74f, -0.05f}, {0.66f, 0.38f, 1.38f}, 0.16f);
    // Rounded upper shoulders & sloping front glacis
    d_hull = cut_plane(d_hull, p, {0.0f, 1.06f,  1.15f}, Vector3(0.0f, 0.72f,  0.69f), 0.10f);
    d_hull = cut_plane(d_hull, p, {0.0f, 1.04f, -1.30f}, Vector3(0.0f, 0.52f, -0.85f), 0.08f);
    if (p.y > 0.96f && mp.x < 0.68f) {
        const float seam = std::min(std::abs(p.z + 0.55f), std::abs(p.z - 0.55f));
        if (seam < 0.025f && std::abs(d_hull) < 0.025f) {
            d_hull += 0.016f * (1.0f - seam / 0.025f);
        }
    }

    // 2. MASSIVE YELLOW FRONT BUMPER BAR: x -1.40..1.40, y 0.38..0.80, z 1.35..1.75,
    //    cast-metal rounding 0.10, curving back at ends, round bay in the middle
    const float curve_z = 0.22f * std::pow(clampf((mp.x - 0.85f) / 0.55f, 0.0f, 1.0f), 2.0f);
    float d_bumper = sd_box(p, {0.0f, 0.59f, 1.55f - curve_z}, {0.72f, 0.21f, 0.20f}, 0.10f); // between the tracks
    // Round bay recessed into the middle of the bumper
    d_bumper = smax(d_bumper, -sd_cylinder_y(p, {0.0f, 0.59f, 1.82f}, 0.36f, 0.30f, 0.04f), 0.03f);

    SculptSample res{smin(d_hull, d_bumper, 0.03f), CLOTH};

    // 3. HEADLAMPS IN BUMPER: square rounded frames, dark recess, big white domed LAMP discs (r=0.15) at (+-0.95, 0.60, 1.74)
    if (sd_box(mp, {0.58f, 0.60f, 1.62f}, {0.24f, 0.22f, 0.26f}, 0.0f) < res.dist + 0.08f) {
        const Vector3 hl_c(0.58f, 0.60f, 1.74f); // in the bumper, not in the tracks
        // Dark recess cut into bumper face
        const float d_rec = sd_box(mp, hl_c - Vector3(0.0f, 0.0f, 0.05f), {0.120f, 0.110f, 0.09f}, 0.030f);
        res = op_subtract(res, d_rec, RUBBER, 0.012f);
        // Square rounded METAL frame around the recess (with real hole cut through)
        const float d_f_out = sd_box(mp, hl_c - Vector3(0.0f, 0.0f, 0.02f), {0.145f, 0.132f, 0.045f}, 0.040f);
        const float d_f_in  = sd_box(mp, hl_c, {0.114f, 0.104f, 0.12f}, 0.026f);
        res = op_union(res, {smax(d_f_out, -d_f_in, 0.010f), METAL});
        // Domed white LAMP disc sticking out of the recess (visible from front)
        const float d_lamp = sd_ellipsoid(mp, hl_c, {0.105f, 0.105f, 0.050f});
        res = op_union(res, {d_lamp, LAMP});
    }

    // 4. BIG ROUND BLACK OBSERVATION DOME (GLASS r=0.42 at (0, 0.98, 1.20))
    //    framed by thick METAL torus ring (sd_ring around Z, R=0.44, r=0.06, at z=1.32) + 10 bolts
    if (sd_sphere(p, {0.0f, 0.78f, 1.28f}, 0.62f) < res.dist + 0.08f) {
        const Vector3 obs_c(0.0f, 0.78f, 1.20f);
        res = op_union(res, {sd_sphere(p, obs_c, 0.42f), GLASS});
        const float d_oring = sd_ring(p, {0.0f, 0.78f, 1.32f}, {0.0f, 0.0f, 1.0f}, 0.44f, 0.060f);
        res = op_union(res, {d_oring, METAL});
        for (int b = 0; b < 10; ++b) {
            const float a = static_cast<float>(b) * (6.2831853f / 10.0f);
            res = op_union(res, {sd_sphere(p, {0.44f * std::cos(a), 0.78f + 0.44f * std::sin(a), 1.375f}, 0.025f), METAL});
        }
    }

    // 5. SHAPED METAL FENDERS with 9 broad diagonal ribs (0.09 wide, 0.04 deep), curved down at ends + SIDE SKIRTS
    if (sd_box(mp, {1.06f, 0.78f, 0.0f}, {0.40f, 0.42f, 1.72f}, 0.0f) < res.dist + 0.08f) {
        // Curved fender top & front/back drops
        const float end_drop = 0.28f * std::pow(clampf((std::abs(p.z) - 1.15f) / 0.48f, 0.0f, 1.0f), 2.0f);
        const float ez = std::max(0.0f, std::abs(p.z) - 1.18f);
        const float track_top = 0.44f + std::sqrt(std::max(0.0f, 0.425f * 0.425f - ez * ez));
        const float fy = std::max(0.96f - end_drop, track_top + 0.10f); // never down into the track
        float d_fend = sd_box(mp, {1.06f, fy, 0.0f}, {0.32f, 0.048f, 1.60f}, 0.032f);
        // 9 broad diagonal ribs across the top of the fender (~0.09 wide, ~0.04 deep)
        if (p.y > 0.88f && std::abs(p.z) < 1.35f) {
            const float diag = p.z + mp.x * 0.45f;
            const float rib = std::cos(diag * (9.0f * 3.14159265f / 1.35f));
            d_fend -= 0.020f * rib;
        }
        // Side skirt along outer edge with 3 recessed panels & bolts
        float d_skirt = sd_box(mp, {1.36f, 0.76f, 0.0f}, {0.038f, 0.17f, 1.24f}, 0.020f);
        for (int s = -1; s <= 1; ++s) {
            const float sz = static_cast<float>(s) * 0.80f;
            d_skirt = smax(d_skirt, -sd_box(mp, {1.40f, 0.76f, sz}, {0.028f, 0.11f, 0.30f}, 0.015f), 0.010f);
            res = op_union(res, {sd_sphere(mp, {1.39f, 0.87f, sz - 0.28f}, 0.022f), METAL});
            res = op_union(res, {sd_sphere(mp, {1.39f, 0.87f, sz + 0.28f}, 0.022f), METAL});
        }
        res = op_union(res, {smin(d_fend, d_skirt, 0.020f), METAL});
    }

    // 6. ENGINE DECK BEHIND: 6 ventilation slots, 2 exhaust pipes, bolts
    if (sd_box(p, {0.0f, 1.02f, -1.00f}, {0.72f, 0.30f, 0.62f}, 0.0f) < res.dist + 0.08f) {
        for (int v = 0; v < 6; ++v) {
            const float vz = -0.68f - v * 0.115f;
            res = op_subtract(res, sd_box(p, {0.0f, 1.12f, vz}, {0.38f, 0.04f, 0.028f}, 0.008f), HARD, 0.008f);
        }
        res = op_union(res, {sd_capsule(mp, {0.42f, 0.92f, -1.32f}, {0.42f, 0.82f, -1.54f}, 0.058f), METAL});
        for (int b = 0; b < 5; ++b) {
            const float bz = -1.24f + b * 0.44f;
            res = op_union(res, {sd_sphere(mp, {0.56f, 1.11f, bz}, 0.024f), METAL});
        }
    }

    // 7. TRACKS & WHEELS (unchanged)
    if (sd_box(mp, {1.08f, 0.46f, 0.0f}, {0.36f, 0.52f, 1.68f}, 0.0f) < res.dist + 0.08f) {
        const float qz = std::max(0.0f, std::abs(p.z) - 1.18f);
        const float qy = p.y - 0.44f;
        const float r_loop = std::sqrt(qz * qz + qy * qy);
        const float d_belt_rad = std::abs(r_loop - 0.37f) - 0.055f;
        const float d_belt_x = std::abs(mp.x - 1.075f) - 0.255f;
        float d_belt = smax(d_belt_rad, d_belt_x, 0.020f);

        const float perim = (p.z > 1.18f || p.z < -1.18f)
            ? (std::atan2(qy, (p.z > 0.0f ? qz : -qz)) * 0.37f)
            : (p.z);
        const float cleat = std::max(0.0f, std::cos(perim * 26.0f));
        if (r_loop > 0.35f) {
            d_belt -= 0.024f * cleat * cleat;
        }
        res = op_union(res, {smax(d_belt, -p.y, 0.015f), RUBBER});

        const float d_inner = smax(r_loop - 0.32f, std::abs(mp.x - 1.04f) - 0.16f, 0.02f);
        res = op_union(res, {d_inner, HARD});

        for (int w = 0; w < 5; ++w) {
            const float wz = -1.04f + w * 0.52f;
            const Vector3 wc(1.08f, 0.32f, wz);
            const float wr = std::sqrt((p.y - wc.y) * (p.y - wc.y) + (p.z - wc.z) * (p.z - wc.z));
            const float d_whl = smax(wr - 0.22f, std::abs(mp.x - wc.x) - 0.23f, 0.018f);
            const float d_hub = smax(wr - 0.09f, std::abs(mp.x - (wc.x + 0.06f)) - 0.22f, 0.015f);
            res = op_union(res, {std::min(d_whl, d_hub), METAL});
        }
        const float sr = std::sqrt((p.y - 0.48f) * (p.y - 0.48f) + (p.z - 1.24f) * (p.z - 1.24f));
        const float d_sproc = smax(sr - 0.24f, std::abs(mp.x - 1.08f) - 0.25f, 0.018f);
        res = op_union(res, {d_sproc, METAL});
    }

    return res;
}

// Turret (RightArm): turns around Y axis at shoulder = (0, 1.16, -0.10)
static SculptSample sculpt_coelacanth_turret(const Vector3 &p) {
    const Vector3 tc(0.0f, 1.32f, -0.10f);

    // Rounded flattened METAL dome: r=0.55, height 0.42
    float d_dome = sd_ellipsoid(p, tc, {0.55f, 0.30f, 0.58f});
    d_dome = smax(d_dome, 1.16f - p.y, 0.025f);
    // Turret ring base
    d_dome = smin(d_dome, sd_cylinder_y(p, {0.0f, 1.18f, -0.10f}, 0.52f, 0.055f, 0.015f), 0.02f);
    // Top hatch
    d_dome = std::min(d_dome, sd_cylinder_y(p, {-0.14f, 1.61f, -0.16f}, 0.18f, 0.032f, 0.012f));
    // Rear ammunition box
    d_dome = std::min(d_dome, sd_box(p, {0.0f, 1.38f, -0.72f}, {0.30f, 0.16f, 0.18f}, 0.025f));
    SculptSample res{d_dome, METAL};

    // Periscope (GLASS) in metal hood
    res = op_union(res, {sd_box(p, {0.20f, 1.63f, -0.02f}, {0.075f, 0.065f, 0.075f}, 0.015f), METAL});
    res = op_union(res, {sd_box(p, {0.20f, 1.63f,  0.04f}, {0.055f, 0.040f, 0.025f}, 0.008f), GLASS});

    // Gas cannon: mantlet, barrel along z at y=1.40 r=0.085 from z=0.40..1.45,
    // thick muzzle brake with 2 slots and a really hollow bore
    if (sd_box(p, {0.0f, 1.40f, 0.90f}, {0.28f, 0.24f, 0.72f}, 0.0f) < res.dist + 0.08f) {
        const float d_mant = sd_box(p, {0.0f, 1.40f, 0.42f}, {0.22f, 0.15f, 0.14f}, 0.035f);
        const float d_bar  = sd_capsule(p, {0.0f, 1.40f, 0.40f}, {0.0f, 1.40f, 1.44f}, 0.085f);
        const float d_mb   = sd_box(p, {0.0f, 1.40f, 1.38f}, {0.135f, 0.115f, 0.115f}, 0.025f);
        res = op_union(res, {std::min({d_mant, d_bar, d_mb}), METAL});

        // 2 side slots in muzzle brake + really hollow bore down the barrel
        res = op_subtract(res, sd_box(p, {0.0f, 1.40f, 1.34f}, {0.16f, 0.032f, 0.026f}, 0.008f), HARD, 0.006f);
        res = op_subtract(res, sd_box(p, {0.0f, 1.40f, 1.42f}, {0.16f, 0.032f, 0.026f}, 0.008f), HARD, 0.006f);
        const float d_bore = sd_capsule(p, {0.0f, 1.40f, 1.15f}, {0.0f, 1.40f, 1.56f}, 0.052f);
        res = op_subtract(res, d_bore, HARD, 0.008f);
    }

    return res;
}

} // namespace

SculptSample sculpt_coelacanth(UnitPart part, const Vector3 &p) {
    switch (part) {
        case UnitPart::Torso:    return sculpt_coelacanth_torso(p);
        case UnitPart::RightArm: return sculpt_coelacanth_turret(p);
        default:                 return {10.0f, METAL};
    }
}

const UnitShape &shape_coelacanth() {
    static const UnitShape s = {
        1.75f,
        {0.0f, 1.16f, -0.10f}, {0.0f, 1.40f, 0.40f}, {0.0f, 1.40f, 1.45f},
        {0.0f, 0.50f,  0.00f}, {0.0f, 1.40f, 1.50f},
        {
            /* 0 Torso */        make_box({-1.46f, -0.02f, -1.72f}, { 1.46f, 1.40f, 1.84f}),
            /* 1 LeftArm */      empty_box(),
            /* 2 RightArm */     make_box({-0.62f,  1.12f, -0.96f}, { 0.62f, 1.76f, 1.56f}),
            /* 3 LeftForearm */  empty_box(),
            /* 4 RightForearm */ empty_box(),
            /* 5 LeftLeg */      empty_box(),
            /* 6 RightLeg */     empty_box()
        },
        /* cloth */       {0.72f, 0.42f, 0.03f},
        /* hard */        {0.10f, 0.13f, 0.16f},
        /* rubber */      {0.035f, 0.04f, 0.045f},
        /* metal */       {0.22f, 0.27f, 0.32f},
        /* glass */       {0.01f, 0.03f, 0.05f},
        /* lamp */        {1.00f, 0.95f, 0.75f},
        /* skin */        {0.40f, 0.30f, 0.24f},
        /* skin_dark */   {0.25f, 0.18f, 0.14f},
        /* darkskin */    {0.04f, 0.05f, 0.06f},
        /* claw */        {0.78f, 0.76f, 0.65f},
        /* skin_scales */  0.0f
    };
    return s;
}

} // namespace tftd
