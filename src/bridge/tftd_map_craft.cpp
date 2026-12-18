// The Triton on the battlefield: one model instead of tile blocks. The rules keep using its tiles. Nothing of it can be
// broken (armour 255), so the model never has to change; only its doors move.
#include "bridge/tftd_map_node.h"
#include "mesh/craft_smooth.h"
#include "mesh/triton_model.h"
#include "mesh/voxel_mesh_builder.h"

#include <godot_cpp/classes/array_mesh.hpp>
#include <godot_cpp/classes/file_access.hpp>
#include <godot_cpp/classes/omni_light3d.hpp>
#include <godot_cpp/classes/resource_loader.hpp>
#include <godot_cpp/classes/shader.hpp>
#include <godot_cpp/classes/shader_material.hpp>
#include <godot_cpp/classes/tween.hpp>
#include <godot_cpp/variant/utility_functions.hpp>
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

// A craft sculpted in Blender (tools/blender/petrel.py). File 'TRM1': u32 size, then that many bytes packed by zlib:
// 16 materials of 5 floats (colour, roughness, metal), then the four parts in the order of TritonPart, each with
// u32 points, u32 indices, positions, normals (3 floats a point), colours (4 bytes a point) and the indices (u32).
struct CraftFile {
    tftd::TritonMesh parts[4];
    PackedColorArray paint;      // of the 16 materials
    PackedVector2Array surface;  // roughness, metal
};

bool read_craft(const String &path, CraftFile &out) {
    const PackedByteArray raw = FileAccess::get_file_as_bytes(path);
    uint32_t size = 0;
    if (raw.size() < 8 || std::memcmp(raw.ptr(), "TRM1", 4) != 0) return false;
    std::memcpy(&size, raw.ptr() + 4, 4);
    const PackedByteArray data = raw.slice(8).decompress(size, FileAccess::COMPRESSION_DEFLATE);
    if (data.size() != static_cast<int64_t>(size) || size < 16 * 20) return false;
    const uint8_t *p = data.ptr();
    size_t at = 0;
    for (int i = 0; i < 16; ++i, at += 20) {
        float m[5];
        std::memcpy(m, p + at, 20);
        out.paint.push_back(Color(m[0], m[1], m[2]));
        out.surface.push_back(Vector2(m[3], m[4]));
    }
    for (auto &part : out.parts) {
        uint32_t n[2];
        if (at + 8 > size) return false;
        std::memcpy(n, p + at, 8);
        at += 8;
        const size_t points = n[0], need = points * 28 + static_cast<size_t>(n[1]) * 4;
        if (at + need > size) return false;
        part.pos.resize(points * 3);
        part.nrm.resize(points * 3);
        part.col.resize(points * 4);
        part.idx.resize(n[1]);
        std::memcpy(part.pos.data(), p + at, points * 12);
        std::memcpy(part.nrm.data(), p + at + points * 12, points * 12);
        std::memcpy(part.col.data(), p + at + points * 24, points * 4);
        std::memcpy(part.idx.data(), p + at + points * 28, static_cast<size_t>(n[1]) * 4);
        at += need;
        for (const uint32_t i : part.idx) {
            if (i >= points) return false;
        }
    }
    return true;
}

} // namespace

// "original": the craft is drawn from the game files. Keep what its parts look like, for show_original_craft().
void TftdMapNode::keep_craft_art(const std::vector<tftd::Sprite32x40> &sprites) {
    _craft_shapes.clear();
    _craft_art.clear();
    if (_field.triton.x < 0 || _craft_model != "original") return;
    _craft_shapes = _tile_shapes;
    // Each tile picture alone does not say how deep its solid is: a wing or a hull side drawn over several tiles came
    // out as separate lumps. The game's collision layers do say it, and they join from tile to tile. So the craft's
    // solids are those layers, and each part's picture is laid on them from the side the game looks from.
    for (size_t i = _field.triton_first; i <= _field.triton_last && i < _mcd_table.size(); ++i) {
        const tftd::McdRecord &rec = _mcd_table[i].rec;
        tftd::TileShape shape;
        shape.voxels.assign(16 * 16 * 12, tftd::TileShape::EMPTY);
        int filled = 0;
        const size_t sprite = _mcd_table[i].sprite_offset + rec.frame[0];
        const tftd::Sprite32x40 *picture = sprite < sprites.size() ? &sprites[sprite] : nullptr;
        for (int z = 0; z < 12; ++z) {
            if (rec.loft[z] == 0 || rec.loft[z] >= _loftemps.size()) continue;
            const tftd::LoftSlice &slice = _loftemps[rec.loft[z]];
            for (int k = 0; k < 256; ++k) {
                if (!slice.is_solid(k % 16, k / 16)) continue;
                // The layers are coarse: a swept wing is a full square in them. The picture has the true outline, so
                // only what lies behind a painted pixel stays.
                const float vx = (k % 16) + 0.5f, vy = (k / 16) + 0.5f, vz = z + 0.5f;
                const int u = static_cast<int>(16.0f + (vx - vy)), v = static_cast<int>(24.5f + 0.5f * (vx + vy) - 2.0f * vz);
                bool painted = picture == nullptr;
                for (int dv = -1; dv <= 1 && !painted; ++dv) { // one pixel of grace: the pictures' edges are ragged, and
                    for (int du = -1; du <= 1 && !painted; ++du) { // a missing pixel would cut a groove between two tiles
                        const int pu = u + du, pv = v + dv;
                        painted = pu >= 0 && pv >= 0 && pu < tftd::Sprite32x40::WIDTH && pv < tftd::Sprite32x40::HEIGHT &&
                                  picture->pixels[pv * tftd::Sprite32x40::WIDTH + pu].a >= 128;
                    }
                }
                if (!painted) continue;
                shape.voxels[z * 256 + k] = tftd::TileShape::PAINTED;
                ++filled;
            }
        }
        if (filled > 0) _craft_shapes[i] = shape;
    }
    _craft_art.resize(_mcd_table.size());
    for (size_t i = _field.triton_first; i <= _field.triton_last && i < _mcd_table.size(); ++i) {
        const size_t sprite = _mcd_table[i].sprite_offset + _mcd_table[i].rec.frame[0];
        if (sprite < sprites.size()) _craft_art[i] = sprites[sprite];
    }
}

// Its tiles keep their heights, which units stand on, but are not drawn with the map.
void TftdMapNode::hide_craft_tiles() {
    if (_field.triton.x < 0) return;
    for (size_t i = _field.triton_first; i <= _field.triton_last && i < _tile_shapes.size(); ++i) {
        _tile_shapes[i].voxels.clear();
        _tile_shapes[i].flat_top = false;
    }
}

void TftdMapNode::show_original_craft() {
    for (int level = 0; level < 2; ++level) {
        if (!_craft_levels[level]) continue;
        const tftd::SmoothMesh m = tftd::build_smooth_craft(_map_data, _craft_shapes, _craft_art, _field.triton_first,
            _field.triton_last, _field.triton.x, _field.triton.y, 10, 20, level);
        Ref<ArrayMesh> mesh;
        mesh.instantiate();
        if (m.idx.size() > 0) {
            Array arrays;
            arrays.resize(Mesh::ARRAY_MAX);
            arrays[Mesh::ARRAY_VERTEX] = m.pos;
            arrays[Mesh::ARRAY_NORMAL] = m.nrm;
            arrays[Mesh::ARRAY_COLOR] = m.col;
            arrays[Mesh::ARRAY_INDEX] = m.idx;
            mesh->add_surface_from_arrays(Mesh::PRIMITIVE_TRIANGLES, arrays);
        }
        _craft_levels[level]->set_mesh(mesh);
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

    _craft_levels[0] = _craft_levels[1] = nullptr;
    if (_craft_model == "original") {
        Ref<ShaderMaterial> paint;
        paint.instantiate();
        paint->set_shader(ResourceLoader::get_singleton()->load("res://shaders/craft_original.gdshader"));
        for (int level = 0; level < 2 && level < static_cast<int>(_level_roots.size()); ++level) {
            auto *node = memnew(MeshInstance3D);
            node->set_name(level == 0 ? "Triton" : "TritonRoof");
            node->set_material_override(paint);
            node->set_position(Vector3(_field.triton.x * tftd::TILE_XY, 0.0f, _field.triton.y * tftd::TILE_XY));
            _level_roots[level]->add_child(node);
            _craft_levels[level] = node;
        }
        show_original_craft();
        return;
    }

    Ref<ShaderMaterial> mat;
    mat.instantiate();
    CraftFile file;
    const bool sculpted = _craft_model != "triton" && read_craft("res://meshes/craft/" + _craft_model + ".bin", file);
    if (sculpted) {
        mat->set_shader(ResourceLoader::get_singleton()->load("res://shaders/craft.gdshader"));
        mat->set_shader_parameter("paint", file.paint);
        mat->set_shader_parameter("surface", file.surface);
    } else {
        if (_craft_model != "triton") UtilityFunctions::push_warning("No craft model '", _craft_model, "': showing the Triton.");
        mat->set_shader(ResourceLoader::get_singleton()->load("res://shaders/triton.gdshader"));
    }
    const Vector3 at(_field.triton.x * tftd::TILE_XY, 0.0f, _field.triton.y * tftd::TILE_XY);
    auto add = [&](tftd::TritonPart part, int level, const char *name) {
        auto *node = memnew(MeshInstance3D);
        node->set_name(name);
        node->set_mesh(to_mesh(sculpted ? file.parts[static_cast<int>(part)] : tftd::build_triton(part)));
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
    if (_craft_levels[0]) { // drawn from the game files: the open door is another part
        show_original_craft();
        return;
    }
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
