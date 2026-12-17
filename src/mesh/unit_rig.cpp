#include "mesh/unit_rig.h"
#include "mesh/unit_model_builder.h"

#include <algorithm>
#include <cmath>

#include <godot_cpp/classes/mesh.hpp>
#include <godot_cpp/variant/array.hpp>
#include <godot_cpp/variant/packed_float32_array.hpp>
#include <godot_cpp/variant/packed_int32_array.hpp>
#include <godot_cpp/variant/packed_vector3_array.hpp>

using namespace godot;

namespace tftd {

namespace {

PackedVector3Array vertices_of(const Ref<ArrayMesh> &mesh) {
    if (mesh.is_null() || mesh->get_surface_count() == 0) return PackedVector3Array();
    return mesh->surface_get_arrays(0)[Mesh::ARRAY_VERTEX];
}

// The points furthest out in directions spread evenly over the sphere.
std::vector<Vector3> outermost(const std::vector<Vector3> &pts) {
    constexpr int DIRS = 64;
    std::vector<Vector3> out;
    if (pts.empty()) return out;
    for (int i = 0; i < DIRS; ++i) {
        const float y = 1.0f - 2.0f * (i + 0.5f) / DIRS, r = std::sqrt(1.0f - y * y), a = 2.39996323f * i;
        const Vector3 d(r * std::cos(a), y, r * std::sin(a));
        const Vector3 *best = &pts[0];
        for (const Vector3 &p : pts) {
            if (p.dot(d) > best->dot(d)) best = &p;
        }
        if (std::find(out.begin(), out.end(), *best) == out.end()) out.push_back(*best);
    }
    return out;
}

Vector3 centre_at(const std::vector<Vector3> &pts, float y, float band) {
    Vector3 lo(1e9f, 0, 1e9f), hi(-1e9f, 0, -1e9f);
    bool any = false;
    for (const Vector3 &p : pts) {
        if (std::abs(p.y - y) > band) continue;
        lo = Vector3(std::min(lo.x, p.x), y, std::min(lo.z, p.z));
        hi = Vector3(std::max(hi.x, p.x), y, std::max(hi.z, p.z));
        any = true;
    }
    return any ? (lo + hi) * 0.5f : Vector3(0, y, 0);
}

// Looks for a waist between the shoulders and the crown, seen from the front; 0 if the head sits on the shoulders.
float find_neck(const std::vector<Vector3> &torso, float shoulder, float crown) {
    constexpr int ROWS = 40;
    const float lo = shoulder - 0.05f, step = (crown - lo) / ROWS;
    if (step <= 0.004f) return 0.0f;
    float width[ROWS] = {};
    for (const Vector3 &p : torso) {
        const int r = static_cast<int>((p.y - lo) / step);
        if (r >= 0 && r < ROWS) width[r] = std::max(width[r], std::abs(p.x));
    }
    int best = -1;
    for (int r = 3; r < ROWS * 3 / 4; ++r) {
        if (width[r] <= 0.0f) continue;
        float above = 0.0f;
        for (int k = r + 1; k < ROWS; ++k) above = std::max(above, width[k]);
        if (above > width[r] * 1.12f && (best < 0 || width[r] < width[best])) best = r;
    }
    return best < 0 ? 0.0f : lo + (best + 0.5f) * step;
}

} // namespace

void build_rig(UnitModel &model, bool two_legs) {
    UnitRig rig;
    std::vector<Vector3> pts[RIG_PARTS];
    const UnitPartMesh *parts[7] = {&model.torso, &model.left_arm, &model.right_arm, &model.left_forearm,
        &model.right_forearm, &model.left_leg, &model.right_leg}; // the first pieces, in the order of RigPart
    for (int i = 0; i < 7; ++i) {
        rig.joint[i] = parts[i]->pivot;
        const PackedVector3Array v = vertices_of(parts[i]->far_mesh.is_valid() ? parts[i]->far_mesh : parts[i]->mesh);
        for (int64_t k = 0; k < v.size(); ++k) pts[i].push_back(v[k] + parts[i]->pivot);
    }
    if (model.shell.mesh.is_valid()) { // the dome or bell moves with the body
        const PackedVector3Array v = vertices_of(model.shell.far_mesh.is_valid() ? model.shell.far_mesh : model.shell.mesh);
        for (int64_t k = 0; k < v.size(); ++k) pts[RIG_TORSO].push_back(v[k] + model.shell.pivot);
    }
    if (model.skinned.is_valid()) {
        const Ref<ArrayMesh> &mesh = model.skinned_far.is_valid() ? model.skinned_far : model.skinned;
        const Array arrays = mesh->surface_get_arrays(0);
        const PackedVector3Array v = arrays[Mesh::ARRAY_VERTEX];
        const PackedInt32Array bones = arrays[Mesh::ARRAY_BONES];
        const PackedFloat32Array weights = arrays[Mesh::ARRAY_WEIGHTS];
        for (int64_t k = 0; k < v.size(); ++k) {
            int top = 0;
            for (int j = 1; j < 4; ++j) {
                if (weights[k * 4 + j] > weights[k * 4 + top]) top = j;
            }
            const int b = bones[k * 4 + top];
            if (b >= 0 && b < RIG_PARTS) pts[b].push_back(v[k]); // the bones are in the order of RigPart
        }
        rig.knees = rig.neck = true;
        for (int s = 0; s < 2; ++s) rig.joint[RIG_SHIN_L + s] = model.skin_joint[s];
        rig.joint[RIG_HEAD] = model.skin_joint[2];
    } else if (two_legs) {
        for (int s = 0; s < 2; ++s) {
            std::vector<Vector3> &leg = pts[RIG_THIGH_L + s];
            if (leg.empty()) continue;
            float low = 1e9f;
            for (const Vector3 &p : leg) low = std::min(low, p.y);
            const float knee = low + (rig.joint[RIG_THIGH_L + s].y - low) * 0.54f;
            rig.joint[RIG_SHIN_L + s] = centre_at(leg, knee, 0.05f);
            std::vector<Vector3> thigh;
            for (const Vector3 &p : leg) (p.y < knee ? pts[RIG_SHIN_L + s] : thigh).push_back(p);
            leg.swap(thigh);
            rig.knees = true;
        }
        float crown = 0.0f;
        for (const Vector3 &p : pts[RIG_TORSO]) crown = std::max(crown, p.y);
        const float neck = find_neck(pts[RIG_TORSO], rig.joint[RIG_ARM_R].y, crown);
        if (neck > 0.0f) {
            rig.joint[RIG_HEAD] = centre_at(pts[RIG_TORSO], neck, 0.03f);
            std::vector<Vector3> trunk;
            for (const Vector3 &p : pts[RIG_TORSO]) (p.y > neck ? pts[RIG_HEAD] : trunk).push_back(p);
            pts[RIG_TORSO].swap(trunk);
            rig.neck = true;
        }
    }
    for (int i = 0; i < RIG_PARTS; ++i) rig.hull[i] = outermost(pts[i]);
    model.rig = rig;
}

} // namespace tftd
