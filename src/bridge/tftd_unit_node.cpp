#include "bridge/tftd_unit_node.h"

#include <algorithm>
#include <cmath>
#include <godot_cpp/classes/geometry_instance3d.hpp>

using namespace godot;

constexpr float PI_F = 3.14159265359f;
constexpr float FINE_MESH_RANGE = 16.0f; // metres from the camera
constexpr float AIM_TIME = 0.8f;
static constexpr float LUNGE_TIME = 0.35f;
static constexpr float FLINCH_TIME = 0.6f;
static constexpr float WALK_TILES_PER_SEC = 2.0f; // straight on; a diagonal takes longer
constexpr float AIM_TWIST = 0.64f; // a rifle points this far to the left of the chest

static float wrap_angle(float a) {
    while (a > PI_F) a -= 2.0f * PI_F;
    while (a < -PI_F) a += 2.0f * PI_F;
    return a;
}

void TftdUnitNode::_bind_methods() {
    ClassDB::bind_method(D_METHOD("set_facing", "dir"), &TftdUnitNode::set_facing);
    ClassDB::bind_method(D_METHOD("set_look", "number"), &TftdUnitNode::set_look);
    ClassDB::bind_method(D_METHOD("get_look"), &TftdUnitNode::get_look);
    ClassDB::bind_method(D_METHOD("get_facing"), &TftdUnitNode::get_facing);
    ClassDB::bind_method(D_METHOD("get_grid_pos"), &TftdUnitNode::get_grid_pos);
    ClassDB::bind_method(D_METHOD("get_faction"), &TftdUnitNode::get_faction);
    ClassDB::bind_method(D_METHOD("get_tu"), &TftdUnitNode::get_tu);
    ClassDB::bind_method(D_METHOD("get_max_tu"), &TftdUnitNode::get_max_tu);
    ClassDB::bind_method(D_METHOD("get_health"), &TftdUnitNode::get_health);
    ClassDB::bind_method(D_METHOD("get_max_health"), &TftdUnitNode::get_max_health);
    ClassDB::bind_method(D_METHOD("is_moving"), &TftdUnitNode::is_moving);
    ClassDB::bind_method(D_METHOD("aim_at", "world_target"), &TftdUnitNode::aim_at);
    ClassDB::bind_method(D_METHOD("take_damage", "raw_damage"), &TftdUnitNode::take_damage);
    ClassDB::bind_method(D_METHOD("set_death_blow", "travel", "damage"), &TftdUnitNode::set_death_blow);
    ClassDB::bind_method(D_METHOD("set_death_delay", "seconds"), &TftdUnitNode::set_death_delay);
    ClassDB::bind_method(D_METHOD("set_corpse_room", "open_directions"), &TftdUnitNode::set_corpse_room);
    ClassDB::bind_method(D_METHOD("is_dying"), &TftdUnitNode::is_dying);
    ClassDB::bind_method(D_METHOD("get_body_extent", "only_part"), &TftdUnitNode::get_body_extent, DEFVAL(-1));

    ClassDB::bind_method(D_METHOD("get_size"), &TftdUnitNode::get_size);
    ClassDB::bind_method(D_METHOD("is_flying"), &TftdUnitNode::is_flying);
    ClassDB::bind_method(D_METHOD("get_type_key"), &TftdUnitNode::get_type_key);
    ClassDB::bind_method(D_METHOD("update_skeleton"), &TftdUnitNode::update_skeleton); // for tests that pose the parts by hand
    ClassDB::bind_method(D_METHOD("is_melee"), &TftdUnitNode::is_melee);
    ClassDB::bind_method(D_METHOD("get_fire_sound"), &TftdUnitNode::get_fire_sound);
    ClassDB::bind_method(D_METHOD("get_hit_sound"), &TftdUnitNode::get_hit_sound);
    ClassDB::bind_method(D_METHOD("get_death_sound"), &TftdUnitNode::get_death_sound);
    ClassDB::bind_method(D_METHOD("get_reactions"), &TftdUnitNode::get_reactions);
    ClassDB::bind_method(D_METHOD("is_alive"), &TftdUnitNode::is_alive);
    ClassDB::bind_method(D_METHOD("get_armor"), &TftdUnitNode::get_armor);
    ClassDB::bind_method(D_METHOD("get_firing_accuracy"), &TftdUnitNode::get_firing_accuracy);
    ClassDB::bind_method(D_METHOD("is_kneeling"), &TftdUnitNode::is_kneeling);
    ClassDB::bind_method(D_METHOD("can_kneel"), &TftdUnitNode::can_kneel);
    ClassDB::bind_method(D_METHOD("get_weapon_key"), &TftdUnitNode::get_weapon_key);
    ADD_SIGNAL(MethodInfo("footfall", PropertyInfo(Variant::INT, "phase")));
    ADD_SIGNAL(MethodInfo("wounded", PropertyInfo(Variant::INT, "part"), PropertyInfo(Variant::INT, "wounds")));
    ClassDB::bind_method(D_METHOD("get_wounds", "part"), &TftdUnitNode::get_wounds);
    ClassDB::bind_method(D_METHOD("flinch_from", "offset", "delay"), &TftdUnitNode::flinch_from);
    ClassDB::bind_method(D_METHOD("get_total_wounds"), &TftdUnitNode::get_total_wounds);
    ClassDB::bind_method(D_METHOD("add_wounds", "part", "count"), &TftdUnitNode::add_wounds);
    ClassDB::bind_method(D_METHOD("get_wound_place", "part"), &TftdUnitNode::get_wound_place);
    ClassDB::bind_method(D_METHOD("can_be_wounded"), &TftdUnitNode::can_be_wounded);
    ADD_SIGNAL(MethodInfo("step_completed", PropertyInfo(Variant::VECTOR3I, "tile")));
    ADD_SIGNAL(MethodInfo("unit_died"));
    ADD_SIGNAL(MethodInfo("death_finished")); // the body has come to rest
    ADD_SIGNAL(MethodInfo("movement_finished", PropertyInfo(Variant::VECTOR3I, "new_tile")));

    ClassDB::bind_static_method("TftdUnitNode", D_METHOD("make", "type_key"), &TftdUnitNode::make);
    ClassDB::bind_method(D_METHOD("walk_to", "point", "speed"), &TftdUnitNode::walk_to, DEFVAL(2.0f));
    ClassDB::bind_method(D_METHOD("walk_path", "points", "speed"), &TftdUnitNode::walk_path, DEFVAL(2.0f));
    ClassDB::bind_method(D_METHOD("stop_walking"), &TftdUnitNode::stop_walking);
    ClassDB::bind_method(D_METHOD("is_walking"), &TftdUnitNode::is_walking);
    ClassDB::bind_method(D_METHOD("face_toward", "point"), &TftdUnitNode::face_toward);
    ClassDB::bind_method(D_METHOD("set_yaw", "radians"), &TftdUnitNode::set_yaw);
    ClassDB::bind_method(D_METHOD("get_yaw"), &TftdUnitNode::get_yaw);
    ClassDB::bind_method(D_METHOD("set_busy", "kind"), &TftdUnitNode::set_busy);
    ClassDB::bind_method(D_METHOD("get_busy"), &TftdUnitNode::get_busy);
    ClassDB::bind_method(D_METHOD("set_work_height", "height"), &TftdUnitNode::set_work_height);
    ClassDB::bind_method(D_METHOD("lie_on_back"), &TftdUnitNode::lie_on_back);
    ClassDB::bind_method(D_METHOD("set_glasses", "on"), &TftdUnitNode::set_glasses);
    ClassDB::bind_method(D_METHOD("get_part_point", "part"), &TftdUnitNode::get_part_point);
    ClassDB::bind_method(D_METHOD("get_body_height"), &TftdUnitNode::get_body_height);
    ClassDB::bind_method(D_METHOD("get_body_yaw"), &TftdUnitNode::get_body_yaw);
    ClassDB::bind_method(D_METHOD("set_hand_targets", "left", "right", "use_left", "work"), &TftdUnitNode::set_hand_targets, DEFVAL(true), DEFVAL(1.0f));
    ClassDB::bind_method(D_METHOD("clear_hand_targets"), &TftdUnitNode::clear_hand_targets);
    ClassDB::bind_method(D_METHOD("get_palm_offset", "right"), &TftdUnitNode::get_palm_offset);
    ClassDB::bind_method(D_METHOD("set_head_bend", "radians"), &TftdUnitNode::set_head_bend);
    ADD_SIGNAL(MethodInfo("arrived"));
}

void TftdUnitNode::setup_from_model(
    const tftd::UnitModel &model,
    const Vector3i &grid_pos,
    int facing,
    const tftd::UnitType &type
) {
    _type = &type;
    _hover_time = static_cast<float>(grid_pos.x * 7 + grid_pos.y * 3); // so that they do not bob in step
    _grid_pos = grid_pos;
    _facing = ((facing % 8) + 8) % 8;
    _faction = type.faction;
    _tu = _max_tu = type.tu;
    _health = _max_health = type.health;
    _reactions = type.reactions;
    _firing_accuracy = type.firing_accuracy;
    _armor = type.front_armor;
    _stand_height = type.stand_height;
    _loft_id = type.loft_id;
    _melee_skill = type.melee_skill;
    _strength = type.strength;
    if (const auto *weapon = tftd::find_weapon_type(type.weapon)) _weapon_type = weapon;
    _back_depth = model.back_depth;
    _rig = &model.rig; // the model lives in the cache
    _body_height = model.height;
    _current_yaw = -static_cast<float>(_facing) * (PI_F / 4.0f);

    if (_body_pivot) {
        _body_pivot->queue_free();
    }
    _body_pivot = memnew(Node3D);
    _body_pivot->set_name("BodyPivot");
    _body_pivot->set_rotation(Vector3(0.0f, _current_yaw, 0.0f));
    add_child(_body_pivot);

    auto add_part = [&](const char *name, const tftd::UnitPartMesh &pm) {
        MeshInstance3D *mi = add_mesh(_body_pivot, name, pm.mesh, pm.far_mesh, model.material);
        mi->set_position(pm.pivot);
        // Skin patterns are laid over the whole body, not over each part.
        mi->set_instance_shader_parameter("part_offset", pm.pivot);
        if (auto *far = mi->get_node_or_null(NodePath("Far"))) {
            static_cast<MeshInstance3D *>(far)->set_instance_shader_parameter("part_offset", pm.pivot);
        }
        return mi;
    };

    _torso     = add_part("Torso", model.torso);
    _left_arm  = add_part("LeftArm", model.left_arm);
    _right_arm = add_part("RightArm", model.right_arm);
    _left_leg  = add_part("LeftLeg", model.left_leg);
    _right_leg = add_part("RightLeg", model.right_leg);
    _hold = model.hold;
    if (model.shell.mesh.is_valid()) {
        _shell = add_mesh(_body_pivot, "Shell", model.shell.mesh, model.shell.far_mesh, model.shell_material);
        _shell->set_position(model.shell.pivot);
        _shell->set_cast_shadows_setting(GeometryInstance3D::SHADOW_CASTING_SETTING_OFF);
        if (auto *far = _shell->get_node_or_null(NodePath("Far"))) {
            static_cast<MeshInstance3D *>(far)->set_cast_shadows_setting(GeometryInstance3D::SHADOW_CASTING_SETTING_OFF);
        }
    }
    if (model.right_forearm.mesh.is_valid() || model.skinned.is_valid()) {
        _left_forearm = add_part("LeftForearm", model.left_forearm);
        _right_forearm = add_part("RightForearm", model.right_forearm);
        _elbow_l = model.left_forearm.pivot;
        _elbow_r = model.right_forearm.pivot;
        _palm_r = model.right_palm;
    }
    _skeleton = nullptr;
    if (model.skinned.is_valid() && _left_forearm) {
        // One body mesh, bent by bones that copy the parts' transforms (update_skeleton), so the animation of
        // the parts drives it unchanged.
        _skeleton = memnew(Skeleton3D);
        _skeleton->set_name("Skeleton");
        _body_pivot->add_child(_skeleton);
        static const char *NAMES[tftd::RIG_PARTS] = {"Torso", "LeftArm", "RightArm", "LeftForearm", "RightForearm",
            "LeftLeg", "RightLeg", "LeftShin", "RightShin", "Head"};
        for (int i = 0; i < tftd::RIG_PARTS; ++i) {
            _skeleton->add_bone(NAMES[i]);
            _skeleton->set_bone_rest(i, Transform3D(Basis(), model.rig.joint[i]));
        }
        for (int lod = 0; lod < 2; ++lod) {
            const Ref<ArrayMesh> &mesh = lod == 0 ? model.skinned : model.skinned_far;
            if (mesh.is_null() || mesh->get_surface_count() == 0) continue;
            auto *body = memnew(MeshInstance3D);
            body->set_name(lod == 0 ? "Body" : "BodyFar");
            body->set_mesh(mesh);
            body->set_skin(model.skin);
            body->set_surface_override_material(0, model.skin_material.is_valid() ? model.skin_material : model.material);
            if (model.skinned_far.is_valid()) {
                if (lod == 0) body->set_visibility_range_end(FINE_MESH_RANGE);
                else body->set_visibility_range_begin(FINE_MESH_RANGE);
            }
            _skeleton->add_child(body);
            body->set_skeleton_path(NodePath(".."));
        }
        update_skeleton();
    }
}

void TftdUnitNode::update_skeleton() {
    if (!_skeleton) return;
    const MeshInstance3D *bones[7] = {_torso, _left_arm, _right_arm, _left_forearm, _right_forearm, _left_leg, _right_leg};
    for (int i = 0; i < 7; ++i) _skeleton->set_bone_pose(i, bones[i]->get_transform());
    for (int i = tftd::RIG_SHIN_L; i < tftd::RIG_PARTS; ++i) { // these hang on the legs and on the torso
        const int owner = i == tftd::RIG_HEAD ? tftd::RIG_TORSO : i - 2;
        const Transform3D joint(Basis(_bend[i - tftd::RIG_SHIN_L]), _rig->joint[i] - _rig->joint[owner]);
        _skeleton->set_bone_pose(i, bones[owner]->get_transform() * joint);
        if (i == tftd::RIG_HEAD && _shell) _shell->set_transform(bones[owner]->get_transform() * joint * Transform3D(Basis(), -_rig->joint[i])); // the glass of a helmet
    }
}

void TftdUnitNode::set_look(int number) {
    _look = ((number % 4) + 4) % 4;
    if (!_skeleton) return;
    const std::string_view key = _type->key;
    const tftd::Look &look = tftd::LOOKS[key.back() == 'F' ? 1 : 0][((number % 4) + 4) % 4];
    for (const char *name : {"Body", "BodyFar"}) {
        auto *body = Object::cast_to<MeshInstance3D>(_skeleton->get_node_or_null(NodePath(name)));
        if (!body) continue;
        body->set_instance_shader_parameter("skin_tint", Vector3(look.skin[0], look.skin[1], look.skin[2]));
        body->set_instance_shader_parameter("hair_tint", Vector3(look.hair[0], look.hair[1], look.hair[2]));
    }
}

MeshInstance3D *TftdUnitNode::add_mesh(Node3D *parent, const char *name, const Ref<ArrayMesh> &mesh,
        const Ref<ArrayMesh> &far_mesh, const Ref<ShaderMaterial> &material) {
    auto *mi = memnew(MeshInstance3D);
    mi->set_name(name);
    mi->set_mesh(mesh);
    if (mesh.is_valid() && mesh->get_surface_count() > 0) mi->set_surface_override_material(0, material);
    if (far_mesh.is_valid() && far_mesh->get_surface_count() > 0) {
        // The fine mesh only where its detail can be seen.
        auto *far = memnew(MeshInstance3D);
        far->set_name("Far");
        far->set_mesh(far_mesh);
        far->set_surface_override_material(0, material);
        far->set_visibility_range_begin(FINE_MESH_RANGE);
        mi->set_visibility_range_end(FINE_MESH_RANGE);
        mi->add_child(far);
    }
    parent->add_child(mi);
    return mi;
}

void TftdUnitNode::set_held_item(const tftd::ItemModel &item) {
    if (_weapon) {
        _weapon->queue_free();
        _weapon = nullptr;
    }
    if (!_right_forearm || !item.near_mesh.is_valid()) return;
    _weapon = add_mesh(_body_pivot, "Weapon", item.near_mesh, item.far_mesh, item.material);
    _two_handed = item.two_handed;
    _support = item.support;
    _muzzle = item.muzzle;
    pose_arms(0.0f, 1.0f);
}

void TftdUnitNode::clear_held_item() {
    if (_weapon) {
        _weapon->queue_free();
        _weapon = nullptr;
    }
    _two_handed = false;
}

Vector3 TftdUnitNode::aim_at(const Vector3 &world_target) {
    if (!_body_pivot) return get_global_position();
    if (_type->gait != tftd::Gait::Walk) {
        // The weapon is part of the body, or sits in the turret.
        const Vector3 to = world_target - get_global_position();
        _aim_yaw = std::atan2(-to.x, -to.z);
        _aim_timer = AIM_TIME;
        const Transform3D body = get_global_transform() * _body_pivot->get_transform();
        if (tftd::gait_has_turret(_type->gait)) {
            _turret_yaw = wrap_angle(_aim_yaw - _current_yaw);
            _right_arm->set_rotation(Vector3(0.0f, _turret_yaw, 0.0f));
            return body.xform(_right_arm->get_transform().xform(_hold - _right_arm->get_position()));
        }
        _current_yaw = _aim_yaw;
        _body_pivot->set_rotation(Vector3(0.0f, _current_yaw, 0.0f));
        return get_global_transform().xform(_body_pivot->get_transform().xform(_hold));
    }
    if (!_weapon) return get_global_position() + Vector3(0.0f, _body_height * 0.6f, 0.0f);
    const Vector3 d = world_target - get_global_position() - _hold.y * Vector3(0, 1, 0);
    _aim_yaw = std::atan2(-d.x, -d.z);
    _aim_pitch = std::clamp(std::atan2(d.y, std::sqrt(d.x * d.x + d.z * d.z)), -0.8f, 0.8f);
    _aim_timer = AIM_TIME;
    _current_yaw = wrap_angle(_aim_yaw - (_two_handed ? AIM_TWIST : 0.0f));
    _body_pivot->set_rotation(Vector3(0.0f, _current_yaw, 0.0f));
    pose_arms(0.0f, 1.0f);
    return get_global_transform().xform(_body_pivot->get_transform().xform(_weapon->get_transform().xform(_muzzle)));
}

// Places the arms: swinging, or with both hands brought to the weapon. `blend` is how far to move there now.
void TftdUnitNode::flinch_from(const Vector3 &offset, float delay) {
    if (!is_alive() || _type->gait != tftd::Gait::Walk || _flinch_timer > 0.0f || _flinch_delay > 0.0f) return;
    const Vector3 right(std::cos(_current_yaw), 0.0f, -std::sin(_current_yaw));
    _flinch_side = offset.dot(right) >= 0.0f ? 1.0f : -1.0f;
    _flinch_delay = std::max(0.001f, delay);
}

float TftdUnitNode::flinch_amount() const {
    if (_flinch_timer <= 0.0f) return 0.0f;
    const float p = 1.0f - _flinch_timer / FLINCH_TIME;
    const float in = std::sin(std::min(1.0f, p * 5.0f) * PI_F * 0.5f);
    const float out = std::clamp((p - 0.35f) / 0.65f, 0.0f, 1.0f);
    return in * (1.0f - out * out * (3.0f - 2.0f * out));
}

void TftdUnitNode::play_lunge() {
    _lunge_timer = LUNGE_TIME;
}

void TftdUnitNode::pose_arms(float swing, float blend) {
    if (!_right_forearm) {
        _left_arm->set_rotation(Vector3(-swing * 0.8f, 0.0f, 0.0f));
        _right_arm->set_rotation(Vector3(swing * 0.8f, 0.0f, 0.0f));
        return;
    }
    const Vector3 x_axis(1, 0, 0);
    Quaternion want[4] = {Quaternion(x_axis, -swing * 0.8f), Quaternion(x_axis, -swing * 0.8f + 0.12f + std::max(0.0f, -swing) * 0.5f),
        Quaternion(x_axis, swing * 0.8f), Quaternion(x_axis, swing * 0.8f + 0.12f + std::max(0.0f, swing) * 0.5f)};
    const Vector3 palm_l(-_palm_r.x, _palm_r.y, _palm_r.z);

    // Two-bone solution from the shoulder to a hand target, elbow hanging down and out.
    auto reach = [&](int i, const Vector3 &shoulder, const Vector3 &elbow, const Vector3 &palm, const Vector3 &target, float side) {
        const float l1 = (elbow - shoulder).length(), l2 = (palm - elbow).length();
        const Vector3 d = target - shoulder;
        const float len = std::clamp(d.length(), std::abs(l1 - l2) + 0.01f, (l1 + l2) * 0.995f);
        const Vector3 u = d.normalized();
        const float a = (l1 * l1 - l2 * l2 + len * len) / (2.0f * len);
        const float h = std::sqrt(std::max(0.0f, l1 * l1 - a * a));
        Vector3 pole(side * 0.7f, -1.0f, 0.3f);
        pole = (pole - u * pole.dot(u)).normalized();
        const Vector3 new_elbow = u * a + pole * h;
        want[i] = Quaternion((elbow - shoulder).normalized(), new_elbow.normalized());
        const Vector3 fore = want[i].xform(palm - elbow).normalized();
        want[i + 1] = Quaternion(fore, (u * len - new_elbow).normalized()) * want[i];
    };
    const Vector3 sh_l = _left_arm->get_position() - Vector3(0.0f, _bob, 0.0f);
    const Vector3 sh_r = _right_arm->get_position() - Vector3(0.0f, _bob, 0.0f);
    Basis weapon_basis;
    if (_weapon && !_dying && !_dead) {
        const bool aiming = _aim_timer > 0.0f;
        Vector3 dir(0.0f, 0.0f, -1.0f);
        if (_two_handed) dir = aiming ? Vector3(-std::sin(AIM_TWIST), 0.0f, -std::cos(AIM_TWIST)) : Vector3(-0.80f, -0.10f, -0.59f);
        if (aiming) dir = dir * std::cos(_aim_pitch) + Vector3(0.0f, std::sin(_aim_pitch), 0.0f);
        Vector3 grip = _hold;
        if (!_two_handed) grip += Vector3(0.17f, 0.0f, -0.10f);
        if (aiming) grip += Vector3(0.03f, _body_height * 0.035f, 0.0f);
        weapon_basis = Basis::looking_at(dir);
        reach(2, sh_r, _elbow_r, _palm_r, grip, 1.0f);
        if (_two_handed) reach(0, sh_l, _elbow_l, palm_l, grip + weapon_basis.xform(_support), -1.0f);
    }
    {
        Vector3 hand_l, hand_r;
        bool use_l = true;
        float nod = 0.0f, lean = 0.0f;
        if (!_weapon && !_dying && !_dead && busy_hands(hand_l, hand_r, use_l, nod, lean)) {
            reach(2, sh_r, _elbow_r, _palm_r, hand_r, 1.0f);
            if (use_l) reach(0, sh_l, _elbow_l, palm_l, hand_l, -1.0f);
        }
    }
    if (_lunge_timer > 0.0f && !_dying) {
        // Both arms swing up in front and come back.
        const float lift = std::sin((1.0f - _lunge_timer / LUNGE_TIME) * PI_F) * 1.5f;
        want[0] = want[1] = Quaternion(x_axis, lift * 0.85f);
        want[2] = want[3] = Quaternion(x_axis, lift);
        blend = 1.0f;
    }
    for (int i = 0; i < 4; ++i) _arm_rot[i] = _arm_rot[i].slerp(want[i], blend).normalized();
    if (const float e = flinch_amount(); e > 0.0f && !_dying) { // the free arm comes up before the face
        const int a = _weapon || _flinch_side < 0.0f ? 0 : 2;
        _arm_rot[a] = _arm_rot[a].slerp(Quaternion(x_axis, 1.25f), e).normalized();
        _arm_rot[a + 1] = _arm_rot[a + 1].slerp(Quaternion(x_axis, 2.3f), e).normalized();
    }

    const Vector3 bob(0.0f, _bob, 0.0f);
    _left_arm->set_quaternion(_arm_rot[0]);
    _right_arm->set_quaternion(_arm_rot[2]);
    const Vector3 el_l = sh_l + _arm_rot[0].xform(_elbow_l - sh_l), el_r = sh_r + _arm_rot[2].xform(_elbow_r - sh_r);
    _left_forearm->set_transform(Transform3D(Basis(_arm_rot[1]), el_l + bob));
    _right_forearm->set_transform(Transform3D(Basis(_arm_rot[3]), el_r + bob));
    if (_weapon && !_dying && !_dead) {
        const Quaternion q = _weapon->get_quaternion().slerp(weapon_basis.get_rotation_quaternion(), blend).normalized();
        _weapon->set_transform(Transform3D(Basis(q), el_r + _arm_rot[3].xform(_palm_r - _elbow_r) + bob));
    }
}

// Tentacles that drift, a turret, an attack with the whole body.
void TftdUnitNode::pose_special(float dt) {
    _hover_time += dt;
    float lift = 0.0f, forward = 0.0f, lean = 0.0f;
    if (_lunge_timer > 0.0f) forward = std::sin((1.0f - _lunge_timer / LUNGE_TIME) * PI_F) * 0.55f;
    if (_type->gait == tftd::Gait::Hover) {
        lift = 0.10f + std::sin(_hover_time * 1.7f) * 0.05f;
        lean = _moving ? -0.12f : 0.0f;
        const float reach = _moving ? 0.16f : 0.07f, speed = _moving ? 5.0f : 1.7f;
        const float trail = _moving ? -0.18f : 0.0f;
        _left_leg->set_rotation(Vector3(trail + std::sin(_hover_time * speed - 1.0f) * reach, 0.0f, std::sin(_hover_time * speed * 0.8f) * reach * 0.7f));
        _right_leg->set_rotation(Vector3(trail + std::sin(_hover_time * speed + 0.9f) * reach, 0.0f, std::sin(_hover_time * speed * 0.8f + 2.0f) * reach * 0.7f));
    }
    if (_type->gait == tftd::Gait::HoverTank) { // heavier than anything alive: it hardly rocks
        lift = 0.16f + std::sin(_hover_time * 1.2f) * 0.035f;
        _nose_down += ((_moving ? -0.09f : 0.0f) - _nose_down) * std::min(1.0f, dt * 4.0f);
        lean = _nose_down + std::sin(_hover_time * 0.9f) * 0.008f;
    }
    if (tftd::gait_has_turret(_type->gait)) {
        const float want = _aim_timer > 0.0f ? wrap_angle(_aim_yaw - _current_yaw) : 0.0f;
        _turret_yaw = wrap_angle(_turret_yaw + wrap_angle(want - _turret_yaw) * std::min(1.0f, dt * 5.0f));
        _right_arm->set_rotation(Vector3(0.0f, _turret_yaw, 0.0f));
    }
    _body_pivot->set_rotation(Vector3(lean, _current_yaw, 0.0f));
    _body_pivot->set_position(Basis(Vector3(0, 1, 0), _current_yaw).xform(Vector3(0.0f, lift, -forward)));
}

void TftdUnitNode::vanish() {
    _vanished = true;
    _vanish_pending = _dying && _death.clock < 0.0f;
    if (!_vanish_pending) finish_vanish();
}

void TftdUnitNode::set_rise_delay(float seconds) {
    _rise_delay = seconds;
    if (_body_pivot && seconds > 0.0f) _body_pivot->set_visible(false);
}

void TftdUnitNode::finish_vanish() {
    _vanish_pending = false;
    _dying = false;
    _dead = true;
    if (_body_pivot) _body_pivot->set_visible(false);
    if (_weapon && _rig) drop_weapon(_death.clock = _death.time); // what he held is left lying there
}

void TftdUnitNode::set_facing(int dir) {
    _facing = ((dir % 8) + 8) % 8;
}

// Turns the body toward _facing and swings the limbs; they settle back when the unit stops.
void TftdUnitNode::animate(float dt) {
    if (!_body_pivot) return;
    _aim_timer = std::max(0.0f, _aim_timer - dt);
    _lunge_timer = std::max(0.0f, _lunge_timer - dt);
    if (_flinch_delay > 0.0f) {
        _flinch_delay -= dt;
        if (_flinch_delay <= 0.0f) _flinch_timer = FLINCH_TIME;
    } else {
        _flinch_timer = std::max(0.0f, _flinch_timer - dt);
    }
    const bool turret = tftd::gait_has_turret(_type->gait); // only its turret turns to aim
    const float target_yaw = _aim_timer > 0.0f && !turret ? _aim_yaw - (_two_handed ? AIM_TWIST : 0.0f)
        : _yaw_free ? _free_yaw : -static_cast<float>(_facing) * (PI_F / 4.0f);
    _current_yaw = wrap_angle(_current_yaw + wrap_angle(target_yaw - _current_yaw) * std::min(1.0f, dt * (_lively ? 7.0f : 14.0f)));
    if (_type->gait == tftd::Gait::Walk) {
        const float e = flinch_amount(); // ducks forward and leans away from the shot
        _body_pivot->set_rotation(Vector3(-0.20f * e - _lean, _current_yaw, _flinch_side * 0.26f * e));
    } else {
        pose_special(dt);
        if (_type->gait != tftd::Gait::AllFours) return;
    }

    const bool legs = _type->gait == tftd::Gait::Walk && _rig && _rig->knees;
    float swing = 0.0f;
    if (legs) {
        // Two-legged walk: each foot stays where it is put while it bears the weight and the knee lifts it forward
        // in the swing; the hips sink a little as both feet touch. Worked out from where the feet are (two-bone).
        _stride_blend += ((_moving ? 1.0f : 0.0f) - _stride_blend) * std::min(1.0f, dt * (_moving ? 12.0f : 8.0f));
        const float hip = _rig->joint[tftd::RIG_THIGH_L].y, knee = _rig->joint[tftd::RIG_SHIN_L].y;
        const float a = std::max(0.05f, hip - knee), b = std::max(0.05f, knee), reach = a + b;
        const float step = stride_step();
        const float low = std::sqrt(std::max(0.0f, reach * reach - step * step * 0.25f)) * 0.995f, high = reach * 0.997f;
        const float s2 = std::sin(_gait * 2.0f * PI_F);
        const float h = low + (high - low) * s2 * s2; // hip height: lowest at a footfall
        float thigh[2], bend[2];
        for (int leg = 0; leg < 2; ++leg) {
            const float p = std::fmod(_gait + (leg == 0 ? 0.0f : 0.5f), 1.0f);
            float fwd, lift = 0.0f;
            if (p < 0.6f) {
                fwd = step * (0.5f - p / 0.6f); // planted: the body passes over it
            } else {
                const float u = (p - 0.6f) / 0.4f;
                const float e = u * u * (3.0f - 2.0f * u);
                fwd = step * (e - 0.5f);
                lift = std::sin(u * PI_F) * reach * 0.10f;
            }
            const float down = h - lift;
            const float len = std::clamp(std::sqrt(fwd * fwd + down * down), std::abs(a - b) + 0.01f, reach * 0.9995f);
            const float knee_in = std::acos(std::clamp((a * a + b * b - len * len) / (2.0f * a * b), -1.0f, 1.0f));
            const float at_hip = std::acos(std::clamp((a * a + len * len - b * b) / (2.0f * a * len), -1.0f, 1.0f));
            thigh[leg] = std::atan2(fwd, down) + at_hip; // forward is positive
            bend[leg] = -(PI_F - knee_in);
        }
        const float w = _stride_blend;
        swing = (thigh[0] - thigh[1]) * 0.5f * w;
        // Kneeling: the left thigh forward with the shin under it, the right knee on the ground, the body that much lower.
        const float kneel_to = _kneeling && !_moving ? 1.0f : 0.0f;
        _kneel += (kneel_to - _kneel) * std::min(1.0f, dt * 10.0f);
        if (std::abs(_kneel - kneel_to) < 0.002f) _kneel = kneel_to;
        const float k = _kneel;
        _left_leg->set_rotation(Vector3(thigh[0] * w + 1.45f * k, 0.0f, 0.0f));
        _right_leg->set_rotation(Vector3(thigh[1] * w - 0.10f * k, 0.0f, 0.0f));
        _bend[0] = Quaternion(Vector3(1, 0, 0), bend[0] * w - 1.45f * k);
        _bend[1] = Quaternion(Vector3(1, 0, 0), bend[1] * w - 1.45f * k);
        apply_bends();
        const float drop = std::max(0.0f, hip - std::max(hip - knee, knee) - 0.03f);
        _body_pivot->set_position(Vector3(0.0f, (h - hip) * w - drop * k, 0.0f));
    } else {
        float bob = 0.0f;
        swing = _left_leg->get_rotation().x;
        if (_moving) {
            swing = std::sin(_gait * 2.0f * PI_F) * 0.55f;
            bob = std::abs(std::cos(_gait * 2.0f * PI_F)) * 0.06f; // highest when the legs pass each other
        } else {
            swing *= 1.0f - std::min(1.0f, dt * 12.0f);
        }
        _left_leg->set_rotation(Vector3(swing, 0.0f, 0.0f));
        _right_leg->set_rotation(Vector3(-swing, 0.0f, 0.0f));
        for (MeshInstance3D *part : {_torso, _left_arm, _right_arm}) {
            part->set_position(part->get_position() + Vector3(0.0f, bob - _bob, 0.0f));
        }
        _bob = bob;
    }
    pose_arms(swing, std::min(1.0f, dt * (_lively ? 6.0f : 14.0f)));
    if (_lively) live_head(dt);
}

// How far one step carries the body: as long as the legs allow, up to a little more than half a tile.
float TftdUnitNode::stride_step() const {
    if (!_rig || !_rig->knees) return 1.0f;
    return std::min(1.15f, _rig->joint[tftd::RIG_THIGH_L].y * 0.85f);
}

bool TftdUnitNode::can_kneel() const {
    return _type && _type->gait == tftd::Gait::Walk && _type->size == 1 && _faction == 0 && _rig && _rig->knees;
}

void TftdUnitNode::spend_tu(int amount) {
    if (debug_free_tu && _faction == 0) return;
    _tu = std::max(0, _tu - amount);
}

void TftdUnitNode::reset_tu() {
    _tu = _max_tu * std::max(0, 100 - 10 * (_wounds[WOUND_RIGHT_LEG] + _wounds[WOUND_LEFT_LEG])) / 100;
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

bool TftdUnitNode::can_be_wounded() const {
    return _faction == 0 && _type->gait == tftd::Gait::Walk && _type->size == 1;
}

void TftdUnitNode::add_wounds(int part, int count) {
    if (part < 0 || part >= WOUND_PARTS || count <= 0) return;
    _wounds[part] = static_cast<uint8_t>(std::min(255, _wounds[part] + count));
    emit_signal("wounded", part, static_cast<int>(_wounds[part]));
}

Vector3 TftdUnitNode::get_wound_place(int part) const {
    const float h = _body_height * (_kneeling ? 0.68f : 1.0f);
    switch (part) {
        case WOUND_HEAD: return Vector3(0.0f, h * 0.93f, -0.08f);
        case WOUND_TORSO: return Vector3(0.0f, h * 0.68f, -0.14f);
        case WOUND_RIGHT_ARM: return Vector3(0.27f, h * 0.66f, -0.04f);
        case WOUND_LEFT_ARM: return Vector3(-0.27f, h * 0.66f, -0.04f);
        case WOUND_RIGHT_LEG: return Vector3(0.12f, h * 0.28f, -0.05f);
        default: return Vector3(-0.12f, h * 0.28f, -0.05f);
    }
}

void TftdUnitNode::take_damage(int raw_damage) {
    lose_health(std::max(0, raw_damage - _armor));
}

void TftdUnitNode::lose_health(int net) {
    if (_dead || _dying || (debug_invincible && _faction == 0)) return;
    _health = std::max(0, _health - net);
    if (_health == 0) {
        _moving = false;
        _dying = true;
        if (_weapon) {
            // Dropped: it belongs to the tile now, not to the falling body.
            _weapon_fall_from = _body_pivot->get_transform() * _weapon->get_transform();
            _body_pivot->remove_child(_weapon);
            add_child(_weapon);
            _weapon->set_transform(_weapon_fall_from);
        }
        begin_death();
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
    _gait = 0.0f;
    _moving = true;
}

void TftdUnitNode::_process(double delta) {
    if (_rise_delay > 0.0f) {
        _rise_delay -= static_cast<float>(delta);
        if (_rise_delay <= 0.0f && _body_pivot) _body_pivot->set_visible(true);
    }
    if (_vanish_pending) {
        _death.clock += static_cast<float>(delta);
        if (_death.clock < 0.0f) return;
        finish_vanish();
        emit_signal("death_finished");
        return;
    }
    if (_dying) {
        animate_death(static_cast<float>(delta));
        if (_death.clock >= _death.time) {
            _dying = false;
            _dead = true;
            emit_signal("death_finished");
        }
        return;
    }
    if (_dead) return;
    _life_time += static_cast<float>(delta);
    animate(static_cast<float>(delta));
    update_skeleton();
    if (_free_walk) {
        walk_freely(static_cast<float>(delta));
        return;
    }
    if (_moving && _path_idx + 1 >= _path_world.size()) { // called off before the next step began: the walk is over
        _moving = false;
        emit_signal("movement_finished", _grid_pos);
        return;
    }
    if (!_moving) return;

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
    // Others walk at an even pace, diagonals included, and the legs keep step with the ground they cover.
    const Vector3 leg = _path_world[_path_idx + 1] - _path_world[_path_idx];
    const float across = std::max(0.5f, Vector2(leg.x, leg.z).length() / 2.0f); // in tiles
    const float tiles_per_sec = (_faction == 1 && !is_visible()) ? 45.0f : WALK_TILES_PER_SEC / across;
    const float before = _step_progress;
    _step_progress = std::min(1.0f, _step_progress + static_cast<float>(delta) * tiles_per_sec);
    const float gait_before = _gait;
    _gait += (_step_progress - before) * across * 2.0f / (2.0f * stride_step());
    for (int foot = 0; foot < 2; ++foot) { // a foot comes down at 0 (left) and at 0.5 (right) of the cycle
        const float at = foot * 0.5f;
        if (std::floor(gait_before - at) != std::floor(_gait - at)) emit_signal("footfall", foot);
    }
    _gait = std::fmod(_gait, 1.0f);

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
