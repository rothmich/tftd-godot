#pragma once

#include <godot_cpp/variant/vector3.hpp>

#include <vector>

namespace tftd {

struct UnitModel;

// The pieces a body can move: the model's parts, with the legs split at the knee and the head at the neck.
enum RigPart { RIG_TORSO, RIG_ARM_L, RIG_ARM_R, RIG_FORE_L, RIG_FORE_R, RIG_THIGH_L, RIG_THIGH_R, RIG_SHIN_L, RIG_SHIN_R, RIG_HEAD, RIG_PARTS };

// A tail cast in one piece with the torso: straight enough to be measured along `dir` from `root`.
struct Tail {
    godot::Vector3 root, dir;
    float length = 0.0f; // 0: none
    float radius = 0.0f; // what lies further from its line does not belong to it
    static constexpr int BINS = 6;
    std::vector<godot::Vector3> hull[BINS]; // outermost points, from the root to the tip

    bool holds(const godot::Vector3 &p) const;
    // The place of a point when the tail bends about `axis`: by `near` in its first part, by `far` in the rest (radians).
    godot::Vector3 bent(const godot::Vector3 &p, const godot::Vector3 &axis, float near, float far) const;
};

// Where a model bends, and a few outermost points of every piece, for laying it on the floor. All in body space,
// as the model stands at rest.
struct UnitRig {
    godot::Vector3 joint[RIG_PARTS]; // where the piece hangs on the one before it
    std::vector<godot::Vector3> hull[RIG_PARTS];
    bool knees = false;
    bool neck = false;
    bool slim = false; // a person, who stays on the shoulder when lying on the side
    float knee_band = 0.07f; // half the height over which the bend is spread
    float neck_band = 0.04f;
    Tail tail;
};

// Finds the joints and the points from the finished meshes; two_legs: only then are there knees and a neck.
// tail: root, direction, length and radius, if it has one.
// soft_front: in body space, what hangs in front of the chest further than this (a trunk, a hose) bears no weight.
void build_rig(UnitModel &model, bool two_legs, const Tail &tail = Tail(), bool has_neck = true, float soft_front = 1e9f);

} // namespace tftd
