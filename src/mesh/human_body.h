#pragma once

#include <godot_cpp/classes/array_mesh.hpp>
#include <godot_cpp/classes/skin.hpp>
#include <godot_cpp/variant/vector3.hpp>

#include <array>

namespace tftd {

enum class HumanStyle { Civilian, Sailor, Zombie, Passenger, Tourist }; // the first three share one mesh file, in this order

// The whole body of the civilian, the sailor and the zombie (their joints are in shape_civilian() and so on): Blender Studio's Human Base Meshes male (CC0, see
// project/meshes/README.md), dressed by colouring and puffing out the skin where a garment covers it.
// The mesh is in body space (Godot axes) and skinned to bones in the order of the body parts:
// torso, left arm, right arm, left forearm, right forearm, left leg, right leg; then left shin, right shin, head.
// joints: receives the knees and the neck.
godot::Ref<godot::ArrayMesh> build_human_body(bool fine, HumanStyle style, godot::Vector3 joints[3]);

// Bind poses for those bones, whose rests sit at `pivots` (Godot axes, the parts' positions).
godot::Ref<godot::Skin> human_body_skin(const std::array<godot::Vector3, 10> &pivots);

} // namespace tftd
