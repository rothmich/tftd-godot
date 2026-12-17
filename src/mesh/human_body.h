#pragma once

#include <godot_cpp/classes/array_mesh.hpp>
#include <godot_cpp/classes/skin.hpp>
#include <godot_cpp/variant/vector3.hpp>

#include <array>

namespace tftd {

enum class HumanStyle { Civilian, Sailor };

// Joints of the ready-made body, in sculpt space (x right, y up, z forward), right side; the left mirrors them.
// Measured by tools/blender/export_body.py after it lowers the arms.
struct HumanJoints {
    static constexpr float SHOULDER[3] = {0.335f, 2.00f, -0.069f};
    static constexpr float ELBOW[3] = {0.376f, 1.629f, -0.065f};
    static constexpr float WRIST[3] = {0.417f, 1.329f, 0.019f};
    static constexpr float HIP[3] = {0.125f, 1.33f, -0.028f};
};

// The whole body of the civilian and the sailor: Blender Studio's Human Base Meshes male (CC0, see
// project/meshes/README.md), dressed by colouring and puffing out the skin where a garment covers it.
// The mesh is in body space (Godot axes) and skinned to seven bones in the order of the body parts:
// torso, left arm, right arm, left forearm, right forearm, left leg, right leg.
godot::Ref<godot::ArrayMesh> build_human_body(bool fine, HumanStyle style);

// Bind poses for those seven bones, whose rests sit at `pivots` (Godot axes, the parts' positions).
godot::Ref<godot::Skin> human_body_skin(const std::array<godot::Vector3, 7> &pivots);

} // namespace tftd
