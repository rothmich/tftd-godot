// The rude gesture: an aquanaut who sees an alien for the first time sometimes gives it the finger. The free hand
// (the left one when the right holds a weapon) goes up and forward toward the alien, the back of the hand to it and the
// middle finger straight up, the rest a fist; it is jabbed at the alien twice, held, and comes down again. The sign is
// a hand of its own (tools/blender/rude_hands.py), hung on the forearm in place of the body's hand, which the creature
// shader hides meanwhile. With a two-handed weapon no hand is free: he pumps the weapon over his head instead. Without
// a rude hand (a civilian) he shakes his fist. The body turns a little toward the alien.
// It is all for the eye: no time units, no move, no delay; anything he is told to do (walk, aim, throw, strike) or that
// happens to him (a shot passing, dying) ends it.
#include "bridge/tftd_unit_node.h"

#include <godot_cpp/core/class_db.hpp>

#include <algorithm>
#include <cmath>

using namespace godot;

namespace {
constexpr float PI_G = 3.14159265359f;
constexpr float GESTURE_WAIT = 0.9f;  // he may be finishing a step: this long the gesture waits to start
constexpr float GESTURE_UP = 0.22f;   // the arm goes up
constexpr float GESTURE_DOWN = 0.25f; // and down again at the end
constexpr float SHAKE_HZ = 4.2f;
constexpr float SWAP_IN = 0.10f;  // the rude hand is shown this long after the arm starts up
constexpr float SWAP_OUT = 0.12f; // and the body's own hand again this long before the arm is down
constexpr float JAB_AT[2] = {0.30f, 0.56f};
constexpr float JAB_TIME = 0.20f;
constexpr float PUMP_HZ = 3.0f;

// The jabs at the alien: quick out, slower back.
float jab(float t) {
    float j = 0.0f;
    for (float at : JAB_AT) {
        const float x = (t - at) / JAB_TIME;
        if (x <= 0.0f || x >= 1.0f) continue;
        j = std::max(j, x < 0.3f ? std::sin(x / 0.3f * PI_G * 0.5f) : std::cos((x - 0.3f) / 0.7f * PI_G * 0.5f));
    }
    return j;
}

float wrap(float a) {
    while (a > PI_G) a -= 2.0f * PI_G;
    while (a < -PI_G) a += 2.0f * PI_G;
    return a;
}
} // namespace

void TftdUnitNode::bind_gesture_methods() {
    ClassDB::bind_method(D_METHOD("play_gesture", "world_target"), &TftdUnitNode::play_gesture);
    ClassDB::bind_method(D_METHOD("is_gesturing"), &TftdUnitNode::is_gesturing);
    ClassDB::bind_method(D_METHOD("is_human"), &TftdUnitNode::is_human);
}

bool TftdUnitNode::is_human() const {
    return _type && _type->gait == tftd::Gait::Walk && _type->size == 1 && _rig && _rig->knees && _right_forearm &&
        (_faction == 0 || _faction == 2);
}

bool TftdUnitNode::has_sighted(uint64_t id) const {
    return std::find(_sighted.begin(), _sighted.end(), id) != _sighted.end();
}

bool TftdUnitNode::first_sight_of(uint64_t id) {
    if (has_sighted(id)) return false;
    _sighted.push_back(id);
    return true;
}

// Standing free: not walking, aiming, holding a hand out, striking, wincing, getting up or down, nor going down.
bool TftdUnitNode::gesture_allowed() const {
    if (!is_human() || !is_alive() || _moving || _aim_timer > 0.0f || _present_timer > 0.0f || _kick_timer > 0.0f) return false;
    if (striking() || _flinch_timer > 0.0f || _flinch_delay > 0.0f) return false;
    return _kneel == (_kneeling ? 1.0f : 0.0f);
}

bool TftdUnitNode::play_gesture(const Vector3 &world_target) {
    if (!is_human() || !is_alive() || gesturing()) return false;
    const Vector3 d = world_target - get_global_position();
    if (d.x * d.x + d.z * d.z < 1e-4f) return false;
    _gesture_yaw = std::atan2(-d.x, -d.z);
    _gesture_wait = GESTURE_WAIT;
    if (gesture_allowed()) {
        _gesture_wait = 0.0f;
        _gesture_clock = 0.0f;
    }
    return true;
}

void TftdUnitNode::tick_gesture(float dt) {
    if (_gesture_wait > 0.0f) {
        _gesture_wait = std::max(0.0f, _gesture_wait - dt);
        if (gesture_allowed()) {
            _gesture_wait = 0.0f;
            _gesture_clock = 0.0f;
        }
        return;
    }
    if (!gesturing()) return;
    if (!gesture_allowed()) { // told to do something else, or hit: that comes first
        _gesture_clock = -1.0f;
        return;
    }
    _gesture_clock += dt;
    if (_gesture_clock >= GESTURE_TIME) _gesture_clock = -1.0f;
}

void TftdUnitNode::end_gesture() {
    _gesture_wait = 0.0f;
    if (!gesturing()) return;
    _gesture_clock = -1.0f;
    pose_rude_hand();
}

// The body turns toward the alien, but not more than a little past the way he faces: the feet stay put.
float TftdUnitNode::gesture_yaw(float yaw) const {
    const float off = std::clamp(wrap(_gesture_yaw - yaw), -1.0f, 1.0f);
    const float t = _gesture_clock;
    const float in = std::min(1.0f, t / GESTURE_UP), out = std::min(1.0f, std::max(0.0f, (GESTURE_TIME - t) / GESTURE_DOWN));
    return yaw + off * std::min(in, out) * 0.8f;
}

Vector3 TftdUnitNode::gesture_toward() const {
    const float rel = wrap(_gesture_yaw - _current_yaw);
    return Vector3(-std::sin(rel), 0.0f, -std::cos(rel));
}

// Where the hand goes, in the body's space (x right, y up, -z forward), from its shoulder. The finger: up and forward
// toward the alien, the elbow bent below it so that the forearm stands up, clear of the helmet; each jab pushes it at
// the alien. The fist (no rude hand): up and out, the arm nearly straight, shaken by bending the elbow in and out.
Vector3 TftdUnitNode::gesture_hand(const Vector3 &shoulder, float arm, bool left) const {
    const float t = _gesture_clock;
    const float side = left ? -1.0f : 1.0f;
    const Vector3 low(side * 0.10f * arm, -0.95f * arm, -0.05f * arm);
    if (t < 0.0f || t > GESTURE_TIME - GESTURE_DOWN) return shoulder + low;
    const float up = std::min(1.0f, t / GESTURE_UP);
    const float e = up * up * (3.0f - 2.0f * up);
    if (gesture_finger()) {
        // Not across the body: an alien on the other side is shown the finger from the hand's own side, the arm
        // clear of the helmet; the hand still turns its back to it (pose_rude_hand).
        Vector3 toward = gesture_toward();
        toward.x = side * std::max(side * toward.x, 0.05f);
        toward.normalize();
        const float j = jab(t);
        const Vector3 high = (toward * 0.62f + Vector3(side * 0.20f, 0.78f, 0.0f)).normalized() * arm * 0.80f +
            toward * (arm * 0.20f * j) + Vector3(0.0f, arm * 0.05f * j, 0.0f);
        return shoulder + low.lerp(high, e);
    }
    const float shake = t > GESTURE_UP ? std::sin((t - GESTURE_UP) * SHAKE_HZ * 2.0f * PI_G) : 0.0f;
    const Vector3 dir = Vector3(side * (0.48f - 0.06f * shake), 0.84f + 0.12f * shake, -0.34f).normalized();
    const Vector3 high = dir * arm * (0.90f + 0.09f * shake);
    return shoulder + low.lerp(high, e);
}

// Two-handed: the weapon goes up over the head, the muzzle up and toward the alien, and is pumped; both hands stay on it.
void TftdUnitNode::gesture_weapon(Vector3 &grip, Vector3 &dir, float arm) const {
    const float t = _gesture_clock;
    if (t < 0.0f) return;
    const float in = std::min(1.0f, t / GESTURE_UP), out = std::min(1.0f, std::max(0.0f, (GESTURE_TIME - t) / GESTURE_DOWN));
    const float k = std::min(in, out);
    const float e = k * k * (3.0f - 2.0f * k);
    const float pump = t > GESTURE_UP ? std::max(0.0f, std::sin((t - GESTURE_UP) * PUMP_HZ * 2.0f * PI_G)) : 0.0f;
    const Vector3 toward = gesture_toward();
    grip = grip.lerp(_hold + Vector3(0.06f * arm, (0.95f + 0.18f * pump) * arm, 0.0f) + toward * (0.22f * arm), e);
    dir = dir.lerp((toward * 0.75f + Vector3(0.0f, 0.66f, 0.0f)).normalized(), e).normalized();
}

// The rude hand in place of the body's own while the free hand is up: hung on the forearm at the wrist, turned so
// that the finger stands up and the back of the hand faces the alien. The body's hand is drawn into the wrist.
void TftdUnitNode::pose_rude_hand() {
    if (!_rude_hand[0]) return;
    const float t = _gesture_clock;
    const bool show = gesture_finger() && gesturing() && !_dying && !_dead && t > SWAP_IN && t < GESTURE_TIME - SWAP_OUT;
    const int s = gesture_left() ? 0 : 1;
    const float m = s == 0 ? -1.0f : 1.0f;
    const Vector3 wrist(_rude_wrist.x * m, _rude_wrist.y, _rude_wrist.z), axis(_rude_axis.x * m, _rude_axis.y, _rude_axis.z);
    const Vector3 elbow = s == 0 ? _elbow_l : _elbow_r;
    const MeshInstance3D *fore = s == 0 ? _left_forearm : _right_forearm;
    const Transform3D tf = fore->get_transform();
    const Vector3 now = tf.xform(wrist - elbow);
    if (show) {
        // The hand's frame at rest: along the arm, and the back of the hand (the palm faces the thigh).
        const Vector3 palm = Vector3(-m, 0.0f, 0.0f) - axis * (-m * axis.x);
        const Vector3 a0 = tf.basis.xform(axis).normalized();
        Vector3 b0 = tf.basis.xform(-palm);
        b0 = (b0 - a0 * b0.dot(a0)).normalized();
        const Vector3 toward = gesture_toward();
        const float j = jab(t);
        const Vector3 a1 = (Vector3(0.0f, 1.0f, 0.0f) + toward * (0.18f + 0.25f * j) + a0 * 0.35f).normalized();
        Vector3 b1 = toward - a1 * toward.dot(a1);
        b1 = b1.length_squared() > 1e-6f ? b1.normalized() : b0;
        const Basis from(a0, b0, a0.cross(b0)), to(a1, b1, a1.cross(b1)); // columns
        const float in = std::min(1.0f, (t - SWAP_IN) / 0.08f);
        const Quaternion turn = Quaternion().slerp((to * from.transposed()).get_rotation_quaternion(), in);
        const Basis hand = Basis(turn) * tf.basis;
        _rude_hand[s]->set_transform(Transform3D(hand, now - hand.xform(wrist - elbow)));
    }
    _rude_hand[s]->set_visible(show);
    _rude_hand[1 - s]->set_visible(false);
    if (!show && !_rude_shown) return;
    _rude_shown = show;
    if (!_skeleton) return;
    for (const char *name : {"Body", "BodyFar"}) {
        auto *body = Object::cast_to<MeshInstance3D>(_skeleton->get_node_or_null(NodePath(name)));
        if (!body) continue;
        body->set_instance_shader_parameter("hand_cut", Vector4(wrist.x, wrist.y, wrist.z, show ? _rude_hide.y : 0.0f));
        body->set_instance_shader_parameter("hand_axis", Vector4(axis.x, axis.y, axis.z, _rude_hide.x));
        body->set_instance_shader_parameter("hand_to", Vector4(now.x, now.y, now.z, static_cast<float>(s == 0 ? tftd::RIG_FORE_L : tftd::RIG_FORE_R)));
    }
}
