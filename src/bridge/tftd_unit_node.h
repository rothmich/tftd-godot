#pragma once

#include "loaders/tftd_formats.h"

#include "game/unit_types.h"
#include "game/weapon_types.h"
#include "mesh/item_model_builder.h"
#include "mesh/unit_model_builder.h"

#include <godot_cpp/classes/mesh_instance3d.hpp>
#include <godot_cpp/classes/node3d.hpp>
#include <godot_cpp/classes/skeleton3d.hpp>
#include <godot_cpp/variant/quaternion.hpp>
#include <godot_cpp/variant/transform3d.hpp>
#include <godot_cpp/variant/vector3.hpp>
#include <godot_cpp/variant/vector3i.hpp>
#include <vector>

namespace godot {

class TftdUnitNode : public Node3D {
    GDCLASS(TftdUnitNode, Node3D)

private:
    Node3D *_body_pivot = nullptr;
    MeshInstance3D *_torso = nullptr;
    MeshInstance3D *_left_arm = nullptr;
    MeshInstance3D *_right_arm = nullptr;
    MeshInstance3D *_left_leg = nullptr;
    MeshInstance3D *_right_leg = nullptr;
    MeshInstance3D *_left_forearm = nullptr;
    MeshInstance3D *_right_forearm = nullptr;
    MeshInstance3D *_weapon = nullptr;
    const tftd::UnitType *_type = &tftd::UNIT_TYPES[0];
    Skeleton3D *_skeleton = nullptr; // people: bones that follow the parts and bend one body mesh
    MeshInstance3D *_shell = nullptr; // glass dome or jelly bell
    float _hover_time = 0.0f;
    float _turret_yaw = 0.0f;
    Vector3 _elbow_l, _elbow_r, _palm_r, _hold; // resting places in the body
    Vector3 _support, _muzzle;                  // on the weapon
    Quaternion _arm_rot[4];                     // left upper, left fore, right upper, right fore
    Transform3D _weapon_fall_from;
    bool _two_handed = false;
    float _aim_timer = 0.0f;
    float _lunge_timer = 0.0f;
    float _aim_yaw = 0.0f;
    float _aim_pitch = 0.0f;
    float _bob = 0.0f;
    float _current_yaw = 0.0f;
    float _walk_cycle = 0.0f;
    float _back_depth = 0.0f;
    float _body_height = 0.0f;
    int _facing = 4; // 0=N .. 7=NW
    Vector3i _grid_pos = Vector3i(0, 0, 0);

    int _faction = 0; // 0 = X-COM, 1 = Alien
    int _tu = 60;
    int _max_tu = 60;
    int _health = 40;
    int _max_health = 40;

    uint8_t _loft_id = 3;
    int _stand_height = 22;
    const tftd::WeaponType *_weapon_type = &tftd::WEAPON_TYPES[0];
    int _melee_skill = 0;
    int _strength = 0;
    int _armor = 12;
    int _firing_accuracy = 65;
    int _reactions = 45;
    bool _dying = false;
    bool _dead = false;
    float _death_timer = 0.0f;

    std::vector<Vector3i> _path_tiles;
    std::vector<int> _path_costs;
    std::vector<Vector3> _path_world;
    size_t _path_idx = 0;
    float _step_progress = 0.0f;
    int _footfalls = 0; // of this step
    bool _moving = false;

    MeshInstance3D *add_mesh(Node3D *parent, const char *name, const Ref<ArrayMesh> &mesh, const Ref<ArrayMesh> &far_mesh, const Ref<ShaderMaterial> &material);
    void animate(float dt);
    void pose_arms(float swing, float blend);
    void pose_special(float dt); // units that do not walk on two legs
    void fall(float t);

protected:
    static void _bind_methods();

public:
    TftdUnitNode() = default;
    ~TftdUnitNode() override = default;

    void setup_from_model(const tftd::UnitModel &model, const Vector3i &grid_pos, int facing, const tftd::UnitType &type);

    void set_held_item(const tftd::ItemModel &item);
    // Brings the weapon to bear at once and holds it there for a moment; returns the muzzle.
    Vector3 aim_at(const Vector3 &world_target);

    void _process(double delta) override;
    void update_skeleton(); // copies the parts' transforms to the bones of a skinned body

    int get_faction() const { return _faction; }
    int get_tu() const { return _tu; }
    int get_max_tu() const { return _max_tu; }
    int get_health() const { return _health; }
    int get_max_health() const { return _max_health; }
    void spend_tu(int amount);
    void reset_tu();

    // TUs are spent as each step completes, so a cancelled walk only costs what was walked.
    void start_path(const std::vector<Vector3i> &tiles, const std::vector<Vector3> &world_pts, const std::vector<int> &costs);
    void cancel_path();
    bool next_tile(Vector3i &out) const;
    void set_grid_pos(const Vector3i &pos) { _grid_pos = pos; }
    const tftd::WeaponType &get_weapon_type() const { return *_weapon_type; }
    bool is_melee() const { return _weapon_type->melee; }
    int get_fire_sound() const { return _weapon_type->fire_sound; }
    int get_hit_sound() const { return _weapon_type->hit_sound; }
    int get_death_sound() const { return _type ? tftd::unit_sounds(_type->key).death : -1; }
    int get_melee_skill() const { return _melee_skill; }
    int get_strength() const { return _strength; }
    void play_lunge();
    uint8_t get_loft_id() const { return _loft_id; }
    int get_stand_height() const { return _stand_height; }
    bool is_alive() const { return !_dead && !_dying && _health > 0; }
    int get_armor() const { return _armor; }
    int get_firing_accuracy() const { return _firing_accuracy; }
    void set_reactions(int r) { _reactions = r; }
    int get_reactions() const { return _reactions; }
    float reaction_score() const { return static_cast<float>(_reactions) * _tu / (_max_tu > 0 ? _max_tu : 1); }
    void take_damage(int raw_damage);
    bool is_moving() const { return _moving; }

    void set_facing(int dir);
    int get_facing() const { return _facing; }
    Vector3i get_grid_pos() const { return _grid_pos; }
    const tftd::UnitType &get_type() const { return *_type; }
    String get_type_key() const { return _type->key; }
    int get_size() const { return _type->size; }
    bool is_flying() const { return _type->gait == tftd::Gait::Hover; }
    bool covers(const Vector3i &tile) const {
        const Vector3i d = tile - _grid_pos;
        return d.z == 0 && d.x >= 0 && d.y >= 0 && d.x < _type->size && d.y < _type->size;
    }
    void vanish(); // the body is gone: something else stands up in its place
};

} // namespace godot
