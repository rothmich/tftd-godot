#pragma once

#include "loaders/tftd_formats.h"
#include "mesh/unit_rig.h"

#include <godot_cpp/classes/array_mesh.hpp>
#include <godot_cpp/classes/shader_material.hpp>
#include <godot_cpp/classes/skin.hpp>
#include <godot_cpp/variant/vector3.hpp>
#include <string>
#include <vector>

namespace tftd {

struct UnitPartMesh {
    godot::Ref<godot::ArrayMesh> mesh;
    godot::Ref<godot::ArrayMesh> far_mesh; // lighter copy for a distant camera; may be empty
    godot::Vector3 pivot; // World-space offset from unit feet (s*0.125, z*0.1, -f*0.125)
};

struct UnitModel {
    UnitPartMesh torso;
    UnitPartMesh left_arm;
    UnitPartMesh right_arm;
    UnitPartMesh left_leg;
    UnitPartMesh right_leg;
    // Only sculpted units have arms that bend; for the others these stay empty.
    UnitPartMesh left_forearm;
    UnitPartMesh right_forearm;
    UnitPartMesh shell; // transparent dome over the body; mostly empty
    godot::Ref<godot::ShaderMaterial> shell_material;
    godot::Vector3 right_palm; // resting place of the right palm, the left one mirrors it
    godot::Vector3 hold;       // where the right hand holds a two-handed weapon, or the muzzle of a built-in one
    godot::Ref<godot::ShaderMaterial> material; // shared by all units of this type
    // People: one body mesh skinned to the parts above (in the order torso, arms, forearms, legs); the parts
    // then carry only what is sculpted on top, like the sailor's cap.
    godot::Ref<godot::ArrayMesh> skinned, skinned_far;
    godot::Ref<godot::Skin> skin;
    godot::Ref<godot::ShaderMaterial> skin_material; // for the skinned mesh, if it differs from `material`
    godot::Vector3 skin_joint[3]; // left knee, right knee, neck: bones 7 to 9
    // Aquanauts: the hand making the rude sign (tftd_unit_gesture.cpp), left and right, each hung on its forearm (pivot:
    // that elbow). It stands in for the body's own hand: what lies beyond the right wrist (rude_wrist, at rest) along
    // rude_axis, less far than rude_hide.x and nearer the axis than rude_hide.y; the left side mirrors it.
    UnitPartMesh rude_hand[2];
    godot::Vector3 rude_wrist, rude_axis;
    godot::Vector2 rude_hide;
    UnitRig rig;
    float back_depth = 0.0f; // how far the body reaches behind its centre, for lying on the floor
    float height = 0.0f;
    bool valid = false;
};

// Space-carves a 5-part 3D unit model from the 8-direction standing sprites.
// If mirror_arms is true (aquatoids), builds right_arm from views 0 & 1 and mirrors it to left_arm.
UnitModel build_unit_model(const std::vector<Sprite32x40> &sprites, bool mirror_arms);

// Cached wrapper keyed by unit type name (e.g. "TDXCOM_0", "AQUA") so map changes do not rebuild.
const UnitModel &get_cached_unit_model(
    const std::string &cache_key,
    const std::vector<Sprite32x40> &sprites,
    bool mirror_arms
);

// Must run before Godot shuts down: the cache holds meshes.
void clear_unit_model_cache();

} // namespace tftd
