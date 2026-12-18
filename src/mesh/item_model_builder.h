#pragma once

#include "loaders/tftd_formats.h"

#include <godot_cpp/classes/array_mesh.hpp>
#include <godot_cpp/classes/shader_material.hpp>
#include <godot_cpp/variant/vector3.hpp>
#include <godot_cpp/variant/transform3d.hpp>
#include <godot_cpp/variant/vector2.hpp>
#include <godot_cpp/variant/string.hpp>
#include <string>
#include <vector>

namespace tftd {

struct ItemDef {
    const char *name;
    int bigobs_index;
    bool two_handed;
    float metres_per_pixel;
};

struct ItemModel {
    godot::Ref<godot::ArrayMesh> near_mesh;
    godot::Ref<godot::ArrayMesh> far_mesh;
    godot::Vector3 grip;   // Local grip origin (0, 0, 0)
    godot::Vector3 muzzle; // Local muzzle tip (pointing along -Z forward)
    godot::Vector3 support; // Where the second hand goes
    godot::Vector2 grip_picture; // the grip in the picture's own pixels (x right, y down)
    godot::Ref<godot::ShaderMaterial> material;
    float length = 0.0f;
    bool two_handed = false;
};

// Item table mapping TFTD names to BIGOBS.PCK indices and handedness.
const std::vector<ItemDef> &get_item_table();
const ItemDef *find_item_def(const std::string &name);

// Builds a 3D item model from a 32x48 BIGOBS picture:
// 8x xBR-style edge-following upscale -> exact 2D EDT -> per-row round/flat thickness
// -> brightness relief (<= 8 mm) -> mirrored height-field mesh with hard-edge normal splitting.
// keep_paint: the picture's colours and glints as painted (for the inventory pictures), not evened out for lighting.
ItemModel build_item_model(const BigPicture &pic, bool two_handed, float metres_per_pixel = 0.022f, bool keep_paint = false);

// Cached wrapper keyed by BIGOBS index so map changes do not rebuild items.
const ItemModel &get_cached_item_model(
    int bigobs_index,
    const std::vector<BigPicture> &bigobs,
    bool two_handed,
    float metres_per_pixel = 0.022f
);

void clear_item_model_cache();

// Where the items modelled in Blender are (item_NN.glb); they replace the models made from the pictures.
void set_item_model_dir(const godot::String &dir);

// A model written by Blender (glTF binary) as one mesh, `place` applied, one surface for each material.
godot::Ref<godot::ArrayMesh> load_glb_mesh(const godot::String &path, const godot::Transform3D &place);

} // namespace tftd
