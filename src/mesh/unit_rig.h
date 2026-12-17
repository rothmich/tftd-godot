#pragma once

#include <godot_cpp/variant/vector3.hpp>

#include <vector>

namespace tftd {

struct UnitModel;

// The pieces a body can move: the model's parts, with the legs split at the knee and the head at the neck.
enum RigPart { RIG_TORSO, RIG_ARM_L, RIG_ARM_R, RIG_FORE_L, RIG_FORE_R, RIG_THIGH_L, RIG_THIGH_R, RIG_SHIN_L, RIG_SHIN_R, RIG_HEAD, RIG_PARTS };

// Where a model bends, and a few outermost points of every piece, for laying it on the floor. All in body space,
// as the model stands at rest.
struct UnitRig {
    godot::Vector3 joint[RIG_PARTS]; // where the piece hangs on the one before it
    std::vector<godot::Vector3> hull[RIG_PARTS];
    bool knees = false;
    bool neck = false;
    float knee_band = 0.07f; // half the height over which the bend is spread
    float neck_band = 0.04f;
};

// Finds the joints and the points from the finished meshes; two_legs: only then are there knees and a neck.
void build_rig(UnitModel &model, bool two_legs);

} // namespace tftd
