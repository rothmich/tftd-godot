// Blows by hand: each melee weapon and each creature that fights by hand has its own short strike, keyed in time.
// The keys give where each hand goes (from its own shoulder, in arm lengths, in the body's space: x right, y up,
// -z forward), where the blade points, and how the whole body leans (x), turns (y), dips a shoulder (z), steps in
// and drops. pose_arms() and animate() follow them; the blow lands at the key marked as the impact.
#include "bridge/tftd_unit_node.h"

#include <godot_cpp/classes/mesh.hpp>
#include <godot_cpp/classes/mesh_instance3d.hpp>
#include <godot_cpp/core/class_db.hpp>

#include <algorithm>
#include <cctype>
#include <cmath>
#include <iterator>
#include <string>

using namespace godot;

namespace {

struct StrikeKey {
    float t;
    float r[3], l[3], d[3];
    float lean, twist, roll, step, drop, tentacles;
};

struct StrikeKind {
    const char *name;
    float time;     // seconds, all of it
    float impact;   // fraction of the time at which it lands
    float hold_end; // fraction: the point stays in until then (thrusts)
    float reach;    // how far ahead of him the point gets as keyed, in the body's own measure; 0: no farther step
    const StrikeKey *keys;
    int count;
};

// Vibro blade, a drill: a short aim with the point (the left hand forward to steady it) and the arm drawn back by
// the ribs, the point driven in at the chest, held there with the body braced and leaning into it while the blade
// bores (strike_pose() adds the judder and the pushes), then pulled out.
constexpr StrikeKey DRILL[] = {
    {0.00f, {0.20f, -0.70f, -0.50f}, {-0.10f, -0.85f, -0.15f}, {0.00f, 0.25f, -1.00f}, 0.00f, 0.00f, 0.00f, 0.00f, 0.00f, 0.0f},
    {0.16f, {0.30f, -0.58f, 0.04f}, {-0.16f, -0.48f, -0.62f}, {0.04f, 0.04f, -1.00f}, 0.06f, -0.30f, 0.04f, -0.06f, 0.00f, 0.0f},
    {0.27f, {-0.08f, -0.24f, -0.96f}, {-0.24f, -0.58f, -0.45f}, {-0.04f, -0.04f, -1.00f}, -0.20f, 0.20f, -0.03f, 0.28f, 0.05f, 0.0f},
    {0.70f, {-0.06f, -0.22f, -0.98f}, {-0.24f, -0.60f, -0.42f}, {-0.04f, -0.05f, -1.00f}, -0.25f, 0.22f, -0.03f, 0.34f, 0.07f, 0.0f},
    {0.84f, {0.28f, -0.62f, -0.12f}, {-0.14f, -0.75f, -0.20f}, {0.06f, 0.14f, -1.00f}, 0.05f, -0.10f, 0.00f, -0.03f, 0.00f, 0.0f},
    {1.00f, {0.20f, -0.70f, -0.50f}, {-0.10f, -0.85f, -0.15f}, {0.00f, 0.25f, -1.00f}, 0.00f, 0.00f, 0.00f, 0.00f, 0.00f, 0.0f},
};
// Thermic lance: drawn back by the hip, driven straight in at the chest, held there while the point burns, pulled out.
constexpr StrikeKey THRUST[] = {
    {0.00f, {0.20f, -0.70f, -0.50f}, {-0.10f, -0.85f, -0.15f}, {0.00f, 0.10f, -1.00f}, 0.00f, 0.00f, 0.00f, 0.00f, 0.00f, 0.0f},
    {0.26f, {0.34f, -0.74f, 0.08f}, {-0.20f, -0.50f, -0.60f}, {0.14f, 0.10f, -1.00f}, 0.08f, -0.38f, 0.04f, -0.08f, 0.00f, 0.0f},
    {0.36f, {-0.12f, -0.20f, -0.97f}, {-0.30f, -0.70f, 0.25f}, {-0.06f, -0.03f, -1.00f}, -0.22f, 0.24f, -0.04f, 0.32f, 0.05f, 0.0f},
    {0.62f, {-0.12f, -0.18f, -0.95f}, {-0.30f, -0.70f, 0.25f}, {-0.06f, -0.03f, -1.00f}, -0.20f, 0.22f, -0.04f, 0.30f, 0.05f, 0.0f},
    {0.80f, {0.30f, -0.70f, -0.22f}, {-0.15f, -0.80f, -0.05f}, {0.12f, 0.10f, -1.00f}, 0.04f, -0.08f, 0.00f, 0.00f, 0.00f, 0.0f},
    {1.00f, {0.20f, -0.70f, -0.50f}, {-0.10f, -0.85f, -0.15f}, {0.00f, 0.10f, -1.00f}, 0.00f, 0.00f, 0.00f, 0.00f, 0.00f, 0.0f},
};
// Heavy thermic lance: both hands on it (the left is put on the shaft), a crouch, a step into it with the body behind
// the point, a long burn, and the recoil back.
constexpr StrikeKey RAM[] = {
    {0.00f, {0.00f, -0.70f, -0.40f}, {0, 0, 0}, {-0.15f, 0.10f, -1.00f}, 0.00f, 0.00f, 0.00f, 0.00f, 0.00f, 0.0f},
    {0.28f, {0.10f, -0.80f, 0.18f}, {0, 0, 0}, {-0.12f, 0.16f, -1.00f}, 0.12f, -0.24f, 0.00f, -0.12f, 0.08f, 0.0f},
    {0.40f, {-0.22f, -0.55f, -0.70f}, {0, 0, 0}, {-0.05f, 0.12f, -1.00f}, -0.24f, 0.10f, 0.00f, 0.46f, 0.12f, 0.0f},
    {0.68f, {-0.22f, -0.53f, -0.68f}, {0, 0, 0}, {-0.05f, 0.12f, -1.00f}, -0.22f, 0.10f, 0.00f, 0.44f, 0.12f, 0.0f},
    {0.82f, {0.05f, -0.75f, -0.05f}, {0, 0, 0}, {-0.12f, 0.16f, -1.00f}, 0.10f, -0.05f, 0.00f, -0.08f, 0.02f, 0.0f},
    {1.00f, {0.00f, -0.70f, -0.40f}, {0, 0, 0}, {-0.15f, 0.10f, -1.00f}, 0.00f, 0.00f, 0.00f, 0.00f, 0.00f, 0.0f},
};
// Anything else in the hand (the tazer), or a fist: cocked back with the shoulder, a straight punch, the shoulder dips
// into it, the other hand pulled back.
constexpr StrikeKey PUNCH[] = {
    {0.00f, {0.10f, -0.55f, -0.45f}, {-0.10f, -0.55f, -0.50f}, {0.00f, 0.00f, -1.00f}, 0.00f, 0.00f, 0.00f, 0.00f, 0.00f, 0.0f},
    {0.26f, {0.12f, -0.45f, 0.12f}, {-0.12f, -0.42f, -0.58f}, {0.00f, 0.10f, -1.00f}, 0.02f, -0.30f, 0.12f, -0.04f, 0.00f, 0.0f},
    {0.40f, {-0.18f, -0.12f, -0.97f}, {-0.10f, -0.60f, 0.02f}, {-0.05f, 0.00f, -1.00f}, -0.14f, 0.30f, -0.16f, 0.16f, 0.03f, 0.0f},
    {0.58f, {-0.16f, -0.14f, -0.94f}, {-0.10f, -0.60f, 0.02f}, {-0.05f, 0.00f, -1.00f}, -0.12f, 0.27f, -0.14f, 0.15f, 0.03f, 0.0f},
    {1.00f, {0.10f, -0.80f, -0.25f}, {-0.10f, -0.80f, -0.25f}, {0.00f, 0.00f, -1.00f}, 0.00f, 0.00f, 0.00f, 0.00f, 0.00f, 0.0f},
};
// Thermal tazer: a short cock of the wrist, a quick jab, the electrode pressed on him and held there while the
// charge goes through (strike_pose() adds the tremble), and drawn back.
constexpr StrikeKey TAZER[] = {
    {0.00f, {0.10f, -0.55f, -0.45f}, {-0.10f, -0.55f, -0.50f}, {0.00f, 0.00f, -1.00f}, 0.00f, 0.00f, 0.00f, 0.00f, 0.00f, 0.0f},
    {0.22f, {0.16f, -0.40f, -0.12f}, {-0.12f, -0.45f, -0.55f}, {0.00f, 0.08f, -1.00f}, 0.03f, -0.24f, 0.08f, -0.04f, 0.00f, 0.0f},
    {0.34f, {-0.16f, -0.16f, -0.97f}, {-0.10f, -0.62f, 0.00f}, {-0.05f, 0.00f, -1.00f}, -0.12f, 0.26f, -0.10f, 0.16f, 0.02f, 0.0f},
    {0.70f, {-0.15f, -0.15f, -0.96f}, {-0.10f, -0.62f, 0.00f}, {-0.05f, 0.00f, -1.00f}, -0.14f, 0.25f, -0.10f, 0.17f, 0.02f, 0.0f},
    {0.84f, {0.12f, -0.48f, -0.28f}, {-0.10f, -0.70f, -0.25f}, {0.00f, 0.05f, -1.00f}, 0.02f, -0.05f, 0.02f, -0.02f, 0.00f, 0.0f},
    {1.00f, {0.10f, -0.80f, -0.25f}, {-0.10f, -0.80f, -0.25f}, {0.00f, 0.00f, -1.00f}, 0.00f, 0.00f, 0.00f, 0.00f, 0.00f, 0.0f},
};
// Calcinite: both claws flung up and wide, then snapped down and forward together onto the target.
constexpr StrikeKey CLAW[] = {
    {0.00f, {0.05f, -0.90f, -0.20f}, {-0.05f, -0.90f, -0.20f}, {0, 0, -1}, 0.00f, 0.00f, 0.00f, 0.00f, 0.00f, 0.0f},
    {0.28f, {0.38f, 0.45f, -0.05f}, {-0.38f, 0.45f, -0.05f}, {0, 0, -1}, 0.14f, 0.00f, 0.00f, -0.06f, 0.00f, 0.0f},
    {0.42f, {-0.22f, -0.25f, -0.92f}, {0.22f, -0.25f, -0.92f}, {0, 0, -1}, -0.30f, 0.00f, 0.00f, 0.28f, 0.06f, 0.0f},
    {0.62f, {-0.12f, -0.65f, -0.65f}, {0.12f, -0.65f, -0.65f}, {0, 0, -1}, -0.22f, 0.00f, 0.00f, 0.22f, 0.06f, 0.0f},
    {1.00f, {0.05f, -0.92f, -0.15f}, {-0.05f, -0.92f, -0.15f}, {0, 0, -1}, 0.00f, 0.00f, 0.00f, 0.00f, 0.00f, 0.0f},
};
// Zombie: the arms come up and open, a lurch forward, the hands close on the target.
constexpr StrikeKey GRAB[] = {
    {0.00f, {0.05f, -0.85f, -0.25f}, {-0.05f, -0.85f, -0.25f}, {0, 0, -1}, 0.00f, 0.00f, 0.00f, 0.00f, 0.00f, 0.0f},
    {0.30f, {0.38f, -0.05f, -0.75f}, {-0.38f, -0.05f, -0.75f}, {0, 0, -1}, 0.06f, 0.00f, 0.08f, -0.04f, 0.00f, 0.0f},
    {0.46f, {-0.10f, -0.15f, -0.98f}, {0.10f, -0.15f, -0.98f}, {0, 0, -1}, -0.36f, 0.00f, -0.06f, 0.36f, 0.05f, 0.0f},
    {0.70f, {-0.06f, -0.25f, -0.92f}, {0.06f, -0.25f, -0.92f}, {0, 0, -1}, -0.30f, 0.00f, -0.04f, 0.32f, 0.05f, 0.0f},
    {1.00f, {0.05f, -0.88f, -0.20f}, {-0.05f, -0.88f, -0.20f}, {0, 0, -1}, 0.00f, 0.00f, 0.00f, 0.00f, 0.00f, 0.0f},
};
// Tentaculat: it rears up and back with its tentacles trailing, then dives at the target and lashes them forward.
constexpr StrikeKey LASH[] = {
    {0.00f, {0, 0, 0}, {0, 0, 0}, {0, 0, -1}, 0.00f, 0.00f, 0.00f, 0.00f, 0.00f, 0.0f},
    {0.32f, {0, 0, 0}, {0, 0, 0}, {0, 0, -1}, 0.35f, 0.00f, 0.00f, -0.18f, -0.28f, -0.6f},
    {0.48f, {0, 0, 0}, {0, 0, 0}, {0, 0, -1}, -0.18f, 0.00f, 0.00f, 0.55f, -0.10f, 2.0f},
    {0.68f, {0, 0, 0}, {0, 0, 0}, {0, 0, -1}, -0.12f, 0.00f, 0.00f, 0.45f, -0.05f, 1.1f},
    {1.00f, {0, 0, 0}, {0, 0, 0}, {0, 0, -1}, 0.00f, 0.00f, 0.00f, 0.00f, 0.00f, 0.0f},
};
// Hallucinoid: the great bell rises with its stinging tentacles spread, and comes down on the target with its weight.
constexpr StrikeKey SLAM[] = {
    {0.00f, {0, 0, 0}, {0, 0, 0}, {0, 0, -1}, 0.00f, 0.00f, 0.00f, 0.00f, 0.00f, 0.0f},
    {0.36f, {0, 0, 0}, {0, 0, 0}, {0, 0, -1}, 0.22f, 0.00f, 0.00f, -0.25f, -0.55f, -0.6f},
    {0.50f, {0, 0, 0}, {0, 0, 0}, {0, 0, -1}, -0.28f, 0.00f, 0.00f, 0.85f, 0.10f, 1.0f},
    {0.72f, {0, 0, 0}, {0, 0, 0}, {0, 0, -1}, -0.20f, 0.00f, 0.06f, 0.70f, 0.05f, 0.6f},
    {1.00f, {0, 0, 0}, {0, 0, 0}, {0, 0, -1}, 0.00f, 0.00f, 0.00f, 0.00f, 0.00f, 0.0f},
};
// Whatever else: the whole body lunges.
constexpr StrikeKey LUNGE[] = {
    {0.00f, {0, 0, 0}, {0, 0, 0}, {0, 0, -1}, 0.00f, 0.00f, 0.00f, 0.00f, 0.00f, 0.0f},
    {0.26f, {0, 0, 0}, {0, 0, 0}, {0, 0, -1}, 0.10f, 0.00f, 0.00f, -0.12f, 0.00f, 0.0f},
    {0.40f, {0, 0, 0}, {0, 0, 0}, {0, 0, -1}, -0.20f, 0.00f, 0.00f, 0.55f, 0.00f, 0.0f},
    {0.62f, {0, 0, 0}, {0, 0, 0}, {0, 0, -1}, -0.15f, 0.00f, 0.00f, 0.45f, 0.00f, 0.0f},
    {1.00f, {0, 0, 0}, {0, 0, 0}, {0, 0, -1}, 0.00f, 0.00f, 0.00f, 0.00f, 0.00f, 0.0f},
};

template <size_t N> constexpr int count(const StrikeKey (&)[N]) { return static_cast<int>(N); }

// In the order of TftdUnitNode::Strike.
constexpr StrikeKind KINDS[] = {
    {"", 0.0f, 0.0f, 0.0f, 0.0f, nullptr, 0},
    {"drill", 1.15f, 0.27f, 0.70f, 1.90f, DRILL, count(DRILL)},
    {"thrust", 0.75f, 0.36f, 0.62f, 2.00f, THRUST, count(THRUST)},
    {"ram", 0.90f, 0.40f, 0.68f, 1.95f, RAM, count(RAM)},
    {"punch", 0.50f, 0.40f, 0.58f, 1.75f, PUNCH, count(PUNCH)},
    {"claw", 0.60f, 0.42f, 0.42f, 1.40f, CLAW, count(CLAW)},
    {"grab", 0.65f, 0.46f, 0.70f, 1.80f, GRAB, count(GRAB)},
    {"lash", 0.60f, 0.48f, 0.48f, 0.0f, LASH, count(LASH)},
    {"slam", 0.80f, 0.50f, 0.50f, 0.0f, SLAM, count(SLAM)},
    {"lunge", 0.45f, 0.40f, 0.40f, 0.0f, LUNGE, count(LUNGE)},
    {"tazer", 0.85f, 0.34f, 0.70f, 1.40f, TAZER, count(TAZER)},
};

const StrikeKind &kind_of(int s) { return KINDS[std::clamp(s, 0, static_cast<int>(std::size(KINDS)) - 1)]; }

Vector3 v3(const float (&a)[3]) { return Vector3(a[0], a[1], a[2]); }

} // namespace

TftdUnitNode::Strike TftdUnitNode::choose_strike() const {
    switch (_type->gait) {
        case tftd::Gait::Walk: {
            if (_weapon) {
                std::string key = _weapon_type->key ? _weapon_type->key : "";
                std::transform(key.begin(), key.end(), key.begin(), [](unsigned char c) { return static_cast<char>(std::tolower(c)); });
                if (key.find("vibro") != std::string::npos) return Strike::Slash;
                if (key.find("tazer") != std::string::npos) return Strike::Tazer;
                if (key.find("heavy thermic") != std::string::npos) return Strike::Ram;
                if (key.find("thermic") != std::string::npos) return Strike::Thrust;
                return Strike::Punch;
            }
            const std::string_view type = _type->key;
            if (type == "CALCIN") return Strike::Claw;
            if (type == "ZOMBIE") return Strike::Grab;
            return Strike::Punch;
        }
        case tftd::Gait::Hover: return _type->size > 1 ? Strike::Slam : Strike::Lash;
        default: return Strike::Lunge;
    }
}

float TftdUnitNode::play_strike(const Vector3 &world_target) {
    _strike = choose_strike();
    _strike_skid = false;
    const StrikeKind &k = kind_of(static_cast<int>(_strike));
    _strike_time = k.time;
    _strike_impact = k.time * k.impact;
    _strike_hold = k.time * (k.hold_end - k.impact);
    _aim_timer = 0.0f;
    const Vector3 d = world_target - get_global_position();
    const float away = Vector2(d.x, d.z).length();
    _strike_yaw = away > 0.01f ? std::atan2(-d.x, -d.z) : _current_yaw;
    // Facing away from the target: he turns to it first, and only then winds up (animate() turns him at its quick
    // rate meanwhile), so the blow never starts pointing the wrong way.
    float off = std::abs(std::remainder(_strike_yaw - _current_yaw, 2.0f * 3.14159265f));
    _strike_lead = off > 0.35f ? 0.05f + 0.13f * off / 3.14159265f : 0.0f;
    _strike_clock = -_strike_lead;
    // Farther than the blow reaches as keyed (a neighbour across the corner): he steps that much farther into it.
    const float scale = std::max(0.1f, get_scale().x);
    _strike_extra = k.reach > 0.0f ? std::clamp((away + 0.1f) / scale - k.reach, 0.0f, 2.5f) : 0.0f;
    // The whole-body lunges carry the body itself to the target: its step at the impact is scaled so that its front
    // ends at the target's surface, nearer or farther, never inside him.
    _strike_gain = 1.0f;
    if (k.reach <= 0.0f && k.keys) {
        float step = 0.0f, lean = 0.0f;
        for (int j = 0; j < k.count; ++j)
            if (std::abs(k.keys[j].t - k.impact) < 0.001f) step = k.keys[j].step, lean = k.keys[j].lean;
        // How far its body (and a bell or dome over it) reaches in front of its centre, in its own measure.
        float front = 0.0f;
        for (const MeshInstance3D *m : {_torso, _shell}) {
            if (!m) continue;
            const Ref<Mesh> mesh = m->get_mesh();
            if (mesh.is_valid()) front = std::max(front, -(m->get_transform().xform(mesh->get_aabb())).position.z);
        }
        if (front <= 0.0f) front = 0.30f * _body_height * static_cast<float>(std::max(1, _type->size));
        front += std::max(0.0f, std::sin(-lean)) * 0.5f * _body_height; // leaning in carries the top farther
        if (step > 0.01f) _strike_gain = std::clamp((away / scale - front - 0.05f) / step, 0.0f, 3.0f);
    }
    return _strike_impact + _strike_lead;
}

String TftdUnitNode::get_strike_name() const {
    return kind_of(static_cast<int>(_strike)).name;
}

TftdUnitNode::StrikePose TftdUnitNode::strike_pose() const {
    StrikePose p;
    const StrikeKind &k = kind_of(static_cast<int>(_strike));
    if (!k.keys || _strike_time <= 0.0f) return p;
    const float u = std::clamp(_strike_clock / _strike_time, 0.0f, 1.0f);
    int i = 0;
    while (i + 2 < k.count && u > k.keys[i + 1].t) ++i;
    const StrikeKey &a = k.keys[i], &b = k.keys[i + 1];
    float s = std::clamp((u - a.t) / std::max(0.001f, b.t - a.t), 0.0f, 1.0f);
    s = s * s * (3.0f - 2.0f * s);
    auto mix = [s](float x, float y) { return x + (y - x) * s; };
    p.right = v3(a.r).lerp(v3(b.r), s);
    p.left = v3(a.l).lerp(v3(b.l), s);
    p.dir = v3(a.d).normalized().lerp(v3(b.d).normalized(), s);
    if (p.dir.length() < 0.05f) p.dir = Vector3(0, 1, 0);
    p.dir = p.dir.normalized();
    p.lean = mix(a.lean, b.lean);
    p.twist = mix(a.twist, b.twist);
    p.roll = mix(a.roll, b.roll);
    p.step = mix(a.step, b.step) * _strike_gain;
    if (_strike_extra > 0.0f) {
        float at_impact = 0.0f; // the step as keyed where the blow lands: the extra comes in the same measure
        for (int j = 0; j < k.count; ++j) if (std::abs(k.keys[j].t - k.impact) < 0.001f) at_impact = k.keys[j].step;
        if (at_impact > 0.01f) p.step += _strike_extra * std::clamp(p.step / at_impact, 0.0f, 1.0f);
    }
    p.drop = mix(a.drop, b.drop);
    p.tentacles = mix(a.tentacles, b.tentacles);
    const float c = _strike_clock, in = c - _strike_impact; // seconds since the point got there
    const bool held = in > 0.0f && in < _strike_hold;
    auto smooth = [](float x) { x = std::clamp(x, 0.0f, 1.0f); return x * x * (3.0f - 2.0f * x); };
    if (_strike_skid && (_strike == Strike::Slash || _strike == Strike::Tazer) && c > 0.0f) {
        // A miss: the point never gets home; he comes in that much shorter all through the blow.
        const float k = smooth(c / std::max(0.05f, _strike_impact)) * (1.0f - smooth((in - _strike_hold) / (0.2f * _strike_time)));
        const float shorter = _strike == Strike::Slash ? 0.32f : 0.22f;
        p.step -= shorter * k;
        p.right.z += 0.08f * k;
    }
    if (_strike == Strike::Slash) {
        if (_strike_skid && in > 0.0f) {
            // A miss: the point comes in short, glances off him and is thrown out to the side and down, the body
            // pulled back with it; a moment's judder as it skids.
            const float g = smooth(in / 0.12f);
            p.right += Vector3(0.24f, -0.12f, 0.16f) * g;
            p.dir = (p.dir + Vector3(0.55f, -0.30f, 0.0f) * g).normalized();
            p.step -= 0.12f * g;
            p.lean += 0.10f * g;
            p.twist -= 0.08f * g;
            if (in < 0.14f) p.right += Vector3(std::sin(c * 211.0f), std::cos(c * 173.0f), 0.0f) * 0.020f;
        } else if (held) {
            // Boring in: the hand and blade judder fast and hard enough to be seen from the game's own view, the body
            // leans into it with small pushes (a few a second), the shoulder rocking under the load.
            const float e = std::min(1.0f, in / 0.04f) * std::min(1.0f, (_strike_hold - in) / 0.05f);
            const float push = 0.5f + 0.5f * std::sin(in * 6.2831853f * 4.5f);
            p.right += Vector3(std::sin(c * 173.0f) * 0.032f + std::sin(c * 97.0f) * 0.014f, std::cos(c * 151.0f) * 0.028f,
                               std::sin(c * 211.0f) * 0.018f - 0.06f * push) * e;
            p.dir = (p.dir + Vector3(std::sin(c * 131.0f), std::cos(c * 167.0f), 0.0f) * 0.04f * e).normalized();
            p.step += 0.06f * push * e;
            p.lean -= 0.05f * push * e;
            p.roll += std::sin(c * 89.0f) * 0.022f * e;
            p.twist += std::sin(c * 23.0f) * 0.025f * e;
        } else if (c > 0.0f && c < _strike_impact) { // the blade buzzes in his hand on the way in
            p.right += Vector3(std::sin(c * 191.0f), std::cos(c * 157.0f), 0.0f) * 0.006f;
        }
    } else if (_strike == Strike::Tazer) {
        if (_strike_skid && in > 0.0f) { // a miss: the jab finds nothing to press on and is drawn back at once
            const float g = smooth(in / 0.10f);
            p.right += Vector3(0.06f, -0.06f, 0.22f) * g;
            p.step -= 0.08f * g;
        } else if (held) { // the charge: a tremble in the arm, sharp kicks with the snaps
            const float e = std::min(1.0f, in / 0.03f) * std::min(1.0f, (_strike_hold - in) / 0.04f);
            const float snap = std::pow(std::max(0.0f, std::sin(in * 6.2831853f * 7.0f)), 8.0f);
            p.right += Vector3(std::sin(c * 199.0f) * 0.014f, std::cos(c * 163.0f) * 0.014f, 0.035f * snap) * e;
            p.roll += std::sin(c * 141.0f) * 0.016f * e;
        }
    } else if (held) {
        // The point is in and burning: the arm shudders with it.
        const float w = _strike_clock * 70.0f;
        p.right += Vector3(std::sin(w) * 0.012f, std::cos(w * 1.3f) * 0.012f, 0.0f);
    }
    if (_strike_skid && (_strike == Strike::Slash || _strike == Strike::Tazer) && in > 0.0f) {
        // After a miss he does not stand there with the point in the empty water: it is drawn back to his guard (the
        // aim as keyed) at once, and from there the blow ends as keyed.
        const StrikeKey &guard = k.keys[1];
        const float w = smooth((in - 0.10f) / 0.22f) * (1.0f - smooth((in - _strike_hold) / (0.14f * _strike_time)));
        if (w > 0.0f) {
            p.right = p.right.lerp(v3(guard.r), w);
            p.left = p.left.lerp(v3(guard.l), w);
            p.dir = p.dir.lerp(v3(guard.d).normalized(), w).normalized();
            p.lean += (guard.lean - p.lean) * w;
            p.twist += (guard.twist - p.twist) * w;
            p.roll += (guard.roll - p.roll) * w;
            p.step += (guard.step - p.step) * w;
            p.drop += (guard.drop - p.drop) * w;
        }
    }
    return p;
}

Vector3 TftdUnitNode::get_weapon_tip() const {
    if (!_body_pivot) return get_global_position();
    const Transform3D body = get_global_transform() * _body_pivot->get_transform();
    if (_weapon && _weapon->get_parent() == _body_pivot) return body.xform(_weapon->get_transform().xform(_muzzle));
    if (_right_forearm) return body.xform(_right_forearm->get_transform().xform(_palm_r - _elbow_r));
    return body.xform(_hold);
}

Vector3 TftdUnitNode::get_weapon_grip() const {
    if (!_body_pivot) return get_global_position();
    const Transform3D body = get_global_transform() * _body_pivot->get_transform();
    if (_weapon && _weapon->get_parent() == _body_pivot) return body.xform(_weapon->get_transform().origin);
    if (_right_forearm) return body.xform(_right_forearm->get_transform().origin);
    return body.xform(_hold * 0.8f);
}

void TftdUnitNode::shudder(float seconds, float strength) {
    if (!is_alive()) return;
    if (_shudder_timer <= 0.0f) _shudder_strength = 0.0f;
    _shudder_timer = std::max(_shudder_timer, seconds);
    _shudder_strength = std::max(_shudder_strength, strength);
}

// A charge through him: the whole body jerks, quick and small, in every direction at once; it dies off at the end.
Vector3 TftdUnitNode::shudder_rotation() const {
    if (_shudder_timer <= 0.0f || _dying || _dead) return Vector3();
    const float t = _shudder_timer, a = _shudder_strength * std::min(1.0f, t / 0.08f);
    return Vector3(std::sin(t * 157.0f) * 0.060f, std::sin(t * 113.0f + 1.0f) * 0.045f, std::sin(t * 191.0f + 2.0f) * 0.055f) * a;
}

void TftdUnitNode::bind_strike_methods() {
    ClassDB::bind_method(D_METHOD("set_strike_skid", "skid"), &TftdUnitNode::set_strike_skid);
    ClassDB::bind_method(D_METHOD("shudder", "seconds", "strength"), &TftdUnitNode::shudder);
}
