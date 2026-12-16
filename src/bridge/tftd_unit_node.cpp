#include "bridge/tftd_unit_node.h"

#include <algorithm>
#include <cmath>
#include <godot_cpp/classes/base_material3d.hpp>
#include <godot_cpp/classes/geometry_instance3d.hpp>
#include <godot_cpp/classes/image.hpp>
#include <godot_cpp/variant/packed_byte_array.hpp>

using namespace godot;

static void blit_over(tftd::Sprite32x40 &dst, const tftd::Sprite32x40 &src, int dy = 0) {
    constexpr int W = tftd::Sprite32x40::WIDTH;
    for (int y = std::max(0, dy); y < tftd::Sprite32x40::HEIGHT; ++y) {
        for (int x = 0; x < W; ++x) {
            const auto &p = src.pixels[(y - dy) * W + x];
            if (p.a > 0) dst.pixels[y * W + x] = p;
        }
    }
}

static Ref<ImageTexture> sprite_to_texture(const tftd::Sprite32x40 &spr) {
    PackedByteArray bytes;
    bytes.resize(tftd::Sprite32x40::WIDTH * tftd::Sprite32x40::HEIGHT * 4);
    uint8_t *dst = bytes.ptrw();

    for (size_t i = 0; i < spr.pixels.size(); ++i) {
        dst[i * 4 + 0] = spr.pixels[i].r;
        dst[i * 4 + 1] = spr.pixels[i].g;
        dst[i * 4 + 2] = spr.pixels[i].b;
        dst[i * 4 + 3] = spr.pixels[i].a;
    }

    Ref<Image> img = Image::create_from_data(
        tftd::Sprite32x40::WIDTH,
        tftd::Sprite32x40::HEIGHT,
        false,
        Image::FORMAT_RGBA8,
        bytes
    );
    return ImageTexture::create_from_image(img);
}

void TftdUnitNode::_bind_methods() {
    ClassDB::bind_method(D_METHOD("set_facing", "dir"), &TftdUnitNode::set_facing);
    ClassDB::bind_method(D_METHOD("get_facing"), &TftdUnitNode::get_facing);
    ClassDB::bind_method(D_METHOD("get_grid_pos"), &TftdUnitNode::get_grid_pos);
    ClassDB::bind_method(D_METHOD("get_faction"), &TftdUnitNode::get_faction);
    ClassDB::bind_method(D_METHOD("get_tu"), &TftdUnitNode::get_tu);
    ClassDB::bind_method(D_METHOD("get_max_tu"), &TftdUnitNode::get_max_tu);
    ClassDB::bind_method(D_METHOD("get_health"), &TftdUnitNode::get_health);
    ClassDB::bind_method(D_METHOD("get_max_health"), &TftdUnitNode::get_max_health);
    ClassDB::bind_method(D_METHOD("is_moving"), &TftdUnitNode::is_moving);
    ClassDB::bind_method(D_METHOD("update_billboard", "camera_world_pos"), &TftdUnitNode::update_billboard);

    ClassDB::bind_method(D_METHOD("get_reactions"), &TftdUnitNode::get_reactions);
    ClassDB::bind_method(D_METHOD("is_alive"), &TftdUnitNode::is_alive);
    ClassDB::bind_method(D_METHOD("get_armor"), &TftdUnitNode::get_armor);
    ClassDB::bind_method(D_METHOD("get_firing_accuracy"), &TftdUnitNode::get_firing_accuracy);
    ADD_SIGNAL(MethodInfo("step_completed", PropertyInfo(Variant::VECTOR3I, "tile")));
    ADD_SIGNAL(MethodInfo("unit_died"));
    ADD_SIGNAL(MethodInfo("movement_finished", PropertyInfo(Variant::VECTOR3I, "new_tile")));
}

void TftdUnitNode::setup_from_sprites(
    const std::vector<tftd::Sprite32x40> &sprites,
    const Vector3i &grid_pos,
    int facing,
    bool aquatoid
) {
    _grid_pos = grid_pos;
    _facing = ((facing % 8) + 8) % 8;

    // Composite all 8 standing directions using OpenXcom drawRoutine0 bases:
    // Left arm: 0..7, Right arm: 8..15, Legs: 16..23, Torso: 32..39
    auto composite_dir = [&](int dir, size_t la, size_t ra, size_t legs, size_t torso, int bob) -> Ref<ImageTexture> {
        tftd::Sprite32x40 comp;
        comp.pixels.fill({0, 0, 0, 0});
        auto safe_blit = [&](size_t idx, int dy = 0) {
            if (idx < sprites.size()) blit_over(comp, sprites[idx], dy);
        };
        if (dir <= 2) {
            safe_blit(la); safe_blit(legs); safe_blit(torso, bob); safe_blit(ra);
        } else if (dir == 3) {
            safe_blit(legs); safe_blit(torso, bob); safe_blit(la); safe_blit(ra);
        } else if (dir == 4) {
            safe_blit(legs); safe_blit(ra); safe_blit(torso, bob); safe_blit(la);
        } else if (dir <= 6) {
            safe_blit(ra); safe_blit(legs); safe_blit(torso, bob); safe_blit(la);
        } else {
            safe_blit(la); safe_blit(ra); safe_blit(legs); safe_blit(torso, bob);
        }
        return sprite_to_texture(comp);
    };

    // Torso bob per walk phase, from OpenXcom drawing routines 13 (aquanaut) and 15 (aquatoid).
    static constexpr int BOB_HUMAN[8] = {2, 1, 0, 1, 2, 1, 0, 1};
    static constexpr int BOB_AQUATOID[8] = {1, 0, 0, 1, 2, 1, 0, 0};

    for (int dir = 0; dir < 8; ++dir) {
        _dir_textures[dir] = composite_dir(dir, dir, 8 + dir, 16 + dir, 32 + dir, 0);
        for (int phase = 0; phase < 8; ++phase) {
            const size_t la    = static_cast<size_t>(40 + 24 * dir + phase);
            const size_t ra    = static_cast<size_t>(48 + 24 * dir + phase);
            const size_t legs  = static_cast<size_t>(56 + 24 * dir + phase);
            const size_t torso = static_cast<size_t>(32 + dir);
            _walk_textures[dir][phase] = composite_dir(dir, la, ra, legs, torso,
                aquatoid ? BOB_AQUATOID[phase] : BOB_HUMAN[phase]);
        }
    }

    _is_aquatoid = aquatoid;
    const size_t die_base = aquatoid ? 256 : 259;
    for (int f = 0; f < 3; ++f) {
        if (die_base + f < sprites.size()) {
            _death_textures[f] = sprite_to_texture(sprites[die_base + f]);
        }
    }
    _armor = aquatoid ? 4 : 12; // front armour from armors.rul

    if (!_sprite) {
        _sprite = memnew(Sprite3D);
        _sprite->set_billboard_mode(BaseMaterial3D::BILLBOARD_FIXED_Y);
        _sprite->set_texture_filter(BaseMaterial3D::TEXTURE_FILTER_NEAREST);
        _sprite->set_alpha_cut_mode(SpriteBase3D::ALPHA_CUT_DISCARD);
        _sprite->set_draw_flag(SpriteBase3D::FLAG_SHADED, true);
        _sprite->set_cast_shadows_setting(GeometryInstance3D::SHADOW_CASTING_SETTING_ON);
        _sprite->set_pixel_size(0.09f); // terrain sprites use ~0.09 m/px, soldiers are ~22 px tall
        _sprite->set_centered(true);
        _sprite->set_position(Vector3(0.0f, 12.0f * 0.09f, 0.0f));
        add_child(_sprite);
    }

    _last_display_dir = -1;
    _sprite->set_texture(_dir_textures[_facing]);
}

void TftdUnitNode::set_facing(int dir) {
    _facing = ((dir % 8) + 8) % 8;
    _last_display_dir = -1;
    if (is_inside_tree()) update_billboard(_last_cam_pos);
}

void TftdUnitNode::set_stats(int faction, int max_tu, int max_health) {
    _faction = faction;
    _max_tu = max_tu;
    _tu = max_tu;
    _max_health = max_health;
    _health = max_health;
}

void TftdUnitNode::spend_tu(int amount) {
    _tu = std::max(0, _tu - amount);
}

void TftdUnitNode::reset_tu() {
    _tu = _max_tu;
}

void TftdUnitNode::cancel_path() {
    _path_tiles.resize(std::min(_path_tiles.size(), _path_idx + 1));
    _path_world.resize(std::min(_path_world.size(), _path_idx + 1));
}

bool TftdUnitNode::next_tile(Vector3i &out) const {
    if (!_moving || _path_idx + 1 >= _path_tiles.size()) return false;
    out = _path_tiles[_path_idx + 1];
    return true;
}

void TftdUnitNode::take_damage(int raw_damage) {
    if (_dead || _dying) return;
    const int net = std::max(0, raw_damage - _armor);
    _health = std::max(0, _health - net);
    if (_health == 0) {
        _moving = false;
        _dying = true;
        _death_timer = 0.0f;
        if (_sprite && _death_textures[0].is_valid()) {
            _sprite->set_texture(_death_textures[0]);
        }
        emit_signal("unit_died");
    }
}

void TftdUnitNode::start_path(
    const std::vector<Vector3i> &tiles,
    const std::vector<Vector3> &world_pts,
    const std::vector<int> &costs
) {
    if (tiles.size() < 2 || tiles.size() != world_pts.size() || costs.size() + 1 != tiles.size()) return;
    _path_costs = costs;
    _path_tiles = tiles;
    _path_world = world_pts;
    _path_idx = 0;
    _step_progress = 0.0f;
    _moving = true;
}

void TftdUnitNode::_process(double delta) {
    if (_dying) {
        _death_timer += static_cast<float>(delta);
        const int frame = std::min(2, static_cast<int>(_death_timer * 6.0f));
        if (_sprite && _death_textures[frame].is_valid()) {
            _sprite->set_texture(_death_textures[frame]);
        }
        if (_death_timer >= 0.5f) {
            _dying = false;
            _dead = true;
            if (_sprite) {
                _sprite->set_cast_shadows_setting(GeometryInstance3D::SHADOW_CASTING_SETTING_OFF);
            }
        }
        return;
    }
    if (_dead) return;
    if (!_moving || _path_idx + 1 >= _path_world.size()) return;

    const Vector3i &a_tile = _path_tiles[_path_idx];
    const Vector3i &b_tile = _path_tiles[_path_idx + 1];
    const int dx = b_tile.x - a_tile.x;
    const int dy = b_tile.y - a_tile.y;
    if (dx != 0 || dy != 0) {
        // Map (dx, dy) to 0..7 facing
        static constexpr int lut[3][3] = { {7, 0, 1}, {6, -1, 2}, {5, 4, 3} };
        const int new_dir = lut[dy + 1][dx + 1];
        if (new_dir >= 0 && new_dir != _facing) {
            _facing = new_dir;
            _last_display_dir = -1;
        }
    }

    // Aliens nobody sees hurry along; they still stop at every tile for spotting and reactions.
    const float tiles_per_sec = (_faction == 1 && !is_visible()) ? 45.0f : 3.5f;
    _step_progress += static_cast<float>(delta) * tiles_per_sec;

    if (_step_progress >= 1.0f) {
        _step_progress = 0.0f;
        spend_tu(_path_costs[_path_idx]);
        ++_path_idx;
        _grid_pos = _path_tiles[_path_idx];
        set_position(_path_world[_path_idx]);
        emit_signal("step_completed", _grid_pos); // a listener may cancel the rest of the path

        if (_path_idx + 1 >= _path_world.size()) {
            _moving = false;
            _last_display_phase = -1;
            update_billboard(_last_cam_pos);
            emit_signal("movement_finished", _grid_pos);
            return;
        }
    } else {
        set_position(_path_world[_path_idx].lerp(_path_world[_path_idx + 1], _step_progress));
    }

    update_billboard(_last_cam_pos);
}

void TftdUnitNode::update_billboard(const Vector3 &camera_world_pos) {
    _last_cam_pos = camera_world_pos;
    if (!_sprite || _dying || _dead) return;

    const Vector3 to_cam = camera_world_pos - get_global_position();
    const double angle = std::atan2(static_cast<double>(to_cam.x), static_cast<double>(-to_cam.z));
    constexpr double SECTOR = 3.14159265358979323846 / 4.0;
    const int cam_sector = (static_cast<int>(std::llround(angle / SECTOR)) % 8 + 8) % 8;

    const int display_dir = ((_facing - (cam_sector - 3)) % 8 + 8) % 8;
    const int phase = _moving ? std::clamp(static_cast<int>(_step_progress * 8.0f), 0, 7) : -1;

    if (display_dir != _last_display_dir || phase != _last_display_phase) {
        _last_display_dir = display_dir;
        _last_display_phase = phase;
        if (phase >= 0) {
            _sprite->set_texture(_walk_textures[display_dir][phase]);
        } else {
            _sprite->set_texture(_dir_textures[display_dir]);
        }
    }
}
