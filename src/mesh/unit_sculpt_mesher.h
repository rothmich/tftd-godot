#pragma once

#include "mesh/unit_sculpt.h"

#include <array>
#include <godot_cpp/classes/array_mesh.hpp>

namespace tftd {

// Builds a single part mesh (vertices shifted relative to sculpt_pivot).
godot::Ref<godot::ArrayMesh> build_sculpt_mesh(UnitKind kind, UnitPart part, float cell = 0.010f);

// Builds all 7 parts of a unit in parallel using std::thread for the SDF/mesh arrays only,
// then constructs the Godot ArrayMesh objects on the calling thread.
std::array<godot::Ref<godot::ArrayMesh>, 7> build_all_sculpt_meshes(UnitKind kind, float cell = 0.010f);

} // namespace tftd
