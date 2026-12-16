#pragma once

#include "loaders/tftd_formats.h"

#include <godot_cpp/classes/array_mesh.hpp>
#include <godot_cpp/variant/vector3.hpp>
#include <string>
#include <vector>

namespace tftd {

struct UnitPartMesh {
    godot::Ref<godot::ArrayMesh> mesh;
    godot::Vector3 pivot; // World-space offset from unit feet (s*0.125, z*0.1, -f*0.125)
};

struct UnitModel {
    UnitPartMesh torso;
    UnitPartMesh left_arm;
    UnitPartMesh right_arm;
    UnitPartMesh left_leg;
    UnitPartMesh right_leg;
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
