#pragma once

#include <godot_cpp/classes/array_mesh.hpp>
#include <godot_cpp/variant/vector3.hpp>

namespace tftd {

enum class HeadStyle { Civilian, Sailor };

// Adds the ready-made human head to a torso mesh made by the sculpt mesher. The head comes from Blender Studio's
// Human Base Meshes (CC0, see project/meshes/README.md); `pivot` is the torso's pivot in sculpt space.
// The short hair is painted on the scalp and raised a little; the eyes get a dark iris.
godot::Ref<godot::ArrayMesh> add_human_head(const godot::Ref<godot::ArrayMesh> &torso, const godot::Vector3 &pivot,
        bool fine, HeadStyle style);

} // namespace tftd
