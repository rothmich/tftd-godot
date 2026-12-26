#include "bridge/sws_wear.h"
#include "bridge/tftd_map_node.h"
#include <godot_cpp/classes/sphere_mesh.hpp>
#include <godot_cpp/classes/standard_material3d.hpp>
#include "bridge/tftd_unit_node.h"

#include <algorithm>
#include <cmath>
#include <godot_cpp/classes/geometry_instance3d.hpp>

using namespace godot;

constexpr float PI_F = 3.14159265359f;
constexpr float FINE_MESH_RANGE = 16.0f; // metres from the camera
constexpr float AIM_TIME = 0.8f;
static constexpr float FLINCH_TIME = .54f;
static constexpr float WALK_TILES_PER_SEC = 2.0f; // straight on; a diagonal takes longer
constexpr float AIM_TWIST = 0.64f; // a rifle points this far to the left of the chest

static float wrap_angle(float a) {
    while (a > PI_F) a -= 2.0f * PI_F;
    while (a < -PI_F) a += 2.0f * PI_F;
    return a;
}

void TftdUnitNode::reset_armor(int percent) {
    std::string_view key = _type->key;
    if (key == "LOBSTER") {
        const String role = get_meta("alien_role", "");
        if (role == "LOBSTERMAN_COMMANDER") key = "LOBSTER_COMMANDER";
        else if (role == "LOBSTERMAN_NAVIGATOR" || role == "LOBSTERMAN_TECHNICIAN") key = "LOBSTER_SPECIALIST";
    } else if (key.starts_with("TDXCOM_2") && has_meta("magnetic_ion")) key = "MAGNETIC";
    _protection = &tftd::armor_profile(key);
    _plates = _protection->plates(percent);
}

// TFTD standard difficulty.rul. Growth is integer-truncated before scaling aim.
void TftdUnitNode::apply_alien_difficulty(int level) {
    if (_faction != 1 || !_type || level < 0 || level > 4) return;
    constexpr int coefficient[] = {0, 1, 2, 4, 6};
    constexpr int percent[] = {40, 70, 100, 110, 120};
    const auto grow = [k = coefficient[level]](int stat, int growth) {
        return stat + stat * growth * k / 100;
    };
    const Array stats = get_meta("alien_stats", Array());
    const auto stat = [&](int index, int fallback) { return stats.size() == 6 ? int(stats[index]) : fallback; };
    if (stats.size() == 6) _health = _max_health = int(stats[1]);
    _tu = _max_tu = grow(stat(0, _type->tu), 8);
    _strength = grow(stat(2, _type->strength), 4);
    _reactions = grow(stat(3, _type->reactions), 6);
    _melee_skill = grow(stat(4, _type->melee_skill), 8);
    _firing_accuracy = grow(stat(5, _type->firing_accuracy), 6) * percent[level] / 100;
    reset_armor(percent[level]);
}

void TftdUnitNode::_bind_methods() {
    bind_gesture_methods();
    bind_strike_methods();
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
    ClassDB::bind_method(D_METHOD("play_transformation", "next"), &TftdUnitNode::play_transformation);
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
    ClassDB::bind_method(D_METHOD("is_conscious"), &TftdUnitNode::is_conscious);
    ClassDB::bind_method(D_METHOD("panic_action", "start"), &TftdUnitNode::panic_action);
    ADD_SIGNAL(MethodInfo("condition_changed", PropertyInfo(Variant::STRING, "condition")));
    ClassDB::bind_method(D_METHOD("is_alive"), &TftdUnitNode::is_alive);
    ClassDB::bind_method(D_METHOD("get_plate", "side"), &TftdUnitNode::get_plate);
    ClassDB::bind_method(D_METHOD("get_armor"), &TftdUnitNode::get_armor);
    ClassDB::bind_method(D_METHOD("get_firing_accuracy"), &TftdUnitNode::get_firing_accuracy);
    ClassDB::bind_method(D_METHOD("is_kneeling"), &TftdUnitNode::is_kneeling);
    ClassDB::bind_method(D_METHOD("can_kneel"), &TftdUnitNode::can_kneel);
    ClassDB::bind_method(D_METHOD("get_weapon_key"), &TftdUnitNode::get_weapon_key);
    ADD_SIGNAL(MethodInfo("footfall", PropertyInfo(Variant::INT, "phase")));
    ADD_SIGNAL(MethodInfo("wounded", PropertyInfo(Variant::INT, "part"), PropertyInfo(Variant::INT, "wounds")));
    ClassDB::bind_method(D_METHOD("get_wounds", "part"), &TftdUnitNode::get_wounds);
    ClassDB::bind_method(D_METHOD("flinch_from", "offset", "delay"), &TftdUnitNode::flinch_from);
    ClassDB::bind_method(D_METHOD("present_hand", "world_target", "seconds", "overarm"), &TftdUnitNode::present_hand, DEFVAL(false));
    ClassDB::bind_method(D_METHOD("kick_hand"), &TftdUnitNode::kick_hand);
    ClassDB::bind_method(D_METHOD("get_present_palm"), &TftdUnitNode::get_present_palm);
    ClassDB::bind_method(D_METHOD("play_strike", "world_target"), &TftdUnitNode::play_strike);
    ClassDB::bind_method(D_METHOD("get_strike_name"), &TftdUnitNode::get_strike_name);
    ClassDB::bind_method(D_METHOD("get_strike_time"), &TftdUnitNode::get_strike_time);
    ClassDB::bind_method(D_METHOD("get_strike_hold"), &TftdUnitNode::get_strike_hold);
    ClassDB::bind_method(D_METHOD("is_striking"), &TftdUnitNode::is_striking);
    ClassDB::bind_method(D_METHOD("get_weapon_tip"), &TftdUnitNode::get_weapon_tip);
    ClassDB::bind_method(D_METHOD("get_weapon_grip"), &TftdUnitNode::get_weapon_grip);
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
    ClassDB::bind_method(D_METHOD("get_idle"), &TftdUnitNode::get_idle);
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
    reset_armor(100);
    _stand_height = type.stand_height;
    _loft_id = type.loft_id;
    _melee_skill = type.melee_skill;
    _strength = type.strength;
    if (const auto *weapon = tftd::find_weapon_type(type.weapon)) _weapon_type = weapon;
    _back_depth = model.back_depth;
    _rig = &model.rig; // the model lives in the cache
    _body_height = model.height;
    // As tall as the game has it: a level is 24 voxels high and an aquanaut stands 22 of them, so his head clears
    // the ceiling (the deck lifts him 2). A model sculpted taller is made smaller, all of it alike.
    {
        const float fit_to = static_cast<float>(_stand_height - 1) * 2.4f / 24.0f; // a voxel's room under the ceiling
        // The tracked chassis was authored to fill a four-tile bay. Its
        // combat loft height describes the hull, not the sight on the turret.
        const float fit = type.gait != tftd::Gait::Tracks && _stand_height > 0 && model.height > fit_to ? std::max(0.7f, fit_to / model.height) : 1.0f;
        set_scale(Vector3(fit, fit, fit));
    }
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
    _left_forearm = _right_forearm = nullptr;
    if (model.right_forearm.mesh.is_valid() || model.skinned.is_valid()) {
        _left_forearm = add_part("LeftForearm", model.left_forearm);
        _right_forearm = add_part("RightForearm", model.right_forearm);
        _elbow_l = model.left_forearm.pivot;
        _elbow_r = model.right_forearm.pivot;
        _palm_r = model.right_palm;
    }
    _rude_hand[0] = _rude_hand[1] = nullptr; // the old ones went with the old body pivot
    _rude_shown = false;
    if (model.rude_hand[0].mesh.is_valid() && model.rude_hand[1].mesh.is_valid() && _left_forearm) { // tftd_unit_gesture.cpp
        _rude_hand[0] = add_part("RudeHandLeft", model.rude_hand[0]);
        _rude_hand[1] = add_part("RudeHandRight", model.rude_hand[1]);
        for (MeshInstance3D *hand : _rude_hand) hand->set_visible(false);
        _rude_wrist = model.rude_wrist;
        _rude_axis = model.rude_axis;
        _rude_hide = model.rude_hide;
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
        if (model.skin->get_bind_count() == tftd::RIG_PARTS + 2) {
            for (int side = 0; side < 2; ++side) {
                const int bone = _skeleton->add_bone(side ? "RightBoot" : "LeftBoot");
                _skeleton->set_bone_rest(bone, model.skin->get_bind_pose(bone).inverse());
            }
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
        Basis bend(_bend[i - tftd::RIG_SHIN_L]);
        if (i == tftd::RIG_HEAD && _flinch_timer > 0.f) {
            const float tuck = flinch_amount();
            bend = Basis(Vector3(1,0,0), -.21f * tuck) * Basis(Vector3(0,0,1), .068f * _flinch_side * tuck) * bend;
        }
        const Transform3D joint(bend, _rig->joint[i] - _rig->joint[owner]);
        _skeleton->set_bone_pose(i, bones[owner]->get_transform() * joint);
        if (i != tftd::RIG_HEAD && _skeleton->get_bone_count() == tftd::RIG_PARTS + 2) {
            const int side = i - tftd::RIG_SHIN_L, foot = tftd::RIG_PARTS + side;
            const Transform3D shin = bones[owner]->get_transform() * joint;
            Transform3D boot(shin.basis, shin.xform(_skeleton->get_bone_rest(foot).origin - _rig->joint[i]));
            const bool bracing = _flinch_timer > 0.f && is_alive() && _rig->knees && _type->gait == tftd::Gait::Walk;
            if (bracing) {
                const float flex = .39f * flinch_amount(.052f) * (1.f - _kneel) * (1.f - _stride_blend);
                boot.basis = shin.basis * Basis(Vector3(1,0,0), flex);
            }
            if (_faction != 1 && is_alive() && _stride_blend > .001f && !striking()) {
                const float p = std::fmod(_gait + .5f * side, 1.f);
                const float swing = std::clamp((p - .55f) / .45f, 0.f, 1.f);
                const float roll = -std::sin(swing * PI_F * 2.f) * .20f;
                const Basis counter = bracing ? brace_rotation().transposed() : Basis();
                boot.basis = Basis(boot.basis.get_rotation_quaternion().slerp(
                        (counter * Basis(Vector3(1,0,0), roll)).get_rotation_quaternion(), _stride_blend * (1.f - _kneel)));
            }
            if (_vanish_pending && String(_type->key)!="ZOMBIE") boot.basis=Basis();
            _skeleton->set_bone_pose(foot, boot);
        }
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

float TftdUnitNode::aim_twist() const {
    return _two_handed ? (_weapon_left ? -AIM_TWIST : AIM_TWIST) : 0.f;
}

void TftdUnitNode::set_held_item(const tftd::ItemModel &item) {
    set_inventory_hands(nullptr, Carry::Free, &item, item.two_handed ? Carry::LongGun : Carry::Pistol, 1);
}

void TftdUnitNode::set_inventory_hands(const tftd::ItemModel *left, Carry l, const tftd::ItemModel *right, Carry r, int active) {
    if (!_right_forearm || !_left_forearm || !is_alive()) return;
    const tftd::ItemModel *models[] = {left, right};
    if (_carry[0] == l && _carry[1] == r && active == (_weapon ? (_weapon_left ? 0 : 1) : -1)) {
        bool same = true;
        for (int i = 0; i < 2; ++i) {
            auto *node = i == active ? _weapon : _gear[i];
            if (models[i] ? (!node || node->get_mesh() != models[i]->near_mesh) : node != nullptr) same = false;
        }
        if (same) return;
    }
    clear_held_item();
    for (int i = 0; i < 2; ++i) {
        const auto *item = models[i];
        if (!item || item->near_mesh.is_null()) continue;
        _carry[i] = i ? r : l;
        const char *name = i == active ? "Weapon" : (i ? "HeldRight" : "HeldLeft");
        auto *node = add_mesh(_body_pivot, name, item->near_mesh, item->far_mesh, item->material);
        node->set_meta("hand", i ? 2 : 3);
        if (i == active) {
            _weapon = node;
            _weapon_left = i == 0;
            _two_handed = _carry[i] == Carry::LongGun && !models[1-i];
            _support = item->support;
            _muzzle = item->muzzle;
        } else _gear[i] = node;
    }
    pose_arms(0.0f, 1.0f);
}

static void retire_item(MeshInstance3D *&node) {
    if (!node) return;
    node->hide();
    node->queue_free();
    node = nullptr;
}

void TftdUnitNode::clear_gear() {
    for (auto &gear : _gear) retire_item(gear);
    _carry[0] = _carry[1] = Carry::Free;
}

void TftdUnitNode::clear_held_item() {
    clear_gear();
    retire_item(_weapon);
    _weapon_left = _two_handed = false;
}

Vector3 TftdUnitNode::aim_at(const Vector3 &world_target) {
    if (!_body_pivot) return get_global_position();
    if (_type->gait != tftd::Gait::Walk) {
        if (_type->gait == tftd::Gait::AllFours) _kick_timer = KICK_TIME;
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
    if (!_weapon) return get_global_position() + Vector3(0.0f, _body_height * get_scale().y * 0.6f, 0.0f);
    const Vector3 d = world_target - get_global_position() - _hold.y * Vector3(0, 1, 0);
    _aim_yaw = std::atan2(-d.x, -d.z);
    _aim_pitch = std::clamp(std::atan2(d.y, std::sqrt(d.x * d.x + d.z * d.z)), -0.8f, 0.8f);
    _aim_timer = AIM_TIME;
    _current_yaw = wrap_angle(_aim_yaw - aim_twist());
    _body_pivot->set_rotation(Vector3(0.0f, _current_yaw, 0.0f));
    pose_arms(0.0f, 1.0f);
    return get_global_transform().xform(_body_pivot->get_transform().xform(_weapon->get_transform().xform(_muzzle)));
}

void TftdUnitNode::flinch_from(const Vector3 &offset, float delay) {
    if (!is_alive() || tftd::gait_has_turret(_type->gait) || _flinch_timer > 0.0f || _flinch_delay > 0.0f) return;
    const Vector3 right(std::cos(_current_yaw), 0.0f, -std::sin(_current_yaw));
    // Offset is measured at closest approach. A centered overhead pass has no lateral shove.
    _flinch_side = std::clamp(float(offset.dot(right)) / .48f, -1.f, 1.f);
    const float proximity = std::clamp((1.42f - float(offset.length())) / 1.05f, 0.f, 1.f);
    const float high = std::clamp((float(offset.y) + .62f) / .8f, 0.f, 1.f);
    _flinch_strength = (.09f + .91f * proximity) * (.54f + .46f * high);
    if (std::string_view(_type->key) == "LOBSTER") _flinch_strength *= .32f;
    _flinch_delay = std::max(.001f, delay);
}

void TftdUnitNode::present_hand(const Vector3 &world_target, float seconds, bool overarm) {
    _throw_left = bool(get_meta("throw_from_left", occupied(1)));
    if (has_meta("throw_from_left")) remove_meta("throw_from_left");
    set_meta("overarm_throw", overarm);
    if (!_body_pivot || _type->gait != tftd::Gait::Walk || !_right_forearm) return;
    const Vector3 d = world_target - get_global_position() - Vector3(0.0f, _body_height * get_scale().y * 0.75f, 0.0f);
    _aim_yaw = std::atan2(-d.x, -d.z);
    _present_pitch = std::clamp(std::atan2(d.y, std::sqrt(d.x * d.x + d.z * d.z)), -0.5f, 0.35f);
    _present_timer = std::max(seconds, 0.05f);
    _present_in = 0.0f;
}

void TftdUnitNode::kick_hand() {
    if (_present_timer > 0.0f) _kick_timer = KICK_TIME;
}

Vector3 TftdUnitNode::get_present_palm() const {
    if (!_body_pivot || !_right_forearm) return get_global_position() + Vector3(0.0f, _body_height * get_scale().y * 0.6f, 0.0f);
    const bool left = present_left();
    const MeshInstance3D *fore = left ? _left_forearm : _right_forearm;
    const Vector3 palm = left ? Vector3(-_palm_r.x, _palm_r.y, _palm_r.z) : _palm_r;
    const Vector3 elbow = left ? _elbow_l : _elbow_r;
    return get_global_transform().xform(_body_pivot->get_transform().xform(fore->get_transform().xform(palm - elbow)));
}

// The neck responds first, then shoulders, then knees. No frozen pose at the peak.
float TftdUnitNode::flinch_amount(float lag) const {
    if (_flinch_timer <= 0.f || !is_alive()) return 0.f;
    const float elapsed = FLINCH_TIME - _flinch_timer;
    // The shell carries more inertia than a cloth suit.
    const float peak = .093f + lag * 1.7f + (std::string_view(_type->key) == "LOBSTER" ? .045f : 0.f);
    const float t = std::clamp(elapsed < peak ? (elapsed - lag) / (peak - lag)
                                             : _flinch_timer / (FLINCH_TIME - peak), 0.f, 1.f);
    return _flinch_strength * t * t * (3.f - 2.f * t);
}

Basis TftdUnitNode::brace_rotation() const {
    const float e = flinch_amount(.023f) * (1.f - .32f * _kneel);
    return Basis(Vector3(0,1,0), .115f * _flinch_side * e)
         * Basis(Vector3(0,0,1), .135f * _flinch_side * e)
         * Basis(Vector3(1,0,0), -.205f * e);
}

void TftdUnitNode::pose_arms(float swing, float blend) {
    if (!_right_forearm) {
        float l = -swing * 0.8f, r = swing * 0.8f;
        if (striking() && !_dying) { // each whole arm swung toward its hand's place
            const StrikePose p = strike_pose();
            l = std::atan2(-p.left.z, -p.left.y);
            r = std::atan2(-p.right.z, -p.right.y);
        }
        _left_arm->set_rotation(Vector3(l, 0.0f, 0.0f));
        _right_arm->set_rotation(Vector3(r, 0.0f, 0.0f));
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
    Basis weapon_basis, gear_basis[2];
    const bool carrying = !_dying && !_dead;
    const float phase = _gait * 2.f * PI_F;
    const float weight = _stride_blend * (1.f - _kneel);
    const bool aiming = _aim_timer > 0.f;
    // The two palms have their own shoulder targets. Only a free opposite
    // hand may take a rifle's support grip.
    for (int side = 0; side < 2 && carrying; ++side) {
        if (!occupied(side)) continue;
        const bool left = side == 0;
        const bool active = _weapon && left == _weapon_left;
        const float sign = left ? -1.f : 1.f;
        const Vector3 sh = left ? sh_l : sh_r, el = left ? _elbow_l : _elbow_r, pm = left ? palm_l : _palm_r;
        const float length = (el - sh).length() + (pm - el).length();
        const float cycle = sign * std::cos(phase) * weight;
        Vector3 dir(0,0,-1), grip;
        if (active && _two_handed) {
            grip = _hold;
            grip.x *= sign;
            dir = aiming ? Vector3(-sign*std::sin(AIM_TWIST),0,-std::cos(AIM_TWIST)) : Vector3(-sign*.80f,-.10f,-.59f);
            if (aiming) {
                grip.y += _body_height*.035f;
                grip.x += sign*.03f;
                dir = dir*std::cos(_aim_pitch) + Vector3(0,std::sin(_aim_pitch),0);
            } else if (gesturing() && !left) {
                gesture_weapon(grip,dir,length);
            } else {
                grip += Vector3(.019f*std::sin(phase),.018f*std::cos(2.f*phase),-.025f*std::cos(phase))*weight;
                dir.y += .019f*weight*std::sin(2.f*phase);
                grip += _idle_hands; // standing about: the breath and a drift (tftd_unit_idle.cpp)
                dir = Basis(Vector3(0,1,0), _idle_aim).xform(dir);
            }
        } else if (active && aiming) {
            // Extend the firing arm from its own shoulder.
            dir = Vector3(0,std::sin(_aim_pitch),-std::cos(_aim_pitch));
            grip = sh + (dir*.91f + Vector3(-sign*.075f,-.055f,0))*length;
        } else {
            // Relative to the shoulder, in arm lengths. A carried tool swings
            // with the stride, while a pistol is held close at low ready.
            Vector3 rest(.10f,-.83f,-.29f);
            float arc=.22f, pitch=-.16f;
            switch (_carry[side]) {
                case Carry::Pistol: rest=Vector3(-.045f,-.40f,-.68f); arc=.062f; pitch=-.36f; break;
                case Carry::LongGun: rest=Vector3(.095f,-.44f,-.55f); arc=.05f; pitch=-.45f; break;
                case Carry::Blade: rest=Vector3(.14f,-.61f,-.49f); arc=.11f; pitch=.34f; break;
                case Carry::Grenade: rest=Vector3(.14f,-.69f,-.43f); arc=.16f; pitch=.06f; break;
                case Carry::Scanner: rest=Vector3(-.04f,-.38f,-.63f); arc=.048f; pitch=.38f; break;
                case Carry::Kit: rest=Vector3(.22f,-.86f,-.18f); arc=.13f; pitch=-.05f; break;
                case Carry::Flare: rest=Vector3(.20f,-.56f,-.55f); arc=.12f; pitch=.27f; break;
                default: break;
            }
            rest.x *= sign;
            rest.z -= arc*cycle;
            rest.y += .035f*std::cos(2.f*phase)*weight + .24f*arc*cycle + .24f*_kneel;
            grip = sh + rest*length + _idle_hands;
            pitch += arc*.42f*cycle;
            dir = Basis(Vector3(0,1,0), _idle_aim).xform(Vector3(.05f*sign,std::sin(pitch),-std::cos(pitch)));
        }
        Basis &basis = active ? weapon_basis : gear_basis[side];
        basis = Basis::looking_at(dir);
        reach(2*side,sh,el,pm,grip,sign);
        if (active && _two_handed) {
            Vector3 support = _support;
            support.x *= sign;
            reach(2-2*side,left?sh_r:sh_l,left?_elbow_r:_elbow_l,left?_palm_r:palm_l,grip+basis.xform(support),-sign);
        }
    }
    {
        Vector3 hand_l, hand_r;
        bool use_l = true;
        float nod = 0.0f, lean = 0.0f;
        if (!occupied(0) && !occupied(1) && !_dying && !_dead && busy_hands(hand_l, hand_r, use_l, nod, lean)) {
            reach(2, sh_r, _elbow_r, _palm_r, hand_r, 1.0f);
            if (use_l) reach(0, sh_l, _elbow_l, palm_l, hand_l, -1.0f);
        }
    }
    if (_present_timer > 0.0f && !_dying && !_dead) {
        // The free arm straight out toward the target, palm forward; the jet's kick drives it back a little.
        const bool left = present_left();
        const float k = _kick_timer > 0.0f ? std::sin((1.0f - _kick_timer / KICK_TIME) * PI_F) * (_kick_timer / KICK_TIME) * 2.0f : 0.0f;
        const Vector3 sh = left ? sh_l : sh_r;
        const Vector3 el = left ? _elbow_l : _elbow_r;
        const Vector3 pm = left ? palm_l : _palm_r;
        const float arm = (el - sh).length() + (pm - el).length();
        // Draw back over the shoulder, extend through release at 0.38 s, then follow through.
        const bool overarm = bool(get_meta("overarm_throw", false));
        float pitch = _present_pitch;
        if (overarm) {
            const float f = std::clamp((_present_in - .18f) / .32f, 0.f, 1.f);
            pitch = 2.14f - 2.45f * f * f * (3.f - 2.f * f);
        }
        const Vector3 dir = Vector3(left ? 0.06f : -0.06f, std::sin(pitch), -std::cos(pitch)).normalized();
        reach(left ? 0 : 2, sh, el, pm, sh + dir * arm * (0.93f - 0.16f * k) + Vector3(0.0f, 0.04f * k, 0.0f), left ? -1.0f : 1.0f);
        blend = std::max(blend, std::min(1.0f, _present_in * 6.0f));
    }
    if (striking() && !_dying && _strike != Strike::Lash && _strike != Strike::Slam && _strike != Strike::Lunge) {
        // The blow's keys: each hand to its place, the blade the way it cuts; the left hand on the shaft of a heavy lance.
        const StrikePose p = strike_pose();
        const float arm_r = (_elbow_r - sh_r).length() + (_palm_r - _elbow_r).length();
        const float arm_l = (_elbow_l - sh_l).length() + (palm_l - _elbow_l).length();
        const Vector3 grip = _weapon_left ? sh_l + Vector3(-p.right.x,p.right.y,p.right.z)*arm_l : sh_r + p.right * arm_r;
        if (_weapon && !_dead) {
            const float v = std::abs(p.dir.y);
            weapon_basis = Basis::looking_at(p.dir, (Vector3(0, 1, 0) + Vector3(0, 0, 1) * v * v * v * v * 2.0f).normalized());
        }
        if (_weapon_left) reach(0, sh_l, _elbow_l, palm_l, grip, -1.f);
        else reach(2, sh_r, _elbow_r, _palm_r, grip, 1.f);
        if (!occupied(_weapon_left ? 1 : 0)) {
            const Vector3 support = grip + weapon_basis.xform(_muzzle * .42f);
            if (_weapon_left) reach(2, sh_r, _elbow_r, _palm_r, _strike == Strike::Ram ? support : sh_r + Vector3(-p.left.x,p.left.y,p.left.z)*arm_r, 1.f);
            else reach(0, sh_l, _elbow_l, palm_l, _strike == Strike::Ram ? support : sh_l + p.left*arm_l, -1.f);
        }
        blend = std::max(blend, std::min(1.0f, _strike_clock / 0.06f));
    }
    if (gesturing() && !(occupied(0) && occupied(1)) && !_two_handed && !_dying && !_dead) { // the rude gesture: the free hand up (tftd_unit_gesture.cpp)
        const bool left = gesture_left();
        const Vector3 sh = left ? sh_l : sh_r, el = left ? _elbow_l : _elbow_r, pm = left ? palm_l : _palm_r;
        reach(left ? 0 : 2, sh, el, pm, gesture_hand(sh, (el - sh).length() + (pm - el).length(), left), left ? -1.0f : 1.0f);
    }
    for (int i = 0; i < 4; ++i) _arm_rot[i] = _arm_rot[i].slerp(want[i], blend).normalized();
    const Vector3 bob(0.0f, _bob, 0.0f);
    _left_arm->set_quaternion(_arm_rot[0]);
    _right_arm->set_quaternion(_arm_rot[2]);
    const Vector3 el_l = sh_l + _arm_rot[0].xform(_elbow_l - sh_l), el_r = sh_r + _arm_rot[2].xform(_elbow_r - sh_r);
    _left_forearm->set_transform(Transform3D(Basis(_arm_rot[1]), el_l + bob));
    _right_forearm->set_transform(Transform3D(Basis(_arm_rot[3]), el_r + bob));
    for (int side = 0; side < 2 && carrying; ++side) {
        const bool active = _weapon && _weapon_left == (side == 0);
        auto *node = active ? _weapon : _gear[side];
        if (!node) continue;
        const Basis &basis = active ? weapon_basis : gear_basis[side];
        const Quaternion q = node->get_quaternion().slerp(basis.get_rotation_quaternion(),blend).normalized();
        const Vector3 palm = side ? el_r + _arm_rot[3].xform(_palm_r - _elbow_r)
                                  : el_l + _arm_rot[1].xform(palm_l - _elbow_l);
        node->set_transform(Transform3D(Basis(q),palm+bob));
    }
    pose_rude_hand();
}

// Separate limbs reuse the hand_cut slot reserved for skinned hands.
// Vertex displacement is local to each limb, including its far mesh. Never edit
// the shared material, since several aliens of the same species can be present.
static void limb_response(MeshInstance3D *part, const Vector4 &motion) {
    part->set_instance_shader_parameter("hand_cut", motion);
    if (auto *far = Object::cast_to<MeshInstance3D>(part->get_node_or_null(NodePath("Far"))))
        far->set_instance_shader_parameter("hand_cut", motion);
}

static void clear_response(MeshInstance3D *a, MeshInstance3D *b, MeshInstance3D *c, MeshInstance3D *d) {
    for (auto *limb : {a,b,c,d}) limb_response(limb, Vector4());
}

// Tentacles that drift, a turret, an attack with the whole body.
void TftdUnitNode::pose_special(float dt) {
    _hover_time += dt;
    float lift = 0.0f, forward = 0.0f, lean = 0.0f;
    StrikePose blow;
    if (striking()) blow = strike_pose();
    if (_type->gait == tftd::Gait::Hover) {
        lift = 0.10f + std::sin(_hover_time * 1.7f) * 0.05f;
        lean = _moving ? -0.12f : 0.0f;
        const float reach = _moving ? 0.16f : 0.07f, speed = _moving ? 5.0f : 1.7f;
        const float trail = _moving ? -0.18f : 0.0f;
        _left_leg->set_rotation(Vector3(trail + std::sin(_hover_time * speed - 1.0f) * reach, 0.0f, std::sin(_hover_time * speed * 0.8f) * reach * 0.7f));
        _right_leg->set_rotation(Vector3(trail + std::sin(_hover_time * speed + 0.9f) * reach, 0.0f, std::sin(_hover_time * speed * 0.8f + 2.0f) * reach * 0.7f));
        if (blow.tentacles != 0.0f) { // whipped forward, or spread wide and trailing as it rears
            const float spread = std::max(0.0f, -blow.tentacles) * 0.6f;
            _left_leg->rotate_object_local(Vector3(1, 0, 0), blow.tentacles);
            _right_leg->rotate_object_local(Vector3(1, 0, 0), blow.tentacles * 0.85f);
            _left_leg->rotate_object_local(Vector3(0, 0, 1), -spread);
            _right_leg->rotate_object_local(Vector3(0, 0, 1), spread);
        }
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
    float lateral = 0.f, bank = 0.f, pitch = 0.f, center = 0.f;
    if (_flinch_timer > 0.f) {
        const std::string_view species = _type->key;
        const float side = _flinch_side;
        const float start = flinch_amount();
        const float settle = flinch_amount(.075f);
        if (species == "BIODRON") {
            // Bank first, then translate a little as the stabilizers catch up.
            center = 1.19f;
            bank = side * (.38f * start - .15f * settle);
            pitch = -.095f * start;
            lateral = -.19f * side * flinch_amount(.042f);
            lift -= .092f * settle;
        } else if (species == "XARQUID") {
            // Draw the feeding arms under the shell, then jet tail first (+Z).
            center = 1.38f;
            const float jet = flinch_amount(.064f);
            forward -= .395f * jet;
            lateral = -.095f * side * jet;
            lift += .095f * jet;
            pitch = -.125f * start + .065f * jet;
            bank = .084f * side * start;
            for (auto *limb : {_left_leg, _right_leg}) {
                const float fold = flinch_amount(limb == _left_leg ? .01f : .024f);
                limb_response(limb, Vector4(0, .24f * fold, .47f * fold, 0));
            }
        } else if (species == "TENTAC" || species == "HALLUCIN") {
            const bool bell = species == "HALLUCIN";
            center = bell ? 1.74f : 1.32f;
            const float recoil = flinch_amount(bell ? .047f : .017f);
            lateral = -(bell ? .14f : .195f) * side * recoil;
            forward -= (bell ? .105f : .145f) * recoil;
            lift += (bell ? .108f : .074f) * recoil;
            pitch = (bell ? .047f : .122f) * recoil;
            bank = (bell ? .068f : .136f) * side * recoil;
            for (auto *limb : {_left_leg, _right_leg}) {
                // The distal ends lag the roots, then trail the returning bell.
                const float lag = (bell ? .122f : .092f) + (limb == _left_leg ? .008f : 0.f);
                const float drag = recoil - flinch_amount(lag);
                limb_response(limb, Vector4(.28f * side * drag, -.24f * drag, 0, 0));
                limb->rotate_object_local(Vector3(1,0,0), .11f * drag);
            }
        }
    }
    if (_type->gait == tftd::Gait::AllFours) {
        // Four-beat lateral sequence. The front paw lands just after the
        // opposite hind paw. Drive the cycle from distance, even on diagonals.
        _stride_blend += ((_moving ? 1.f : 0.f) - _stride_blend) * std::min(1.f, dt * 13.f);
        const float w = _stride_blend, phase = _gait * 2.f * PI_F;
        const float breath = std::sin(_hover_time * 2.34f);
        const float kick = _kick_timer > 0 ? std::sin(PI_F * _kick_timer / KICK_TIME) : 0.f;
        const float duck = .178f * flinch_amount(.046f);
        lift = .021f * breath * (1.f-w) - w * (.055f + .038f * std::cos(2.f * phase))
             - duck - .045f * kick;
        // Transmit head yaw, nod and tail sweep to both LODs. The head
        // counters the vertical motion of the shoulder line during travel.
        limb_response(_torso, Vector4(.12f * std::sin(_hover_time * 1.12f) * (1.f-w),
            .044f * breath + .035f * w * std::cos(phase*2.f) - .42f * duck + .083f * kick,
            .19f * std::sin(_hover_time * 1.75f) + .30f * w * std::sin(phase-.7f), -2.f));
        MeshInstance3D *feet[] = {_left_arm, _right_arm, _left_leg, _right_leg};
        for (int i=0; i<4; ++i) {
            const bool front = i<2;
            const float p = std::fmod(_gait + (i%2 ? .5f : 0.f) + (front ? 0.f : .68f), 1.f);
            const float u = std::clamp((p-.62f)/.38f, 0.f, 1.f);
            const float reach = 2.f * stride_step() * (.31f-p+u*u*(3.f-2.f*u)) * w;
            const float arc = std::sin(PI_F*u);
            const float rise = (front ? .22f : .165f) * arc * arc * w;
            // Sagittal two-link IK from the sculpt's shoulder/elbow/wrist
            // or hip/knee/hock. Solve relative to rest to avoid a pose snap.
            const float a = front ? std::hypot(.49f,.27f) : std::hypot(.43f,.48f);
            const float b = front ? std::hypot(.51f,.43f) : std::hypot(.54f,.62f);
            const float down = (front ? 1.f : .97f) + lift - rise;
            const float fwd = (front ? .16f : -.14f) + reach;
            const float dist = std::clamp(std::hypot(down,fwd), std::abs(a-b)+.001f, a+b-.001f);
            const float sign = front ? -1.f : 1.f;
            const float angle = std::atan2(fwd,down);
            const float upper = angle + sign*std::acos(std::clamp((a*a+dist*dist-b*b)/(2*a*dist),-1.f,1.f))
                                - (front ? std::atan2(-.27f,.49f) : std::atan2(.48f,.43f));
            const float lower = angle - sign*std::acos(std::clamp((b*b+dist*dist-a*a)/(2*b*dist),-1.f,1.f))
                                - (front ? std::atan2(.43f,.51f) : std::atan2(-.62f,.54f));
            limb_response(feet[i],Vector4(upper,lower,-.28f * arc * arc * w * (1.f-u),-1.f));
        }
    }
    lean += blow.lean;
    lift -= blow.drop;
    forward += blow.step;
    _body_pivot->set_rotation(Vector3(lean, _current_yaw + blow.twist, blow.roll));
    const Basis yaw(Vector3(0,1,0), _current_yaw);
    Vector3 shift = yaw.xform(Vector3(lateral, lift, -forward));
    if (center > 0.f) {
        const Basis turn = Basis(Vector3(0,0,1), bank) * Basis(Vector3(1,0,0), pitch);
        const Vector3 pivot(0,center,0);
        shift += _body_pivot->get_basis().xform(pivot - turn.xform(pivot));
        _body_pivot->set_basis(_body_pivot->get_basis() * turn);
    }
    _body_pivot->set_position(shift);
}

void TftdUnitNode::vanish() {
    _vanished = true;
    _vanish_pending = _dying && _death.clock < 0.0f;
    if (!_vanish_pending) finish_vanish();
}

// Combat assigns the tile immediately. Both rigs share an impact clock for the handoff.
static constexpr float CHANGE_TIME = 1.85f;
static float phase(float t, float a, float b) {
    const float f = std::clamp((t-a)/(b-a),0.f,1.f);
    return f*f*(3.f-2.f*f);
}

void TftdUnitNode::play_transformation(TftdUnitNode *next) {
    if (!next || next == this || !_dying || _vanished || !next->is_alive()) return;
    _vanished = _vanish_pending = true;
    next->_rise_delay = CHANGE_TIME + std::max(0.f, -_death.clock);
    if (next->_body_pivot) next->_body_pivot->hide();
}

// Tendrils unfurl from the rib cage, wrap the host and recoil as the new body emerges.
void TftdUnitNode::animate_change(float t) {
    const bool hatch = _type->gait == tftd::Gait::Hover;
    if (!_body_pivot || t < 0.f) return;
    // Both humanoid rigs perform the same motion, with the infection advancing
    // through corresponding areas of their rest meshes during the crouch.
    const bool host = _vanished && String(_type->key) != "ZOMBIE";
    if (host || (!hatch && !_vanished)) {
        using namespace tftd;
        const float change = phase(t,.31f,1.20f);
        const float wave = t >= 1.20f ? 0.f : (host ? -1.f : 1.f)*(.001f+change);
        Node *root = _skeleton ? static_cast<Node *>(_skeleton) : _body_pivot;
        for (int i=0; i<root->get_child_count(); ++i) {
            auto *part = Object::cast_to<MeshInstance3D>(root->get_child(i));
            if (!part || part==_shell) continue;
            if (host) part->set_instance_shader_parameter("cut_radii", Vector4(1,1,1,wave));
            part->set_instance_shader_parameter("infection", wave);
            if (auto *far=Object::cast_to<MeshInstance3D>(part->get_node_or_null(NodePath("Far"))))
                far->set_instance_shader_parameter("infection", wave);
        }
        if (_shell && host && change>.36f) _shell->hide();
        _body_pivot->set_visible(host ? change<1.f : change>0.f);
        if (!_rig || !_rig->knees || !_body_pivot->is_visible() || t>=CHANGE_TIME) return;
        const float recoil = phase(t,0,.15f)*(1-phase(t,.15f,.40f));
        const float crouch = phase(t,.18f,.76f)*(1-phase(t,.92f,1.58f));
        const float reach = phase(t,.87f,1.32f)*(1-phase(t,1.39f,CHANGE_TIME));
        const float spasm = std::sin(30*t)*phase(t,.18f,.42f)*(1-phase(t,1.08f,1.53f));
        const float weight = phase(t,0,.14f)*(1-phase(t,1.55f,CHANGE_TIME));
        const Vector3 x(1,0,0), y(0,1,0), z(0,0,1);
        const auto &j = _rig->joint;
        const float bend = .70f*crouch+.08f*reach;
        const float hip = j[RIG_THIGH_L].y;
        const float drop = (hip-.10f)*(1-std::cos(bend));
        const Basis torso = Basis(z,.13f*crouch+.065f*spasm)*Basis(y,.32f*crouch-.19f*reach)*
                            Basis(x,.33f*recoil-.67f*crouch-.22f*reach+.06f*spasm);
        const Vector3 waist(0,hip,0);
        auto pose = [&](Node3D *part, const Basis &b, Vector3 p) {
            if (!part) return;
            Transform3D target(b,p);
            part->set_transform(part->get_transform().interpolate_with(target,weight));
        };
        pose(_torso,torso,waist+torso.xform(j[RIG_TORSO]-waist));
        for (int i=0;i<2;++i) {
            const float side=i ? -1.f : 1.f;
            const Vector3 shoulder=waist+torso.xform(j[RIG_ARM_L+i]-waist);
            const Basis arm=Basis(z,-side*(.14f+.39f*recoil+.09f*spasm+.15f*crouch))*
                Basis(x,.32f*recoil+(.30f+.15f*side)*crouch+(1.04f+.21f*side)*reach);
            const Basis fore=Basis(y,-side*.67f*crouch)*arm*Basis(x,.16f+(.73f+.51f*side)*crouch+.10f*spasm+.48f*recoil);
            pose(i?_right_arm:_left_arm,arm,shoulder);
            pose(i?_right_forearm:_left_forearm,fore,shoulder+arm.xform(j[RIG_FORE_L+i]-j[RIG_ARM_L+i]));
            pose(i?_right_leg:_left_leg,Basis(x,bend),j[RIG_THIGH_L+i]);
            _bend[i]=_bend[i].slerp(Quaternion(x,-2*bend),weight);
        }
        _bend[2]=_bend[2].slerp(Quaternion(z,.25f*crouch-.21f*reach)*Quaternion(x,.32f*recoil-.31f*crouch+.28f*reach+.13f*spasm),weight);
        _body_pivot->set_position(_body_pivot->get_position().lerp(Vector3(0,-drop,0),weight));
        _body_pivot->set_rotation(Vector3(0,_current_yaw,0));
        apply_bends();
        return;
    }

    if (t >= CHANGE_TIME) {
        if (_growth) { _growth->queue_free(); _growth = nullptr; }
        _body_pivot->set_scale(Vector3(1,1,1));
        _body_pivot->show();
        return;
    }
    if (!_growth) {
        _growth = memnew(Node3D);
        _growth->set_name("Tendrils");
        add_child(_growth);
        Ref<SphereMesh> bead;
        bead.instantiate();
        bead->set_radial_segments(9);
        bead->set_rings(5);
        Ref<StandardMaterial3D> tissue[3];
        for (int i=0;i<3;++i) {
            tissue[i].instantiate();
            tissue[i]->set_albedo(i==0 ? Color(.37,.018,.075) : i==1 ? Color(.91,.22,.29) : Color(.07,.47,.34));
            tissue[i]->set_roughness(.24f);
        }
        for (int i=0;i<8;++i) {
            for (int j=0;j<7;++j) {
                auto *seg=memnew(MeshInstance3D);
                seg->set_mesh(bead);
                seg->set_material_override(tissue[j>=5 ? 2 : i%3==1 ? 1 : 0]);
                _growth->add_child(seg);
            }
        }
    }
    const float unfurl = phase(t,.02f,.59f)*(1.f-phase(t,.90f,1.55f));
    const float rise = phase(t,.58f,hatch ? 1.45f : 1.62f);
    const float pulse = std::sin(24.f*t);
    const float base = 1.18f-.70f*phase(t,0,.57f)+.65f*rise;
    _growth->set_visible(unfurl>.01f);
    for (int i=0;i<8;++i) {
        const float a=i*PI_F*.25f;
        Vector3 p(0,base,0);
        for (int j=0;j<7;++j) {
            const float u=(j+1)/7.f, twist=a+u*(1.15f+.54f*std::sin(8*t+i));
            const float r=unfurl*(.62f*std::sin(2.3f*u)+.14f*u*std::cos(i+t*10));
            const Vector3 q(r*std::cos(twist),base+unfurl*u*(.42f+.64f*std::sin(a*3+6*t+u*2)),r*std::sin(twist));
            auto *seg=Object::cast_to<MeshInstance3D>(_growth->get_child(i*7+j));
            const float width=std::max(.002f,unfurl*(.23f-.17f*u+.02f*pulse));
            const Vector3 v=q-p;
            Basis b = v.length_squared()>.000001f ? Basis(Quaternion(Vector3(0,1,0),v.normalized())) : Basis();
            seg->set_transform(Transform3D(b.scaled_local(Vector3(width,v.length()+width*.65f,width)), (p+q)*.5f));
            p=q;
        }
    }
    if (t<.49f) return;
    _body_pivot->show();
    const float open=phase(t,.49f,.86f), slack=1.f-phase(t,1.15f,CHANGE_TIME);
    const float twitch=slack*std::sin(18*t);
    auto tr=_body_pivot->get_transform();
    const float size=.05f+.95f*open;
    tr.basis=tr.basis.orthonormalized()*Basis(Vector3(1,0,0),-.50f*(1-rise)+.09f*twitch)
            *Basis(Vector3(0,0,1),.14f*twitch);
    tr.basis=tr.basis.scaled(Vector3(size,size*(.42f+.58f*rise),size));
    tr.origin.y += .42f*(1-open)+(hatch ? .20f : .06f)*std::sin(PI_F*rise);
    _body_pivot->set_transform(tr);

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
    if (_strike != Strike::None) {
        _strike_clock += dt;
        if (_strike_clock >= _strike_time) _strike = Strike::None;
    }
    _present_timer = std::max(0.0f, _present_timer - dt);
    _present_in += dt;
    _kick_timer = std::max(0.0f, _kick_timer - dt);
    _shudder_timer = std::max(0.0f, _shudder_timer - dt);
    tick_gesture(dt);
    const bool reacting = _flinch_timer > 0.f;
    if (_flinch_delay > 0.0f) {
        _flinch_delay -= dt;
        if (_flinch_delay <= 0.f) _flinch_timer = std::max(0.f, FLINCH_TIME + _flinch_delay);
    } else {
        _flinch_timer = std::max(0.0f, _flinch_timer - dt);
    }
    if (reacting && _flinch_timer <= 0.f && _type->gait != tftd::Gait::Walk)
        clear_response(_left_arm, _right_arm, _left_leg, _right_leg);
    const bool turret = tftd::gait_has_turret(_type->gait); // only its turret turns to aim
    float target_yaw = _aim_timer > 0.0f && !turret ? _aim_yaw - aim_twist() : _yaw_free ? _free_yaw : -static_cast<float>(_facing) * (PI_F / 4.0f);
    if (_present_timer > 0.0f) target_yaw = _aim_yaw + (present_left() ? -0.35f : 0.35f); // the free shoulder leads
    if (gesturing()) target_yaw = gesture_yaw(target_yaw);
    const bool blow = striking() && !turret;
    if (blow) target_yaw = _strike_yaw;
    _current_yaw = wrap_angle(_current_yaw + wrap_angle(target_yaw - _current_yaw) * std::min(1.0f, dt * (blow ? 20.0f : _lively ? 7.0f : 14.0f)));
    StrikePose sp;
    if (blow && _type->gait == tftd::Gait::Walk) sp = strike_pose();
    const Vector3 strike_shift = Basis(Vector3(0, 1, 0), _current_yaw).xform(Vector3(0.0f, -sp.drop, -sp.step)) * (1.0f - _kneel);
    if (_type->gait == tftd::Gait::Walk) {
        const float kick = _kick_timer > 0.0f ? std::sin((1.0f - _kick_timer / KICK_TIME) * PI_F) * 0.10f : 0.0f; // the jet pushes back
        _body_pivot->set_rotation(Vector3(-_lean + kick + sp.lean, _current_yaw + sp.twist, sp.roll));
        if (_shudder_timer > 0.0f) _body_pivot->set_rotation(_body_pivot->get_rotation() + shudder_rotation()); // tftd_unit_strike.cpp
        if (!(_rig && _rig->knees)) _body_pivot->set_position(strike_shift);
    } else {
        pose_special(dt);
        if (_shudder_timer > 0.0f) _body_pivot->set_rotation(_body_pivot->get_rotation() + shudder_rotation()); // tftd_unit_strike.cpp
        return;
    }

    const bool legs = _type->gait == tftd::Gait::Walk && _rig && _rig->knees;
    if (legs) tick_idle(dt); // standing about: breath, sway, glances (tftd_unit_idle.cpp)
    float swing = 0.0f;
    if (legs) {
        // Two-legged walk: each foot stays where it is put while it bears the weight and the knee lifts it forward
        // in the swing; the hips sink a little as both feet touch. Worked out from where the feet are (two-bone).
        _stride_blend += ((_moving ? 1.0f : 0.0f) - _stride_blend) * std::min(1.0f, dt * (_moving ? 12.0f : 8.0f));
        const float hip = _rig->joint[tftd::RIG_THIGH_L].y, knee = _rig->joint[tftd::RIG_SHIN_L].y;
        const float ankle = _faction != 1 && _skeleton && _skeleton->get_bone_count()==tftd::RIG_PARTS+2 ? hip*.13f : 0.f;
        const float a = std::max(0.05f, hip - knee), b = std::max(0.05f, knee - ankle), reach = a + b;
        const float step = stride_step();
        const float low = std::sqrt(std::max(0.0f, reach * reach - step * step * 0.25f)) * 0.995f, high = reach * 0.997f;
        const float s2 = std::sin(_gait * 2.0f * PI_F);
        const bool human = _faction != 1;
        const float phase = (_gait - .025f) * 2.0f * PI_F;
        const float pass = std::sin(phase);
        // Both legs can reach their contacts through the short double support interval.
        const float h = human ? reach * (.87f + .092f * pass * pass) : low + (high - low) * s2 * s2; // hip height: lowest at a footfall
        float thigh[2], bend[2];
        for (int leg = 0; leg < 2; ++leg) {
            const float p = std::fmod(_gait + (leg == 0 ? 0.0f : 0.5f), 1.0f);
            float fwd, lift = 0.0f;
            if (human) {
                // Cycle distance = two steps. During contact the foot moves back
                // at exactly body speed. Ease its world position between contacts.
                const float u = std::clamp((p - .55f) / .45f, 0.f, 1.f);
                const float advance = u * u * (3.f - 2.f * u);
                fwd = step * (.55f - 2.f * p + 2.f * advance);
                const float arc = std::sin(PI_F * u);
                lift = reach * .137f * arc * arc * (1.35f - .7f * u);
            } else if (p < 0.6f) {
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
        // Stepping into a blow: the left foot forward with the knee bent, the right leg straight behind.
        const float lunge = std::clamp(sp.step / 0.45f, -0.4f, 1.0f) * (1.0f - k);
        const float flex = .39f * flinch_amount(.052f) * (1.f - k) * (1.f - w);
        _left_leg->set_rotation(Vector3(flex + thigh[0] * w + 1.45f * k + 0.55f * lunge, 0.0f, 0.0f));
        _right_leg->set_rotation(Vector3(flex + thigh[1] * w - 0.10f * k - 0.30f * lunge, 0.0f, 0.0f));
        _bend[0] = Quaternion(Vector3(1, 0, 0), bend[0] * w - 2.f * flex - 1.45f * k - 0.65f * std::max(0.0f, lunge));
        _bend[1] = Quaternion(Vector3(1, 0, 0), bend[1] * w - 2.f * flex - 1.45f * k);
        apply_bends();
        const float drop = std::max(0.0f, hip - std::max(hip - knee, knee) - 0.03f);
        Vector3 pelvis(0.0f, (h + ankle - hip) * w - drop * k, 0.0f);
        if (human) {
            // Transfer weight toward the planted foot without displacing it.
            const float shift = -.043f * reach * pass * w * (1.f - k);
            pelvis += Basis(Vector3(0, 1, 0), _current_yaw).xform(Vector3(shift, 0, 0));
            const float bank = -shift / h;
            _left_leg->rotate_object_local(Vector3(0,0,1), bank);
            _right_leg->rotate_object_local(Vector3(0,0,1), bank);
        }
        if (_idle_sway != 0.0f) { // standing about: the hips over one foot, then the other; the feet stay put
            pelvis += Basis(Vector3(0, 1, 0), _current_yaw).xform(Vector3(_idle_sway, 0, 0));
            const float bank = -_idle_sway / h;
            _left_leg->rotate_object_local(Vector3(0,0,1), bank);
            _right_leg->rotate_object_local(Vector3(0,0,1), bank);
        }
        // Fold at the hips. Counter-transform both legs so turning the shoulders
        // carries the hands and gun together without sweeping the feet sideways.
        _left_leg->set_position(_rig->joint[tftd::RIG_THIGH_L]);
        _right_leg->set_position(_rig->joint[tftd::RIG_THIGH_R]);
        if (_flinch_timer > 0.f) {
            const Vector3 waist(0, hip, 0);
            const Basis turn = brace_rotation();
            const Transform3D brace(turn, waist - turn.xform(waist));
            const Transform3D counter = brace.inverse();
            for (auto *leg : {_left_leg, _right_leg}) leg->set_transform(counter * leg->get_transform());
            pelvis += _body_pivot->get_basis().xform(brace.origin);
            if (_skeleton && _skeleton->get_bone_count() == tftd::RIG_PARTS + 2) {
                // The modeled knee is offset from the ankle. Compensate both height and fore/aft motion.
                const Vector3 thigh = _rig->joint[tftd::RIG_SHIN_L] - _rig->joint[tftd::RIG_THIGH_L];
                const Vector3 shin = _skeleton->get_bone_rest(tftd::RIG_PARTS).origin - _rig->joint[tftd::RIG_SHIN_L];
                const Basis fold(Vector3(1,0,0), flex);
                pelvis += _body_pivot->get_basis().xform(thigh + shin - fold.xform(thigh) - fold.transposed().xform(shin));
            } else {
                pelvis.y -= reach * (1.f - std::cos(flex));
            }
            _body_pivot->set_basis(_body_pivot->get_basis() * turn);
        }
        _body_pivot->set_position(pelvis + strike_shift);
    }
    pose_arms(swing, std::min(1.0f, dt * (_lively ? 6.0f : 14.0f)));
    if (_lively) live_head(dt);
    else if (legs && _rig->neck && (_idle > 0.0f || _idle_neck_on)) { // the idle glance; left alone once it has faded
        _idle_neck_on = _idle > 0.0f;
        _bend[2] = _idle_neck_on ? _idle_neck : Quaternion();
        apply_bends();
    }
}

// How far one step carries the body: as long as the legs allow, up to a little more than half a tile.
float TftdUnitNode::stride_step() const {
    if (_type && _type->gait == tftd::Gait::AllFours) return .85f;
    if (!_rig || !_rig->knees) return 1.0f;
    if (_faction != 1) return std::min(1.10f, _rig->joint[tftd::RIG_THIGH_L].y * .745f);
    return std::min(1.15f, _rig->joint[tftd::RIG_THIGH_L].y * 0.85f);
}

bool TftdUnitNode::can_kneel() const {
    return _type && _type->gait == tftd::Gait::Walk && _type->size == 1 && _faction == 0 && _rig && _rig->knees;
}

void TftdUnitNode::spend_tu(int amount) {
    if (debug_free_tu && _faction == 0) return;
    _tu = std::max(0, _tu - amount);
}

void TftdUnitNode::panic_action(bool start) {
    if (!has_meta("panic_action")) return;
    if (start && is_conscious()) {
        reset_tu();
    } else {
        _tu = 0;
        remove_meta("panic_action");
    }
}

// Knockouts retain HP, gear and identity. Captured is a provisional
// recovery flag and disappears when the alien wakes up or is killed.
void TftdUnitNode::sync_stun() {
    if (!is_alive()) return;
    if (!is_conscious()) {
        _tu = 0;
        cancel_path();
        if (has_meta("unconscious")) return;
        set_meta("unconscious", true);
        if (_type->faction == 1) set_meta("captured", true);
        set_meta("stun_pose", -_death_delay);
        emit_signal("condition_changed", "Unconscious");
    } else if (has_meta("unconscious")) {
        remove_meta("unconscious");
        remove_meta("captured");
        remove_meta("stun_pose");
        _body_pivot->set_transform(Transform3D(Basis(Vector3(0,1,0),_current_yaw),Vector3()));
        emit_signal("condition_changed", "Regained consciousness");
    }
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
    // Untyped scripted damage (e.g. transformation), already scaled.
    lose_health(std::max(0, raw_damage - get_armor()));
}

void TftdUnitNode::lose_health(int net) {
    if (_dead || _dying || (debug_invincible && _faction == 0)) return;
    _health = std::max(0, _health - net);
    if (tftd::gait_has_turret(_type->gait) && _health > 0)
        set_part_parameter("burnt", tftd::sws_wear(_health, _max_health));
    if (_health == 0) {
        if (has_meta("unconscious")) {
            remove_meta("captured");
            remove_meta("unconscious");
            remove_meta("stun_pose");
        }
        if (_rise_delay>0.f) {
            animate_change(CHANGE_TIME);
            _rise_delay=0.f;
        }
        _moving = false;
        _dying = true;
        clear_gear();
        if (_weapon) {
            // Dropped: it belongs to the tile now, not to the falling body.
            _weapon_fall_from = _body_pivot->get_transform() * _weapon->get_transform();
            _body_pivot->remove_child(_weapon);
            add_child(_weapon);
            _weapon->set_transform(_weapon_fall_from);
        }
        end_gesture(); // no rude hand left in the air while he falls (tftd_unit_gesture.cpp)
        if (_flinch_timer > 0.f && _type->gait != tftd::Gait::Walk)
            clear_response(_left_arm, _right_arm, _left_leg, _right_leg);
        if (_type->gait == tftd::Gait::AllFours) {
            clear_response(_left_arm, _right_arm, _left_leg, _right_leg);
            limb_response(_torso, Vector4());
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
    if (_rise_delay > 0.f) {
        _rise_delay = std::max(0.f,_rise_delay-static_cast<float>(delta));
        _life_time += static_cast<float>(delta);
        animate(static_cast<float>(delta));
        animate_change(CHANGE_TIME-_rise_delay);
        update_skeleton();
        return;
    }
    if (_vanish_pending) {
        _death.clock += static_cast<float>(delta);
        const float t=_death.clock;
        if (t < 0.f) return;
        if (String(_type->key) != "ZOMBIE") {
            animate_change(t);
            update_skeleton();
        } else if (t < .70f && _body_pivot) {
            const float fold=phase(t,.10f,.65f);
            const float shrink=1.f-.97f*phase(t,.38f,.70f);
            const float shake=std::sin(37.f*t);
            _body_pivot->set_rotation(Vector3(.21f*shake-.56f*fold,_current_yaw,.12f*shake));
            _body_pivot->set_position(Vector3(0,.31f*(1-shrink),0));
            _body_pivot->set_scale(Vector3(shrink,shrink*(1-.39f*fold),shrink));
        } else if (_body_pivot) _body_pivot->hide();
        if (_weapon && _rig) drop_weapon(t);
        if (t < CHANGE_TIME) return;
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
    if (has_meta("unconscious") && !_moving && _body_pivot) {
        const float age = float(get_meta("stun_pose", 1.f));
        if (age >= 1.f) return;
        const float next = std::min(1.f, age + float(delta));
        set_meta("stun_pose", next);
        if (next < 0.f) return;
        const float u = std::min(1.f, next / .55f);
        const float t = u*u*(3.f-2.f*u);
        const Basis yaw(Vector3(0,1,0),_current_yaw);
        const float half = .5f*_body_height;
        const float angle = t*1.53f;
        const float drop = half*std::sin(angle);
        _body_pivot->set_transform(Transform3D(yaw*Basis(Vector3(1,0,0),angle),
            yaw.xform(Vector3(0,.34f*t,-drop))));
        update_skeleton();
        return;
    }
    if (_moving && !_free_walk && _path_idx + 1 < _path_tiles.size() && _step_progress == 0.f) {
        Node *level = get_parent();
        auto *map = level ? Object::cast_to<TftdMapNode>(level->get_parent()) : nullptr;
        if (map && map->waiting_for_door(_path_tiles[_path_idx], _path_tiles[_path_idx + 1], get_size())) return;
        if (map && _faction == 1 && is_visible() && !map->squad_sees_step(this)) {
            set_visible(false);
            set_meta("in_sight", false);
        }
    }
    const float old_yaw = _current_yaw;
    _life_time += static_cast<float>(delta);
    animate(static_cast<float>(delta));
    update_skeleton();
    // Local forward is -Z. Integrate the rolling distance, including
    // opposite motion around the yaw axis when turning on the spot.
    auto drive = [&](float metres, float yaw) {
        if (_type->gait != tftd::Gait::Tracks) return;
        // tank01.py puts the small front wheels in the forearm slots.
        // Each pair follows its own arc and rolls at its actual tyre radius.
        auto roll = [&](MeshInstance3D *wheel, float radius) {
            if (!wheel) return;
            wheel->rotate_object_local(Vector3(1,0,0), -(metres + wheel->get_position().x * yaw) / radius);
        };
        for (auto *wheel : {_left_leg, _right_leg}) roll(wheel, .49f * 1.60f);
        for (auto *wheel : {_left_forearm, _right_forearm}) roll(wheel, .207f * 1.60f);
    };
    if (_type->gait == tftd::Gait::Tracks) drive(0.f, wrap_angle(_current_yaw-old_yaw));
    if (_free_walk) {
        const Vector3 before = get_position();
        walk_freely(static_cast<float>(delta));
        drive(before.distance_to(get_position()), 0.f);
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
    // The map owns these rates so reinforcements and units changing decks inherit them.
    const Node *battle = get_parent() ? get_parent()->get_parent() : nullptr;
    const float rate = battle
        ? float(battle->get_meta(_faction == 0 ? "xcom_rate" : "alien_rate", 1.0)) : 1.0f;
    const float tiles_per_sec = (_faction != 0 && !is_visible()) ? 45.0f : WALK_TILES_PER_SEC * rate / across;
    const float before = _step_progress;
    _step_progress = std::min(1.0f, _step_progress + static_cast<float>(delta) * tiles_per_sec);
    // Footfalls fire before step_completed commits the logical tile.
    set_position(_path_world[_path_idx].lerp(_path_world[_path_idx + 1], _step_progress));
    if (leg.x != 0.f || leg.z != 0.f) drive(leg.length() * (_step_progress-before), 0.f);
    const float gait_before = _gait;
    _gait += (_step_progress - before) * across * 2.0f / (2.0f * stride_step());
    for (int foot = 0; foot < 2; ++foot) { // a foot comes down at 0 (left) and at 0.5 (right) of the cycle
        const float at = foot * 0.5f;
        if (std::floor(gait_before - at) != std::floor(_gait - at)) emit_signal("footfall", foot);
    }
    _gait = std::fmod(_gait, 1.0f);

    if (_step_progress >= 1.0f) {
        _step_progress = 0.0f;
        if (get_size()==1 && !debug_free_tu)
            set_meta("energy",std::max(0,int(get_meta("energy",60))-_path_costs[_path_idx]/2));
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
    }
}
