#include "mesh/unit_sculpt_more.h"
#include "mesh/sculpt_ops.h"

#include <algorithm>
#include <array>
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

// Planar logarithmic spiral nautilus shell in x=0 plane, centre (0, 1.45, -0.45),
// outer radius ~1.12, half-width 0.62 at opening (forward & down), ~1.6 turns,
// 26 rounded growth ribs (0.035 high), flame stripes (HARD vs CLAW).
static SculptSample sd_xarquid_shell(const Vector3 &p) {
    constexpr float TWO_PI = 6.2831853f;
    const float qz = p.z + 0.45f;
    const float qy = p.y - 1.45f;
    const float r = std::sqrt(qz * qz + qy * qy);
    float theta = std::atan2(-qy, qz); // 0 = forward, pi/2 = down: the whorl runs up over the back and in again below
    if (theta < 0.0f) theta += TWO_PI;

    // Logarithmic spiral: R(ang) = r0 * exp(growth * ang)
    constexpr float R0 = 0.1076f;
    constexpr float GROWTH = 0.16f;
    constexpr float MAX_ANG = 12.92f; // two turns, ends facing forward and slightly down

    // Nearest whorl index k from log(r / R0) / (GROWTH * 2*pi)
    const float raw_k = (r > 1e-4f) ? (std::log(r / R0) / (GROWTH * TWO_PI) - theta / TWO_PI) : 0.0f;
    const int k_base = static_cast<int>(std::floor(raw_k));

    float best_d = 10.0f;
    float best_ang = 0.0f;

    for (int dk = -1; dk <= 1; ++dk) {
        const float ang = theta + static_cast<float>(k_base + dk) * TWO_PI;
        if (ang < 0.3f || ang > MAX_ANG + 0.35f) continue;

        const float ang_c = clampf(ang, 0.3f, MAX_ANG);
        const float rc = R0 * std::exp(GROWTH * ang_c);
        // Elliptical tube cross-section: radial half-height ~0.46*rc, x half-width ~0.80*rc (0.62 at opening)
        const float rad_r = rc * 0.46f;
        const float rad_x = std::min(0.62f, rc * 0.80f);

        const float dr = (r - rc) / std::max(rad_r, 0.02f);
        const float dx = p.x / std::max(rad_x, 0.02f);
        float d_tube = (std::sqrt(dr * dr + dx * dx) - 1.0f) * std::min(rad_r, rad_x);

        // Trim cleanly at the forward/down opening (ang == MAX_ANG)
        if (ang > MAX_ANG) {
            d_tube = std::max(d_tube, (ang - MAX_ANG) * rc);
        }

        // 26 rounded growth ribs across the outer whorl (0.035 high)
        const float rib_w = clampf((ang_c - 5.5f) / 4.0f, 0.0f, 1.0f);
        d_tube -= 0.035f * (0.5f + 0.5f * std::cos(ang_c * 26.0f / 1.6f)) * rib_w;

        if (d_tube < best_d) {
            best_d = d_tube;
            best_ang = ang_c;
        }
    }

    // Irregular brown-purple flame stripes (HARD) on cream (CLAW) — material swap only
    const float flame = std::sin(best_ang * 14.0f + 1.8f * std::sin(std::abs(p.x) * 7.5f));
    const uint8_t mat = (flame > 0.10f) ? HARD : CLAW;
    return {best_d * 0.7f, mat};
}

// Deterministic table of 40 round pale spots on the Xarquid spade hood (u in [0.08..0.92], v in [-0.85..0.85])
struct HoodSpot { float u, v, r; };
static const std::array<HoodSpot, 40> &xarquid_hood_spots() {
    static const std::array<HoodSpot, 40> spots = []() {
        std::array<HoodSpot, 40> arr{};
        constexpr float GOLDEN = 2.39996323f;
        for (int i = 0; i < 40; ++i) {
            const float f = (static_cast<float>(i) + 0.5f) / 40.0f;
            const float a = static_cast<float>(i) * GOLDEN;
            const float rad = std::sqrt(f);
            arr[i] = {
                0.10f + 0.80f * (0.5f + 0.48f * rad * std::cos(a)),
                0.82f * rad * std::sin(a),
                mixf(0.014f, 0.030f, std::abs(std::sin(static_cast<float>(i) * 2.17f)))
            };
        }
        return arr;
    }();
    return spots;
}

static SculptSample sculpt_xarquid_torso(const Vector3 &p) {
    const Vector3 mp(std::abs(p.x), p.y, p.z);

    // 1. NAUTILUS SHELL (your corrected sd_xarquid_shell, opening at (0, 1.17, 0.35))
    SculptSample res = sd_xarquid_shell(p);

    // 2. SPADE / HORSESHOE-CRAB HOOD SHIELD:
    //    starts at upper lip (0, 1.95, 0.25) width 1.15, slopes forward & down to blunt point (0, 1.05, 1.35),
    //    0.10..0.16 thick, slightly domed, sharp pale CLAW rim (0.05), centre keel + 2 side ribs,
    //    back corners at (+-0.66, 1.62, 0.30) sticking out as points, ~40 flat CLAW spots
    if (sd_box(p, {0.0f, 1.48f, 0.78f}, {0.82f, 0.68f, 0.72f}, 0.0f) < res.dist + 0.12f) {
        const float u = clampf((p.z - 0.25f) / 1.10f, 0.0f, 1.0f); // 0 at rear lip, 1 at blunt nose
        // Half-width profile: 0.58 at u=0, widens slightly to 0.66 near back corners, tapers to 0.12 blunt point at u=1
        const float half_w = mixf(0.64f, 0.16f, std::pow(u, 2.2f)) + 0.08f * std::exp(-std::pow((u - 0.12f) / 0.14f, 2.0f));
        // Sloping hood spine y(u) with gentle transverse dome
        const float x_rel = mp.x / std::max(half_w, 0.05f);
        const float hood_y = mixf(1.95f, 1.05f, u) - 0.14f * std::min(1.2f, x_rel * x_rel);
        const float half_thick = mixf(0.080f, 0.052f, u);

        // 2D spade silhouette distance in (x, z)
        const float d_side = mp.x - half_w;
        const float d_ends = std::max(0.25f - p.z, p.z - 1.35f);
        const float d_plan = smax(d_side, d_ends, 0.06f);
        // Extrude to 0.10..0.16 thick curved slab
        float d_hood = smax(std::abs(p.y - hood_y) - half_thick, d_plan, 0.032f);

        // Pointed back corners at (+-0.66, 1.62, 0.30)
        d_hood = smin(d_hood, sd_round_cone(mp, {0.50f, 1.66f, 0.38f}, {0.68f, 1.60f, 0.26f}, 0.065f, 0.025f), 0.025f);

        // Raised centre keel + 2 fine side ribs on top of hood
        const float d_keel = sd_round_cone(p, {0.0f, 1.98f, 0.28f}, {0.0f, 1.10f, 1.32f}, 0.045f, 0.028f);
        const float d_rib  = sd_round_cone(mp, {0.22f, 1.92f, 0.34f}, {0.10f, 1.14f, 1.24f}, 0.028f, 0.020f);
        d_hood = smin(d_hood, std::min(d_keel, d_rib), 0.022f);

        // Material: pale CLAW rim (0.05 wide) around edge, ~40 flat CLAW spots on top, else green SKIN
        uint8_t hood_mat = SKIN;
        if (d_plan > -0.040f) {
            hood_mat = CLAW;
        } else if (d_hood < 0.03f && p.y >= hood_y) {
            const float v_norm = p.x / std::max(half_w, 0.05f);
            for (const auto &sp : xarquid_hood_spots()) {
                const float du = (u - sp.u) * 1.10f;
                const float dv = (v_norm - sp.v) * half_w;
                if (du * du + dv * dv < sp.r * sp.r) {
                    hood_mat = CLAW;
                    break;
                }
            }
        }
        res = op_smooth_union(res, {d_hood, hood_mat}, 0.035f);
    }

    // 3. SOFT WRINKLED HEAD (DARKSKIN) filling shell opening at (0, 1.17, 0.35) & reaching 0.15 into it,
    //    plus forward funnel and side-protruding red LAMP eyes with sd_ring (DARKSKIN) & GLASS horizontal slit
    if (sd_box(p, {0.0f, 1.20f, 0.56f}, {0.68f, 0.52f, 0.52f}, 0.0f) < res.dist + 0.10f) {
        float d_head = sd_ellipsoid(p, {0.0f, 1.18f, 0.48f}, {0.48f, 0.36f, 0.42f});
        // Reach 0.15 into shell opening (z ~ 0.20) so there is zero gap
        d_head = smin(d_head, sd_ellipsoid(p, {0.0f, 1.17f, 0.24f}, {0.46f, 0.35f, 0.26f}), 0.05f);
        d_head -= 0.012f * std::sin(p.y * 28.0f + p.z * 22.0f); // Wrinkles
        // Forward funnel below head
        float d_funnel = sd_round_cone(p, {0.0f, 1.00f, 0.56f}, {0.0f, 0.94f, 0.98f}, 0.16f, 0.11f);
        res = op_smooth_union(res, {smin(d_head, d_funnel, 0.04f), DARKSKIN}, 0.04f);
        res = op_subtract(res, sd_sphere(p, {0.0f, 0.94f, 0.99f}, 0.068f), HARD, 0.015f);

        // Eyes: eyeball r=0.14 at (+-0.46, 1.22, 0.72), LAMP red, sd_ring (DARKSKIN, R=0.13, r=0.035) around X,
        //       horizontal dark GLASS slit on outside
        const Vector3 eye_c(0.46f, 1.22f, 0.72f);
        const float d_ering = sd_ring(mp, eye_c - Vector3(0.03f, 0.0f, 0.0f), {1.0f, 0.0f, 0.0f}, 0.13f, 0.035f);
        res = op_smooth_union(res, {d_ering, DARKSKIN}, 0.015f);
        res = op_union(res, {sd_sphere(mp, eye_c, 0.14f), LAMP});
        res = op_union(res, {sd_ellipsoid(mp, eye_c + Vector3(0.132f, 0.0f, 0.01f), {0.024f, 0.026f, 0.098f}), GLASS});
    }

    return res;
}

// 10 varied tentacles per side (DARKSKIN) emerging as one thick mass from under the hood around (0, 1.00, 0.80),
// lengths 0.9..1.5, r=0.09..0.028, 2 bends each, fan spread x=0..1.3, z=0.8..1.75 (some creeping on floor y=0.06, some curling up).
static SculptSample sculpt_xarquid_tentacles(const Vector3 &p_in, bool is_left) {
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);
    if (sd_box(p, {0.65f, 0.65f, 1.24f}, {0.78f, 0.70f, 0.66f}, 0.0f) > 0.16f) {
        return {10.0f, DARKSKIN};
    }

    // Thick root mass under the hood so tentacles emerge as one organic bundle
    float d = sd_ellipsoid(p, {0.14f, 1.02f, 0.78f}, {0.26f, 0.20f, 0.22f});

    // {root_x, root_y, root_z, mid_x, mid_y, mid_z, tip_x, tip_y, tip_z}
    static constexpr float TENT[10][9] = {
        {0.05f, 1.04f, 0.82f,  0.14f, 0.42f, 1.32f,  0.10f, 0.07f, 1.72f}, // 0: floor creeper front
        {0.11f, 1.08f, 0.84f,  0.28f, 0.88f, 1.38f,  0.22f, 1.12f, 1.62f}, // 1: curled upward front
        {0.18f, 1.02f, 0.82f,  0.44f, 0.36f, 1.28f,  0.56f, 0.06f, 1.68f}, // 2: floor creeper
        {0.24f, 1.06f, 0.80f,  0.62f, 0.74f, 1.24f,  0.74f, 0.96f, 1.52f}, // 3: curled upward mid
        {0.28f, 0.98f, 0.78f,  0.76f, 0.30f, 1.18f,  0.96f, 0.07f, 1.54f}, // 4: floor creeper wide
        {0.32f, 1.02f, 0.74f,  0.88f, 0.66f, 1.08f,  1.18f, 0.84f, 1.32f}, // 5: reaching out & up
        {0.34f, 0.94f, 0.72f,  0.94f, 0.24f, 1.02f,  1.28f, 0.07f, 1.24f}, // 6: wide floor creeper
        {0.15f, 0.92f, 0.76f,  0.34f, 0.22f, 1.06f,  0.42f, 0.06f, 1.44f}, // 7: low inner creeper
        {0.22f, 0.94f, 0.82f,  0.54f, 0.52f, 1.36f,  0.46f, 0.68f, 1.70f}, // 8: S-bend forward
        {0.08f, 0.96f, 0.78f,  0.22f, 0.58f, 1.16f,  0.34f, 0.28f, 1.50f}  // 9: mid-low S-bend
    };

    constexpr int SEGS = 8;
    for (int i = 0; i < 10; ++i) {
        const Vector3 a(TENT[i][0], TENT[i][1], TENT[i][2]);
        const Vector3 b(TENT[i][3], TENT[i][4], TENT[i][5]);
        const Vector3 c(TENT[i][6], TENT[i][7], TENT[i][8]);

        // Conservative capsule bound for this tentacle
        if (std::min(sd_capsule(p, a, b, 0.22f), sd_capsule(p, b, c, 0.20f)) > d + 0.06f) continue;

        auto eval_pt = [&](float t) -> Vector3 {
            // Quadratic Bezier a->b->c plus secondary bend in perpendicular direction
            const float mt = 1.0f - t;
            Vector3 q = a * (mt * mt) + b * (2.0f * mt * t) + c * (t * t);
            const float sgn = (i % 2 == 0) ? 1.0f : -1.0f;
            q.x += sgn * 0.085f * std::sin(t * 6.28318f) * t;
            q.y = std::max(0.055f, q.y + 0.055f * std::sin(t * 4.712f + static_cast<float>(i)));
            return q;
        };

        Vector3 prev = a;
        for (int s = 1; s <= SEGS; ++s) {
            const float t0 = static_cast<float>(s - 1) / static_cast<float>(SEGS);
            const float t1 = static_cast<float>(s) / static_cast<float>(SEGS);
            const Vector3 cur = eval_pt(t1);
            const float r0 = mixf(0.090f, 0.028f, t0);
            const float r1 = mixf(0.090f, 0.028f, t1);
            d = smin(d, sd_round_cone(p, prev, cur, r0, r1), 0.022f);
            prev = cur;
        }
    }

    if (d < 0.06f) {
        d -= 0.008f * std::sin((p.y * 1.4f + p.z * 1.2f) * 38.0f);
    }
    return {d, DARKSKIN};
}

} // namespace

SculptSample sculpt_xarquid(UnitPart part, const Vector3 &p) {
    switch (part) {
        case UnitPart::Torso:    return sculpt_xarquid_torso(p);
        case UnitPart::LeftLeg:  return sculpt_xarquid_tentacles(p, true);
        case UnitPart::RightLeg: return sculpt_xarquid_tentacles(p, false);
        default:                 return {10.0f, SKIN};
    }
}

const UnitShape &shape_xarquid() {
    static const UnitShape s = {
        2.60f,
        {0.0f, 1.0f, 0.0f}, {0.0f, 1.0f, 0.0f}, {0.0f, 1.0f, 0.0f},
        {0.15f, 1.15f, 0.70f}, {0.0f, 1.30f, 1.20f},
        {
            /* 0 Torso */        make_box({-0.82f, 0.30f, -1.68f}, { 0.82f, 2.66f, 1.46f}),
            /* 1 LeftArm */      empty_box(),
            /* 2 RightArm */     empty_box(),
            /* 3 LeftForearm */  empty_box(),
            /* 4 RightForearm */ empty_box(),
            /* 5 LeftLeg */      make_box({-1.50f, -0.02f, 0.45f}, { 0.10f, 1.44f, 1.86f}),
            /* 6 RightLeg */     make_box({-0.10f, -0.02f, 0.45f}, { 1.50f, 1.44f, 1.86f})
        },
        /* cloth */       {0.30f, 0.10f, 0.14f},
        /* hard */        {0.30f, 0.10f, 0.14f},
        /* rubber */      {0.36f, 0.20f, 0.10f},
        /* metal */       {0.40f, 0.42f, 0.44f},
        /* glass */       {0.02f, 0.02f, 0.03f},
        /* lamp */        {0.90f, 0.08f, 0.04f},
        /* skin */        {0.10f, 0.30f, 0.07f},
        /* skin_dark */   {0.03f, 0.12f, 0.03f},
        /* darkskin */    {0.36f, 0.20f, 0.10f},
        /* claw */        {0.75f, 0.66f, 0.50f},
        /* skin_scales */  0.0f
    };
    return s;
}

} // namespace tftd
