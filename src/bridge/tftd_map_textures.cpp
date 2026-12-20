// The enlarged tile pictures and what terrain.gdshader needs to know about them.
#include "bridge/tftd_map_node.h"
#include "mesh/tile_art.h"

#include <algorithm>
#include <atomic>
#include <cstring>
#include <godot_cpp/classes/image.hpp>
#include <godot_cpp/classes/resource_loader.hpp>
#include <godot_cpp/classes/shader.hpp>
#include <godot_cpp/classes/texture2d_array.hpp>
#include <godot_cpp/variant/typed_array.hpp>
#include <thread>

using namespace godot;

namespace {

Ref<Image> image_from(const std::vector<uint8_t> &rgba, int w, int h) {
    PackedByteArray bytes;
    bytes.resize(static_cast<int64_t>(rgba.size()));
    std::memcpy(bytes.ptrw(), rgba.data(), rgba.size());
    Ref<Image> img = Image::create_from_data(w, h, false, Image::FORMAT_RGBA8, bytes);
    img->generate_mipmaps();
    return img;
}

Ref<ImageTexture> grain_texture() { // the same for every map; freed with the last map node
    static std::vector<uint8_t> grain = tftd::make_grain();
    return ImageTexture::create_from_image(image_from(grain, tftd::GRAIN_SIZE, tftd::GRAIN_SIZE));
}

} // namespace

void TftdMapNode::make_tile_art(const std::vector<tftd::Sprite32x40> &sprites, const std::vector<std::string> &set_of_sprite) {
    // Only pictures this map can show: the parts on it, and what they break or open into.
    std::vector<uint8_t> part_used(_mcd_table.size(), 0);
    std::vector<size_t> open = {1}; // scorched earth
    for (const tftd::MapTile &t : _map_data.tiles) {
        for (const uint16_t part : {t.floor, t.west_wall, t.north_wall, t.object}) open.push_back(part);
    }
    std::vector<int> layer_of(sprites.size(), -1);
    std::vector<size_t> used;
    while (!open.empty()) {
        const size_t part = open.back();
        open.pop_back();
        if (part == 0 || part >= _mcd_table.size() || part_used[part]) continue;
        part_used[part] = 1;
        if (_model_only && part < _tile_shapes.size() && _tile_shapes[part].modelled) continue; // a model alone: drawn by its model
        const auto &mcd = _mcd_table[part];
        if (mcd.rec.die_mcd) open.push_back(mcd.mcd_offset + mcd.rec.die_mcd);
        if (mcd.rec.ufo_door || mcd.rec.door) open.push_back(mcd.mcd_offset + mcd.rec.alt_mcd);
        const size_t sprite = mcd.sprite_offset + mcd.rec.frame[0];
        if (sprite < sprites.size() && layer_of[sprite] < 0) {
            layer_of[sprite] = static_cast<int>(used.size());
            used.push_back(sprite);
        }
    }
    if (used.empty()) return;

    std::vector<std::vector<uint8_t>> art(used.size());
    std::atomic<size_t> next{0};
    auto work = [&] {
        for (size_t i; (i = next++) < used.size();) art[i] = tftd::upscale_tile(sprites[used[i]]);
    };
    std::vector<std::thread> helpers;
    for (unsigned n = std::min<size_t>(std::thread::hardware_concurrency(), used.size()); n > 1; --n) helpers.emplace_back(work);
    work();
    for (std::thread &t : helpers) t.join();

    TypedArray<Image> layers;
    for (const auto &a : art) layers.push_back(image_from(a, tftd::ART_W, tftd::ART_H));
    Ref<Texture2DArray> pictures;
    pictures.instantiate();
    pictures->create_from_images(layers);

    // Two pixels per picture: layer, grain, roughness, relief; runs into its neighbours.
    Ref<Image> info = Image::create(2, static_cast<int>(sprites.size()), false, Image::FORMAT_RGBAF);
    for (size_t i = 0; i < sprites.size(); ++i) {
        const tftd::Surface s = tftd::surface_of(set_of_sprite[i]);
        info->set_pixel(0, static_cast<int>(i), Color(static_cast<float>(std::max(0, layer_of[i])), s.grain, s.roughness, s.relief));
        info->set_pixel(1, static_cast<int>(i), Color(s.seamless ? 1.0f : 0.0f, 0, 0, 1));
    }
    _tops_image = Image::create(_map_data.cols, _map_data.rows * _map_data.levels, false, Image::FORMAT_RGBF);
    _tops_texture = ImageTexture::create_from_image(_tops_image);
    for (int z = 0; z < _map_data.levels; ++z) show_tops(0, 0, _map_data.cols, _map_data.rows, z);

    _terrain_mat->set_shader_parameter("art_tex", pictures);
    _terrain_mat->set_shader_parameter("info_tex", ImageTexture::create_from_image(info));
    _terrain_mat->set_shader_parameter("tops_tex", _tops_texture);
    _terrain_mat->set_shader_parameter("grain_tex", grain_texture());
}

// Where a tile is level all over, its neighbours can run into it: picture (-1: none), picture row of the corner of that
// top, height in layers.
void TftdMapNode::show_tops(int x0, int y0, int x1, int y1, int level) {
    if (_tops_image.is_null()) return;
    for (int y = y0; y < std::min<int>(y1, _map_data.rows); ++y) {
        for (int x = x0; x < std::min<int>(x1, _map_data.cols); ++x) {
            const tftd::MapTile &t = _map_data.at(x, y, level);
            const bool filled = t.object && t.object < _tile_shapes.size() && _tile_shapes[t.object].ground;
            const size_t part = filled ? t.object : t.floor;
            Color c(-1, 0, 0);
            if (part && part < _tile_shapes.size() && _tile_shapes[part].flat_top) {
                const tftd::TileShape &s = _tile_shapes[part];
                const float height = *std::max_element(s.top.begin(), s.top.end());
                // Half a step up, as build_chunk_mesh does.
                c = Color(static_cast<float>(_mcd_table[part].sprite_offset + _mcd_table[part].rec.frame[0]), s.art_row - 2.0f * (height + 0.5f), height);
            }
            _tops_image->set_pixel(x, level * _map_data.rows + y, c);
        }
    }
    _tops_texture->update(_tops_image);
}

void TftdMapNode::apply_terrain_shader() {
    if (_terrain_mat.is_null()) return;
    _terrain_mat->set_shader(ResourceLoader::get_singleton()->load(
        _textures_enhanced ? "res://shaders/terrain.gdshader" : "res://shaders/tftd_fog.gdshader"));
}

void TftdMapNode::set_textures_enhanced(bool v) {
    _textures_enhanced = v;
    apply_terrain_shader();
    apply_wear(); // the original pictures: the models plain too
}

bool TftdMapNode::get_textures_enhanced() const { return _textures_enhanced; }
