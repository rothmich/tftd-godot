#include "mesh/mesh_head.h"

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
#include <godot_cpp/variant/packed_int32_array.hpp>
#include <godot_cpp/variant/packed_vector3_array.hpp>
#include <godot_cpp/variant/typed_array.hpp>
#include <godot_cpp/variant/utility_functions.hpp>

using namespace godot;

namespace tftd {

namespace {

// Written by the Blender script in project/meshes/README.md:
// 'THD1', u32 vertices, u32 triangles, per vertex 3 f32 position, 3 f32 normal, u8 part (0 skin, 1 eye), u32 indices.
// Sculpt space: x right, y up, z forward, crown at y 2.60.
struct HeadData {
    std::vector<Vector3> pos, nrm;
    std::vector<uint8_t> part;
    std::vector<int32_t> idx;
    bool tried = false;
};

const HeadData &head_data(bool fine) {
    static HeadData heads[2];
    HeadData &h = heads[fine ? 1 : 0];
    if (h.tried) return h;
    h.tried = true;
    const String path = fine ? "res://meshes/human_head_near.bin" : "res://meshes/human_head_far.bin";
    const PackedByteArray b = FileAccess::get_file_as_bytes(path);
    const uint8_t *d = b.ptr();
    const int64_t n = b.size();
    uint32_t nv = 0, nt = 0;
    if (n >= 12 && std::memcmp(d, "THD1", 4) == 0) {
        std::memcpy(&nv, d + 4, 4);
        std::memcpy(&nt, d + 8, 4);
    }
    if (nv == 0 || n < 12 + int64_t(nv) * 25 + int64_t(nt) * 12) {
        UtilityFunctions::push_warning("Human head mesh missing or damaged: ", path);
        return h;
    }
    const uint8_t *q = d + 12;
    for (uint32_t i = 0; i < nv; ++i, q += 25) {
        float f[6];
        std::memcpy(f, q, sizeof(f));
        h.pos.emplace_back(f[0], f[1], f[2]);
        h.nrm.emplace_back(f[3], f[4], f[5]);
        h.part.push_back(q[24]);
    }
    h.idx.resize(size_t(nt) * 3);
    std::memcpy(h.idx.data(), q, h.idx.size() * 4);
    for (int32_t i : h.idx) {
        if (i < 0 || uint32_t(i) >= nv) {
            UtilityFunctions::push_warning("Human head mesh has a bad index: ", path);
            h.pos.clear();
            return h;
        }
    }
    return h;
}

float smooth(float e0, float e1, float x) {
    const float t = std::clamp((x - e0) / (e1 - e0), 0.0f, 1.0f);
    return t * t * (3.0f - 2.0f * t);
}

// How much of a scalp point is hair: 0 skin, 1 hair. Measured on this head: forehead top at y 2.52,
// ears at |x| 0.10..0.14, y 2.34..2.46, z -0.06..0.00.
float hair_mask(const Vector3 &p, HeadStyle style) {
    const float a = std::abs(std::atan2(p.x, p.z + 0.01f)); // 0 at the face, pi at the back
    // Hairline height around the head: forehead, temples, sideburns in front of the ears, behind the ears, nape.
    static constexpr float A[] = {0.0f, 0.9f, 1.25f, 1.55f, 2.1f, 3.1416f};
    static constexpr float H[] = {2.525f, 2.505f, 2.44f, 2.40f, 2.38f, 2.34f}; // a squared-off nape, not a point
    float hl = H[5];
    for (int i = 0; i < 5; ++i) {
        if (a <= A[i + 1]) {
            hl = H[i] + (H[i + 1] - H[i]) * (a - A[i]) / (A[i + 1] - A[i]);
            break;
        }
    }
    if (style == HeadStyle::Sailor) hl += 0.01f; // a shorter navy cut
    float m = smooth(hl - 0.004f, hl + 0.014f, p.y);
    const Vector3 ear(std::abs(p.x) - 0.122f, p.y - 2.40f, p.z + 0.028f);
    const float e = (ear.x / 0.040f) * (ear.x / 0.040f) + (ear.y / 0.065f) * (ear.y / 0.065f) + (ear.z / 0.045f) * (ear.z / 0.045f);
    if (e < 1.6f) m *= smooth(1.0f, 1.6f, e);
    return m;
}

// The bottom of the mesh's neck is bent onto the oval of the sculpted neck (mesh_head_neck in sculpt_people.h),
// so that the two meet without a step: its edge 2 mm inside that neck, 1.5 mm outside it from 1 cm higher up.
// The sculpted oval: half width 0.112, half depth 0.093, centre z -0.040.
void blend_into_neck(Vector3 &p, Vector3 &n) {
    const float w = smooth(2.262f, 2.215f, p.y);
    if (w <= 0.0f) return;
    const float off = -0.002f + 0.0035f * smooth(2.215f, 2.225f, p.y);
    const float HW = 0.112f + off, HD = 0.093f + off, CZ = -0.040f;
    const float a = std::atan2(p.x / HW, (p.z - CZ) / HD);
    const Vector3 on(HW * std::sin(a), p.y, CZ + HD * std::cos(a));
    const Vector3 out = Vector3(std::sin(a) / HW, 0.0f, std::cos(a) / HD).normalized();
    p = p.lerp(on, w);
    n = n.lerp(out, w).normalized();
}

} // namespace

Ref<ArrayMesh> add_human_head(const Ref<ArrayMesh> &torso, const Vector3 &pivot, bool fine, HeadStyle style) {
    const HeadData &h = head_data(fine);
    if (torso.is_null() || torso->get_surface_count() == 0 || h.pos.empty()) return torso;

    Array arrays = torso->surface_get_arrays(0);
    PackedVector3Array verts = arrays[Mesh::ARRAY_VERTEX];
    PackedVector3Array norms = arrays[Mesh::ARRAY_NORMAL];
    PackedColorArray cols = arrays[Mesh::ARRAY_COLOR];
    PackedByteArray c0 = arrays[Mesh::ARRAY_CUSTOM0];
    PackedByteArray c1 = arrays[Mesh::ARRAY_CUSTOM1];
    PackedInt32Array inds = arrays[Mesh::ARRAY_INDEX];
    const int64_t base = verts.size();
    if (cols.size() != base || c0.size() != base * 4 || c1.size() != base * 4) return torso;

    const float thick = style == HeadStyle::Sailor ? 0.006f : 0.011f; // hair raised off the scalp
    for (size_t i = 0; i < h.pos.size(); ++i) {
        Vector3 p = h.pos[i];
        Vector3 n = h.nrm[i];
        if (h.part[i] == 0) blend_into_neck(p, n);
        uint8_t w[8] = {0, 0, 0, 0, 0, 0, 255, 0}; // SKIN
        if (h.part[i] == 1) {
            // Eye: white (CLAW, the remainder) with a dark iris (GLASS) where it looks forward.
            for (uint8_t &x : w) x = 0;
            if (n.z > 0.93f) w[4] = 255;
        } else {
            const float m = hair_mask(p, style);
            p += n * (thick * m);
            w[6] = static_cast<uint8_t>(std::lround(255.0f * (1.0f - m)));
            w[7] = static_cast<uint8_t>(255 - w[6]); // DARKSKIN, the hair
        }
        // Sculpt space looks along +z, Godot along -z; parts are stored relative to their pivot.
        verts.push_back(Vector3(p.x - pivot.x, p.y - pivot.y, -(p.z - pivot.z)));
        norms.push_back(Vector3(n.x, n.y, -n.z));
        cols.push_back(Color(1.0f, 1.0f, 1.0f, 1.0f));
        for (int k = 0; k < 4; ++k) c0.push_back(w[k]);
        for (int k = 4; k < 8; ++k) c1.push_back(w[k]);
    }
    // Blender winds its faces the other way round; with the mirror in z they come out the way Godot wants them.
    for (int32_t i : h.idx) inds.push_back(int32_t(base) + i);

    arrays[Mesh::ARRAY_VERTEX] = verts;
    arrays[Mesh::ARRAY_NORMAL] = norms;
    arrays[Mesh::ARRAY_COLOR] = cols;
    arrays[Mesh::ARRAY_CUSTOM0] = c0;
    arrays[Mesh::ARRAY_CUSTOM1] = c1;
    arrays[Mesh::ARRAY_INDEX] = inds;
    arrays[Mesh::ARRAY_TANGENT] = Variant(); // Godot adds tangents when it stores a mesh; the shader does not use them
    Ref<ArrayMesh> out;
    out.instantiate();
    const uint64_t flags = // the material weights are bytes, as the sculpt mesher writes them
        (static_cast<uint64_t>(Mesh::ARRAY_CUSTOM_RGBA8_UNORM) << Mesh::ARRAY_FORMAT_CUSTOM0_SHIFT) |
        (static_cast<uint64_t>(Mesh::ARRAY_CUSTOM_RGBA8_UNORM) << Mesh::ARRAY_FORMAT_CUSTOM1_SHIFT);
    out->add_surface_from_arrays(Mesh::PRIMITIVE_TRIANGLES, arrays, TypedArray<Array>(), Dictionary(), flags);
    return out;
}

} // namespace tftd
