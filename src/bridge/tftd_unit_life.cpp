// Units outside a battle: the base's people at work, walking about, a body on the autopsy table. The part of
// TftdUnitNode that needs no map: places are in the parent's space, in battle units (a person is about 2.6 tall).
#include "bridge/tftd_unit_node.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <string_view>

#include <godot_cpp/variant/utility_functions.hpp>

using namespace godot;
using namespace tftd;

namespace {

constexpr float PI_F = 3.14159265359f;

float wrap(float a) {
    while (a > PI_F) a -= 2.0f * PI_F;
    while (a < -PI_F) a += 2.0f * PI_F;
    return a;
}

} // namespace

TftdUnitNode *TftdUnitNode::make(const String &type_key) {
    const UnitType *type = find_unit_type(type_key.utf8().get_data());
    if (!type) {
        UtilityFunctions::push_error("TftdUnitNode.make: unknown unit type ", type_key);
        return nullptr;
    }
    static const std::vector<Sprite32x40> no_sprites; // all types are sculpted
    auto *unit = memnew(TftdUnitNode);
    unit->set_name(type->name);
    unit->setup_from_model(get_cached_unit_model(type->key, no_sprites, false), Vector3i(), 0, *type);
    unit->set_scale(Vector3(1.0f, 1.0f, 1.0f)); // its sculpted size: the battlescape's fit under a level's ceiling is not for rooms built in metres
    unit->_lively = true;
    unit->_yaw_free = true;
    unit->_free_yaw = unit->_current_yaw = 0.0f;
    // Each one moves a little differently.
    uint64_t h = unit->get_instance_id() * 0x9E3779B97F4A7C15ull;
    h ^= h >> 29;
    unit->_life_seed = static_cast<float>(h % 10007u) / 10007.0f * 100.0f;
    if (type->faction == 0 || std::string_view(type->key).substr(0, 9) == "SCIENTIST") unit->set_look(0); // people of several looks
    return unit;
}

void TftdUnitNode::walk_to(const Vector3 &point, float speed) {
    PackedVector3Array pts;
    pts.push_back(point);
    walk_path(pts, speed);
}

void TftdUnitNode::walk_path(const PackedVector3Array &points, float speed) {
    if (_dead || _dying || points.is_empty() || !_body_pivot) return;
    _free_path.assign(points.ptr(), points.ptr() + points.size());
    _free_idx = 0;
    _free_speed = std::max(0.05f, speed);
    _free_walk = true;
    _moving = true;
    _yaw_free = true;
}

void TftdUnitNode::stop_walking() {
    if (!_free_walk) return;
    _free_walk = false;
    _moving = false;
    _free_path.clear();
}

void TftdUnitNode::face_toward(const Vector3 &point) {
    const Vector3 d = point - get_position();
    if (d.x * d.x + d.z * d.z < 1e-6f) return;
    set_yaw(std::atan2(-d.x, -d.z));
}

void TftdUnitNode::set_yaw(float radians) {
    _yaw_free = true;
    _free_yaw = wrap(radians);
    _facing = static_cast<int>(std::lround(-_free_yaw / (PI_F / 4.0f)) + 16) % 8;
}

void TftdUnitNode::set_busy(int kind) {
    _busy = std::clamp(kind, 0, 7);
}

void TftdUnitNode::set_work_height(float height) {
    _work_height = std::max(0.0f, height);
}

void TftdUnitNode::set_glasses(bool on) {
    if (!_skeleton) return;
    for (int i = 0; i < _skeleton->get_child_count(); ++i) {
        if (auto *body = Object::cast_to<MeshInstance3D>(_skeleton->get_child(i))) body->set_instance_shader_parameter("glasses", on ? 1.0f : 0.0f);
    }
}

// Straight from point to point at an even pace; the legs keep step with the ground covered, as in a battle.
void TftdUnitNode::walk_freely(float dt) {
    if (_free_idx >= _free_path.size()) {
        stop_walking();
        emit_signal("arrived");
        return;
    }
    const Vector3 at = get_position();
    const Vector3 goal = _free_path[_free_idx];
    Vector3 to = goal - at;
    const float flat = Vector2(to.x, to.z).length();
    float step = _free_speed * dt;
    if (flat > 0.01f) {
        _free_yaw = std::atan2(-to.x, -to.z);
        // Turn on the spot first, standing, rather than walk sideways or backwards; going on only once facing the way.
        const float off = std::abs(wrap(_free_yaw - _current_yaw));
        const float go = std::clamp((0.5f - off) / 0.35f, 0.0f, 1.0f);
        step *= go;
        _moving = go > 0.0f;
    }
    const float moved = std::min(step, std::max(flat, std::abs(static_cast<float>(to.y))));
    const float gait_before = _gait;
    _gait += std::min(step, flat) / (2.0f * stride_step());
    for (int foot = 0; foot < 2; ++foot) { // a foot comes down at 0 (left) and at 0.5 (right) of the cycle
        const float k = foot * 0.5f;
        if (std::floor(gait_before - k) != std::floor(_gait - k)) emit_signal("footfall", foot);
    }
    _gait = std::fmod(_gait, 1.0f);
    const float dist = to.length();
    if (dist <= moved + 1e-4f) {
        set_position(goal);
        if (++_free_idx >= _free_path.size()) {
            stop_walking();
            emit_signal("arrived");
        }
        return;
    }
    if (flat > 1e-4f) set_position(at + to * (moved / flat)); // up or down a slope as it goes
    else set_position(at + Vector3(0.0f, std::copysign(moved, static_cast<float>(to.y)), 0.0f));
}

// Hands at work, in body space (facing -Z, feet at the origin); false: nothing to do with them.
bool TftdUnitNode::busy_hands(Vector3 &left, Vector3 &right, bool &use_left, float &nod, float &lean) const {
    nod = 0.0f;
    lean = 0.0f;
    if (!_lively || _busy == 0 || _moving || !_right_forearm || !_rig) return false;
    const float s = _body_height / 2.6f; // the woman is a little smaller
    const float t = _life_time + _life_seed;
    auto wave = [&](float f, float ph) { return std::sin(t * f + ph + _life_seed * 1.7f); };
    // Now and then a pause, then a burst of work.
    const float pace = 0.55f + 0.45f * std::max(0.0f, wave(0.23f, 0.0f));
    float h = 0.0f;
    use_left = true;
    if (_hands_set) { // given places in the world, worked at with small movements
        const Transform3D inv = (get_global_transform() * _body_pivot->get_transform()).affine_inverse();
        const float saw = wave(1.6f, 0.0f) * pace * _hands_work, pick = std::max(0.0f, wave(0.9f, 1.3f)) * pace * _hands_work;
        right = inv.xform(_hand_world_r) + Vector3(0.035f * saw, 0.012f + 0.02f * pick, 0.01f * wave(0.7f, 2.0f));
        left = inv.xform(_hand_world_l) + Vector3(0.008f * wave(0.5f, 0.4f), 0.006f * wave(0.8f, 1.1f), 0.008f * wave(0.6f, 2.6f));
        use_left = _hands_set_left;
        nod = _busy == 5 ? 0.55f : 0.35f;
        lean = _busy == 5 ? 0.10f : 0.04f;
        return true;
    }
    switch (_busy) {
        case 1: { // at a bench: handling things, now this hand, now that one
            h = _work_height > 0.0f ? _work_height + 0.12f : 1.44f * s;
            const float reach_out = std::max(0.0f, wave(0.31f, 2.0f)) * 0.10f;
            right = Vector3(0.15f * s + 0.05f * wave(0.9f, 0.3f) * pace + reach_out * 0.5f, h + 0.03f * std::max(0.0f, wave(1.7f, 1.0f)) * pace, -0.36f * s - reach_out);
            left = Vector3(-0.15f * s + 0.04f * wave(0.7f, 2.1f) * pace, h + 0.025f * std::max(0.0f, wave(1.3f, 0.2f)) * pace, -0.33f * s + 0.03f * wave(0.5f, 1.4f));
            nod = 0.38f;
            lean = 0.05f;
            break;
        }
        case 2: { // typing: quick small taps, the hands drifting along the keys
            h = _work_height > 0.0f ? _work_height + 0.05f : 1.36f * s;
            const float drift = 0.02f * wave(0.4f, 0.0f);
            right = Vector3(0.12f * s + drift, h + 0.014f * std::max(0.0f, wave(11.0f, 0.0f)) * pace, -0.34f * s);
            left = Vector3(-0.12f * s + drift, h + 0.014f * std::max(0.0f, wave(11.0f, 1.9f)) * pace, -0.34f * s);
            nod = 0.16f;
            lean = 0.03f;
            break;
        }
        case 3: { // at a microscope: bent to the eyepieces, the fingers on the knobs
            h = _work_height > 0.0f ? _work_height + 0.10f : 1.42f * s;
            right = Vector3(0.13f * s, h + 0.006f * wave(1.1f, 0.0f), -0.27f * s + 0.006f * wave(0.8f, 1.0f));
            left = Vector3(-0.13f * s, h + 0.006f * wave(0.9f, 2.0f), -0.28f * s);
            nod = 0.62f;
            lean = 0.10f;
            break;
        }
        case 4: { // writing on a clipboard held against the chest
            left = Vector3(-0.07f * s, 1.62f * s, -0.30f * s);
            right = Vector3(0.02f * s + 0.035f * wave(1.9f, 0.0f) * pace, 1.645f * s + 0.012f * wave(6.0f, 0.4f) * pace, -0.33f * s);
            nod = 0.45f;
            break;
        }
        case 5: { // at the autopsy table: reaching over the body, instruments in the hands
            h = _work_height > 0.0f ? _work_height + 0.08f : 1.62f * s;
            const float reach_in = std::max(0.0f, wave(0.27f, 0.7f)) * 0.12f;
            right = Vector3(0.13f * s + 0.05f * wave(0.8f, 0.0f) * pace, h + 0.04f * wave(1.4f, 0.9f) * pace, -0.42f * s - reach_in);
            left = Vector3(-0.15f * s + 0.03f * wave(0.6f, 2.5f) * pace, h + 0.02f * wave(1.1f, 0.3f), -0.38f * s - reach_in * 0.5f);
            nod = 0.52f;
            lean = 0.08f;
            break;
        }
        case 6: { // writing on a board at the height of the face
            right = Vector3(0.16f * s + 0.08f * wave(0.8f, 0.0f) * pace, 2.02f * s + 0.04f * wave(2.3f, 1.0f) * pace, -0.50f * s);
            use_left = false;
            nod = -0.05f;
            break;
        }
        case 7: { // arms folded
            right = Vector3(-0.10f * s, 1.70f * s, -0.24f * s);
            left = Vector3(0.11f * s, 1.66f * s, -0.22f * s);
            nod = 0.05f;
            break;
        }
        default: return false;
    }
    return true;
}

// The head: bent to the work, or looking round now and then while standing.
void TftdUnitNode::live_head(float dt) {
    if (!_skeleton || !_rig || !_rig->neck) return;
    Vector3 l, r;
    bool use_l;
    float nod = 0.0f, lean = 0.0f;
    const bool busy = busy_hands(l, r, use_l, nod, lean);
    const float t = _life_time + _life_seed;
    float turn = 0.0f;
    if (!_moving) {
        const float look = std::sin(t * 0.13f) + 0.6f * std::sin(t * 0.31f + 1.0f);
        turn = (busy ? 0.12f : 0.45f) * std::clamp(look, -1.0f, 1.0f) * std::abs(std::sin(t * 0.07f + 0.5f));
        nod += busy ? 0.04f * std::sin(t * 0.9f) : 0.05f * std::sin(t * 0.21f);
    }
    const Quaternion want = Quaternion(Vector3(0, 1, 0), turn) * Quaternion(Vector3(1, 0, 0), -nod);
    const float k = std::min(1.0f, dt * 3.0f);
    _bend[2] = _bend[2].slerp(want, k).normalized();
    _lean += ((busy ? lean : 0.0f) - _lean) * k;
}

// Laid on the back as a body on a table: flat, the arms along the sides, the legs straight.
void TftdUnitNode::lie_on_back() {
    if (!_rig || !_body_pivot) return;
    stop_walking();
    _busy = 0;
    _moving = false;
    clear_held_item();
    // Limbs in body space, in the order of RigPart from RIG_ARM_L: arms, forearms, thighs, shins, head.
    auto limb = [](float side, float out, float fwd) {
        return Quaternion(Vector3(0, 0, 1), side * out * PI_F / 180.0f) * Quaternion(Vector3(1, 0, 0), fwd * PI_F / 180.0f);
    };
    Quaternion q[9];
    for (int i = 0; i < 8; ++i) {
        const float s = i % 2 == 0 ? -1.0f : 1.0f;
        const float out = i < 2 ? 7.0f : i < 4 ? 5.0f : i < 6 ? 3.0f : 2.0f;
        q[i] = limb(s, out, i < 4 ? 4.0f : 0.0f);
    }
    q[8] = Quaternion();
    for (int i = 0; i < 4; ++i) _arm_rot[i] = q[i == 0 ? 0 : i == 1 ? 2 : i == 2 ? 1 : 3];
    const Vector3 up(0, 1, 0), dir(0, 0, -1); // the head toward -Z
    const Basis turn = Basis(up.cross(dir).normalized(), PI_F * 0.5f) * Basis(up, PI_F);
    _torso->set_position(_rig->joint[RIG_TORSO]);
    _bob = 0.0f;
    for (MeshInstance3D *part : {_torso, _left_leg, _right_leg}) {
        part->set_extra_cull_margin(1.0f);
        if (auto *far = Object::cast_to<MeshInstance3D>(part->get_node_or_null(NodePath("Far")))) far->set_extra_cull_margin(1.0f);
    }
    const float floor = _corpse_floor;
    _corpse_floor = 0.0f;
    lay_down(Transform3D(turn, -dir * (_body_height * 0.5f)), q, 1.0f, 0.0f);
    _corpse_floor = floor;
    // Centre it: the middle of all its outermost points over the origin.
    MeshInstance3D *nodes[7] = {_torso, _left_arm, _right_arm, _left_forearm, _right_forearm, _left_leg, _right_leg};
    const Transform3D body = _body_pivot->get_transform();
    Vector3 lo(1e9f, 1e9f, 1e9f), hi = -lo;
    for (int i = 0; i < RIG_PARTS; ++i) {
        Transform3D xf;
        if (i < 7) {
            if (!nodes[i]) continue;
            xf = body * nodes[i]->get_transform();
        } else {
            const int owner = i == RIG_HEAD ? RIG_TORSO : i - 2;
            if (!nodes[owner]) continue;
            xf = body * nodes[owner]->get_transform() * Transform3D(Basis(_bend[i - RIG_SHIN_L]), _rig->joint[i] - _rig->joint[owner]);
        }
        for (const Vector3 &p : _rig->hull[i]) {
            const Vector3 w = xf.xform(p - _rig->joint[i]);
            lo = lo.min(w);
            hi = hi.max(w);
        }
    }
    if (lo.x < hi.x) {
        const Vector3 mid = (lo + hi) * 0.5f;
        _body_pivot->set_position(_body_pivot->get_position() - Vector3(mid.x, 0.0f, mid.z));
    }
    _dying = false;
    _dead = true;
    update_skeleton();
}

void TftdUnitNode::set_hand_targets(const Vector3 &left, const Vector3 &right, bool use_left, float work) {
    _hands_work = std::clamp(work, 0.0f, 2.0f);
    _hand_world_l = left;
    _hand_world_r = right;
    _hands_set = true;
    _hands_set_left = use_left;
}

void TftdUnitNode::clear_hand_targets() {
    _hands_set = false;
}

Vector3 TftdUnitNode::get_palm_offset(bool right) const {
    const Vector3 p = _palm_r - _elbow_r;
    return right ? p : Vector3(-p.x, p.y, p.z);
}

void TftdUnitNode::set_head_bend(float radians) {
    if (!_rig || !_rig->neck) return;
    _bend[2] = Quaternion(Vector3(1, 0, 0), radians);
    apply_bends();
    update_skeleton();
}

Vector3 TftdUnitNode::get_part_point(int part) const {
    if (!_body_pivot || !_rig) return get_global_position();
    const Vector3 standing = get_wound_place(part);
    MeshInstance3D *node = _torso;
    int joint = RIG_TORSO;
    switch (part) {
        case WOUND_RIGHT_ARM: node = _right_arm; joint = RIG_ARM_R; break;
        case WOUND_LEFT_ARM: node = _left_arm; joint = RIG_ARM_L; break;
        case WOUND_RIGHT_LEG: node = _right_leg; joint = RIG_THIGH_R; break;
        case WOUND_LEFT_LEG: node = _left_leg; joint = RIG_THIGH_L; break;
        default: break;
    }
    if (!node) return get_global_position();
    return get_global_transform().xform(_body_pivot->get_transform().xform(node->get_transform().xform(standing - _rig->joint[joint])));
}
