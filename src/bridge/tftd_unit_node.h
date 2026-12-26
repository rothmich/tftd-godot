#pragma once

#include "loaders/tftd_formats.h"

#include "game/unit_types.h"
#include "game/unit_armor.h"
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
#include <godot_cpp/variant/vector2.hpp>
#include <godot_cpp/variant/vector4.hpp>
#include <vector>

namespace godot {

class TftdUnitNode : public Node3D {
    friend class TftdMapNode;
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
    // _weapon is the active combat mesh. Other hand contents never change combat stats.
    MeshInstance3D *_weapon = nullptr;
    MeshInstance3D *_gear[2] = {}; // left, right (excluding _weapon)
    bool _weapon_left = false;
    bool _throw_left = false;
    bool occupied(int side) const { return _gear[side] || (_weapon && side == (_weapon_left ? 0 : 1)); }
    float aim_twist() const;
    void clear_gear();
    const tftd::UnitType *_type = &tftd::UNIT_TYPES[0];
    Skeleton3D *_skeleton = nullptr; // people: bones that follow the parts and bend one body mesh
    MeshInstance3D *_shell = nullptr; // glass dome or jelly bell
    float _hover_time = 0.0f, _nose_down = 0.0f;
    float _turret_yaw = 0.0f;
    Vector3 _elbow_l, _elbow_r, _palm_r, _hold; // resting places in the body
    Vector3 _support, _muzzle;                  // on the weapon
    Quaternion _arm_rot[4];                     // left upper, left fore, right upper, right fore
    Transform3D _weapon_fall_from;
    bool _two_handed = false;
    float _aim_timer = 0.0f;
    // A blow by hand (see tftd_unit_strike.cpp): which, how far into it, how long it takes, when it lands.
    enum class Strike : uint8_t { None, Slash, Thrust, Ram, Punch, Claw, Grab, Lash, Slam, Lunge, Tazer }; // Slash: the vibro blade's drill
    struct StrikePose {
        Vector3 right, left, dir;            // hand targets from each shoulder, in arm lengths; where the blade points
        float lean = 0.0f, twist = 0.0f, roll = 0.0f, step = 0.0f, drop = 0.0f, tentacles = 0.0f;
    };
    Strike _strike = Strike::None;
    float _strike_clock = 0.0f, _strike_time = 0.0f, _strike_impact = 0.0f, _strike_hold = 0.0f, _strike_yaw = 0.0f;
    float _strike_extra = 0.0f; // a farther step, to reach a target that stands farther off
    float _strike_lead = 0.0f;  // seconds he turns to face the target before the blow starts (the clock runs from -lead)
    float _strike_gain = 1.0f;  // the whole-body lunges (reach 0): their step scaled to end at the target, not in it
    Strike choose_strike() const;
    bool striking() const { return _strike != Strike::None && _strike_clock < _strike_time; }
    StrikePose strike_pose() const;
    bool _strike_skid = false; // the blow misses: the point skids off instead of going in
    float _shudder_timer = 0.0f, _shudder_strength = 0.0f; // shaking under a blow that holds on him (the tazer's charge, the drill)
    Vector3 shudder_rotation() const;
    static void bind_strike_methods();
    float _flinch_timer = 0.f, _flinch_delay = 0.f;
    float _flinch_side = 0.f, _flinch_strength = 0.f;
    float flinch_amount(float lag = 0.f) const;
    Basis brace_rotation() const;
    // The pulse glove: the free hand held out toward a throw's target, then the kick of the water jet from its palm.
    float _present_timer = 0.0f, _present_in = 0.0f, _kick_timer = 0.0f, _present_pitch = 0.0f;
    static constexpr float KICK_TIME = 0.35f;
    bool present_left() const { return _throw_left; }
    // A rude gesture at an alien just seen (tftd_unit_gesture.cpp): the free hand raised toward it showing the middle
    // finger (a hand of its own, hung on the forearm, while the body's hand is hidden), jabbed twice and held; with a
    // two-handed weapon the weapon is pumped over the head instead; without a rude hand (civilians) the fist is shaken.
    float _gesture_clock = -1.0f, _gesture_wait = 0.0f, _gesture_yaw = 0.0f;
    std::vector<uint64_t> _sighted; // the aliens he has had in view (instance ids): one gesture at most for each
    MeshInstance3D *_rude_hand[2] = {nullptr, nullptr}; // left, right
    Vector3 _rude_wrist, _rude_axis;                     // the right wrist at rest, the arm's way there
    Vector2 _rude_hide;
    bool _rude_shown = false;
    bool gesturing() const { return _gesture_clock >= 0.0f; }
    bool gesture_allowed() const;
    bool gesture_left() const { return occupied(1); } // the hand without the weapon's grip
    bool gesture_finger() const { return !(occupied(0) && occupied(1)) && !_two_handed && _rude_hand[0] != nullptr; }
    Vector3 gesture_toward() const; // level, in the body's space: the way to the alien
    Vector3 gesture_hand(const Vector3 &shoulder, float arm, bool left) const;
    void gesture_weapon(Vector3 &grip, Vector3 &dir, float arm) const; // two-handed: the weapon pumped
    void pose_rude_hand(); // after the arms: the rude hand or the body's own
    void end_gesture();    // cut short at once: the arm is left to the death fall, the body's own hand back
    float gesture_yaw(float yaw) const;
    void tick_gesture(float dt);
    static void bind_gesture_methods();
    // Standing about (tftd_unit_idle.cpp): breathing, the weight from foot to foot, glances about, the weapon drifting.
    float _idle = 0.0f;        // 0..1: how much of it shows; faded in while nothing else is going on
    float _idle_time = 0.0f;
    float _idle_seed = -1.0f;  // each unit its own rhythm (from its instance id)
    float _idle_sway = 0.0f;   // the hips to the side, in metres (feet kept where they are)
    Vector3 _idle_hands;       // added to the hands' places at rest: the breath, a drift
    float _idle_aim = 0.0f;    // the weapon's drift to the side, radians
    Quaternion _idle_neck;     // the head's glance and nod
    bool _idle_neck_on = false;
    void tick_idle(float dt);
public:
    float get_idle() const { return _idle; } // for tests: how much of the idle motion shows
private:
    float _aim_yaw = 0.0f;
    float _aim_pitch = 0.0f;
    float _bob = 0.0f;
    float _current_yaw = 0.0f;
    float _gait = 0.0f; // where the legs are in their cycle of two steps, 0..1; it moves with the distance walked
    float _stride_blend = 0.0f; // 1 while walking, easing to 0 on stopping
    float _back_depth = 0.0f;
    float _body_height = 0.0f;
    int _facing = 4; // 0=N .. 7=NW
    Vector3i _grid_pos = Vector3i(0, 0, 0);

    int _faction = 0; // 0 = X-COM, 1 = Alien
    int _tu = 60;
    int _max_tu = 60;
    int _health = 40;
    uint8_t _wounds[6] = {};
    int _max_health = 40;

    uint8_t _loft_id = 3;
    int _stand_height = 22;
    const tftd::WeaponType *_weapon_type = &tftd::WEAPON_TYPES[0];
    bool _uses_items = false;
    int _look = 0; // which of the four faces (and of the game's MAN_ pictures)
    int _melee_skill = 0;
    int _strength = 0;
    const tftd::ArmorProfile *_protection = &tftd::armor_profiles[0];
    tftd::Plates _plates = _protection->plates();
    void reset_armor(int percent);
    int _firing_accuracy = 65;
    int _reactions = 45;
    bool _kneeling = false;
    float _kneel = 0.0f; // how far down, 0..1
    bool _dying = false;
    bool _dead = false;

    // Dying: see tftd_unit_death.cpp.
    enum class Lies { OnBack, FaceDown, OnSide };
    struct Death {
        float clock = 0.0f, time = 1.45f;
        Lies lies = Lies::OnBack;
        bool knees_first = false;
        bool kneeling = false; // was on one knee when hit: no standing up first
        bool hard = false; // thrown off his feet
        bool swap = false; // the mirrored pose
        bool room = true;  // there is an open tile to fall toward
        Vector3 dir = Vector3(0, 0, 1); // the head falls this way
        float side = 1.0f, yaw_from = 0.0f, yaw_turn = 0.0f;
        int variant = 0;
        float rnd[12] = {};
        Quaternion from[8]; // arms as in _arm_rot, then the thighs, then the shins
        Vector3 start;
        Vector3 weapon_to;
        float weapon_yaw = 0.0f, weapon_spin = 1.0f;
        AABB weapon_box;
        float weapon_floor = 0.0f; // the body on which the weapon lies
    } _death;
    Vector3 _blow;            // the way the deadly shot flew; zero: unknown
    int _blow_damage = 0;
    float _death_delay = 0.0f, _corpse_floor = 0.0f, _fall_height = 0.0f;
    bool _vanished = false, _vanish_pending = false;
    Node3D *_growth = nullptr;
    void animate_change(float t);
    float _rise_delay = 0.0f;
    uint8_t _corpse_neighbours = 0;
    void finish_vanish();
    uint8_t _corpse_room = 0xFF; // bit k: the tile in direction k (0 = N .. 7 = NW) is open
    const tftd::UnitRig *_rig = nullptr;
    Quaternion _bend[3]; // left knee, right knee, neck
    Vector3 _tail_axis = Vector3(1, 0, 0);
    float _tail_near = 0.0f, _tail_far = 0.0f;

    std::vector<Vector3i> _path_tiles;
    std::vector<int> _path_costs;
    std::vector<Vector3> _path_world;
    size_t _path_idx = 0;
    float _step_progress = 0.0f;
    bool _moving = false;

    // Outside a battle (make(), tftd_unit_life.cpp): walking about freely, busy at work, lying still.
    bool _lively = false;
    bool _free_walk = false;
    std::vector<Vector3> _free_path; // in the parent's space
    size_t _free_idx = 0;
    float _free_speed = 2.0f;
    bool _yaw_free = false; // _free_yaw instead of the eight directions of _facing
    float _free_yaw = 0.0f;
    int _busy = 0;
    float _work_height = 0.0f; // 0: as the work wants
    float _life_time = 0.0f, _life_seed = 0.0f, _lean = 0.0f;
    bool _hands_set = false, _hands_set_left = true; // set_hand_targets(): the hands at work at places in the world
    Vector3 _hand_world_l, _hand_world_r;
    float _hands_work = 1.0f; // how much the right hand moves at its work (0: holding still)
    void walk_freely(float dt);
    bool busy_hands(Vector3 &left, Vector3 &right, bool &use_left, float &nod, float &lean) const;
    void live_head(float dt);

    MeshInstance3D *add_mesh(Node3D *parent, const char *name, const Ref<ArrayMesh> &mesh, const Ref<ArrayMesh> &far_mesh, const Ref<ShaderMaterial> &material);
    void animate(float dt);
    void pose_arms(float swing, float blend);
    void pose_special(float dt); // units that do not walk on two legs
    void begin_death();
    void animate_death(float dt);
    void die_walking(float t);
    void die_hovering(float t);
    void die_on_fours(float t);
    void die_as_wreck(float t);
    void drop_weapon(float t);
    void lay_down(Transform3D body, const Quaternion *q, float rest, float hop);
    float lowest(int piece, const Transform3D &xf) const;
    Transform3D sink(int piece, const Transform3D &xf, float weight, float limit, const Transform3D *hanging = nullptr) const;
    void apply_bends();
    void hang_tail(const Transform3D &torso, float rest);
    void set_part_parameter(const char *name, const Variant &value);

protected:
    static void _bind_methods();

public:
    TftdUnitNode() = default;
    ~TftdUnitNode() override = default;

    void setup_from_model(const tftd::UnitModel &model, const Vector3i &grid_pos, int facing, const tftd::UnitType &type);

    // ---- outside a battle (tftd_unit_life.cpp); places and speeds in the parent's space, battle units ----
    // A unit of the type (UNIT_TYPES key) for any scene: standing at the origin facing -Z, no weapon, no map.
    static TftdUnitNode *make(const String &type_key);
    void walk_to(const Vector3 &point, float speed);           // emits "arrived" there
    void walk_path(const PackedVector3Array &points, float speed);
    void stop_walking();
    bool is_walking() const { return _free_walk; }
    void face_toward(const Vector3 &point);
    void set_yaw(float radians); // 0: facing -Z; positive turns to the left (counter-clockwise seen from above)
    float get_yaw() const { return _yaw_free ? _free_yaw : -static_cast<float>(_facing) * 0.785398163f; }
    // What the hands do while standing: 0 nothing, 1 bench work, 2 typing at a terminal, 3 at a microscope,
    // 4 writing on a clipboard, 5 at the autopsy table, 6 writing on a board, 7 arms folded.
    void set_busy(int kind);
    int get_busy() const { return _busy; }
    void set_work_height(float height); // of the hands above the feet; 0: the work's own
    void lie_on_back();  // a body on its back, still, arms at its sides; centred on the origin, head toward -Z, lowest point at y 0
    void set_glasses(bool on);
    Vector3 get_part_point(int part) const; // in the world; part as WOUND_*: 0 head, 1 chest, 2 right arm, 3 left arm, 4 right leg, 5 left leg
    float get_body_height() const { return _body_height; }
    float get_body_yaw() const { return _current_yaw; } // the way the body faces now (get_yaw: the way it turns to)
    // While busy (any kind but 0), the hands work at these world points instead of the pose's own; use_left false: the
    // left hand hangs.
    void set_hand_targets(const Vector3 &left, const Vector3 &right, bool use_left, float work);
    void clear_hand_targets();
    Vector3 get_palm_offset(bool right) const; // the palm on the forearm node (its local space): where a tool is held
    void set_head_bend(float radians); // a body lying still: the head bent at the neck (+ back, - forward)

    void set_held_item(const tftd::ItemModel &item);
    enum class Carry { Free, Pistol, LongGun, Blade, Grenade, Scanner, Flare, Kit, Other };
    void set_inventory_hands(const tftd::ItemModel *left, Carry l, const tftd::ItemModel *right, Carry r, int active);
private:
    Carry _carry[2] = {};
public:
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
    // Units that carry items fight with the item in their hand (TftdMapNode keeps the items).
    bool uses_items() const { return _uses_items; }
    void set_uses_items(bool on) { _uses_items = on; }
    void set_weapon_type(const tftd::WeaponType *w) { if (w) _weapon_type = w; }
    void clear_held_item();
    int get_look() const { return _look; }
    bool is_melee() const { return _weapon_type->melee; }
    String get_weapon_key() const { return _weapon_type->key; }
    int get_fire_sound() const { return _weapon_type->fire_sound; }
    int get_hit_sound() const { return _weapon_type->hit_sound; }
    int get_death_sound() const { return _type ? tftd::unit_sounds(_type->key).death : -1; }
    int get_melee_skill() const { return _melee_skill; }
    int get_strength() const { return _strength; }
    void set_look(int number); // skin and hair of an aquanaut: 0 to 3
    // A blow by hand at what stands there: the kind is chosen from what he holds or what he is. Returns the seconds
    // until it lands.
    float play_strike(const Vector3 &world_target);
    String get_strike_name() const;
    float get_strike_time() const { return _strike_time + _strike_lead; } // from the call: the turn to face, then the blow
    float get_strike_hold() const { return _strike_hold; } // how long the point stays in after it lands
    void set_strike_skid(bool skid) { _strike_skid = skid; } // the blow that was just begun misses
    void shudder(float seconds, float strength); // he shakes where he stands (a charge through him)
    bool is_striking() const { return striking(); }
    Vector3 get_weapon_tip() const;  // in the world: the blade's point, or the striking hand
    Vector3 get_weapon_grip() const; // where the hand holds it
    // A shot passed by: 'offset' from him to where it came closest, in the world; he winces when it gets there.
    void flinch_from(const Vector3 &offset, float delay);
    void present_hand(const Vector3 &world_target, float seconds, bool overarm); // holds the free hand out toward it
    void kick_hand();                                                // the jet fires: the hand and body give back
    Vector3 get_present_palm() const;                                // where the palm is now, in the world
    // For trying things out: the squad pays no time units, takes no damage.
    static inline bool debug_free_tu = false, debug_invincible = false;
    uint8_t get_loft_id() const { return _loft_id; }
    int get_stand_height() const { return _kneeling ? _stand_height * 14 / 22 : _stand_height; } // an aquanaut: 22 and 14
    // Kneeling: a steadier aim and a smaller target. Only people on two legs can.
    bool can_kneel() const;
    float stride_step() const;
    bool is_kneeling() const { return _kneeling; }
    void set_kneeling(bool on) { _kneeling = on && can_kneel(); }
    bool is_conscious() const { return is_alive() && int(get_meta("stun_points", 0)) < _health; }
    void sync_stun();
    void panic_action(bool start);
    bool is_alive() const { return !_dead && !_dying && _health > 0; }
    int get_armor() const { return _plates[tftd::Front]; }
    int get_plate(int side) const { return side >= 0 && side < 5 ? _plates[side] : 0; }
    void apply_alien_difficulty(int level);
    int get_firing_accuracy() const { return _firing_accuracy; }
    void set_reactions(int r) { _reactions = r; }
    int get_reactions() const { return _reactions; }
    float reaction_score() const { return static_cast<float>(_reactions) * _tu / (_max_tu > 0 ? _max_tu : 1); }
    // Where the next damage comes from, so that he falls the right way; travel: the flight of the shot, in the world.
    void set_death_blow(const Vector3 &travel, int damage);
    void set_corpse_room(int open_directions) { _corpse_room = static_cast<uint8_t>(open_directions); }
    void set_corpse_neighbours(int directions) { _corpse_neighbours = static_cast<uint8_t>(directions); } // bodies lying there
    void set_corpse_floor(float height) { _corpse_floor = height; } // drawn ground above the feet
    void set_fall_height(float height) { _fall_height = height; }   // a swimmer sinks this far to the ground
    bool is_dying() const { return _dying; }
    void set_death_delay(float seconds) { _death_delay = seconds; } // until the shot arrives
    Vector2 get_body_extent(int only = -1) const;
    void take_damage(int raw_damage);
    void lose_health(int amount); // past the armour: bleeding
    // Fatal wounds, as the game has them: only the squad's people get them; each costs 1 health at the start of every
    // turn of theirs, a leg wound a tenth of the time units, a head or arm wound a tenth of the aim.
    enum { WOUND_HEAD, WOUND_TORSO, WOUND_RIGHT_ARM, WOUND_LEFT_ARM, WOUND_RIGHT_LEG, WOUND_LEFT_LEG, WOUND_PARTS };
    bool can_be_wounded() const;
    int get_wounds(int part) const { return part >= 0 && part < WOUND_PARTS ? _wounds[part] : 0; }
    int get_total_wounds() const { int n = 0; for (uint8_t w : _wounds) n += w; return n; }
    void add_wounds(int part, int count);
    Vector3 get_wound_place(int part) const; // in the body's own space (BodyPivot), for what shows there
    bool is_moving() const { return _moving; }

    void set_facing(int dir);
    int get_facing() const { return _facing; }
    Vector3i footfall_tile() const {
        return _moving && _step_progress >= 0.5f && _path_idx + 1 < _path_tiles.size()
            ? _path_tiles[_path_idx + 1] : _grid_pos;
    }
    Vector3i get_grid_pos() const { return _grid_pos; }
    const tftd::UnitType &get_type() const { return *_type; }
    String get_type_key() const { return _type->key; }
    int get_size() const { return _type->size; }
    bool is_flying() const { return tftd::gait_flies(_type->gait); }
    bool covers(const Vector3i &tile) const {
        const Vector3i d = tile - _grid_pos;
        return d.z == 0 && d.x >= 0 && d.y >= 0 && d.x < _type->size && d.y < _type->size;
    }
    void vanish(); // the body is gone when the shot arrives: something else stands up in its place
    bool has_vanished() const { return _vanished; }
    void play_transformation(TftdUnitNode *next);
    float get_death_delay() const { return _death_delay; }
    // The rude gesture: asks for it toward a place in the world; it starts as soon as he stands free (not walking,
    // aiming, throwing, striking or getting up) and is dropped if that takes too long. Costs nothing, moves nothing.
    bool play_gesture(const Vector3 &world_target);
    bool is_gesturing() const { return gesturing() || _gesture_wait > 0.0f; }
    bool is_human() const; // a person of the squad (or a civilian): one who would make the gesture
    bool first_sight_of(uint64_t id); // true the first time, and remembers it
    bool has_sighted(uint64_t id) const;
    void forget_sightings() { _sighted.clear(); }
    static constexpr float GESTURE_TIME = 1.3f;
};

} // namespace godot
