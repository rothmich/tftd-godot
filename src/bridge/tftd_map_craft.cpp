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
#include <godot_cpp/classes/tween.hpp>
#include <godot_cpp/variant/utility_functions.hpp>
#include <godot_cpp/classes/property_tweener.hpp>

#include <algorithm>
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
