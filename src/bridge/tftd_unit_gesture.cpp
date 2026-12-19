// The rude gesture: an aquanaut who sees an alien for the first time sometimes shakes his fist at it. The free arm
// (the left one when the right holds a weapon) goes up above the head, the fist is shaken three times, the body turns
// a little toward the alien, and the arm comes down again. It is all for the eye: no time units, no move, no delay;
// anything he is told to do (walk, aim, throw, strike) or that happens to him (a shot passing, dying) ends it.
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

// The body turns toward the alien, but not more than a little past the way he faces: the feet stay put.
float TftdUnitNode::gesture_yaw(float yaw) const {
    const float off = std::clamp(wrap(_gesture_yaw - yaw), -1.0f, 1.0f);
    const float t = _gesture_clock;
    const float in = std::min(1.0f, t / GESTURE_UP), out = std::min(1.0f, std::max(0.0f, (GESTURE_TIME - t) / GESTURE_DOWN));
    return yaw + off * std::min(in, out) * 0.8f;
}

// Where the fist goes, in the body's space (x right, y up, -z forward), from its shoulder: up and out toward the
// alien, the arm nearly straight and well clear of the helmet, so that it reads from the high camera; it is shaken
// by bending the elbow in and out.
Vector3 TftdUnitNode::gesture_hand(const Vector3 &shoulder, float arm, bool left) const {
    const float t = _gesture_clock;
    const float side = left ? -1.0f : 1.0f;
    const Vector3 low(side * 0.10f * arm, -0.95f * arm, -0.05f * arm);
    if (t < 0.0f || t > GESTURE_TIME - GESTURE_DOWN) return shoulder + low;
    const float up = std::min(1.0f, t / GESTURE_UP);
    const float e = up * up * (3.0f - 2.0f * up);
    const float shake = t > GESTURE_UP ? std::sin((t - GESTURE_UP) * SHAKE_HZ * 2.0f * PI_G) : 0.0f;
    const Vector3 dir = Vector3(side * (0.48f - 0.06f * shake), 0.84f + 0.12f * shake, -0.34f).normalized();
    const Vector3 high = dir * arm * (0.90f + 0.09f * shake);
    return shoulder + low.lerp(high, e);
}
