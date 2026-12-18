// Items for the inventory: the 3D models of the item pictures, written out for the Blender script that renders the
// inventory pictures (tools/blender/item_icons.py). They come from the player's own game files and are written only
// to the cache the caller names, never into the project.
#include "bridge/tftd_map_node.h"
#include "mesh/item_model_builder.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <godot_cpp/classes/project_settings.hpp>
#include <godot_cpp/variant/utility_functions.hpp>

using namespace godot;

namespace {

// Paint as the inventory should show it, in sRGB: the picture's own colours for models made from the picture,
// the shader's colour of the strongest material for sculpted ones (which carry no paint of their own).
Color sculpt_colour(const Ref<ShaderMaterial> &mat, const uint8_t *w0, const uint8_t *w1) {
    struct Part {
        const char *param, *fallback;
        Color def;
    };
    static const Part parts[8] = {
        {"col_cloth", nullptr, Color(0.008f, 0.36f, 0.52f)}, {"col_hard", nullptr, Color(0.03f, 0.56f, 0.42f)},
        {"col_rubber", nullptr, Color(0.03f, 0.04f, 0.05f)}, {"col_metal", nullptr, Color(0.42f, 0.48f, 0.52f)},
        {"col_glass", nullptr, Color(0.02f, 0.14f, 0.20f)}, {"col_lamp", nullptr, Color(0.95f, 0.65f, 0.15f)},
        {"col_claw", "col_skin", Color(0.025f, 0.56f, 0.42f)}, {"col_darkskin", nullptr, Color(0.02f, 0.14f, 0.14f)},
    };
    int best = 1;
    int most = -1;
    for (int i = 0; i < 8; ++i) {
        const int w = i < 4 ? w0[i] : w1[i - 4];
        if (w > most) {
            most = w;
            best = i;
        }
    }
    Color c = parts[best].def;
    for (const char *name : {parts[best].param, parts[best].fallback}) {
        if (!name) continue;
        const Variant v = mat.is_valid() ? mat->get_shader_parameter(name) : Variant();
        if (v.get_type() == Variant::VECTOR3) {
            const Vector3 l = v;
            c = Color(l.x, l.y, l.z);
            break;
        }
    }
    return c.linear_to_srgb();
}

int dominant(const uint8_t *w0, const uint8_t *w1) {
    int best = 1, most = -1;
    for (int i = 0; i < 8; ++i) {
        const int w = i < 4 ? w0[i] : w1[i - 4];
        if (w > most) {
            most = w;
            best = i;
        }
    }
    return best;
}

} // namespace

// Writes one binary PLY for each picture of UNITS/BIGOBS.PCK into `dir` (item_NN.ply): position, sRGB paint and the
// material (0 cloth, 1 hard, 2 rubber, 3 metal, 4 glass, 5 lamp, 6 skin, 7 dark skin). Answers how many it wrote.
// The model stands as it is held: muzzle toward -Z, top up (+Y), thickness along X.
int TftdMapNode::export_item_meshes(const String &dir) {
    if (_bigobs.empty()) {
        try {
            _bigobs = tftd::load_bigobs(_tftd_root + "/UNITS/BIGOBS.PCK", _tftd_root + "/UNITS/BIGOBS.TAB", _palette);
        } catch (const std::exception &e) {
            UtilityFunctions::push_error("Item pictures: ", e.what());
            return 0;
        }
    }
    const String out_dir = ProjectSettings::get_singleton()->globalize_path(dir);
    int written = 0;
    // Where each picture is painted in its 32 x 48 frame (x0 y0 x1 y1, ends included), for lining the render up.
    FILE *boxes = std::fopen((out_dir + String("/frames.txt")).utf8().get_data(), "wb");
    for (int i = 0; i < static_cast<int>(_bigobs.size()); ++i) {
        // Made from the picture with its paint as painted, the sculpted weapons too: the truest to the original.
        const tftd::ItemModel model = tftd::build_item_model(_bigobs[i], false, 0.022f, true);
        if (model.near_mesh.is_null() || model.near_mesh->get_surface_count() == 0) continue;
        const Array arrays = model.near_mesh->surface_get_arrays(0);
        const PackedVector3Array verts = arrays[Mesh::ARRAY_VERTEX];
        const PackedColorArray cols = arrays[Mesh::ARRAY_COLOR];
        const PackedByteArray c0 = arrays[Mesh::ARRAY_CUSTOM0];
        const PackedByteArray c1 = arrays[Mesh::ARRAY_CUSTOM1];
        const PackedInt32Array inds = arrays[Mesh::ARRAY_INDEX];
        if (verts.is_empty() || inds.size() < 3) continue;
        const bool sculpted = false;
        const bool weights = c0.size() >= verts.size() * 4 && c1.size() >= verts.size() * 4;

        char name[32];
        std::snprintf(name, sizeof(name), "/item_%02d.ply", i);
        const std::string path = (out_dir + String(name)).utf8().get_data();
        FILE *f = std::fopen(path.c_str(), "wb");
        if (!f) {
            UtilityFunctions::push_error("Cannot write ", String(path.c_str()));
            continue;
        }
        std::fprintf(f, "ply\nformat binary_little_endian 1.0\nelement vertex %d\n"
                        "property float x\nproperty float y\nproperty float z\n"
                        "property uchar red\nproperty uchar green\nproperty uchar blue\nproperty uchar material\n"
                        "element face %d\nproperty list uchar int vertex_indices\nend_header\n",
            static_cast<int>(verts.size()), static_cast<int>(inds.size() / 3));
        for (int v = 0; v < verts.size(); ++v) {
            const Vector3 p = verts[v];
            const float xyz[3] = {p.x, p.y, p.z};
            std::fwrite(xyz, sizeof(float), 3, f);
            const uint8_t zero[4] = {0, 255, 0, 0};
            const uint8_t *w0 = weights ? c0.ptr() + v * 4 : zero;
            const uint8_t *w1 = weights ? c1.ptr() + v * 4 : zero;
            Color c = sculpted || v >= cols.size() ? sculpt_colour(model.material, w0, w1) : cols[v];
            const uint8_t rgbm[4] = {static_cast<uint8_t>(std::lround(std::clamp(c.r, 0.0f, 1.0f) * 255.0f)),
                static_cast<uint8_t>(std::lround(std::clamp(c.g, 0.0f, 1.0f) * 255.0f)),
                static_cast<uint8_t>(std::lround(std::clamp(c.b, 0.0f, 1.0f) * 255.0f)), static_cast<uint8_t>(dominant(w0, w1))};
            std::fwrite(rgbm, 1, 4, f);
        }
        for (int t = 0; t + 2 < inds.size(); t += 3) {
            const uint8_t three = 3;
            const int32_t tri[3] = {inds[t], inds[t + 1], inds[t + 2]};
            std::fwrite(&three, 1, 1, f);
            std::fwrite(tri, sizeof(int32_t), 3, f);
        }
        std::fclose(f);
        ++written;
        if (boxes) {
            int x0 = 99, y0 = 99, x1 = -1, y1 = -1;
            const tftd::BigPicture &pic = _bigobs[i];
            for (int y = 0; y < tftd::BigPicture::HEIGHT; ++y) {
                for (int x = 0; x < tftd::BigPicture::WIDTH; ++x) {
                    if (pic.pixels[y * tftd::BigPicture::WIDTH + x].a == 0) continue;
                    x0 = std::min(x0, x), y0 = std::min(y0, y), x1 = std::max(x1, x), y1 = std::max(y1, y);
                }
            }
            if (x1 >= 0) std::fprintf(boxes, "%d %d %d %d %d\n", i, x0, y0, x1, y1);
        }
    }
    if (boxes) std::fclose(boxes);
    return written;
}
