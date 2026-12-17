#include "mesh/human_body.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <vector>

#include <godot_cpp/classes/file_access.hpp>
#include <godot_cpp/classes/mesh.hpp>
#include <godot_cpp/variant/array.hpp>
#include <godot_cpp/variant/color.hpp>
#include <godot_cpp/variant/dictionary.hpp>
#include <godot_cpp/variant/packed_byte_array.hpp>
#include <godot_cpp/variant/packed_color_array.hpp>
#include <godot_cpp/variant/packed_float32_array.hpp>
#include <godot_cpp/variant/packed_int32_array.hpp>
#include <godot_cpp/variant/packed_vector3_array.hpp>
#include <godot_cpp/variant/transform3d.hpp>
#include <godot_cpp/variant/typed_array.hpp>
#include <godot_cpp/variant/utility_functions.hpp>

using namespace godot;

namespace tftd {

namespace {

// Written by tools/blender/export_body.py: 'THB3', u32 vertices, u32 triangles, u32 styles; per vertex, for each style,
// 9 f32 position, normal and rest position (sculpt space) and 8 u8 material shares (cloth, hard, rubber, metal, glass,
// lamp, skin, darkskin; claw the remainder); then u8 part (0 skin, 1 eye, 2 tooth, 3 hair, 4 cap or glasses), 4 u8 bones, 4 u8 weights;
// then u32 indices.
constexpr int MAX_STYLES = 3;
constexpr int STYLE_BYTES = 36 + 8;

struct BodyData {
    std::vector<Vector3> pos[MAX_STYLES], nrm[MAX_STYLES], rest[MAX_STYLES];
    std::vector<uint8_t> part;
    std::vector<std::array<uint8_t, 8>> shares[MAX_STYLES];
    std::vector<std::array<uint8_t, 4>> bones, weights;
    std::vector<int32_t> idx;
    int styles = 0;
    bool tried = false;
};

// file: 0 the men and the zombie, 1 the woman, 2 the tourist
const BodyData &body_data(bool fine, int file) {
    static const char *NAMES[3] = {"human_body_", "human_woman_", "human_tourist_"};
    static BodyData bodies[6];
    BodyData &b = bodies[(fine ? 1 : 0) + file * 2];
    if (b.tried) return b;
    b.tried = true;
    const String path = String("res://meshes/") + NAMES[file] + (fine ? "near.bin" : "far.bin");
    const PackedByteArray raw = FileAccess::get_file_as_bytes(path);
    const uint8_t *d = raw.ptr();
    const int64_t n = raw.size();
    uint32_t nv = 0, nt = 0, ns = 0;
    if (n >= 16 && std::memcmp(d, "THB3", 4) == 0) {
        std::memcpy(&nv, d + 4, 4);
        std::memcpy(&nt, d + 8, 4);
        std::memcpy(&ns, d + 12, 4);
    }
    const int64_t vertex_bytes = int64_t(ns) * STYLE_BYTES + 9;
    if (nv == 0 || ns == 0 || ns > MAX_STYLES || n < 16 + int64_t(nv) * vertex_bytes + int64_t(nt) * 12) {
        UtilityFunctions::push_warning("Human body mesh missing or damaged: ", path);
        return b;
    }
    b.styles = static_cast<int>(ns);
    const uint8_t *q = d + 16;
    for (uint32_t i = 0; i < nv; ++i, q += vertex_bytes) {
        for (int s = 0; s < b.styles; ++s) {
            float f[9];
            std::memcpy(f, q + s * STYLE_BYTES, sizeof(f));
            b.pos[s].emplace_back(f[0], f[1], f[2]);
            b.nrm[s].emplace_back(f[3], f[4], f[5]);
            b.rest[s].emplace_back(f[6], f[7], f[8]);
            std::array<uint8_t, 8> m;
            std::memcpy(m.data(), q + s * STYLE_BYTES + sizeof(f), 8);
            b.shares[s].push_back(m);
        }
        const uint8_t *r = q + b.styles * STYLE_BYTES;
        b.part.push_back(r[0]);
        b.bones.push_back({r[1], r[2], r[3], r[4]});
        b.weights.push_back({r[5], r[6], r[7], r[8]});
    }
    b.idx.resize(size_t(nt) * 3);
    std::memcpy(b.idx.data(), q, b.idx.size() * 4);
    for (int32_t i : b.idx) {
        if (i < 0 || uint32_t(i) >= nv) {
            UtilityFunctions::push_warning("Human body mesh has a bad index: ", path);
            b.pos[0].clear();
            return b;
        }
    }
    return b;
}

float smooth(float e0, float e1, float x) {
    const float t = std::clamp((x - e0) / (e1 - e0), 0.0f, 1.0f);
    return t * t * (3.0f - 2.0f * t);
}

// How much of a scalp point is hair: 0 skin, 1 hair. Measured on this head: forehead top at y 2.52,
// ears at |x| 0.10..0.14, y 2.34..2.46, z -0.06..0.00.
float hair_mask(const Vector3 &p, HumanStyle style) {
    if (p.y < 2.25f) return 0.0f;
    const float a = std::abs(std::atan2(p.x, p.z + 0.01f)); // 0 at the face, pi at the back
    // Hairline height around the head: forehead, temples, sideburns in front of the ears, behind them, nape.
    static constexpr float A[] = {0.0f, 0.9f, 1.25f, 1.55f, 2.1f, 3.1416f};
    static constexpr float H[] = {2.525f, 2.505f, 2.44f, 2.40f, 2.38f, 2.34f};
    float hl = H[5];
    for (int i = 0; i < 5; ++i) {
        if (a <= A[i + 1]) {
            hl = H[i] + (H[i + 1] - H[i]) * (a - A[i]) / (A[i + 1] - A[i]);
            break;
        }
    }
    if (style == HumanStyle::Sailor) hl += 0.01f; // a shorter navy cut
    float m = smooth(hl - 0.004f, hl + 0.014f, p.y);
    const Vector3 ear(std::abs(p.x) - 0.122f, p.y - 2.40f, p.z + 0.028f);
    const float e = (ear.x / 0.040f) * (ear.x / 0.040f) + (ear.y / 0.065f) * (ear.y / 0.065f) + (ear.z / 0.045f) * (ear.z / 0.045f);
    if (e < 1.6f) m *= smooth(1.0f, 1.6f, e);
    return m;
}

// Material slots of the sculpt shader: CLOTH, HARD, RUBBER, METAL in CUSTOM0, GLASS, LAMP, SKIN, DARKSKIN in
// CUSTOM1, CLAW is what is left.
enum Slot { CLOTH = 0, HARD = 1, RUBBER = 2, METAL = 3, GLASS = 4, LAMP = 5, SKIN = 6, DARKSKIN = 7 };

} // namespace

Ref<ArrayMesh> build_human_body(bool fine, HumanStyle style, Vector3 joints[3]) {
    const bool woman = style == HumanStyle::Passenger;
    const bool tourist = style == HumanStyle::Tourist;
    const BodyData &b = body_data(fine, woman ? 1 : tourist ? 2 : 0);
    const int g = woman || tourist ? 0 : static_cast<int>(style);
    if (b.pos[0].empty() || g >= b.styles) return Ref<ArrayMesh>();
    const bool zombie = style == HumanStyle::Zombie;
    const int64_t nv = static_cast<int64_t>(b.pos[0].size());

    PackedVector3Array verts, norms;
    PackedColorArray cols;
    PackedByteArray c0, c1;
    PackedInt32Array bones, inds;
    PackedFloat32Array weights, rest;
    verts.resize(nv); norms.resize(nv); cols.resize(nv); c0.resize(nv * 4); c1.resize(nv * 4);
    bones.resize(nv * 4); weights.resize(nv * 4); rest.resize(nv * 3);
    uint8_t *w0 = c0.ptrw(), *w1 = c1.ptrw();
    // The file knows seven bones; the knees and the neck are split off here, by height on the standing body.
    constexpr float KNEE = 0.74f, NECK = 2.23f;
    Vector3 lo[3], hi[3];
    for (int j = 0; j < 3; ++j) {
        lo[j] = Vector3(1e9f, 1e9f, 1e9f);
        hi[j] = -lo[j];
    }
    const float hair = woman ? 0.0f : tourist ? 0.003f : zombie ? 0.002f : style == HumanStyle::Sailor ? 0.006f : 0.011f;

    for (int64_t i = 0; i < nv; ++i) {
        Vector3 p = b.pos[g][i];
        const Vector3 n = b.nrm[g][i];
        const Vector3 r = b.rest[g][i]; // standing straight
        uint8_t w[8] = {};
        if (b.part[i] == 1) {
            if (zombie) w[LAMP] = 255; // clouded over, with a dull glow
            else if (n.z > 0.87f) w[GLASS] = 255; // iris; the rest of the eye is white (CLAW)
        } else {
            std::memcpy(w, b.shares[g][i].data(), 8); // garments and painted details, from the exporter
            if (b.part[i] == 0 && w[SKIN] > 0) {
                const float m = hair_mask(r, style);
                p += n * (hair * m);
                const uint8_t to_hair = static_cast<uint8_t>(std::lround(w[SKIN] * m));
                w[SKIN] -= to_hair;
                w[DARKSKIN] += to_hair;
            }
        }
        // Sculpt space looks along +z, Godot along -z.
        verts.set(i, Vector3(p.x, p.y, -p.z));
        rest.set(i * 3, r.x); // Godot hands the shader posed vertices; patterns must stay on the cloth
        rest.set(i * 3 + 1, r.y);
        rest.set(i * 3 + 2, -r.z);
        norms.set(i, Vector3(n.x, n.y, -n.z));
        const float arm = (b.weights[i][1] + b.weights[i][2]) / 255.0f; // the shader paints swimwear on the trunk only
        cols.set(i, Color(arm, 1.0f, 1.0f, 1.0f));
        for (int k = 0; k < 4; ++k) {
            w0[i * 4 + k] = w[k];
            w1[i * 4 + k] = w[k + 4];
            bones.set(i * 4 + k, b.bones[i][k]);
            weights.set(i * 4 + k, b.weights[i][k] / 255.0f);
        }
        if (b.weights[i][1] == 0 && b.weights[i][2] == 0) { // not on an arm: the two arm slots are free
            const float leg = b.weights[i][3] / 255.0f, trunk = b.weights[i][0] / 255.0f;
            const float shin = leg * smooth(KNEE + 0.075f, KNEE - 0.075f, r.y), head = trunk * smooth(NECK - 0.05f, NECK + 0.05f, r.y) *
                (r.y < NECK + 0.01f ? 1.0f - smooth(0.12f, 0.17f, std::abs(r.x)) : 1.0f); // not the slope of the shoulders
            bones.set(i * 4 + 1, b.bones[i][3] + 2); // 5, 6 -> 7, 8
            weights.set(i * 4 + 1, shin);
            weights.set(i * 4 + 3, leg - shin);
            bones.set(i * 4 + 2, 9);
            weights.set(i * 4 + 2, head);
            weights.set(i * 4, trunk - head);
            const int j = leg > 0.5f && std::abs(r.y - KNEE) < 0.03f ? (b.bones[i][3] == 5 ? 0 : 1)
                : trunk > 0.5f && std::abs(r.y - NECK) < 0.03f && std::abs(r.x) < 0.14f && b.part[i] == 0 ? 2 : -1;
            if (j >= 0) {
                lo[j] = lo[j].min(verts[i]);
                hi[j] = hi[j].max(verts[i]);
            }
        }
    }
    for (int j = 0; j < 3; ++j) joints[j] = (lo[j] + hi[j]) * 0.5f;
    // Blender winds its faces the other way round; with the mirror in z they come out as Godot wants them.
    inds.resize(static_cast<int64_t>(b.idx.size()));
    for (size_t t = 0; t < b.idx.size(); ++t) inds.set(static_cast<int64_t>(t), b.idx[t]);

    Array arrays;
    arrays.resize(Mesh::ARRAY_MAX);
    arrays[Mesh::ARRAY_VERTEX] = verts;
    arrays[Mesh::ARRAY_NORMAL] = norms;
    arrays[Mesh::ARRAY_COLOR] = cols;
    arrays[Mesh::ARRAY_CUSTOM0] = c0;
    arrays[Mesh::ARRAY_CUSTOM1] = c1;
    arrays[Mesh::ARRAY_CUSTOM2] = rest;
    arrays[Mesh::ARRAY_BONES] = bones;
    arrays[Mesh::ARRAY_WEIGHTS] = weights;
    arrays[Mesh::ARRAY_INDEX] = inds;
    const uint64_t flags = // the material weights are bytes, as the sculpt mesher writes them
        (static_cast<uint64_t>(Mesh::ARRAY_CUSTOM_RGBA8_UNORM) << Mesh::ARRAY_FORMAT_CUSTOM0_SHIFT) |
        (static_cast<uint64_t>(Mesh::ARRAY_CUSTOM_RGBA8_UNORM) << Mesh::ARRAY_FORMAT_CUSTOM1_SHIFT) |
        (static_cast<uint64_t>(Mesh::ARRAY_CUSTOM_RGB_FLOAT) << Mesh::ARRAY_FORMAT_CUSTOM2_SHIFT);
    Ref<ArrayMesh> mesh;
    mesh.instantiate();
    mesh->add_surface_from_arrays(Mesh::PRIMITIVE_TRIANGLES, arrays, TypedArray<Array>(), Dictionary(), flags);
    return mesh;
}

Ref<Skin> human_body_skin(const std::array<Vector3, 10> &pivots) {
    Ref<Skin> skin;
    skin.instantiate();
    for (int i = 0; i < 10; ++i) skin->add_bind(i, Transform3D(Basis(), -pivots[i]));
    return skin;
}

} // namespace tftd
