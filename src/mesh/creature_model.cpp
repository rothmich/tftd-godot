#include "mesh/creature_model.h"
#include "mesh/human_body.h"

#include <algorithm>
#include <cstring>

#include <godot_cpp/classes/file_access.hpp>
#include <godot_cpp/classes/json.hpp>
#include <godot_cpp/classes/mesh.hpp>
#include <godot_cpp/classes/resource_loader.hpp>
#include <godot_cpp/classes/shader.hpp>
#include <godot_cpp/variant/array.hpp>
#include <godot_cpp/variant/color.hpp>
#include <godot_cpp/variant/dictionary.hpp>
#include <godot_cpp/variant/packed_byte_array.hpp>
#include <godot_cpp/variant/packed_color_array.hpp>
#include <godot_cpp/variant/packed_float32_array.hpp>
#include <godot_cpp/variant/packed_int32_array.hpp>
#include <godot_cpp/variant/packed_vector3_array.hpp>
#include <godot_cpp/variant/typed_array.hpp>
#include <godot_cpp/variant/utility_functions.hpp>

using namespace godot;

namespace tftd {

namespace {

// File 'TCR1': u32 size, then that many bytes packed by zlib: u32 length of a JSON head, the head, and for each of its
// pieces: positions (3 u16, 0..65535 of `size` from `lo`), colour and shade (4 u8), shares of materials (8 u8), bones (4 u8) and
// weights (4 u8) of nv points, then nt triangles (3 u32). Normals are worked out here. Sculpt space: z is forward.
bool read_file(const String &path, PackedByteArray &data, Dictionary &head, int64_t &body) {
    const PackedByteArray raw = FileAccess::get_file_as_bytes(path);
    uint32_t size = 0, length = 0;
    if (raw.size() < 8 || std::memcmp(raw.ptr(), "TCR1", 4) != 0) return false;
    std::memcpy(&size, raw.ptr() + 4, 4);
    data = raw.slice(8).decompress(size, FileAccess::COMPRESSION_DEFLATE);
    if (data.size() != size || size < 4) return false;
    std::memcpy(&length, data.ptr(), 4);
    if (length > size - 4) return false;
    const Variant v = JSON::parse_string(data.slice(4, 4 + length).get_string_from_utf8());
    if (v.get_type() != Variant::DICTIONARY) return false;
    head = v;
    body = 4 + length;
    return head.has("pieces");
}

Vector3 vec(const Variant &v) { // sculpt space to Godot's axes
    const Array a = v;
    return a.size() == 3 ? Vector3(a[0], a[1], -static_cast<float>(a[2])) : Vector3();
}

constexpr int VERTEX_BYTES = 6 + 4 + 8 + 4 + 4;

Ref<ArrayMesh> read_piece(const uint8_t *d, int nv, int nt, const Vector3 &lo, float size, const Vector3 &pivot, bool skinned, float hip_height = 0.f, bool shell_weights = false) {
    PackedVector3Array verts, norms;
    PackedColorArray cols;
    PackedByteArray c0, c1;
    PackedInt32Array inds, bones;
    PackedFloat32Array weights, rest;
    verts.resize(nv);
    norms.resize(nv);
    cols.resize(nv);
    c0.resize(nv * 4);
    c1.resize(nv * 4);
    inds.resize(nt * 3);
    if (shell_weights) rest.resize(nv*3);
    if (skinned) {
        bones.resize(nv * 4);
        weights.resize(nv * 4);
        rest.resize(nv * 3);
    }
    const uint8_t *pos = d, *col = pos + nv * 6, *mat = col + nv * 4, *bon = mat + nv * 8, *wgt = bon + nv * 4;
    const uint8_t *idx = d + int64_t(nv) * VERTEX_BYTES;
    uint8_t *w0 = c0.ptrw(), *w1 = c1.ptrw();
    for (int i = 0; i < nv; ++i) {
        uint16_t q[3];
        std::memcpy(q, pos + i * 6, 6);
        const Vector3 p(lo.x + q[0] * size / 65535.0f, lo.y + q[1] * size / 65535.0f, lo.z - q[2] * size / 65535.0f);
        verts.set(i, p - pivot);
        cols.set(i, Color(col[i * 4] / 255.0f, col[i * 4 + 1] / 255.0f, col[i * 4 + 2] / 255.0f, col[i * 4 + 3] / 255.0f));
        std::memcpy(w0 + i * 4, mat + i * 8, 4);
        std::memcpy(w1 + i * 4, mat + i * 8 + 4, 4);
        // Rigid torso with articulated appendages. Use the rest-position
        // attribute for the two claw weights and antenna flexibility.
        if (shell_weights) {
            for (int k = i*4; k < i*4+4; ++k) {
                const int channel = bon[k] == RIG_ARM_L ? 0 : bon[k] == RIG_ARM_R ? 1 : bon[k] == RIG_HEAD ? 2 : -1;
                if (channel >= 0) rest.set(i*3+channel, wgt[k]/255.f);
            }
        }
        if (!skinned) continue;
        rest.set(i * 3, p.x);
        rest.set(i * 3 + 1, p.y);
        rest.set(i * 3 + 2, p.z);
        // Split the lowest part of each shin into a foot, blending at the
        // ankle. Keep the file's ten-bone layout and the old collision hull.
        for (int k = 0; k < 4; ++k) {
            bones.set(i * 4 + k, std::min<int>(bon[i * 4 + k], RIG_PARTS - 1));
            weights.set(i * 4 + k, wgt[i * 4 + k] / 255.0f);
        }
        if (hip_height > 0.f && p.y < hip_height * .20f) {
            const int first = i * 4;
            const int shin = bones[first];
            if ((shin == RIG_SHIN_L || shin == RIG_SHIN_R) && weights[first] > .999f) {
                const float t = std::clamp((.20f - p.y / hip_height) / .10f, 0.f, 1.f);
                const float w = t * t * (3.f - 2.f * t);
                bones.set(first + 1, RIG_PARTS + shin - RIG_SHIN_L);
                weights.set(first, 1.f - w);
                weights.set(first + 1, w);
            }
        }
    }
    // Counter-clockwise in sculpt space; the mirror in z turns them into what Godot wants.
    for (int i = 0; i < nt * 3; ++i) {
        uint32_t v;
        std::memcpy(&v, idx + int64_t(i) * 4, 4);
        if (v >= static_cast<uint32_t>(nv)) return Ref<ArrayMesh>();
        inds.set(i, static_cast<int32_t>(v));
    }
    const int32_t *ix = inds.ptr();
    const Vector3 *vs = verts.ptr();
    Vector3 *ns = norms.ptrw();
    for (int i = 0; i < nv; ++i) ns[i] = Vector3();
    for (int t = 0; t < nt; ++t) { // clockwise seen from outside
        const int32_t a = ix[t * 3], b = ix[t * 3 + 1], c = ix[t * 3 + 2];
        const Vector3 n = (vs[c] - vs[a]).cross(vs[b] - vs[a]);
        ns[a] += n;
        ns[b] += n;
        ns[c] += n;
    }
    for (int i = 0; i < nv; ++i) ns[i] = ns[i].length_squared() > 0.0f ? ns[i].normalized() : Vector3(0, 1, 0);
    Array arrays;
    arrays.resize(Mesh::ARRAY_MAX);
    arrays[Mesh::ARRAY_VERTEX] = verts;
    arrays[Mesh::ARRAY_NORMAL] = norms;
    arrays[Mesh::ARRAY_COLOR] = cols;
    arrays[Mesh::ARRAY_CUSTOM0] = c0;
    arrays[Mesh::ARRAY_CUSTOM1] = c1;
    arrays[Mesh::ARRAY_INDEX] = inds;
    uint64_t flags = (static_cast<uint64_t>(Mesh::ARRAY_CUSTOM_RGBA8_UNORM) << Mesh::ARRAY_FORMAT_CUSTOM0_SHIFT) |
        (static_cast<uint64_t>(Mesh::ARRAY_CUSTOM_RGBA8_UNORM) << Mesh::ARRAY_FORMAT_CUSTOM1_SHIFT);
    if (skinned) {
        arrays[Mesh::ARRAY_BONES] = bones;
        arrays[Mesh::ARRAY_WEIGHTS] = weights;
    }
    if (skinned || shell_weights) {
        arrays[Mesh::ARRAY_CUSTOM2] = rest;
        flags |= static_cast<uint64_t>(Mesh::ARRAY_CUSTOM_RGB_FLOAT) << Mesh::ARRAY_FORMAT_CUSTOM2_SHIFT;
    }
    Ref<ArrayMesh> mesh;
    mesh.instantiate();
    mesh->add_surface_from_arrays(Mesh::PRIMITIVE_TRIANGLES, arrays, TypedArray<Array>(), Dictionary(), flags);
    return mesh;
}

} // namespace

UnitModel load_creature(const char *name) {
    UnitModel model;
    const String base = String("res://meshes/creatures/") + name;
    if (!FileAccess::file_exists(base + String("_near.bin"))) return model;
    Dictionary meta;
    for (int lod = 0; lod < 2; ++lod) {
        const String path = base + String(lod == 0 ? "_near.bin" : "_far.bin");
        PackedByteArray data;
        Dictionary head;
        int64_t at = 0;
        if (!read_file(path, data, head, at)) {
            if (lod == 0) {
                UtilityFunctions::push_warning("Creature mesh damaged: ", path);
                return model;
            }
            break; // a draft has no far mesh
        }
        if (lod == 0) {
            meta = head;
            const Vector3 sh = vec(head["shoulder"]), el = vec(head["elbow"]), hip = vec(head["hip"]);
            auto left = [](const Vector3 &p) { return Vector3(-p.x, p.y, p.z); };
            model.right_arm.pivot = sh;
            model.left_arm.pivot = left(sh);
            model.right_forearm.pivot = el;
            model.left_forearm.pivot = left(el);
            model.torso.pivot = Vector3(0.0f, hip.y, 0.0f);
            model.right_leg.pivot = hip;
            model.left_leg.pivot = left(hip);
            model.right_palm = vec(head["palm"]);
            model.hold = vec(head["hold"]);
            model.height = head["height"];
            if (head.has("knee")) {
                model.skin_joint[1] = vec(head["knee"]);
                model.skin_joint[0] = left(model.skin_joint[1]);
                model.skin_joint[2] = vec(head["neck"]);
            }
        }
        const Array pieces = head["pieces"];
        for (int i = 0; i < pieces.size(); ++i) {
            const Dictionary piece = pieces[i];
            const int nv = piece["nv"], nt = piece["nt"];
            const int64_t bytes = int64_t(nv) * VERTEX_BYTES + int64_t(nt) * 12;
            if (nv <= 0 || nt <= 0 || at + bytes > data.size()) {
                UtilityFunctions::push_warning("Creature mesh too short: ", path);
                break;
            }
            const String slot = piece["slot"];
            const Vector3 lo = vec(piece["lo"]);
            const float size = piece["size"];
            const std::pair<const char *, UnitPartMesh *> slots[] = {{"torso", &model.torso}, {"left_arm", &model.left_arm},
                {"right_arm", &model.right_arm}, {"left_leg", &model.left_leg}, {"right_leg", &model.right_leg},
                {"left_forearm", &model.left_forearm}, {"right_forearm", &model.right_forearm}, {"shell", &model.shell}};
            if (slot == "skinned") {
                (lod == 0 ? model.skinned : model.skinned_far) = read_piece(data.ptr() + at, nv, nt, lo, size, Vector3(), true, model.right_leg.pivot.y);
            }
            for (const auto &[key, part] : slots) {
                if (slot == key) (lod == 0 ? part->mesh : part->far_mesh) = read_piece(data.ptr() + at, nv, nt, lo, size, part->pivot, false, 0.f, slot == "torso" && bool(head.get("shell_weights", false)));
            }
            at += bytes;
        }
    }
    if (model.skinned.is_valid() && FileAccess::file_exists(base + String("_hand.bin"))) { // the rude hands
        PackedByteArray data;
        Dictionary head;
        int64_t at = 0;
        if (read_file(base + String("_hand.bin"), data, head, at) && head.has("hide")) {
            const Array hide = head["hide"];
            model.rude_wrist = vec(head["wrist"]);
            model.rude_axis = vec(head["axis"]).normalized();
            model.rude_hide = hide.size() == 2 ? Vector2(hide[0], hide[1]) : Vector2();
            const Array pieces = head["pieces"];
            for (int i = 0; i < pieces.size(); ++i) {
                const Dictionary piece = pieces[i];
                const int nv = piece["nv"], nt = piece["nt"];
                const int64_t bytes = int64_t(nv) * VERTEX_BYTES + int64_t(nt) * 12;
                if (nv <= 0 || nt <= 0 || at + bytes > data.size()) break;
                const String slot = piece["slot"];
                const int side = slot == "rude_hand_l" ? 0 : slot == "rude_hand_r" ? 1 : -1;
                if (side >= 0) {
                    UnitPartMesh &hand = model.rude_hand[side];
                    hand.pivot = side == 0 ? model.left_forearm.pivot : model.right_forearm.pivot;
                    hand.mesh = read_piece(data.ptr() + at, nv, nt, vec(piece["lo"]), piece["size"], hand.pivot, false);
                }
                at += bytes;
            }
        } else {
            UtilityFunctions::push_warning("Creature hands damaged: ", base, "_hand.bin");
        }
    }
    if (model.skinned.is_valid()) {
        model.skin = human_body_skin({model.torso.pivot, model.left_arm.pivot, model.right_arm.pivot,
            model.left_forearm.pivot, model.right_forearm.pivot, model.left_leg.pivot, model.right_leg.pivot,
            model.skin_joint[0], model.skin_joint[1], model.skin_joint[2]});
        for (int side = 0; side < 2; ++side) {
            Vector3 ankle = model.skin_joint[side];
            ankle.y = model.right_leg.pivot.y * .13f;
            model.skin->add_bind(RIG_PARTS + side, Transform3D(Basis(), -ankle));
        }
    }
    model.material.instantiate();
    model.material->set_shader(ResourceLoader::get_singleton()->load("res://shaders/creature.gdshader"));
    model.material->set_shader_parameter("skinned_body", false);
    if (model.skinned.is_valid()) {
        model.skin_material = model.material->duplicate();
        model.skin_material->set_shader_parameter("skinned_body", true);
    }
    const Dictionary uniforms = meta.get("uniforms", Dictionary());
    const Array keys = uniforms.keys();
    for (int i = 0; i < keys.size(); ++i) {
        Variant v = uniforms[keys[i]];
        if (v.get_type() == Variant::ARRAY) {
            const Array a = v;
            if (a.size() != 3) {
                UtilityFunctions::push_warning("Creature ", name, ": uniform ", keys[i], " needs three numbers");
                continue;
            }
            v = Vector3(a[0], a[1], a[2]);
        }
        model.material->set_shader_parameter(keys[i], v);
        if (model.skin_material.is_valid()) model.skin_material->set_shader_parameter(keys[i], v);
    }
    if (model.shell.mesh.is_valid()) {
        const Array tint = meta.get("shell_tint", Array());
        model.shell_material.instantiate();
        model.shell_material->set_shader(ResourceLoader::get_singleton()->load("res://shaders/unit_shell.gdshader"));
        if (tint.size() == 3) model.shell_material->set_shader_parameter("tint", Vector3(tint[0], tint[1], tint[2]));
    }
    const Ref<ArrayMesh> &trunk = model.skinned.is_valid() ? model.skinned : model.torso.mesh;
    if (trunk.is_null()) return model;
    model.back_depth = meta.has("back_depth") ? static_cast<float>(meta["back_depth"]) : static_cast<float>(trunk->get_aabb().get_end().z) - 0.05f;
    Tail tail;
    if (meta.has("tail") && model.torso.mesh.is_null()) {
        UtilityFunctions::push_warning("Creature ", name, ": a limp tail must be a torso piece of its own");
    } else if (meta.has("tail")) {
        const Dictionary t = meta["tail"];
        tail.root = vec(t["root"]);
        tail.dir = vec(t["dir"]).normalized();
        tail.length = t["length"];
        tail.radius = t["radius"];
    }
    build_rig(model, meta.get("two_legs", false), tail, meta.get("has_neck", true), meta.get("soft_front", 1e9f));
    model.valid = true;
    return model;
}

} // namespace tftd
