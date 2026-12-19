#pragma once

#include <godot_cpp/classes/array_mesh.hpp>
#include <godot_cpp/classes/skin.hpp>
#include <godot_cpp/variant/vector3.hpp>

#include <array>

namespace tftd {

enum class HumanStyle { Civilian, Sailor, Zombie, Passenger, Tourist, Scientist, ScientistF }; // the first three share one mesh file, in this order

// The whole body of the civilian, the sailor and the zombie (their joints are in shape_civilian() and so on): Blender Studio's Human Base Meshes male (CC0, see
// project/meshes/README.md), dressed by colouring and puffing out the skin where a garment covers it.
// The mesh is in body space (Godot axes) and skinned to bones in the order of the body parts:
// torso, left arm, right arm, left forearm, right forearm, left leg, right leg; then left shin, right shin, head.
// joints: receives the knees and the neck.
godot::Ref<godot::ArrayMesh> build_human_body(bool fine, HumanStyle style, godot::Vector3 joints[3]);

// The scientists' sleeves end this high on the standing body (rest space), for the shader's cuff.
inline constexpr float LAB_COAT_CUFF = 1.335f;
// The coat collar round the neck (standing body, game axes): x radius, z offset, z radius, lowest y, highest y (above: the head).
inline constexpr float COAT_NECK_M[5] = {0.098f, 0.032f, 0.088f, 2.06f, 2.20f};
inline constexpr float COAT_NECK_F[5] = {0.105f, 0.045f, 0.095f, 1.975f, 2.135f};

// Standing positions over rest positions: 1 for the man; the woman's rest positions are the man's size.
float human_rest_scale(bool woman);

// Bind poses for those bones, whose rests sit at `pivots` (Godot axes, the parts' positions).
godot::Ref<godot::Skin> human_body_skin(const std::array<godot::Vector3, 10> &pivots);

} // namespace tftd
