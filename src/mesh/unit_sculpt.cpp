#include "mesh/unit_sculpt.h"
#include "mesh/sculpt_ops.h"
#include "mesh/unit_sculpt_more.h"

namespace tftd {

namespace {

// ============================================================================
// AQUANAUT (2.75 m tall)
// ============================================================================

static SculptSample sculpt_aquanaut_torso(const Vector3 &p) {
    const Vector3 mp(std::abs(p.x), p.y, p.z); // Mirror-symmetric X

    // --- Helmet: hard sphere r=0.36 at (0, 2.40, 0), slightly taller than wide ---
    float d_helm = sd_ellipsoid(p, {0.0f, 2.40f, 0.0f}, {0.355f, 0.375f, 0.365f});
    // Raised centre ridge over the top
    const float d_ridge = sd_ellipsoid(p, {0.0f, 2.43f, -0.01f}, {0.045f, 0.395f, 0.385f});
    d_helm = smin(d_helm, std::max(d_ridge, 2.38f - p.y), 0.012f);
    // Panel seam groove running across crown (z = -0.02)
    const float d_seam = std::max(std::abs(p.z + 0.02f) - 0.006f, 2.28f - p.y);
    d_helm = std::max(d_helm, -std::max(d_seam, std::abs(d_helm) - 0.008f));
    SculptSample res{d_helm, HARD};

    // --- Front window 0.36 x 0.38 at y=2.45: glass sunk 0.02, in a raised frame with 8 bolts ---
    if (p.z > 0.0f) {
        const float shell = sd_ellipsoid(p, {0.0f, 2.40f, 0.0f}, {0.355f, 0.375f, 0.365f});
        const float pane = sd_rect2(p.x, p.y - 2.45f, 0.165f, 0.175f, 0.07f);
        res = op_subtract(res, std::max(pane, -(shell + 0.10f)), METAL);
        res = op_union(res, {std::max(shell + 0.022f, pane - 0.004f), GLASS});
        const float ring = std::abs(pane - 0.020f) - 0.020f;
        res = op_union(res, {sd_laid_on(shell, ring, 0.020f, 0.008f), METAL});
        static constexpr float BOLT[5][2] = {{0.0f, 0.195f}, {0.135f, 0.165f}, {0.185f, 0.0f}, {0.135f, -0.165f}, {0.0f, -0.195f}};
        for (const auto &b : BOLT) {
            const float spot = std::sqrt((mp.x - b[0]) * (mp.x - b[0]) + (p.y - 2.45f - b[1]) * (p.y - 2.45f - b[1])) - 0.011f;
            res = op_union(res, {sd_laid_on(shell, spot, 0.028f, 0.004f), METAL});
        }
    }
    // Ear plates with a grille
    {
        const float ear = std::sqrt((p.y - 2.38f) * (p.y - 2.38f) + (p.z + 0.02f) * (p.z + 0.02f)) - 0.095f;
        const float shell = sd_ellipsoid(p, {0.0f, 2.40f, 0.0f}, {0.355f, 0.375f, 0.365f});
        res = op_union(res, {sd_laid_on(shell, ear, 0.022f, 0.008f), METAL});
        const float slots = std::max(ear + 0.03f, std::abs(std::fmod(p.y + 10.0f, 0.028f) - 0.014f) - 0.005f);
        res = op_subtract(res, std::max(slots, -(shell - 0.010f)), RUBBER);
    }

    // --- Two round lamps r=0.045 in metal housings at (+-0.13, 2.25) ---
    const float d_housing = sd_capsule(mp, {0.15f, 2.215f, 0.26f}, {0.15f, 2.215f, 0.315f}, 0.054f);
    const float d_lamp = sd_sphere(mp, {0.15f, 2.215f, 0.332f}, 0.044f);
    res = op_union(res, {d_housing, METAL});
    res = op_union(res, {d_lamp, LAMP});

    // --- Breathing unit + two short hoses running back under the jaw ---
    res = op_union(res, {sd_box(p, {0.0f, 2.14f, 0.29f}, {0.08f, 0.05f, 0.06f}, 0.015f), METAL});
    for (int i = -1; i <= 1; ++i) {
        res = op_subtract(res, sd_box(p, {0.0f, 2.14f + i * 0.024f, 0.35f}, {0.055f, 0.006f, 0.02f}, 0.002f), RUBBER);
    }
    // Neck seal between helmet and collar
    res = op_union(res, {sd_cylinder_y(p, {0.0f, 2.05f, 0.0f}, 0.235f, 0.13f, 0.02f), RUBBER});
    const float d_hose = sd_capsule(mp, {0.075f, 2.14f, 0.30f}, {0.22f, 2.07f, 0.02f}, 0.028f);
    const float d_hose2 = sd_capsule(mp, {0.22f, 2.07f, 0.02f}, {0.18f, 1.98f, -0.24f}, 0.028f);
    // Ribbed like real breathing hoses
    res = op_union(res, {smin(d_hose, d_hose2, 0.02f) - 0.003f * std::sin((p.z - mp.x) * 260.0f), RUBBER});

    // --- Collar: metal ring r=0.27 at y=2.02 + rubber gasket below ---
    res = op_union(res, {sd_torus_y(p, {0.0f, 2.02f, 0.0f}, 0.27f, 0.036f), METAL});
    res = op_union(res, {sd_torus_y(p, {0.0f, 1.975f, 0.0f}, 0.265f, 0.026f), RUBBER});

    // --- Antenna on left side: x=-0.40, y=2.22..2.87, r=0.012 + base block + tip ---
    res = op_union(res, {sd_box(p, {-0.385f, 2.24f, -0.02f}, {0.035f, 0.055f, 0.045f}, 0.01f), METAL});
    res = op_union(res, {sd_capsule(p, {-0.40f, 2.22f, -0.02f}, {-0.40f, 2.87f, -0.02f}, 0.012f), METAL});
    res = op_union(res, {sd_sphere(p, {-0.40f, 2.87f, -0.02f}, 0.022f), METAL});

    // --- Torso: 0.75 wide x 0.57 deep at y=1.80 narrowing to 0.62 at waist y=1.47 ---
    float d_torso = sd_ellipsoid(p, {0.0f, 1.80f, 0.0f}, {0.365f, 0.31f, 0.265f});
    const float d_waist = sd_ellipsoid(p, {0.0f, 1.47f, 0.0f}, {0.31f, 0.22f, 0.23f});
    const float d_pelvis = sd_ellipsoid(p, {0.0f, 1.32f, 0.0f}, {0.30f, 0.18f, 0.22f});
    d_torso = smin(d_torso, d_waist, 0.05f);
    d_torso = smin(d_torso, d_pelvis, 0.04f);

    // Chest, shoulder blades and ribcage under the cloth: broad and flat
    d_torso = smin(d_torso, sd_ellipsoid(mp, {0.15f, 1.86f, 0.12f}, {0.18f, 0.12f, 0.125f}), 0.07f);
    d_torso = smin(d_torso, sd_ellipsoid(mp, {0.16f, 1.84f, -0.12f}, {0.17f, 0.15f, 0.12f}), 0.06f);
    // Collarbone and shoulder run into the arm
    d_torso = smin(d_torso, sd_round_cone(mp, {0.20f, 1.95f, -0.02f}, {0.46f, 2.00f, -0.05f}, 0.13f, 0.105f), 0.07f);
    // Creases, strongest at the waist
    const float d_under = d_torso - 0.004f;
    const float waist_fold = std::exp(-18.0f * (p.y - 1.60f) * (p.y - 1.60f));
    d_torso += 0.004f * creases(p, 17.0f) + 0.007f * waist_fold * std::sin(p.y * 75.0f + 2.0f * std::sin(mp.x * 9.0f));
    res = op_union(res, {d_torso, CLOTH});
    // Zip seam down the front
    res = op_union(res, {sd_laid_on(d_torso, p.z > 0.0f ? std::max(std::abs(p.x) - 0.012f, std::abs(p.y - 1.70f) - 0.23f) : 1.0f, 0.007f, 0.003f), RUBBER});

    // --- Shoulder harness laid on the suit ---
    const float strap_f = line2(mp.x, p.y, 0.19f, 2.04f, 0.15f, 1.44f) - 0.030f;
    const float strap_c = std::max(std::abs(p.y - 1.76f) - 0.024f, mp.x - 0.18f);
    res = op_union(res, {sd_laid_on(d_under, p.z > 0.0f ? std::min(strap_f, strap_c) : strap_f, 0.016f, 0.005f), RUBBER});
    // Buckles where the straps cross, and a chest instrument
    if (p.z > 0.0f) {
        res = op_union(res, {sd_laid_on(d_under, sd_rect2(mp.x - 0.168f, p.y - 1.76f, 0.040f, 0.034f, 0.008f), 0.030f, 0.006f), METAL});
        res = op_union(res, {sd_laid_on(d_torso, sd_rect2(p.x + 0.168f, p.y - 1.90f, 0.048f, 0.040f, 0.010f), 0.040f, 0.006f), HARD});
        res = op_union(res, {sd_laid_on(d_torso, sd_rect2(p.x + 0.168f, p.y - 1.90f, 0.030f, 0.024f, 0.004f), 0.043f, 0.002f), GLASS});
    }

    // --- Belt with buckle & pouches at y=1.46 ---
    const float d_belt = sd_laid_on(d_under, std::abs(p.y - 1.46f) - 0.042f, 0.018f, 0.006f);
    res = op_union(res, {d_belt, RUBBER});
    res = op_union(res, {sd_box(p, {0.0f, 1.46f, 0.255f}, {0.065f, 0.052f, 0.025f}, 0.008f), METAL});
    res = op_union(res, {sd_box(mp, {0.24f, 1.46f, 0.16f}, {0.065f, 0.075f, 0.055f}, 0.012f), HARD});
    res = op_union(res, {sd_box(mp, {0.32f, 1.46f, -0.02f}, {0.055f, 0.075f, 0.065f}, 0.012f), HARD});

    // --- Flat rebreather backpack with two small cylinders ---
    res = op_union(res, {sd_box(p, {0.0f, 1.78f, -0.31f}, {0.22f, 0.26f, 0.09f}, 0.025f), HARD});
    res = op_union(res, {sd_cylinder_y(mp, {0.11f, 1.74f, -0.40f}, 0.065f, 0.20f, 0.02f), METAL});
    res = op_union(res, {sd_cylinder_y(mp, {0.11f, 1.96f, -0.40f}, 0.026f, 0.035f, 0.006f), METAL});

    return res;
}

static SculptSample sculpt_aquanaut_arm(const Vector3 &p_in, bool is_left, bool forearm) {
    // Author right arm (+X), mirror X for left arm
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);

    const Vector3 sh(0.51f, 2.00f, -0.05f);
    const Vector3 el(0.70f, 1.60f, -0.02f);
    const Vector3 wr(0.72f, 1.25f,  0.10f);
    const Vector3 hd(0.62f, 1.12f,  0.14f);

    // Joint ball hidden inside shoulder + upper arm (diameter 0.22 -> r=0.11)
    float d_upper = sd_ellipsoid(p, sh + Vector3(0.01f, -0.02f, 0.0f), {0.135f, 0.15f, 0.135f});
    d_upper = smin(d_upper, sd_round_cone(p, sh, el, 0.118f, 0.100f), 0.05f);
    d_upper = smin(d_upper, sd_ellipsoid(p, (sh + el) * 0.5f + Vector3(0.0f, 0.02f, 0.05f), {0.085f, 0.13f, 0.085f}), 0.04f); // biceps
    const float elbow = std::exp(-60.0f * (p.y - 1.70f) * (p.y - 1.70f));
    d_upper += 0.0035f * creases(p, 24.0f) + 0.006f * elbow * std::sin(p.y * 110.0f + 3.0f * std::sin(p.z * 14.0f));
    // Cloth folds at the elbow
    d_upper = smin(d_upper, sd_torus_y(p, el + Vector3(0.0f, 0.05f, 0.0f), 0.095f, 0.022f), 0.015f);
    SculptSample res{d_upper, CLOTH};

    // Dark rubber cuff ring at the elbow
    const float d_cuff = sd_capsule(p, el + Vector3(0.0f, 0.02f, 0.0f), el - Vector3(0.0f, 0.03f, -0.01f), 0.114f);
    res = op_union(res, {d_cuff, RUBBER});
    if (!forearm) return res;
    res = {d_cuff, RUBBER};

    // Thick hard gauntlet with a raised outer plate, wrist ring and three rivets
    const Vector3 axis = (wr - el).normalized();
    const float along = (p - el).dot(axis);
    const float d_gaunt = std::max(sd_round_cone(p, el, wr, 0.108f, 0.092f), along - 0.375f);
    res = op_union(res, {d_gaunt, HARD});
    const float plate = std::max({std::abs(along - 0.19f) - 0.125f, std::abs(p.z - el.z - 0.12f * along / 0.37f) - 0.055f, el.x - p.x});
    res = op_union(res, {sd_laid_on(d_gaunt, plate, 0.018f, 0.008f), HARD});
    res = op_subtract(res, std::max(std::abs(along - 0.045f) - 0.004f, -(d_gaunt + 0.008f)), RUBBER);
    res = op_union(res, {sd_laid_on(d_gaunt, std::abs(along - 0.352f) - 0.020f, 0.012f, 0.006f), METAL});

    // Glove: palm, knuckles, four curled fingers and a thumb
    float d_glove = sd_ellipsoid(p, {0.695f, 1.165f, 0.125f}, {0.052f, 0.085f, 0.082f});
    for (int f = 0; f < 4; ++f) {
        const float fz = 0.060f + f * 0.043f;
        const float len = (f == 0 || f == 3) ? 0.85f : 1.0f;
        const Vector3 knuckle(0.705f, 1.115f, fz);
        const Vector3 mid(0.690f, 1.115f - 0.070f * len, fz + 0.005f);
        const Vector3 end(0.635f, 1.085f - 0.070f * len, fz + 0.010f);
        const Vector3 tip(0.615f, 1.120f - 0.070f * len, fz + 0.010f);
        float df = smin(sd_capsule(p, knuckle, mid, 0.022f), sd_capsule(p, mid, end, 0.020f), 0.006f);
        df = smin(df, sd_capsule(p, end, tip, 0.018f), 0.006f);
        d_glove = smin(d_glove, df, 0.010f);
        d_glove = smin(d_glove, sd_sphere(p, knuckle + Vector3(0.012f, 0.0f, 0.0f), 0.021f), 0.008f);
    }
    d_glove = smin(d_glove, sd_round_cone(p, {0.675f, 1.18f, 0.18f}, {0.635f, 1.11f, 0.215f}, 0.027f, 0.021f), 0.014f);
    res = op_union(res, {d_glove, RUBBER});

    return res;
}

static SculptSample sculpt_aquanaut_leg(const Vector3 &p_in, bool is_left) {
    // Author right leg (+X), mirror X for left leg
    const Vector3 p(is_left ? -p_in.x : p_in.x, p_in.y, p_in.z);

    const Vector3 hip(0.20f, 1.40f, 0.00f);
    const Vector3 knee(0.36f, 0.78f, 0.04f);
    const Vector3 ankle(0.44f, 0.30f, -0.02f);
    const Vector3 toe(0.60f, 0.04f, 0.28f);

    // Hip joint ball + thigh (diameter 0.36 -> r=0.18) + calf (diameter 0.24 -> r=0.12)
    float d_leg = sd_sphere(p, hip, 0.175f);
    d_leg = smin(d_leg, sd_round_cone(p, hip, knee, 0.18f, 0.135f), 0.03f);
    d_leg = smin(d_leg, sd_round_cone(p, knee, ankle, 0.13f, 0.108f), 0.025f);
    d_leg = smin(d_leg, sd_ellipsoid(p, {0.385f, 0.62f, -0.045f}, {0.105f, 0.17f, 0.10f}), 0.04f); // calf
    d_leg = smin(d_leg, sd_ellipsoid(p, {0.28f, 1.12f, 0.05f}, {0.15f, 0.22f, 0.14f}), 0.05f);      // thigh
    const float d_shin = d_leg - 0.005f;
    const float bend = std::exp(-45.0f * (p.y - 0.72f) * (p.y - 0.72f)) + std::exp(-70.0f * (p.y - 0.46f) * (p.y - 0.46f));
    d_leg += 0.004f * creases(p, 18.0f) + 0.007f * bend * std::sin(p.y * 85.0f + 2.5f * std::sin(p.x * 11.0f + p.z * 8.0f));
    SculptSample res{d_leg, CLOTH};
    // Seam down the outside and a thigh pocket
    res = op_union(res, {sd_laid_on(d_leg, sd_rect2(p.y - 1.06f, p.z, 0.085f, 0.075f, 0.02f) + (p.x < 0.30f ? 1.0f : 0.0f), 0.022f, 0.010f), CLOTH});

    // Knee pad plate
    if (p.z > knee.z) {
        const float pad = sd_rect2(p.x - knee.x, p.y - knee.y, 0.092f, 0.115f, 0.045f);
        res = op_union(res, {sd_laid_on(d_shin, pad, 0.028f, 0.010f), HARD});
        res = op_union(res, {sd_laid_on(d_shin, pad + 0.030f, 0.040f, 0.008f), HARD});
        res = op_union(res, {sd_laid_on(d_shin, std::abs(p.y - knee.y) - 0.014f, 0.012f, 0.005f), RUBBER});
    }

    // Rubber boot from y=0.40 down: shaft, top rim, straps, foot, grooved 0.04 sole
    float d_boot = sd_round_cone(p, {0.425f, 0.39f, -0.01f}, {0.44f, 0.08f, -0.02f}, 0.132f, 0.125f);
    const float d_foot = sd_round_cone(p, {0.44f, 0.10f, -0.04f}, {0.57f, 0.08f, 0.22f}, 0.11f, 0.085f);
    d_boot = smin(d_boot, d_foot, 0.025f);
    // Flatten bottom of boot above y=0
    d_boot = std::max(d_boot, -p.y);
    // Top rim & ankle straps
    const float d_rim = sd_torus_y(p, {0.425f, 0.395f, -0.01f}, 0.128f, 0.018f);
    const float d_strap1 = sd_torus_y(p, {0.435f, 0.26f, -0.015f}, 0.126f, 0.015f);
    const float d_strap2 = sd_torus_y(p, {0.44f, 0.17f, -0.015f}, 0.125f, 0.015f);
    d_boot = std::min({d_boot, d_rim, d_strap1, d_strap2});

    // Grooved 0.04 m sole
    float d_sole = sd_round_cone(p, {0.44f, 0.02f, -0.05f}, {0.59f, 0.02f, 0.25f}, 0.118f, 0.095f);
    d_sole = std::max({d_sole, -p.y, p.y - 0.04f});
    // Tread grooves on underside
    if (p.y < 0.018f) {
        const float groove = std::sin(p.z * 95.0f);
        if (groove > 0.35f) d_sole += 0.008f;
    }
    res = op_union(res, {std::min(d_boot, d_sole), RUBBER});

    return res;
}

// ============================================================================
// WEAPONS: grip at the origin, z toward the muzzle, about 0.024 m per pixel of the inventory picture
// ============================================================================

// Cylinder along z.
inline float sd_cylinder_z(const Vector3 &p, float y, float z0, float z1, float r, float bevel) {
    return sd_cylinder_y({p.x, p.z, p.y}, {0.0f, 0.5f * (z0 + z1), y}, r, 0.5f * (z1 - z0), bevel);
}

static SculptSample sculpt_gauss_rifle(const Vector3 &p) {
    const Vector3 mp(std::abs(p.x), p.y, p.z);
    // Barrel block with a sunken side panel
    float d_block = sd_box(p, {0.0f, 0.175f, 0.42f}, {0.058f, 0.112f, 0.26f}, 0.016f);
    SculptSample res{d_block, HARD};
    res = op_subtract(res, sd_box(mp, {0.062f, 0.145f, 0.49f}, {0.012f, 0.070f, 0.150f}, 0.006f), METAL);
    // Two glowing coil slots per side, with rings
    for (int i = 0; i < 2; ++i) {
        const float y = i ? 0.105f : 0.185f;
        res = op_subtract(res, sd_box(mp, {0.055f, y, 0.49f}, {0.034f, 0.020f, 0.130f}, 0.008f), RUBBER);
        res = op_union(res, {sd_capsule(mp, {0.030f, y, 0.365f}, {0.030f, y, 0.615f}, 0.011f), LAMP});
        const float zc = clampf(std::round((p.z - 0.49f) / 0.032f), -3.0f, 3.0f) * 0.032f + 0.49f;
        const float ring = std::sqrt((mp.x - 0.030f) * (mp.x - 0.030f) + (p.y - y) * (p.y - y)) - 0.0145f;
        res = op_union(res, {std::max(std::abs(ring) - 0.0035f, std::abs(p.z - zc) - 0.006f), METAL});
    }
    // Vents behind the panel
    for (int i = 0; i < 3; ++i) {
        res = op_subtract(res, sd_box(mp, {0.060f, 0.215f, 0.285f - i * 0.034f}, {0.012f, 0.030f, 0.009f}, 0.004f), RUBBER);
    }
    // Top rail with notches, and sights
    float d_rail = sd_box(p, {0.0f, 0.300f, 0.36f}, {0.020f, 0.018f, 0.30f}, 0.004f);
    const float nz = p.z - std::round(p.z / 0.034f) * 0.034f;
    if (p.z > 0.10f && p.z < 0.62f) d_rail = std::max(d_rail, -sd_box({p.x, p.y, nz}, {0.0f, 0.322f, 0.0f}, {0.05f, 0.012f, 0.008f}, 0.001f));
    res = op_union(res, {d_rail, METAL});
    res = op_union(res, {sd_box(p, {0.0f, 0.335f, 0.64f}, {0.006f, 0.022f, 0.012f}, 0.003f), METAL});
    // Muzzle plate with bolts and twin bores
    res = op_union(res, {sd_box(p, {0.0f, 0.155f, 0.715f}, {0.070f, 0.152f, 0.036f}, 0.010f), METAL});
    for (int i = 0; i < 2; ++i) {
        const float y = i ? 0.105f : 0.185f;
        res = op_union(res, {sd_cylinder_z(p, y, 0.70f, 0.772f, 0.036f, 0.006f), METAL});
        res = op_subtract(res, sd_cylinder_z(p, y, 0.66f, 0.90f, 0.021f, 0.002f), RUBBER);
        res = op_union(res, {sd_cylinder_z(p, y, 0.64f, 0.715f, 0.020f, 0.002f), LAMP});
        const float by = i ? 0.028f : 0.282f;
        res = op_union(res, {sd_sphere(mp, {0.048f, by, 0.750f}, 0.010f), RUBBER});
    }
    // Ribbed cooling fore-end below
    res = op_union(res, {sd_box(p, {0.0f, 0.045f, 0.475f}, {0.034f, 0.042f, 0.155f}, 0.012f), RUBBER});
    const float fz = clampf(std::round((p.z - 0.475f) / 0.030f), -4.0f, 4.0f) * 0.030f + 0.475f;
    res = op_union(res, {sd_box({p.x, p.y, p.z - fz}, {0.0f, 0.032f, 0.0f}, {0.050f, 0.048f, 0.0085f}, 0.004f), HARD});
    // Receiver, power cell in its cradle, sloping tail
    res = op_smooth_union(res, {sd_box(p, {0.0f, 0.135f, 0.06f}, {0.046f, 0.070f, 0.16f}, 0.014f), HARD}, 0.010f);
    res = op_union(res, {sd_box(p, {0.0f, 0.215f, 0.015f}, {0.040f, 0.026f, 0.125f}, 0.010f), RUBBER});
    res = op_union(res, {sd_capsule(p, {0.0f, 0.236f, -0.085f}, {0.0f, 0.236f, 0.110f}, 0.030f), GLASS});
    for (int i = -1; i <= 1; ++i) {
        res = op_union(res, {sd_cylinder_z(p, 0.236f, 0.0125f + i * 0.085f - 0.008f, 0.0125f + i * 0.085f + 0.008f, 0.037f, 0.004f), METAL});
    }
    const float d_tail = sd_round_cone(p, {0.0f, 0.140f, -0.08f}, {0.0f, 0.185f, -0.30f}, 0.052f, 0.034f);
    res = op_smooth_union(res, {std::max(d_tail, std::abs(p.x) - 0.036f), HARD}, 0.012f);
    res = op_subtract(res, sd_capsule(mp, {-0.1f, 0.185f, -0.295f}, {0.1f, 0.185f, -0.295f}, 0.012f), RUBBER);
    res = op_union(res, {sd_box(p, {0.0f, 0.172f, -0.335f}, {0.034f, 0.066f, 0.016f}, 0.008f), RUBBER});
    // Grip with finger grooves, trigger and guard
    const Vector3 g(p.x, p.y, p.z + 0.30f * (p.y - 0.02f) * -1.0f);
    float d_grip = sd_box(g, {0.0f, -0.005f, 0.0f}, {0.030f, 0.105f, 0.042f}, 0.020f) * 0.95f;
    if (g.z > 0.0f) d_grip += 0.004f * std::cos((p.y + 0.01f) * 150.0f);
    res = op_union(res, {d_grip, RUBBER});
    const float gy = p.y - 0.030f, gz = p.z - 0.095f;
    const float guard = std::abs(std::max(std::abs(gy) - 0.030f, std::abs(gz) - 0.045f) - 0.006f) - 0.006f;
    res = op_union(res, {std::max(guard, std::abs(p.x) - 0.012f), METAL});
    res = op_union(res, {sd_capsule(p, {0.0f, 0.062f, 0.075f}, {0.0f, 0.020f, 0.088f}, 0.007f), METAL});
    return res;
}

static SculptSample sculpt_sonic_blasta(const Vector3 &p) {
    const Vector3 mp(std::abs(p.x), p.y, p.z);
    constexpr float AY = 0.095f; // axis of the domes
    const float r = std::sqrt(p.x * p.x + (p.y - AY) * (p.y - AY));
    auto ring = [&](float z, float R, float t) {
        const float q = r - R;
        return std::sqrt(q * q + (p.z - z) * (p.z - z)) - t;
    };
    // Resonator bells, front to back
    float d_bell = sd_cylinder_z(p, AY, 0.715f, 0.840f, 0.165f, 0.045f);
    d_bell = std::min(d_bell, std::max(sd_ellipsoid(p, {0.0f, AY, 0.700f}, {0.158f, 0.158f, 0.135f}), p.z - 0.705f));
    d_bell = std::min(d_bell, sd_ellipsoid(p, {0.0f, AY, 0.500f}, {0.130f, 0.130f, 0.052f}));
    d_bell = std::min(d_bell, sd_ellipsoid(p, {0.0f, AY, 0.325f}, {0.155f, 0.155f, 0.130f}));
    SculptSample res{d_bell, HARD};
    // Horn in the front bell, with the emitter
    res = op_subtract(res, sd_ellipsoid(p, {0.0f, AY, 0.860f}, {0.125f, 0.125f, 0.085f}), DARKSKIN, 0.006f);
    res = op_union(res, {sd_round_cone(p, {0.0f, AY, 0.770f}, {0.0f, AY, 0.890f}, 0.045f, 0.014f), CLAW});
    res = op_union(res, {sd_sphere(p, {0.0f, AY, 0.905f}, 0.022f), LAMP});
    // Grooves around the big bells
    res = op_subtract(res, ring(0.325f, 0.158f, 0.010f), DARKSKIN);
    res = op_subtract(res, ring(0.780f, 0.168f, 0.008f), DARKSKIN);
    // Brass rings
    res = op_union(res, {std::min({ring(0.838f, 0.135f, 0.015f), ring(0.708f, 0.158f, 0.014f), ring(0.565f, 0.075f, 0.020f),
        ring(0.452f, 0.095f, 0.017f), ring(0.205f, 0.085f, 0.018f)}), CLAW});
    // Core tube and neck
    res = op_union(res, {sd_cylinder_z(p, AY, 0.10f, 0.70f, 0.060f, 0.010f), METAL});
    // Brass tuning rods bridging the bells on top
    const float rods = std::min({
        sd_capsule(mp, {0.030f, AY + 0.150f, 0.700f}, {0.030f, AY + 0.168f, 0.455f}, 0.009f),
        sd_capsule(mp, {0.030f, AY + 0.168f, 0.455f}, {0.020f, AY + 0.090f, 0.452f}, 0.009f),
        sd_capsule(mp, {0.030f, AY + 0.115f, 0.225f}, {0.030f, AY + 0.130f, 0.075f}, 0.009f),
        sd_capsule(mp, {0.030f, AY + 0.130f, 0.075f}, {0.020f, AY + 0.050f, 0.030f}, 0.009f)});
    res = op_union(res, {rods, CLAW});
    // Organic grey handle flowing from the neck, with ribs and two lights
    float d_h = sd_round_cone(p, {0.0f, AY, 0.16f}, {0.0f, 0.085f, 0.00f}, 0.072f, 0.056f);
    d_h = smin(d_h, sd_round_cone(p, {0.0f, 0.075f, 0.01f}, {0.0f, -0.085f, -0.055f}, 0.048f, 0.036f), 0.03f);
    d_h = smin(d_h, sd_round_cone(p, {0.0f, 0.095f, 0.00f}, {0.0f, 0.115f, -0.11f}, 0.045f, 0.026f), 0.03f);
    if (p.y < 0.05f) d_h += 0.0045f * std::cos(p.y * 170.0f + p.z * 60.0f);
    res = op_union(res, {d_h, METAL});
    res = op_union(res, {sd_sphere(mp, {0.044f, 0.105f, -0.015f}, 0.013f), LAMP});
    res = op_union(res, {sd_sphere(mp, {0.038f, 0.110f, -0.052f}, 0.010f), LAMP});
    res = op_union(res, {sd_capsule(p, {0.0f, 0.040f, 0.070f}, {0.0f, 0.000f, 0.060f}, 0.009f), CLAW});
    return res;
}

} // namespace

const UnitShape *shape_of(UnitKind kind) {
    switch (kind) {
        case UnitKind::AquaPlastic: return &shape_aquaplastic();
        case UnitKind::IonArmour: return &shape_ionarmour();
        case UnitKind::Aquatoid: return &shape_aquatoid();
        case UnitKind::Gillman: return &shape_gillman();
        case UnitKind::Lobsterman: return &shape_lobsterman();
        case UnitKind::Tasoth: return &shape_tasoth();
        case UnitKind::Calcinite: return &shape_calcinite();
        case UnitKind::DeepOne: return &shape_deepone();
        case UnitKind::Tentaculat: return &shape_tentaculat();
        case UnitKind::BioDrone: return &shape_biodrone();
        case UnitKind::Hallucinoid: return &shape_hallucinoid();
        case UnitKind::Coelacanth: return &shape_coelacanth();
        case UnitKind::Zombie: return &shape_zombie();
        case UnitKind::Sailor: return &shape_sailor();
        case UnitKind::Civilian: return &shape_civilian();
        case UnitKind::Passenger: return &shape_passenger();
        case UnitKind::Tourist: return &shape_tourist();
        case UnitKind::Scientist: return &shape_scientist();
        case UnitKind::ScientistF: return &shape_scientist_f();
        case UnitKind::Xarquid: return &shape_xarquid();
        case UnitKind::Triscene: return &shape_triscene();
        default: return nullptr;
    }
}

// UnitShape::bounds lists the forearms before the legs.
static int bounds_index_of(UnitPart part) {
    switch (part) {
        case UnitPart::LeftForearm:  return 3;
        case UnitPart::RightForearm: return 4;
        case UnitPart::LeftLeg:      return 5;
        case UnitPart::RightLeg:     return 6;
        default:                     return static_cast<int>(part);
    }
}

SculptSample sculpt(UnitKind kind, UnitPart part, const Vector3 &p) {
    switch (kind) {
        case UnitKind::AquaPlastic: return sculpt_aquaplastic(part, p);
        case UnitKind::IonArmour: return sculpt_ionarmour(part, p);
        case UnitKind::Aquatoid: return sculpt_aquatoid(part, p);
        case UnitKind::Gillman: return sculpt_gillman(part, p);
        case UnitKind::Lobsterman: return sculpt_lobsterman(part, p);
        case UnitKind::Tasoth: return sculpt_tasoth(part, p);
        case UnitKind::Calcinite: return sculpt_calcinite(part, p);
        case UnitKind::DeepOne: return sculpt_deepone(part, p);
        case UnitKind::Tentaculat: return sculpt_tentaculat(part, p);
        case UnitKind::BioDrone: return sculpt_biodrone(part, p);
        case UnitKind::Hallucinoid: return sculpt_hallucinoid(part, p);
        case UnitKind::Coelacanth: return sculpt_coelacanth(part, p);
        case UnitKind::Zombie: return sculpt_zombie(part, p);
        case UnitKind::Sailor: return sculpt_sailor(part, p);
        case UnitKind::Civilian: return sculpt_civilian(part, p);
        case UnitKind::Passenger:
        case UnitKind::Tourist:
        case UnitKind::Scientist:
        case UnitKind::ScientistF: return {10.0f, SKIN}; // a ready-made body, nothing is sculpted
        case UnitKind::Xarquid: return sculpt_xarquid(part, p);
        case UnitKind::Triscene: return sculpt_triscene(part, p);
        default: break;
    }
    if (kind == UnitKind::GaussRifle) return sculpt_gauss_rifle(p);
    if (kind == UnitKind::SonicBlasta) return sculpt_sonic_blasta(p);
    if (kind == UnitKind::Aquanaut) {
        switch (part) {
            case UnitPart::Torso:    return sculpt_aquanaut_torso(p);
            case UnitPart::LeftArm:  return sculpt_aquanaut_arm(p, true, false);
            case UnitPart::RightArm: return sculpt_aquanaut_arm(p, false, false);
            case UnitPart::LeftLeg:  return sculpt_aquanaut_leg(p, true);
            case UnitPart::RightLeg: return sculpt_aquanaut_leg(p, false);
            case UnitPart::LeftForearm:  return sculpt_aquanaut_arm(p, true, true);
            case UnitPart::RightForearm: return sculpt_aquanaut_arm(p, false, true);
        }
    }
    return {10.0f, CLOTH};
}

Vector3 sculpt_pivot(UnitKind kind, UnitPart part) {
    if (const UnitShape *sh = shape_of(kind)) {
        const Vector3 mirror(-1.0f, 1.0f, 1.0f);
        switch (part) {
            case UnitPart::Torso:        return Vector3(0.0f, sh->hip.y, 0.0f);
            case UnitPart::LeftArm:      return sh->shoulder * mirror;
            case UnitPart::RightArm:     return sh->shoulder;
            case UnitPart::LeftForearm:  return sh->elbow * mirror;
            case UnitPart::RightForearm: return sh->elbow;
            case UnitPart::LeftLeg:      return sh->hip * mirror;
            case UnitPart::RightLeg:     return sh->hip;
        }
    }
    if (kind == UnitKind::GaussRifle || kind == UnitKind::SonicBlasta) return Vector3();
    if (kind == UnitKind::Aquanaut) {
        switch (part) {
            case UnitPart::Torso:    return { 0.00f, 1.40f,  0.00f};
            case UnitPart::LeftArm:  return {-0.51f, 2.00f, -0.05f};
            case UnitPart::RightArm: return { 0.51f, 2.00f, -0.05f};
            case UnitPart::LeftLeg:  return {-0.20f, 1.40f,  0.00f};
            case UnitPart::RightLeg: return { 0.20f, 1.40f,  0.00f};
            case UnitPart::LeftForearm:  return {-0.70f, 1.60f, -0.02f};
            case UnitPart::RightForearm: return { 0.70f, 1.60f, -0.02f};
        }
    }
    return Vector3();
}

AABB sculpt_bounds(UnitKind kind, UnitPart part) {
    if (const UnitShape *sh = shape_of(kind)) return sh->bounds[bounds_index_of(part)];
    auto make_aabb = [](const Vector3 &mn, const Vector3 &mx) {
        return AABB(mn, mx - mn);
    };
    if (kind == UnitKind::GaussRifle) return make_aabb({-0.09f, -0.14f, -0.37f}, {0.09f, 0.37f, 0.79f});
    if (kind == UnitKind::SonicBlasta) return make_aabb({-0.19f, -0.14f, -0.16f}, {0.19f, 0.29f, 0.94f});
    if (kind == UnitKind::Aquanaut) {
        switch (part) {
            case UnitPart::Torso:    return make_aabb({-0.58f, 1.12f, -0.52f}, { 0.58f, 2.94f, 0.46f});
            case UnitPart::LeftArm:  return make_aabb({-0.90f, 0.94f, -0.24f}, {-0.34f, 2.20f, 0.30f});
            case UnitPart::RightArm: return make_aabb({ 0.34f, 0.94f, -0.24f}, { 0.90f, 2.20f, 0.30f});
            case UnitPart::LeftLeg:  return make_aabb({-0.74f, -0.04f, -0.22f}, {-0.02f, 1.62f, 0.40f});
            case UnitPart::RightLeg: return make_aabb({ 0.02f, -0.04f, -0.22f}, { 0.74f, 1.62f, 0.40f});
            case UnitPart::LeftForearm:  return make_aabb({-0.90f, 0.94f, -0.24f}, {-0.50f, 1.76f, 0.30f});
            case UnitPart::RightForearm: return make_aabb({ 0.50f, 0.94f, -0.24f}, { 0.90f, 1.76f, 0.30f});
        }
    }
    return AABB();
}

} // namespace tftd
