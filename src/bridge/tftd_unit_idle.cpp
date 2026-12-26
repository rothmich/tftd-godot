// Standing about in a battle. A unit on two legs that stands still with nothing to do is not a statue: it breathes (the
// shoulders and the weapon rise and fall a few millimetres, the head nods with it), its weight goes slowly from one
// foot to the other (the hips to the side, the feet left where they are), it glances about now and then and its weapon
// drifts a little in its hands. Each unit has its own rhythm (from its instance id), each kind its own manner: the
// Lobsterman slow and heavy, the Aquatoid twitchy, the Gillman restless, the Tasoth upright and watchful, the zombie
// swaying and slack. It fades in over a second or so of standing and out at once when the unit walks, aims, strikes,
// throws, gestures, is hit or falls; kneeling keeps the breath and the glances but not the sway. All for the eye.
#include "bridge/tftd_unit_node.h"

#include <algorithm>
#include <cmath>
#include <string_view>

using namespace godot;

namespace {
constexpr float TAU_I = 6.28318530718f;

struct Manner {
    float breath_period; // seconds a breath
    float breath;        // how deep: metres the hands rise
    float sway;          // metres the hips go to the side
    float sway_period;   // seconds from one foot to the other and back
    float look;          // radians the head turns at most
    float look_pace;     // how quickly the glances come and go (1: a human's)
    float tilt;          // radians of quick head tilts (the Aquatoid's)
    float drift;         // radians the weapon wanders
};

Manner manner_for(std::string_view key) {
    //                 period breath  sway   sway_p look  pace  tilt  drift
    if (key.rfind("TDXCOM", 0) == 0) return {3.9f, .0055f, .016f, 8.5f, .50f, 1.0f, .00f, .022f};
    if (key == "LOBSTER") return {5.6f, .0080f, .010f, 12.f, .30f, .55f, .00f, .010f};
    if (key == "AQUA") return {2.8f, .0040f, .008f, 6.0f, .55f, 1.7f, .14f, .030f};
    if (key == "GILLMAN") return {3.1f, .0050f, .020f, 6.5f, .60f, 1.4f, .05f, .028f};
    if (key.rfind("TASOTH", 0) == 0) return {4.6f, .0060f, .012f, 10.f, .45f, .80f, .00f, .016f};
    if (key == "DEEPONE") return {4.2f, .0070f, .018f, 9.0f, .35f, .70f, .03f, .018f};
    if (key == "ZOMBIE") return {6.5f, .0030f, .030f, 7.0f, .20f, .40f, .10f, .000f};
    if (key.rfind("CIVIL", 0) == 0) return {3.6f, .0050f, .020f, 7.5f, .55f, 1.2f, .00f, .020f};
    return {4.0f, .0050f, .014f, 9.0f, .40f, 1.0f, .00f, .020f};
}

float smooth(float a, float b, float x) {
    const float t = std::clamp((x - a) / (b - a), 0.0f, 1.0f);
    return t * t * (3.0f - 2.0f * t);
}
} // namespace

void TftdUnitNode::tick_idle(float dt) {
    if (_idle_seed < 0.0f) {
        const uint64_t h = get_instance_id() * 0x9E3779B97F4A7C15ull;
        _idle_seed = static_cast<float>((h >> 33) % 10007u) / 10007.0f * 100.0f;
    }
    // Only when nothing else is going on. Out quickly, in slowly (and only after a short wait while it builds up).
    const bool quiet = is_conscious() && !_moving && _aim_timer <= 0.0f && !striking() && _present_timer <= 0.0f &&
        !gesturing() && _flinch_timer <= 0.0f && _flinch_delay <= 0.0f && _shudder_timer <= 0.0f && !_lively &&
        _stride_blend < 0.05f && !has_meta("unconscious") && !has_meta("no_idle"); // no_idle: a still model (renders)
    _idle += ((quiet ? 1.0f : 0.0f) - _idle) * std::min(1.0f, dt * (quiet ? 0.9f : 9.0f));
    if (_idle < 0.0005f) _idle = 0.0f;
    _idle_time += dt;
    const Manner m = manner_for(std::string_view(_type->key));
    const float t = _idle_time + _idle_seed;
    const float w = _idle;

    // The breath: in a little quicker than out.
    const float bp = std::fmod(t / m.breath_period + _idle_seed * 0.37f, 1.0f);
    const float breath = bp < 0.42f ? smooth(0.0f, 0.42f, bp) : 1.0f - smooth(0.42f, 1.0f, bp);
    // The weight from foot to foot: slow, uneven, resting a while on each side.
    const float s = std::sin(TAU_I * t / m.sway_period) + 0.35f * std::sin(TAU_I * t / (m.sway_period * 2.3f) + 1.7f);
    const float sway = std::clamp(s * 0.8f, -1.0f, 1.0f);
    _idle_sway = m.sway * sway * w * (1.0f - _kneel);
    // The hands rise with the breath and wander a little; the weapon drifts to the side.
    _idle_hands = Vector3(0.004f * std::sin(t * 0.47f + 2.0f), m.breath * (breath - 0.5f) * 2.0f, 0.003f * std::sin(t * 0.31f)) * w;
    _idle_aim = m.drift * (std::sin(t * 0.43f) + 0.5f * std::sin(t * 1.13f + 0.6f)) * 0.67f * w;

    // Glances: now and then the head turns to look about, holds, and comes back to the front.
    const float pace = m.look_pace;
    const float glance = smooth(0.15f, 0.65f, std::sin(t * 0.17f * pace + _idle_seed));
    const float where = std::clamp(std::sin(t * 0.29f * pace + 1.3f) + 0.6f * std::sin(t * 0.71f * pace), -1.0f, 1.0f);
    const float turn = m.look * where * glance;
    const float nod = 0.022f * (breath - 0.5f) + 0.05f * glance * std::sin(t * 0.23f * pace + 0.4f);
    const float tilt = m.tilt * smooth(0.6f, 0.95f, std::sin(t * 0.9f * pace + _idle_seed * 2.0f)) * std::sin(t * 2.3f);
    const Quaternion want = Quaternion(Vector3(0, 1, 0), turn * w) * Quaternion(Vector3(1, 0, 0), -nod * w) *
        Quaternion(Vector3(0, 0, 1), tilt * w);
    _idle_neck = _idle_neck.slerp(want, std::min(1.0f, dt * 4.0f)).normalized();
}
