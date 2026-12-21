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

bool Tail::holds(const Vector3 &p) const {
    if (length <= 0.0f) return false;
    const Vector3 r = p - root;
    const float s = r.dot(dir);
    return s > 0.0f && (r - dir * s).length() < radius;
}

// The same sum as in unit_sculpt.gdshader.
Vector3 Tail::bent(const Vector3 &p, const Vector3 &axis, float near, float far) const {
    auto ease = [](float a, float b, float x) {
        const float t = std::clamp((x - a) / (b - a), 0.0f, 1.0f);
        return t * t * (3.0f - 2.0f * t);
    };
    auto angle = [&](float u) { return near * ease(0.0f, 0.4f, u) + far * ease(0.3f, 1.0f, u); };
    const Vector3 r = p - root;
    const float s = r.dot(dir), u = s / length;
    constexpr int STEPS = 8;
    Vector3 at;
    for (int i = 0; i < STEPS; ++i) at += dir.rotated(axis, angle((i + 0.5f) / STEPS * u)) * (s / STEPS);
    return root + at + (r - dir * s).rotated(axis, angle(u));
}

void build_rig(UnitModel &model, bool two_legs, const Tail &tail, bool has_neck, float soft_front) {
    UnitRig rig;
    rig.tail = tail;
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
            const int bone = bones[k * 4 + top];
            // Render-only ankle joints still belong to the shin for physics.
            const int b = bone == RIG_PARTS || bone == RIG_PARTS+1 ? RIG_SHIN_L + bone - RIG_PARTS : bone;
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
        const float neck = has_neck ? find_neck(pts[RIG_TORSO], rig.joint[RIG_ARM_R].y, crown) : 0.0f;
        if (neck > 0.0f) {
            rig.joint[RIG_HEAD] = centre_at(pts[RIG_TORSO], neck, 0.03f);
            std::vector<Vector3> trunk;
            for (const Vector3 &p : pts[RIG_TORSO]) (p.y > neck ? pts[RIG_HEAD] : trunk).push_back(p);
            pts[RIG_TORSO].swap(trunk);
            rig.neck = true;
        }
    }
    for (int i : {RIG_TORSO, RIG_HEAD}) {
        auto soft = [&](const Vector3 &p) { return std::abs(p.x) < 0.17f && p.z < -soft_front; };
        pts[i].erase(std::remove_if(pts[i].begin(), pts[i].end(), soft), pts[i].end());
    }
    if (tail.length > 0.0f) {
        std::vector<Vector3> trunk, bins[Tail::BINS];
        for (const Vector3 &p : pts[RIG_TORSO]) {
            const float u = (p - tail.root).dot(tail.dir) / tail.length;
            if (tail.holds(p) && u > 0.06f) bins[std::min(Tail::BINS - 1, static_cast<int>(u * Tail::BINS))].push_back(p);
            else trunk.push_back(p);
        }
        pts[RIG_TORSO].swap(trunk);
        for (int i = 0; i < Tail::BINS; ++i) rig.tail.hull[i] = outermost(bins[i]);
    }
    for (int i = 0; i < RIG_PARTS; ++i) rig.hull[i] = outermost(pts[i]);
    model.rig = rig;
}

} // namespace tftd
