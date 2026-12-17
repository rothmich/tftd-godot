#pragma once

#include "mesh/unit_model_builder.h"

namespace tftd {

// Reads res://meshes/creatures/<name>_near.bin and _far.bin, written by tools/blender/creature.py, into a whole unit:
// meshes, joints, material. Returns an invalid model if there is no such file.
UnitModel load_creature(const char *name);

} // namespace tftd
