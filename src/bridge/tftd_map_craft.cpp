// The Triton on the battlefield: one model instead of tile blocks. The rules keep using its tiles. Nothing of it can be
// broken (armour 255), so the model never has to change; only its doors move.
#include "bridge/tftd_map_node.h"
#include "mesh/craft_smooth.h"
#include "mesh/tile_art.h"
#include "mesh/triton_model.h"
#include "mesh/voxel_mesh_builder.h"

#include <godot_cpp/classes/array_mesh.hpp>
#include <godot_cpp/classes/file_access.hpp>
#include <godot_cpp/classes/image.hpp>
#include <godot_cpp/classes/image_texture.hpp>
#include <godot_cpp/classes/omni_light3d.hpp>
#include <godot_cpp/classes/resource_loader.hpp>
#include <godot_cpp/classes/shader.hpp>
#include <godot_cpp/classes/shader_material.hpp>
#include <godot_cpp/classes/base_material3d.hpp>
#include <godot_cpp/classes/mesh_instance3d.hpp>
#include <godot_cpp/classes/tween.hpp>
#include <godot_cpp/variant/utility_functions.hpp>
#include <godot_cpp/core/math.hpp>
#include <godot_cpp/classes/property_tweener.hpp>

#include <algorithm>
#include <map>
#include <memory>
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
    _craft_big.clear();
    const bool generated = craft_is_generated();
    _craft_roles.clear();
    if (_field.triton.x < 0 || (_craft_model != "original" && !generated)) return;
    if (generated) _craft_roles.assign(_mcd_table.size(), 0);
    _craft_shapes = _tile_shapes;
    // Each tile picture alone does not say how deep its solid is: a wing or a hull side drawn over several tiles came
    // out as separate lumps. The game's collision layers do say it, and they join from tile to tile. So the craft's
    // solids are those layers, and each part's picture is laid on them from the side the game looks from.
    for (size_t i = _field.triton_first; i <= _field.triton_last && i < _mcd_table.size(); ++i) {
        const tftd::McdRecord &rec = _mcd_table[i].rec;
        tftd::TileShape shape;
        shape.voxels.assign(16 * 16 * 12, tftd::TileShape::EMPTY);
        int filled = 0;
        for (int z = 0; z < 12; ++z) {
            if (rec.loft[z] == 0 || rec.loft[z] >= _loftemps.size()) continue;
            const tftd::LoftSlice &slice = _loftemps[rec.loft[z]];
            for (int k = 0; k < 256; ++k) {
                if (!slice.is_solid(k % 16, k / 16)) continue;
                shape.voxels[z * 256 + k] = tftd::TileShape::PAINTED;
                ++filled;
            }
        }
        if (generated) {
            // What the rules say the part is. A wall one can see through is a window, an opening wall a door; what
            // stands in a tile is a fitting; what carries units is deck, and its top is where they stand.
            const bool wall = rec.tile_type == 1 || rec.tile_type == 2;
            const bool carries = !wall && (rec.tu_walk != 255 || rec.t_level < 0); // a raised part is stood on at its height
            uint8_t role = 0;
            if (rec.ufo_door || rec.door) role |= tftd::CRAFT_DOOR;
            else if (wall && !rec.stop_los) role |= tftd::CRAFT_WINDOW;
            if (rec.tile_type == 3 && !carries && !rec.big_wall) role |= tftd::CRAFT_FITTING;
            if (carries) role |= tftd::CRAFT_DECK;
            _craft_roles[i] = role;
            if (wall) { // a wall keeps to its edge of the tile: one walks beside it, whatever its collision layers reach
                for (int z = 0; z < 12; ++z) {
                    for (int k = 0; k < 256; ++k) {
                        if ((rec.tile_type == 1 ? k % 16 : k / 16) >= 4) shape.voxels[z * 256 + k] = tftd::TileShape::EMPTY;
                    }
                }
            }
            if (filled == 0 && rec.tile_type == 3 && rec.tu_walk == 255) { // it blocks the tile but has no solid: a fitting
                for (int z = 0; z < 5; ++z) {
                    for (int k = 0; k < 256; ++k) {
                        if (k % 16 >= 3 && k % 16 <= 12 && k / 16 >= 3 && k / 16 <= 12) shape.voxels[z * 256 + k] = tftd::TileShape::PAINTED;
                    }
                }
                filled = 1;
            }
            if (carries && rec.t_level < 0) {
                // One stands on it, though nothing is solid, or nothing under the middle where a unit stands (the
                // Triton's rear chamfer end, 31: a strip along one edge, T -18): a plate over the whole tile.
                bool middle = false;
                for (int z = 0; z < 12 && !middle; ++z) {
                    for (int k = 0; k < 256 && !middle; ++k) {
                        middle = k % 16 >= 5 && k % 16 <= 10 && k / 16 >= 5 && k / 16 <= 10 && shape.voxels[z * 256 + k] != tftd::TileShape::EMPTY;
                    }
                }
                const bool whole = filled == 0 || !middle;
                filled = 1;
                const int top = std::clamp(-rec.t_level / 2, 1, 12);
                for (int k = 0; k < 256; ++k) {
                    bool any = whole || rec.tile_type == 0;
                    for (int z = 0; z < 12 && !any; ++z) any = shape.voxels[z * 256 + k] != tftd::TileShape::EMPTY;
                    for (int z = 0; z < 12; ++z) shape.voxels[z * 256 + k] = any && z < top ? tftd::TileShape::PAINTED : tftd::TileShape::EMPTY;
                }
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
    if (_field.triton.x < 0 || _craft_model == "blender") return; // "blender": its own tiles, modelled piece by piece
    for (size_t i = _field.triton_first; i <= _field.triton_last && i < _tile_shapes.size(); ++i) {
        _tile_shapes[i].voxels.clear();
        _tile_shapes[i].flat_top = false;
    }
}

void TftdMapNode::show_original_craft() {
    // The craft's picture, enlarged like the map's tile pictures, as the surface of all the game's view shows.
    if (_craft_roles.empty()) {
        const int S = tftd::CRAFT_ART, K = tftd::ART_SCALE / S, PW = tftd::Sprite32x40::WIDTH * S, PH = tftd::Sprite32x40::HEIGHT * S;
        if (_craft_big.size() != _craft_art.size()) {
            _craft_big.assign(_craft_art.size(), {});
            for (size_t i = _field.triton_first; i <= _field.triton_last && i < _craft_art.size(); ++i) {
                const std::vector<uint8_t> art = tftd::upscale_tile(_craft_art[i]);
                if (art.size() < static_cast<size_t>(tftd::ART_W) * tftd::ART_H * 4) continue;
                std::vector<uint8_t> &small = _craft_big[i];
                small.assign(static_cast<size_t>(PW) * PH * 4, 0);
                for (int v = 0; v < PH; ++v) {
                    for (int u = 0; u < PW; ++u) {
                        // The enlarged picture is filled out to its corners; what is painted, the original says.
                        if (_craft_art[i].pixels[(v / S) * tftd::Sprite32x40::WIDTH + u / S].a < 128) continue;
                        int sum[3] = {}, n = 0;
                        for (int dv = 0; dv < K; ++dv) {
                            for (int du = 0; du < K; ++du) {
                                const uint8_t *p = &art[(static_cast<size_t>(v * K + dv) * tftd::ART_W + u * K + du) * 4];
                                if (p[3] == 0) continue;
                                sum[0] += p[0]; sum[1] += p[1]; sum[2] += p[2]; ++n;
                            }
                        }
                        if (n == 0) continue;
                        uint8_t *to = &small[(static_cast<size_t>(v) * PW + u) * 4];
                        to[0] = static_cast<uint8_t>(sum[0] / n); to[1] = static_cast<uint8_t>(sum[1] / n); to[2] = static_cast<uint8_t>(sum[2] / n); to[3] = 255;
                    }
                }
            }
        }
        const tftd::CraftPicture pic = tftd::build_craft_picture(_map_data, _craft_big, _field.triton_first, _field.triton_last,
            _field.triton.x, _field.triton.y, _field.craft_cols, _field.craft_rows);
        PackedByteArray bytes;
        bytes.resize(static_cast<int64_t>(pic.rgba.size()));
        std::memcpy(bytes.ptrw(), pic.rgba.data(), pic.rgba.size());
        Ref<Image> img = Image::create_from_data(pic.w, pic.h, false, Image::FORMAT_RGBA8, bytes);
        img->generate_mipmaps();
        const Ref<ImageTexture> tex = ImageTexture::create_from_image(img);
        for (int level = 0; level < 2; ++level) {
            if (!_craft_levels[level]) continue;
            const Ref<ShaderMaterial> mat = _craft_levels[level]->get_material_override();
            if (mat.is_valid()) mat->set_shader_parameter("picture", tex);
        }
    }
    for (int level = 0; level < 2; ++level) {
        if (!_craft_levels[level]) continue;
        std::vector<int> fit;
        const tftd::SmoothMesh m = tftd::build_smooth_craft(_map_data, _craft_shapes, _craft_art, _field.triton_first,
            _field.triton_last, _field.triton.x, _field.triton.y, _field.craft_cols, _field.craft_rows, level, level == 0 && !_craft_fit_told && _craft_roles.empty() ? &fit : nullptr,
            _craft_roles.empty() ? nullptr : &_craft_roles);
        for (size_t k = 0; k + 1 < fit.size(); k += 2) {
            UtilityFunctions::print("Craft from the game files, level ", static_cast<int64_t>(k / 2), ": ", fit[k + 1], " of ", fit[k], " painted pixels have a solid behind them");
        }
        if (!fit.empty()) _craft_fit_told = true;
        Ref<ArrayMesh> mesh;
        mesh.instantiate();
        if (m.idx.size() > 0) {
            Array arrays;
            arrays.resize(Mesh::ARRAY_MAX);
            arrays[Mesh::ARRAY_VERTEX] = m.pos;
            arrays[Mesh::ARRAY_NORMAL] = m.nrm;
            arrays[Mesh::ARRAY_COLOR] = m.col;
            arrays[Mesh::ARRAY_TEX_UV] = m.uv;
            arrays[Mesh::ARRAY_TEX_UV2] = m.shown;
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
    // As in the game (Mapsetup 0041d150), the craft's map blocks and a tile round them start seen, on its levels.
    int top = -1;
    for (const size_t cell : _craft_fog) top = std::max(top, static_cast<int>(cell / (static_cast<size_t>(_map_data.cols) * _map_data.rows)));
    if (_seen.size() == _map_data.tiles.size()) {
        for (int z = 0; z <= top; ++z) {
            for (int y = std::max(0, _field.triton.y - 1); y <= std::min(_map_data.rows - 1, _field.triton.y + _field.craft_rows); ++y) {
                for (int x = std::max(0, _field.triton.x - 1); x <= std::min(_map_data.cols - 1, _field.triton.x + _field.craft_cols); ++x) {
                    const size_t i = (static_cast<size_t>(z) * _map_data.rows + y) * _map_data.cols + x;
                    _seen[i] = tftd::SEEN_ALL;
                    if (_fog[i] == 0) _fog[i] = 128;
                }
            }
        }
    }

    _craft_levels[0] = _craft_levels[1] = nullptr;
    _craft_fit_told = false;
    if (_craft_model == "blender") return; // drawn from its tiles, each piece's model from tools/blender/terrain
    if (_craft_model == "original" || craft_is_generated()) {
        Ref<ShaderMaterial> paint;
        paint.instantiate();
        if (craft_is_generated()) { // the project's own colours
            paint->set_shader(ResourceLoader::get_singleton()->load("res://shaders/craft.gdshader"));
            PackedColorArray colours;
            PackedVector2Array surfaces;
            colours.resize(16);
            surfaces.resize(16);
            for (int i = 0; i < 16; ++i) {
                colours[i] = Color(0.5f, 0.5f, 0.5f);
                surfaces[i] = Vector2(0.6f, 0.2f);
            }
            colours[0] = Color(0.80f, 0.84f, 0.86f); surfaces[0] = Vector2(0.45f, 0.55f); // hull paint
            colours[1] = Color(0.62f, 0.70f, 0.72f); surfaces[1] = Vector2(0.55f, 0.35f); // panels inside
            colours[2] = Color(0.03f, 0.09f, 0.14f); surfaces[2] = Vector2(0.06f, 0.0f);  // glass
            colours[3] = Color(0.86f, 0.58f, 0.12f); surfaces[3] = Vector2(0.50f, 0.40f); // trim
            colours[4] = Color(0.26f, 0.31f, 0.37f); surfaces[4] = Vector2(0.70f, 0.30f); // keel
            colours[5] = Color(0.46f, 0.50f, 0.54f); surfaces[5] = Vector2(0.70f, 0.50f); // deck
            colours[9] = Color(0.15f, 0.85f, 0.65f); // screens
            colours[10] = Color(0.90f, 0.75f, 0.30f); // keys
            colours[14] = Color(1.0f, 0.95f, 0.8f); // lamps
            paint->set_shader_parameter("paint", colours);
            paint->set_shader_parameter("surface", surfaces);
        } else
        paint->set_shader(ResourceLoader::get_singleton()->load("res://shaders/craft_original.gdshader"));
        for (int level = 0; level < 2 && level < static_cast<int>(_level_roots.size()); ++level) {
            auto *node = memnew(MeshInstance3D);
            node->set_name(level == 0 ? "Triton" : "TritonRoof");
            node->set_material_override(paint);
            node->set_position(Vector3(_field.triton.x * tftd::TILE_XY, 0.0f, _field.triton.y * tftd::TILE_XY));
            _level_roots[level]->add_child(node);
            _craft_levels[level] = node;
        }
        if (craft_is_generated()) { // cabin lights: over the decks that have a roof
            int n = 0;
            for (int y = 0; y < _field.craft_rows; ++y) {
                for (int x = 0; x < _field.craft_cols; ++x) {
                    const uint16_t floor = _map_data.at(_field.triton.x + x, _field.triton.y + y, 0).floor;
                    const uint16_t above = _map_data.levels > 1 ? _map_data.at(_field.triton.x + x, _field.triton.y + y, 1).floor : 0;
                    if (floor < _field.triton_first || floor > _field.triton_last || above < _field.triton_first || above > _field.triton_last) continue;
                    if (n++ % 6 != 2) continue;
                    auto *light = memnew(OmniLight3D);
                    light->set_position(Vector3((_field.triton.x + x + 0.5f) * tftd::TILE_XY, 2.0f, (_field.triton.y + y + 0.5f) * tftd::TILE_XY));
                    light->set_color(Color(0.95f, 0.97f, 0.88f));
                    light->set_param(Light3D::PARAM_ENERGY, 0.9f);
                    light->set_param(Light3D::PARAM_RANGE, 6.0f);
                    _level_roots[0]->add_child(light);
                }
            }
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
        cut_at_ceiling(node, level); // the roof's top, above its level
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

namespace {
// What a part's material looks like, so that parts painted alike share a surface: the paint's parameters
// (shaders/terrain_model.gdshader), or a plain material's own colours and finish.
String paint_key(const Ref<Material> &m) {
    if (const Ref<ShaderMaterial> sm = m; sm.is_valid()) {
        String key = "paint";
        key += String(sm->get_shader().is_valid() ? sm->get_shader()->get_path() : String());
        for (const char *p : {"base", "ramp", "ramp_pos", "walk", "foot", "dither", "rough", "metal", "dark", "light", "role", "mottle", "outside", "deck", "wet"}) {
            key += "|" + String(sm->get_shader_parameter(p));
        }
        return key;
    }
    if (const Ref<BaseMaterial3D> bm = m; bm.is_valid()) {
        return "plain|" + String(Variant(bm->get_albedo())) + "|" + String(Variant(bm->get_emission())) + "|" +
            String::num(bm->get_emission_energy_multiplier()) + "|" + String::num(bm->get_roughness()) + "|" +
            String::num(bm->get_metallic()) + "|" + String::num_int64(bm->get_transparency()) + "|" +
            String::num_int64(bm->get_texture(BaseMaterial3D::TEXTURE_ALBEDO).is_valid() ? bm->get_texture(BaseMaterial3D::TEXTURE_ALBEDO)->get_instance_id() : 0);
    }
    return m.is_valid() ? String::num_int64(m->get_instance_id()) : String("none");
}
} // namespace

// The craft alone, for the base's sub pens: a map of nothing but the craft, shown as a battle shows it ("blender": each
// of its pieces modelled in Blender, placed on its tiles), its placed pieces taken out and joined into one mesh (a
// surface for each paint: a few dozen draws instead of hundreds), the map thrown away.
Node3D *TftdMapNode::build_craft_model(const String &tftd_root, const String &craft) {
    auto *map = craft_map(tftd_root, craft);
    return map ? join_models(map, craft) : nullptr;
}

TftdMapNode *TftdMapNode::craft_map(const String &tftd_root, const String &craft) {
    tftd::Battlefield field;
    try {
        field = tftd::craft_alone(tftd_root.utf8().get_data(), craft.utf8().get_data());
    } catch (const std::exception &e) {
        UtilityFunctions::push_warning("No craft '", craft, "' under ", tftd_root, ": ", e.what());
        return nullptr;
    }
    auto *map = memnew(TftdMapNode);
    map->_craft_model = "blender";
    map->_squad_craft = craft;
    map->_field = std::move(field);
    map->_model_only = true;
    map->show_map(tftd_root, map->_field.sets, std::move(map->_field.map), 1, craft);
    return map;
}

// The map an alien sub is fought on, by its type (OpenXcom's xcom2 ufos.rul, battlescapeTerrainData; every one of them
// counts BLANKS, UEXT2, UEXT3, UINT1, UINT2, UINT3).
String TftdMapNode::uso_map(const String &uso_type) {
    String key = uso_type.strip_edges().to_upper().replace(" ", "_");
    if (key.begins_with("STR_")) key = key.substr(4);
    static const char *const MAPS[][2] = {
        {"SURVEY_SHIP", "UFO01"}, {"ESCORT", "UFO02"}, {"CRUISER", "UFO03"}, {"HEAVY_CRUISER", "UFO04"},
        {"HUNTER", "UFO05"}, {"BATTLESHIP", "UFO06"}, {"DREADNOUGHT", "UFO07"}, {"FLEET_SUPPLY_CRUISER", "UFO08"},
    };
    for (const auto &m : MAPS) {
        if (key == m[0] || key == m[1]) return m[1];
    }
    return String();
}

// An alien sub alone, for the interception: a map of nothing but the sub (its map as the battle sets it down, with the
// battle's sets), shown as the battle shows it at that depth (the depth's palette, D<depth>.LBM, and its silt) - its
// Blender pieces with the battle's worn paint and glowing lamps, and any part that has no model from its picture with
// the battle's own terrain shader - all joined into one mesh as build_craft_model does. On these maps the only parts
// with no model are UINT3 11 to 13, whose pictures hold a single dot each: the battle draws them as nothing, and so does
// the model. The maps do not all lay their subs out bow north, so each type's bow is turned to -Z (uso_bow): the Hull
// turned under the node, its mesh and paint kept on the map's own axes, so the paint's checks and tones fall as before.
namespace {
struct UsoKept { Ref<Mesh> mesh; Vector3 size; int64_t parts = 0; };
std::map<std::string, UsoKept> &uso_kept() {
    static std::map<std::string, UsoKept> kept; // the game's folder, the map and the depth -> its model's mesh
    return kept;
}

// How far each sub is turned about +Y (degrees) to bring its bow, as its map lays it out, to -Z (north on the map).
// UFO01 Survey Ship, UFO04 Heavy Cruiser and UFO06 Battleship point west: their spike or forked nose to -X, their
// hulls mirrored about the east-west line, flat to the east. UFO02 Escort is mirrored about its north-west to
// south-east diagonal, its square north-west corner the prow, its wide chamfer the stern. The Cruiser's nose, the
// Hunter's arrowhead, the Dreadnought's notched south (its stern) and the Fleet Supply Cruiser's neck: north already.
float uso_bow(const String &map_name) {
    if (map_name == "UFO01" || map_name == "UFO04" || map_name == "UFO06") return -90.0f;
    if (map_name == "UFO02") return -45.0f;
    return 0.0f;
}

// The sub's node: its joined mesh as "Hull", turned bow to -Z; meta "size" its box on the node's own axes (as turned),
// "hull_size" the mesh's own, "bow_turn" the turn in degrees.
Node3D *uso_node(const String &map_name, const UsoKept &k, bool cached, int depth) {
    auto *out = memnew(Node3D);
    out->set_name(map_name);
    auto *hull = memnew(MeshInstance3D);
    hull->set_name("Hull");
    hull->set_mesh(k.mesh);
    const float turn = uso_bow(map_name);
    hull->set_rotation_degrees(Vector3(0, turn, 0));
    out->add_child(hull);
    const float r = Math::deg_to_rad(turn);
    const float c = Math::abs(Math::cos(r)), s = Math::abs(Math::sin(r));
    out->set_meta("size", Vector3(k.size.x * c + k.size.z * s, k.size.y, k.size.x * s + k.size.z * c));
    out->set_meta("hull_size", k.size);
    out->set_meta("bow_turn", turn);
    out->set_meta("parts", k.parts);
    out->set_meta("map", map_name);
    out->set_meta("depth", depth);
    out->set_meta("cached", cached);
    return out;
}
} // namespace

void TftdMapNode::clear_uso_cache() {
    uso_kept().clear();
    clear_kept_surfaces();
}

float TftdMapNode::uso_bow_turn(const String &map_name) { return uso_bow(map_name); }

Node3D *TftdMapNode::build_uso_model(const String &tftd_root, const String &uso_type, int depth) {
    const String map_name = uso_map(uso_type);
    if (map_name.is_empty()) {
        UtilityFunctions::push_warning("No alien sub of the type '", uso_type, "'");
        return nullptr;
    }
    depth = std::clamp(depth, 0, 3);
    const std::string cache_key = std::string((tftd_root + String("|") + map_name + String("|") + String::num_int64(depth)).utf8().get_data());
    if (const auto it = uso_kept().find(cache_key); it != uso_kept().end()) return uso_node(map_name, it->second, true, depth);
    tftd::Battlefield field;
    try {
        field = tftd::uso_alone(tftd_root.utf8().get_data(), map_name.utf8().get_data());
    } catch (const std::exception &e) {
        UtilityFunctions::push_warning("No alien sub '", map_name, "' under ", tftd_root, ": ", e.what());
        return nullptr;
    }
    auto *map = memnew(TftdMapNode);
    map->_craft_model = "blender";
    map->_field = std::move(field);
    map->_model_only = true;
    map->_model_pictures = true;
    map->show_map(tftd_root, map->_field.sets, std::move(map->_field.map), depth, map_name);
    Node3D *joined = join_models(map, map_name);
    if (!joined) return nullptr;
    auto *hull = Object::cast_to<MeshInstance3D>(joined->get_node_or_null(NodePath("Hull")));
    const UsoKept k{hull ? hull->get_mesh() : Ref<Mesh>(), joined->get_meta("size"), joined->get_meta("parts")};
    memdelete(joined);
    if (k.mesh.is_null()) return nullptr;
    uso_kept()[cache_key] = k;
    return uso_node(map_name, k, false, depth);
}

// The pieces a model-only map placed (and with _model_pictures the tiles' pictures' chunks), where they stand in it,
// taken out and joined into one mesh (a surface for each paint: a few dozen draws instead of hundreds); the map freed.
Node3D *TftdMapNode::join_models(TftdMapNode *map, const String &name) {
    std::vector<JoinPart> parts;
    AABB box;
    int pieces = 0;
    for (Node3D *level : map->_level_roots) {
        if (!level) continue;
        for (int i = 0; i < level->get_child_count(); ++i) {
            auto *child = Object::cast_to<Node3D>(level->get_child(i));
            if (!child) continue;
            const String kind = child->get_name();
            if (map->_model_pictures && kind.begins_with("Chunk_")) { // the parts drawn from their pictures
                add_join_parts(level, child, true, parts, &box, pieces);
                continue;
            }
            if (kind.begins_with("Models_")) add_join_parts(level, child, false, parts, &box, pieces);
        }
    }
    const Ref<ShaderMaterial> pictures = map->_terrain_mat;
    memdelete(map);
    if (pieces == 0) {
        UtilityFunctions::push_warning("No Blender models of '", name, "' (cache/terrain/models)");
        return nullptr;
    }
    const Vector3 middle(box.position.x + box.size.x * 0.5f, box.position.y, box.position.z + box.size.z * 0.5f);
    std::vector<std::pair<String, Ref<Material>>> paints;
    const Ref<ArrayMesh> joined = join_parts(parts, middle, pictures, paints);
    auto *out = memnew(Node3D);
    out->set_name(name);
    auto *hull = memnew(MeshInstance3D);
    hull->set_name("Hull");
    hull->set_mesh(joined);
    out->add_child(hull);
    out->set_meta("size", box.size);
    out->set_meta("parts", static_cast<int64_t>(pieces));
    return out;
}

// The parts under `child` of a level root (a chunk of pictures, or a chunk's Models_ node), where they stand on the
// map, added to `parts` (and their box to `box`, if given; `pieces` counts the models).
void TftdMapNode::add_join_parts(Node3D *level, Node3D *child, bool pictures, std::vector<JoinPart> &parts, AABB *box, int &pieces) {
    if (!level || !child) return;
    auto grow = [&](const AABB &b) {
        if (box) *box = parts.empty() ? b : box->merge(b);
    };
    if (pictures) {
        auto *chunk = Object::cast_to<MeshInstance3D>(child);
        if (!chunk || chunk->get_mesh().is_null() || chunk->get_mesh()->get_surface_count() == 0) return;
        const Transform3D xf = level->get_transform() * chunk->get_transform();
        grow(xf.xform(chunk->get_mesh()->get_aabb()));
        parts.push_back({chunk->get_mesh(), xf, Vector3i(), true});
        return;
    }
    for (int k = 0; k < child->get_child_count(); ++k) {
        auto *part = Object::cast_to<MeshInstance3D>(child->get_child(k));
        if (!part || part->get_mesh().is_null()) continue;
        const Transform3D xf = level->get_transform() * child->get_transform() * part->get_transform();
        grow(xf.xform(part->get_mesh()->get_aabb()));
        parts.push_back({part->get_mesh(), xf, Vector3i(part->get_meta("tile", Vector3i())), false});
        ++pieces;
    }
}

// Parts joined: their footprint's middle (`middle`, on the map) at the origin. Each paint's parts in one surface, each
// vertex keeping its height in its own piece in UV2.x and its tile in UV2.y (x + 256 y + 65536 level), and each paint a
// copy of the battle's that lays what it lays by place on the model's own coordinates instead of the world's
// (own_checks; own_space for the pictures; the grain triplanar in model space): it stays put on a model that moves,
// and shrinks with it, so the model shows the battle's colours and pattern, smaller. `own_offset` takes a vertex
// back to where it lay on the map: the paint's tiles, plates and checks fall as in the battle. `paints` keeps the
// paints made (by key), so meshes joined one after another share them.
Ref<ArrayMesh> TftdMapNode::join_parts(const std::vector<JoinPart> &parts, const Vector3 &middle, const Ref<ShaderMaterial> &pictures,
        std::vector<std::pair<String, Ref<Material>>> &paints) {
    const Transform3D shift(Basis(), -middle);
    struct Piece { const JoinSurface *data; Transform3D xf; Basis nb; float code; };
    struct Paint { String key; Ref<Material> mat; std::vector<Piece> pieces; int64_t verts = 0, indices = 0; };
    std::vector<Paint> by_paint;
    std::vector<std::unique_ptr<JoinSurface>> own_data; // the pictures' chunks: new meshes after every hit, not kept
    std::map<uint64_t, String> keys; // each material's paint key, worked out once
    for (const JoinPart &part : parts) {
        const Ref<Mesh> &mesh = part.mesh;
        const Transform3D xf = shift * part.at;
        const Basis nb = xf.basis.inverse().transposed();
        const float code = static_cast<float>(part.tile.x + 256 * part.tile.y + 65536 * part.tile.z);
        for (int s = 0; s < mesh->get_surface_count(); ++s) {
            if (const Ref<ArrayMesh> am = mesh; am.is_valid() && am->surface_get_primitive_type(s) != Mesh::PRIMITIVE_TRIANGLES) continue;
            const Ref<Material> mat = part.pictures ? Ref<Material>(pictures) : mesh->surface_get_material(s);
            String key = "pictures";
            if (!part.pictures) {
                const uint64_t id = mat.is_valid() ? mat->get_instance_id() : 0;
                const auto known = keys.find(id);
                key = known != keys.end() ? known->second : (keys[id] = paint_key(mat));
            }
            Paint *p = nullptr;
            for (Paint &q : by_paint) {
                if (q.key == key) p = &q;
            }
            if (!p) {
                Ref<Material> own;
                for (const auto &kept : paints) {
                    if (kept.first == key) own = kept.second;
                }
                if (own.is_null()) {
                    own = mat;
                    if (const Ref<ShaderMaterial> sm = mat; sm.is_valid()) {
                        Ref<ShaderMaterial> c = sm->duplicate();
                        c->set_shader_parameter(part.pictures ? "own_space" : "own_checks", true);
                        c->set_shader_parameter("own_offset", middle);
                        own = c;
                    } else if (const Ref<BaseMaterial3D> bm = mat; bm.is_valid() && bm->get_flag(BaseMaterial3D::FLAG_UV1_USE_WORLD_TRIPLANAR)) {
                        Ref<BaseMaterial3D> c = bm->duplicate();
                        c->set_flag(BaseMaterial3D::FLAG_UV1_USE_WORLD_TRIPLANAR, false);
                        own = c;
                    }
                    paints.push_back({key, own});
                }
                by_paint.push_back({key, own});
                p = &by_paint.back();
            }
            const JoinSurface *data = nullptr;
            if (part.pictures) {
                own_data.push_back(std::make_unique<JoinSurface>(read_surface(mesh, s)));
                data = own_data.back().get();
            } else {
                data = &kept_surface(mesh, s);
            }
            p->pieces.push_back({data, xf, nb, code});
            p->verts += data->v.size();
            p->indices += data->idx.is_empty() ? data->v.size() : data->idx.size();
        }
    }
    Ref<ArrayMesh> joined;
    joined.instantiate();
    for (Paint &p : by_paint) {
        if (p.verts == 0) continue;
        PackedVector3Array v, n;
        PackedVector2Array uv, uv2;
        PackedColorArray col;
        PackedInt32Array idx;
        v.resize(p.verts), n.resize(p.verts), uv.resize(p.verts), uv2.resize(p.verts), idx.resize(p.indices);
        const bool with_col = p.key == "pictures";
        if (with_col) col.resize(p.verts);
        Vector3 *pv = v.ptrw(), *pn = n.ptrw();
        Vector2 *puv = uv.ptrw(), *puv2 = uv2.ptrw();
        Color *pc = with_col ? col.ptrw() : nullptr;
        int32_t *pi = idx.ptrw();
        int64_t at = 0, at_i = 0;
        for (const Piece &piece : p.pieces) {
            const JoinSurface &d = *piece.data;
            const int64_t count = d.v.size();
            const Vector3 *sv = d.v.ptr(), *sn = d.n.ptr();
            const Vector2 *suv = d.uv.ptr();
            const Color *sc = d.col.ptr();
            const int64_t nn = d.n.size(), nuv = d.uv.size(), ncol = d.col.size(); // asked once: each asking is a call into the engine
            for (int64_t i = 0; i < count; ++i) {
                pv[at + i] = piece.xf.xform(sv[i]);
                pn[at + i] = i < nn ? piece.nb.xform(sn[i]).normalized() : Vector3(0, 1, 0);
                puv[at + i] = i < nuv ? suv[i] : Vector2();
                puv2[at + i] = Vector2(sv[i].y, piece.code);
                if (pc) pc[at + i] = i < ncol ? sc[i] : Color(0, 0, 0, 1); // the pictures: which part a face is of
            }
            const int32_t first = static_cast<int32_t>(at);
            const int64_t ni = d.idx.size();
            if (ni == 0) {
                for (int64_t i = 0; i < count; ++i) pi[at_i++] = first + static_cast<int32_t>(i);
            } else {
                const int32_t *si = d.idx.ptr();
                for (int64_t i = 0; i < ni; ++i) pi[at_i++] = first + si[i];
            }
            at += count;
        }
        Array arrays;
        arrays.resize(Mesh::ARRAY_MAX);
        arrays[Mesh::ARRAY_VERTEX] = v;
        arrays[Mesh::ARRAY_NORMAL] = n;
        arrays[Mesh::ARRAY_TEX_UV] = uv;
        arrays[Mesh::ARRAY_TEX_UV2] = uv2;
        if (with_col) arrays[Mesh::ARRAY_COLOR] = col;
        arrays[Mesh::ARRAY_INDEX] = idx;
        joined->add_surface_from_arrays(Mesh::PRIMITIVE_TRIANGLES, arrays);
        joined->surface_set_material(joined->get_surface_count() - 1, p.mat);
    }
    return joined;
}

// A surface's arrays, read once: reading them back from a mesh is slow, and the pieces are the same few dozen models
// placed again and again (kept until clear_uso_cache).
TftdMapNode::JoinSurface TftdMapNode::read_surface(const Ref<Mesh> &mesh, int surface) {
    const Array arrays = mesh->surface_get_arrays(surface);
    JoinSurface d;
    d.v = arrays[Mesh::ARRAY_VERTEX];
    d.n = arrays[Mesh::ARRAY_NORMAL];
    d.uv = arrays[Mesh::ARRAY_TEX_UV];
    d.col = arrays[Mesh::ARRAY_COLOR];
    d.idx = arrays[Mesh::ARRAY_INDEX];
    return d;
}

namespace {
struct KeptSurfaces { Ref<Mesh> mesh; std::vector<std::unique_ptr<TftdMapNode::JoinSurface>> surfaces; };
std::map<uint64_t, KeptSurfaces> &kept_surfaces() {
    static std::map<uint64_t, KeptSurfaces> kept; // by the mesh's instance id; the mesh kept with them
    return kept;
}
} // namespace

const TftdMapNode::JoinSurface &TftdMapNode::kept_surface(const Ref<Mesh> &mesh, int surface) {
    KeptSurfaces &k = kept_surfaces()[mesh->get_instance_id()];
    if (k.mesh.is_null()) k.mesh = mesh;
    if (static_cast<int>(k.surfaces.size()) <= surface) k.surfaces.resize(surface + 1);
    if (!k.surfaces[surface]) k.surfaces[surface] = std::make_unique<JoinSurface>(read_surface(mesh, surface));
    return *k.surfaces[surface];
}

void TftdMapNode::clear_kept_surfaces() { kept_surfaces().clear(); }

// The tiles a craft's map fills (MAPS/<craft>.MAP, anything but the two blanks every map counts first), in the battle's
// units: x across (its columns), y along (its rows). Zero if the map cannot be read. An alien sub's by its type too.
Vector2 TftdMapNode::craft_footprint(const String &tftd_root, const String &craft) {
    const String sub = uso_map(craft);
    const String file = sub.is_empty() ? craft : sub;
    tftd::MapData m;
    try {
        m = tftd::load_map((tftd_root + String("/MAPS/") + file + String(".MAP")).utf8().get_data());
    } catch (const std::exception &) {
        return Vector2();
    }
    int lo_x = m.cols, lo_y = m.rows, hi_x = -1, hi_y = -1;
    for (int z = 0; z < m.levels; ++z) {
        for (int y = 0; y < m.rows; ++y) {
            for (int x = 0; x < m.cols; ++x) {
                const tftd::MapTile &t = m.at(x, y, z);
                if (t.floor > 1 || t.west_wall > 1 || t.north_wall > 1 || t.object > 1) {
                    lo_x = std::min(lo_x, x), lo_y = std::min(lo_y, y), hi_x = std::max(hi_x, x), hi_y = std::max(hi_y, y);
                }
            }
        }
    }
    if (hi_x < 0) return Vector2();
    return Vector2((hi_x - lo_x + 1) * tftd::TILE_XY, (hi_y - lo_y + 1) * tftd::TILE_XY);
}
