#include "bridge/tftd_unit_node.h"

#include <algorithm>
#include <cmath>
#include <godot_cpp/classes/geometry_instance3d.hpp>
#include <godot_cpp/classes/standard_material3d.hpp>

using namespace godot;

constexpr float PI_F = 3.14159265359f;

static float wrap_angle(float a) {
    while (a > PI_F) a -= 2.0f * PI_F;
    while (a < -PI_F) a += 2.0f * PI_F;
    return a;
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

    ClassDB::bind_method(D_METHOD("get_reactions"), &TftdUnitNode::get_reactions);
    ClassDB::bind_method(D_METHOD("is_alive"), &TftdUnitNode::is_alive);
    ClassDB::bind_method(D_METHOD("get_armor"), &TftdUnitNode::get_armor);
    ClassDB::bind_method(D_METHOD("get_firing_accuracy"), &TftdUnitNode::get_firing_accuracy);
    ADD_SIGNAL(MethodInfo("step_completed", PropertyInfo(Variant::VECTOR3I, "tile")));
    ADD_SIGNAL(MethodInfo("unit_died"));
    ADD_SIGNAL(MethodInfo("movement_finished", PropertyInfo(Variant::VECTOR3I, "new_tile")));
}

void TftdUnitNode::setup_from_model(
    const tftd::UnitModel &model,
    const Vector3i &grid_pos,
    int facing,
    bool aquatoid
) {
    _grid_pos = grid_pos;
    _facing = ((facing % 8) + 8) % 8;
    _is_aquatoid = aquatoid;
    _armor = aquatoid ? 4 : 12; // front armour from armors.rul
    _back_depth = model.back_depth;
    _body_height = model.height;
    _current_yaw = -static_cast<float>(_facing) * (PI_F / 4.0f);

    if (_body_pivot) {
        _body_pivot->queue_free();
    }
    _body_pivot = memnew(Node3D);
    _body_pivot->set_name("BodyPivot");
    _body_pivot->set_rotation(Vector3(0.0f, _current_yaw, 0.0f));
    add_child(_body_pivot);

    Ref<StandardMaterial3D> mat;
    mat.instantiate();
    mat->set_flag(BaseMaterial3D::FLAG_ALBEDO_FROM_VERTEX_COLOR, true);
    mat->set_flag(BaseMaterial3D::FLAG_SRGB_VERTEX_COLOR, true); // the palette is sRGB
    mat->set_roughness(0.75f);

    auto add_part = [&](const char *name, const tftd::UnitPartMesh &pm) -> MeshInstance3D * {
        auto *mi = memnew(MeshInstance3D);
        mi->set_name(name);
        mi->set_mesh(pm.mesh);
        mi->set_position(pm.pivot);
        mi->set_cast_shadows_setting(GeometryInstance3D::SHADOW_CASTING_SETTING_ON);
        if (pm.mesh.is_valid() && pm.mesh->get_surface_count() > 0) {
            mi->set_surface_override_material(0, mat);
        }
        _body_pivot->add_child(mi);
        return mi;
    };

    _torso     = add_part("Torso", model.torso);
    _left_arm  = add_part("LeftArm", model.left_arm);
    _right_arm = add_part("RightArm", model.right_arm);
    _left_leg  = add_part("LeftLeg", model.left_leg);
    _right_leg = add_part("RightLeg", model.right_leg);
}

void TftdUnitNode::set_facing(int dir) {
    _facing = ((dir % 8) + 8) % 8;
}

// Turns the body toward _facing and swings the limbs; they settle back when the unit stops.
void TftdUnitNode::animate(float dt) {
    if (!_body_pivot) return;
    const float target_yaw = -static_cast<float>(_facing) * (PI_F / 4.0f);
    _current_yaw = wrap_angle(_current_yaw + wrap_angle(target_yaw - _current_yaw) * std::min(1.0f, dt * 14.0f));
    _body_pivot->set_rotation(Vector3(0.0f, _current_yaw, 0.0f));

    float swing = _left_leg->get_rotation().x;
    float bob = 0.0f;
    if (_moving) {
        _walk_cycle += dt * 15.0f;
        swing = std::sin(_walk_cycle) * 0.55f;
        bob = std::abs(std::cos(_walk_cycle)) * 0.06f; // highest when the legs pass each other
    } else {
        _walk_cycle = 0.0f;
        swing *= 1.0f - std::min(1.0f, dt * 12.0f);
    }
    _left_leg->set_rotation(Vector3(swing, 0.0f, 0.0f));
    _right_leg->set_rotation(Vector3(-swing, 0.0f, 0.0f));
    _left_arm->set_rotation(Vector3(-swing * 0.8f, 0.0f, 0.0f));
    _right_arm->set_rotation(Vector3(swing * 0.8f, 0.0f, 0.0f));
    for (MeshInstance3D *part : {_torso, _left_arm, _right_arm}) {
        part->set_position(part->get_position() + Vector3(0.0f, bob - _bob, 0.0f));
    }
    _bob = bob;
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
        // Fall on the back, ending flat on the floor and centred on the tile.
        const float t = std::min(1.0f, _death_timer / 0.5f);
        if (_body_pivot) {
            const Vector3 forward(-std::sin(_current_yaw), 0.0f, -std::cos(_current_yaw));
            _body_pivot->set_rotation(Vector3(t * t * PI_F * 0.5f, _current_yaw, 0.0f));
            _body_pivot->set_position(forward * (t * _body_height * 0.5f) + Vector3(0.0f, t * _back_depth, 0.0f));
        }
        if (t >= 1.0f) {
            _dying = false;
            _dead = true;
        }
        return;
    }
    if (_dead) return;
    animate(static_cast<float>(delta));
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
            emit_signal("movement_finished", _grid_pos);
            return;
        }
    } else {
        set_position(_path_world[_path_idx].lerp(_path_world[_path_idx + 1], _step_progress));
    }
}
