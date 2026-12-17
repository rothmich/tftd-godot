// The Triton on the battlefield: one model instead of tile blocks. The rules keep using its tiles. Nothing of it can be
// broken (armour 255), so the model never has to change; only its doors move.
#include "bridge/tftd_map_node.h"
#include "mesh/triton_model.h"
#include "mesh/voxel_mesh_builder.h"

#include <godot_cpp/classes/array_mesh.hpp>
#include <godot_cpp/classes/omni_light3d.hpp>
#include <godot_cpp/classes/resource_loader.hpp>
#include <godot_cpp/classes/shader.hpp>
#include <godot_cpp/classes/shader_material.hpp>
#include <godot_cpp/classes/tween.hpp>
#include <godot_cpp/classes/property_tweener.hpp>

#include <cstring>

using namespace godot;

namespace {

Ref<ArrayMesh> to_mesh(const tftd::TritonMesh &m) {
    Ref<ArrayMesh> mesh;
    mesh.instantiate();
    const int64_t n = static_cast<int64_t>(m.pos.size() / 3);
    if (n == 0 || m.idx.empty()) return mesh;
    PackedVector3Array pos, nrm;
    PackedColorArray col;
    PackedInt32Array idx;
    pos.resize(n);
    nrm.resize(n);
    col.resize(n);
    idx.resize(static_cast<int64_t>(m.idx.size()));
    for (int64_t i = 0; i < n; ++i) {
        pos[i] = Vector3(m.pos[i * 3], m.pos[i * 3 + 1], m.pos[i * 3 + 2]);
        nrm[i] = Vector3(m.nrm[i * 3], m.nrm[i * 3 + 1], m.nrm[i * 3 + 2]);
        col[i] = Color(m.col[i * 4] / 255.0f, m.col[i * 4 + 1] / 255.0f, 0.0f, 1.0f);
    }
    std::memcpy(idx.ptrw(), m.idx.data(), m.idx.size() * sizeof(uint32_t));
    Array arrays;
    arrays.resize(Mesh::ARRAY_MAX);
    arrays[Mesh::ARRAY_VERTEX] = pos;
    arrays[Mesh::ARRAY_NORMAL] = nrm;
    arrays[Mesh::ARRAY_COLOR] = col;
    arrays[Mesh::ARRAY_INDEX] = idx;
    mesh->add_surface_from_arrays(Mesh::PRIMITIVE_TRIANGLES, arrays);
    return mesh;
}

constexpr float DOOR_WAY = 1.85f; // how far each panel slides into the side

} // namespace

// Its tiles keep their heights, which units stand on, but are not drawn.
void TftdMapNode::hide_craft_tiles() {
    if (_field.triton.x < 0) return;
    for (size_t i = _field.triton_first; i <= _field.triton_last && i < _tile_shapes.size(); ++i) {
        _tile_shapes[i].voxels.clear();
        _tile_shapes[i].flat_top = false;
    }
}

void TftdMapNode::add_craft() {
    _craft_fog.clear();
    _craft_doors[0] = _craft_doors[1] = nullptr;
    if (_field.triton.x < 0) return;

    for (int z = 0; z < _map_data.levels; ++z) {
        for (int y = 0; y < _map_data.rows; ++y) {
            for (int x = 0; x < _map_data.cols; ++x) {
                const auto &t = _map_data.at(x, y, z);
                if (is_craft_part(t.floor) || is_craft_part(t.west_wall) || is_craft_part(t.north_wall) || is_craft_part(t.object)) {
                    _craft_fog.push_back((static_cast<size_t>(z) * _map_data.rows + y) * _map_data.cols + x);
                }
            }
        }
    }

    Ref<ShaderMaterial> mat;
    mat.instantiate();
    mat->set_shader(ResourceLoader::get_singleton()->load("res://shaders/triton.gdshader"));
    const Vector3 at(_field.triton.x * tftd::TILE_XY, 0.0f, _field.triton.y * tftd::TILE_XY);
    auto add = [&](tftd::TritonPart part, int level, const char *name) {
        auto *node = memnew(MeshInstance3D);
        node->set_name(name);
        node->set_mesh(to_mesh(tftd::build_triton(part)));
        node->set_material_override(mat);
        node->set_position(at);
        _level_roots[level]->add_child(node);
        return node;
    };
    add(tftd::TritonPart::HULL, 0, "Triton");
    _craft_doors[0] = add(tftd::TritonPart::DOOR_A, 0, "TritonDoorA");
    _craft_doors[1] = add(tftd::TritonPart::DOOR_B, 0, "TritonDoorB");
    if (_level_roots.size() > 1) add(tftd::TritonPart::ROOF, 1, "TritonRoof");
    for (const float z : {7.0f, 14.0f}) { // cabin lights
        auto *light = memnew(OmniLight3D);
        light->set_position(at + Vector3(10.4f, 2.1f, z));
        light->set_color(Color(0.95f, 0.97f, 0.88f));
        light->set_param(Light3D::PARAM_ENERGY, 1.1f);
        light->set_param(Light3D::PARAM_RANGE, 6.0f);
        light->set_shadow(true);
        _level_roots[0]->add_child(light);
    }
    show_craft_doors(true);
}

void TftdMapNode::show_craft_doors(bool at_once) {
    if (!_craft_doors[0]) return;
    const Vector3 home(_field.triton.x * tftd::TILE_XY, 0.0f, _field.triton.y * tftd::TILE_XY);
    // The two leaves are the west walls of the tiles (6, 6) and (6, 7) and open together.
    const uint16_t leaf = _map_data.at(_field.triton.x + 6, _field.triton.y + 6, 0).west_wall;
    const float way = tftd::DoorKeeper::is_closed_door(_mcd_table, leaf) && _mcd_table[leaf].rec.ufo_door ? 0.0f : DOOR_WAY;
    for (int i = 0; i < 2; ++i) {
        const Vector3 to = home + Vector3(0.0f, 0.0f, i == 0 ? -way : way);
        if (at_once || !is_inside_tree()) {
            _craft_doors[i]->set_position(to);
        } else {
            _craft_doors[i]->create_tween()->tween_property(_craft_doors[i], "position", to, 0.35);
        }
    }
}
