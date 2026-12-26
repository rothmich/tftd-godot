// How units die and how their bodies come to lie: the death part of TftdUnitNode.
//
// A death is a short list of poses; between them the limbs turn, and the body tips over like a falling pole. Every
// frame the body is then set on the floor by its outermost points, and toward the end each limb sinks until it touches
// the floor too, whatever the shape of the body. No physics engine: the same death always ends in the same place.
#include "bridge/tftd_unit_node.h"

#include <algorithm>
#include <cmath>
#include <string_view>
#include <utility>

#include <godot_cpp/classes/mesh.hpp>
#include <godot_cpp/classes/standard_material3d.hpp>
#include <godot_cpp/classes/surface_tool.hpp>
#include <godot_cpp/classes/sphere_mesh.hpp>

using namespace godot;
using namespace tftd; // RigPart

namespace {

constexpr float PI_F = 3.14159265359f;
constexpr float DEG = PI_F / 180.0f;

float ramp(float a, float b, float x) {
    const float t = std::clamp((x - a) / (b - a), 0.0f, 1.0f);
    return t * t * (3.0f - 2.0f * t);
}

float wrap(float a) {
    while (a > PI_F) a -= 2.0f * PI_F;
    while (a < -PI_F) a += 2.0f * PI_F;
    return a;
}

Vector3 up() { return Vector3(0, 1, 0); }

// A limb that hangs down at rest: `out` degrees away from the body, `fwd` degrees forward. side -1 left, 1 right.
Quaternion limb(float side, float out, float fwd) {
    return Quaternion(Vector3(0, 0, 1), side * out * DEG) * Quaternion(Vector3(1, 0, 0), fwd * DEG);
}

// Degrees out and forward for the limbs in the order of RigPart: arms, forearms, thighs, shins (each left, right) and
// the head (turned, nodding). Forearms and shins are measured like the upper parts, not from them.
struct Pose {
    float a[9][2];
};

constexpr Pose FLAIL = {{{66, -30}, {72, 25}, {60, -10}, {75, 50}, {0, 14}, {2, 24}, {0, -38}, {0, -22}, {0, -18}}};
constexpr Pose STAGGER = {{{35, -35}, {28, -50}, {45, 10}, {35, -20}, {6, -14}, {8, 24}, {6, -34}, {8, -6}, {0, -22}}};
constexpr Pose KNEEL = {{{14, 10}, {12, 2}, {18, 24}, {16, 12}, {12, 8}, {14, 14}, {10, -103}, {12, -100}, {0, 30}}};

// On the back: arms thrown out, legs slack.
constexpr Pose ON_BACK[] = {
    {{{78, -8}, {64, 8}, {122, 0}, {30, 12}, {14, 4}, {20, 34}, {10, 0}, {30, -34}, {24, 6}}},
    {{{132, -4}, {28, 8}, {158, 0}, {-34, 62}, {20, 2}, {9, 0}, {16, -4}, {7, -4}, {-34, 4}}},
    {{{46, -6}, {108, -4}, {20, 4}, {150, 6}, {26, 30}, {17, 6}, {44, -30}, {12, 0}, {40, 0}}},
};
// Face down; the arms beside or above the head, one leg drawn up sideways.
constexpr Pose FACE_DOWN[] = {
    {{{118, 4}, {30, -4}, {172, 4}, {18, -8}, {12, 0}, {40, 10}, {10, -4}, {8, -20}, {62, 0}}},
    {{{26, -6}, {140, 4}, {12, -10}, {186, 6}, {44, 12}, {10, 0}, {10, -22}, {13, -6}, {-60, 0}}},
    {{{98, 2}, {104, 2}, {150, 6}, {158, 2}, {16, 0}, {20, 0}, {24, -4}, {30, -8}, {48, 0}}},
};
// On the side, curled a little so that he does not roll.
constexpr Pose ON_SIDE[] = {
    {{{6, 98}, {14, 46}, {4, 128}, {0, 84}, {4, 22}, {-2, 62}, {2, -34}, {-8, -26}, {-6, 12}}},
    {{{10, 150}, {16, 22}, {6, 172}, {10, 58}, {2, 40}, {-4, 14}, {0, -46}, {-6, -22}, {-14, -8}}},
};

bool is_lower_part(int piece) { // hangs on an arm or a thigh
    return piece == RIG_FORE_L || piece == RIG_FORE_R || piece == RIG_SHIN_L || piece == RIG_SHIN_R;
}

} // namespace

void TftdUnitNode::set_death_blow(const Vector3 &travel, int damage) {
    _blow = Vector3(travel.x, 0.0f, travel.z);
    _blow_damage = damage;
}

void TftdUnitNode::begin_death() {
    Death &d = _death;
    d = Death();
    uint32_t seed = static_cast<uint32_t>(_grid_pos.x) * 73856093u ^ static_cast<uint32_t>(_grid_pos.y) * 19349663u ^
        static_cast<uint32_t>(_grid_pos.z) * 83492791u ^ static_cast<uint32_t>(_tu) * 2654435761u ^ static_cast<uint32_t>(_facing) * 40503u;
    for (float &r : d.rnd) {
        seed ^= seed << 13;
        seed ^= seed >> 17;
        seed ^= seed << 5;
        seed += 0x9E3779B9u;
        r = static_cast<float>((seed >> 8) & 0xFFFF) / 65535.0f;
    }

    const Vector3 front(-std::sin(_current_yaw), 0.0f, -std::cos(_current_yaw));
    const Vector3 travel = _blow.length() > 0.01f ? _blow.normalized() : (-front).rotated(up(), (d.rnd[0] - 0.5f) * 1.2f);
    d.hard = _blow_damage > _max_health * 1.1f;
    // 0: hit from behind, PI: from the front.
    const float angle = std::abs(wrap(std::atan2(travel.x, travel.z) - std::atan2(front.x, front.z)));

    const float pick = d.rnd[1];
    Vector3 want = travel;
    if (angle > PI_F * 0.62f) {
        d.lies = pick < 0.58f || d.hard ? Lies::OnBack : pick < 0.84f ? Lies::FaceDown : Lies::OnSide;
        d.knees_first = d.lies == Lies::FaceDown;
    } else if (angle < PI_F * 0.38f) {
        d.lies = pick < 0.72f ? Lies::FaceDown : pick < 0.88f ? Lies::OnSide : Lies::OnBack;
        d.knees_first = d.lies == Lies::FaceDown && pick < 0.34f && !d.hard;
    } else {
        d.lies = pick < 0.46f ? Lies::OnSide : pick < 0.78f ? Lies::OnBack : Lies::FaceDown;
        d.knees_first = !d.hard && d.rnd[2] < 0.25f;
    }
    d.kneeling = _kneel > 0.5f;
    if (d.kneeling && angle <= PI_F * 0.62f) d.knees_first = true; // already down: he tips over forward, unless the shot throws him back
    if (d.knees_first) { // from the knees there is only one way
        d.lies = Lies::FaceDown;
        want = front;
    }
    want = want.rotated(up(), (d.rnd[3] - 0.5f) * 0.7f);

    // Into the open if there is a choice: a body is longer than a tile.
    if (_corpse_room != 0xFF) {
        float best = -1e9f;
        Vector3 to = want;
        d.room = false;
        for (int k = 0; k < 8; ++k) {
            if (!(_corpse_room & (1 << k))) continue;
            const float a = -static_cast<float>(k) * (PI_F / 4.0f);
            const Vector3 dir(-std::sin(a), 0.0f, -std::cos(a));
            const bool behind = (_corpse_room & (1 << ((k + 4) % 8))) != 0; // where the feet point
            const bool body = (_corpse_neighbours & (1 << k)) != 0;
            const float score = dir.dot(want) + (behind ? 0.5f : 0.0f) - (body ? 0.6f : 0.0f);
            if (score > best) {
                best = score;
                to = dir;
                d.room = true;
            }
        }
        if (d.room) { // the exact direction, as far as it stays in that open sector
            const float off = wrap(std::atan2(want.x, want.z) - std::atan2(to.x, to.z));
            want = to.rotated(up(), std::clamp(off, -0.35f, 0.35f));
        }
    }
    if (!d.room) { // hemmed in: curled up, corner to corner
        const float a = std::round((std::atan2(want.x, want.z) - PI_F / 4.0f) / (PI_F / 2.0f)) * (PI_F / 2.0f) + PI_F / 4.0f;
        want = Vector3(std::sin(a), 0.0f, std::cos(a));
        d.lies = Lies::OnSide;
        d.knees_first = false;
    }
    d.dir = want.normalized();
    // The open direction may be another than the one he would have fallen: no pirouettes.
    const float ahead = d.dir.dot(front);
    if (d.knees_first && ahead < 0.5f) d.knees_first = false;
    if (d.lies == Lies::OnBack && ahead > 0.5f) d.lies = Lies::FaceDown;
    if (d.lies == Lies::FaceDown && ahead < -0.5f) d.lies = Lies::OnBack;
    const std::string_view key = _type->key;
    if (d.lies == Lies::OnBack && key == "TASOTHS") d.lies = Lies::OnSide; // its crest would hold it up
    if (d.lies == Lies::OnSide && key == "LOBSTER") d.lies = ahead > 0.0f ? Lies::FaceDown : Lies::OnBack; // and here the claws

    // The body turns while it falls, so that its back, front or side meets the floor.
    const float prone = std::atan2(-d.dir.x, -d.dir.z) + (d.rnd[4] - 0.5f) * 0.45f; // the yaw at which he falls on his face
    d.side = d.rnd[5] < 0.5f ? -1.0f : 1.0f;
    float end = d.lies == Lies::OnBack ? prone + PI_F : prone;
    if (d.lies == Lies::OnSide) {
        const float roll = (_rig->slim ? 78.0f : 38.0f) * DEG; // broad shoulders do not stay on edge: they slump onto the chest
        const float left = prone - roll, right = prone + roll; // the shorter turn
        d.side = std::abs(wrap(left - _current_yaw)) < std::abs(wrap(right - _current_yaw)) ? -1.0f : 1.0f;
        end = d.side < 0.0f ? left : right;
    }
    if (_type->gait == Gait::AllFours) { // rolls away from the shot
        const float across = travel.dot(Vector3(std::cos(_current_yaw), 0.0f, -std::sin(_current_yaw)));
        if (std::abs(across) > 0.25f) d.side = across < 0.0f ? 1.0f : -1.0f;
    }
    d.swap = d.lies == Lies::OnSide ? d.side < 0.0f : d.rnd[11] < 0.5f;
    d.yaw_from = _current_yaw;
    d.yaw_turn = wrap(end - _current_yaw);
    d.variant = std::min(2, static_cast<int>(d.rnd[6] * 3.0f));

    for (int i = 0; i < 4; ++i) d.from[i] = _arm_rot[i];
    if (!_right_forearm || _type->gait == Gait::Tracks) {
        d.from[0] = d.from[1] = _left_arm->get_quaternion();
        d.from[2] = d.from[3] = _right_arm->get_quaternion();
    }
    d.from[4] = _left_leg->get_quaternion();
    d.from[5] = _right_leg->get_quaternion();
    d.from[6] = d.from[4] * _bend[0]; // the shins as they are bent: a stride, or a knee on the ground
    d.from[7] = d.from[5] * _bend[1];
    d.start = _body_pivot->get_position() + Vector3(0.0f, _fall_height, 0.0f);
    _torso->set_position(_rig->joint[RIG_TORSO]); // without the bob of the stride
    _bob = 0.0f;
    for (MeshInstance3D *part : {_torso, _left_leg, _right_leg}) { // the shader bends them out of their boxes
        part->set_extra_cull_margin(1.0f);
        if (auto *far = Object::cast_to<MeshInstance3D>(part->get_node_or_null(NodePath("Far")))) far->set_extra_cull_margin(1.0f);
    }

    switch (_type->gait) {
        case Gait::Walk: d.time = d.knees_first ? (d.kneeling ? 1.4f : 1.75f) : d.hard ? 1.35f : 1.45f; break;
        case Gait::Hover: d.time = _type->size == 2 ? 2.4f : 1.8f; break;
        case Gait::AllFours: d.time = 1.7f; break;
        case Gait::Tracks: d.time = 1.3f; break;
        case Gait::HoverTank: d.time = 1.6f; break;
    }
    if (key == "LOBSTER") d.time = d.hard ? 1.40f : 1.68f;
    d.time += std::sqrt(_fall_height) * 0.5f;
    d.clock = -_death_delay;
    if (_fall_height > 0.0f) _body_pivot->set_position(d.start); // the unit itself is already at the bottom
    if (_weapon) {
        // Thrown out of the hands, to come down beside the legs.
        const Vector3 across = d.dir.cross(up()).normalized();
        float to_side = across.dot(_weapon_fall_from.origin) >= 0.0f ? 1.0f : -1.0f;
        auto open = [&](float s) {
            const Vector3 w = across * s;
            const int k = static_cast<int>(std::lround(std::atan2(w.x, -w.z) / (PI_F / 4.0f)) + 8) % 8;
            return (_corpse_room & (1 << k)) != 0;
        };
        if (!open(to_side) && open(-to_side)) to_side = -to_side;
        const bool beside = open(to_side); // or between his feet and the wall
        d.weapon_to = across * (to_side * (beside ? 1.12f + 0.12f * d.rnd[7] : 0.55f)) + d.dir * (0.30f * d.rnd[8]);
        d.weapon_floor = beside ? 0.0f : _corpse_floor;
        d.weapon_yaw = std::atan2(-d.dir.x, -d.dir.z) + (d.rnd[9] - 0.5f) * (beside ? 1.2f : 0.3f);
        d.weapon_spin = d.rnd[10] < 0.5f ? -1.0f : 1.0f;
        const Ref<Mesh> mesh = _weapon->get_mesh();
        if (mesh.is_valid()) d.weapon_box = mesh->get_aabb();
    }
}

float TftdUnitNode::lowest(int piece, const Transform3D &xf) const {
    float low = 1e9f;
    for (const Vector3 &p : _rig->hull[piece]) low = std::min(low, static_cast<float>(xf.xform(p - _rig->joint[piece]).y));
    return low;
}

// Turns a limb about its joint, downward by gravity or upward out of the floor, until its lowest point touches y = 0.
// `weight` 0..1: how far it has sunk; out of the floor it comes at once. xf places the piece, its joint at the origin.
// hanging: the lower part that moves along stiffly (a leg comes down on its heel, not on its knee).
Transform3D TftdUnitNode::sink(int piece, const Transform3D &xf, float weight, float limit, const Transform3D *hanging) const {
    const std::vector<Vector3> &hull = _rig->hull[piece];
    if (hull.empty()) return xf;
    Vector3 middle;
    for (const Vector3 &p : hull) middle += p - _rig->joint[piece];
    const Vector3 along = xf.basis.xform(middle / static_cast<float>(hull.size()));
    Vector3 flat(along.x, 0.0f, along.z);
    if (flat.length() < 0.02f) { // straight up or down: toward its own front
        const Vector3 front = xf.basis.xform(Vector3(0, 0, -1));
        flat = Vector3(front.x, 0.0f, front.z);
        if (flat.length() < 0.02f) return xf;
    }
    const Vector3 axis = flat.normalized().cross(Vector3(0, -1, 0)).normalized(); // turns the limb downward
    auto turned = [&](float a) { return Transform3D(Basis(axis, a) * xf.basis, xf.origin); };
    const Transform3D lower = hanging ? xf.affine_inverse() * *hanging : Transform3D();
    auto height = [&](float a) {
        const Transform3D at = turned(a);
        const float own = lowest(piece, at);
        return hanging ? std::min(own, lowest(piece + 2, at * lower)) : own;
    };
    // The end at the joint may dip a little: it lies within the part it hangs on.
    const float raw = height(0.0f), dip = raw < 0.0f ? 0.02f : 0.0f;
    const float now = raw + dip;
    if (std::abs(now) < 0.002f || (raw < 0.0f && now > 0.0f)) return xf;
    const bool above = now > 0.0f;
    const float goal = above ? limit : -std::max(limit, 125.0f * DEG); // out of the floor at any price
    // Coarse steps first: the height of the lowest point need not fall evenly.
    constexpr int STEPS = 12;
    float best = 0.0f, best_y = now;
    for (int i = 1; i <= STEPS; ++i) {
        const float a = goal * i / STEPS, y = height(a) + dip;
        if ((y > 0.0f) != above) {
            float lo = goal * (i - 1) / STEPS, hi = a;
            for (int k = 0; k < 12; ++k) {
                const float mid = (lo + hi) * 0.5f;
                if ((height(mid) + dip > 0.0f) == above) lo = mid;
                else hi = mid;
            }
            best = above ? lo : hi; // on the upper side of the floor
            break;
        }
        if (std::abs(y) < std::abs(best_y) - 0.01f) { // not for a trifle
            best_y = y;
            best = a;
        }
    }
    return turned(above ? best * weight : best);
}

void TftdUnitNode::animate_death(float dt) {
    Death &d = _death;
    d.clock = std::min(d.clock + dt, d.time);
    if (d.clock <= 0.0f) return; // not hit yet
    switch (_type->gait) {
        case Gait::Walk: die_walking(d.clock); break;
        case Gait::Hover: die_hovering(d.clock); break;
        case Gait::AllFours: die_on_fours(d.clock); break;
        case Gait::Tracks:
        case Gait::HoverTank: die_as_wreck(d.clock); break;
    }
    if (_weapon) drop_weapon(d.clock);
    const float flicker = d.clock < 0.8f && std::sin(d.clock * 47.0f) > 0.3f ? 0.35f : 1.0f;
    set_part_parameter("lamp_glow", flicker * (1.0f - 0.92f * ramp(0.2f, 1.0f, d.clock / d.time)));
    update_skeleton();
}

static void spill(TftdUnitNode *unit, bool jelly, float age, float floor, float seed, bool shell = false);

void TftdUnitNode::die_walking(float t) {
    const Death &d = _death;
    if (std::string_view(_type->key) == "LOBSTER") {
        // Four DOS collapse frames: legs give, shell rolls over the hip,
        // forelimbs fold and green fluid escapes beneath the breastplate.
        const float strike = d.time - .76f;
        const float phase = t / strike;
        const float buckle = ramp(.09f,.66f,phase);
        const float pitch = std::clamp((phase-.22f)/.78f,0.f,1.f);
        const float settle = ramp(.92f,1.24f,phase);
        const float kick = std::sin(PI_F*ramp(0.f,.32f,phase));
        const float impact = std::sin(PI_F*ramp(0.f,.18f,t-strike));
        const float twist = d.side * (11.f*buckle - 8.f*settle);
        const float lean = 90.f*pitch*pitch + (d.hard ? 13.f : 6.f)*kick - 3.f*impact;
        const float yaw = d.yaw_from + d.yaw_turn*ramp(.08f,1.f,phase);
        const Basis turn = Basis(up().cross(d.dir).normalized(),lean*DEG) * Basis(up(),yaw)
                         * Basis(Vector3(0,0,1),twist*DEG);
        Quaternion q[9];
        constexpr int from[] = {0,2,1,3,4,5,6,7};
        const bool back = d.lies == Lies::OnBack;
        for (int i=0; i<8; ++i) {
            const float side = (i%2) ? 1.f : -1.f;
            const float lag = side == d.side ? 0.f : .11f;
            const float fold = ramp(.04f+lag,.60f+lag,phase);
            const float slack = ramp(.65f+lag,1.19f+lag,phase);
            const float spread = 10.f + 17.f*d.rnd[i];
            const Quaternion brace = i<4 ? limb(side, -13.f, i<2 ? 24.f : 57.f)
                                          : limb(side, spread, (back ? 1.f : -1.f)*(d.hard ? 24.f : 44.f));
            const Quaternion loose = i<4 ? limb(side, spread-18.f, (back ? 1.f : -1.f)*(i<2 ? 5.f : 29.f))
                                          : limb(side, spread*.55f, back ? 12.f : -10.f);
            q[i] = d.from[from[i]].slerp(brace,fold).slerp(loose,slack).normalized();
        }
        q[8] = Quaternion();
        const float slide = _body_height*(d.room ? .37f : .5f)*ramp(.25f,1.f,phase);
        const Vector3 pos = d.start*(1.f-ramp(0.f,1.f,phase)) - d.dir*slide;
        lay_down(Transform3D(turn,pos),q,settle,0.f);

        // Rigid torso uses the skinned-hand slot. The heavier crusher trails
        // the cutter; a small recoil dies out after the carapace hits.
        const float twitch = std::sin(PI_F*ramp(.14f,.39f,t-strike));
        const Vector4 motion(.40f*ramp(.19f,.91f,phase)-.12f*impact+.046f*twitch,
                             .53f*ramp(.04f,.72f,phase)-.065f*impact,
                             kick*.18f - buckle*.37f + settle*.25f + impact*.14f,-1.f);
        _torso->set_instance_shader_parameter("hand_to", motion);
        if (auto *far = Object::cast_to<MeshInstance3D>(_torso->get_node_or_null(NodePath("Far"))))
            far->set_instance_shader_parameter("hand_to", motion);
        spill(this,false,t-strike,_corpse_floor,d.rnd[4]*6.28f,true);
        return;
    }
    // Beats of the fall: hit, (down on the knees), tipping over, striking the floor, lying still.
    const float tip = d.knees_first ? (d.kneeling ? 0.24f : 0.62f) : d.hard ? 0.02f : 0.16f;
    const float strike = tip + (d.knees_first ? 0.50f : d.hard ? 0.48f : 0.62f);

    const float u = std::clamp((t - tip) / (strike - tip), 0.0f, 1.0f);
    float lean = std::pow(u, 2.1f) * 90.0f;
    if (!d.knees_first && !d.hard) lean -= 9.0f * std::sin(ramp(0.0f, 0.3f, t) * PI_F); // recoils first
    if (d.hard) lean += 14.0f * ramp(0.0f, 0.15f, t) * (1.0f - u);
    const float after = std::clamp((t - strike) / 0.30f, 0.0f, 1.0f);
    lean -= (d.hard ? 9.0f : 5.0f) * std::sin(after * PI_F) * (1.0f - after);
    const float yaw = d.yaw_from + d.yaw_turn * ramp(d.knees_first ? 0.25f : 0.0f, strike, t);
    const Basis turn = Basis(up().cross(d.dir).normalized(), lean * DEG) * Basis(up(), yaw);

    const Pose &last = d.lies == Lies::OnBack ? ON_BACK[d.variant] : d.lies == Lies::FaceDown ? FACE_DOWN[d.variant] : ON_SIDE[d.variant % 2];
    const bool swap = d.swap;
    const float to_first = ramp(0.0f, d.knees_first && !d.kneeling ? 0.45f : 0.22f, t);
    const float to_flail = d.knees_first ? 0.0f : ramp(0.18f, strike - 0.12f, t);
    const float to_last = ramp(strike - 0.22f, strike + 0.28f, t);
    const float legs_last = d.knees_first ? ramp(strike - 0.06f, strike + 0.34f, t) : to_last; // or he would stand up again
    const Pose &first = d.knees_first || d.kneeling ? KNEEL : STAGGER; // nobody gets up to die
    static constexpr int FROM[8] = {0, 2, 1, 3, 4, 5, 6, 7}; // arms are kept as left upper, left fore, right upper, right fore
    Quaternion q[9];
    for (int i = 0; i < 9; ++i) {
        const float s = i % 2 == 0 ? -1.0f : 1.0f;
        auto at = [&](const Pose &p, int k, float flip) {
            if (k == 8) return Quaternion(up(), flip * p.a[8][0] * DEG) * Quaternion(Vector3(1, 0, 0), -p.a[8][1] * DEG);
            return limb(s, p.a[k][0], p.a[k][1]);
        };
        q[i] = (i == 8 ? Quaternion() : d.from[FROM[i]]).slerp(at(first, i, 1.0f), to_first);
        q[i] = q[i].slerp(at(FLAIL, i == 8 || d.rnd[9] < 0.5f ? i : i ^ 1, 1.0f), to_flail);
        Quaternion end = at(last, i == 8 || !swap ? i : i ^ 1, swap ? -1.0f : 1.0f);
        end = end * Quaternion(Vector3(1, 0, 0), (d.rnd[(i + 3) % 12] - 0.5f) * 14.0f * DEG);
        if (d.lies == Lies::FaceDown && i >= 4 && i < 8) end = end * Quaternion(up(), -s * (_rig->slim ? 45.0f : 62.0f) * DEG); // toes outward, or he would stand on them
        q[i] = q[i].slerp(end, i >= 4 && i < 8 ? legs_last : to_last).normalized();
    }

    // The feet slide out from under him; the middle of the body ends near the middle of the tile.
    const float half = _body_height * 0.5f;
    Vector3 pos = d.start.lerp(Vector3(), ramp(0.0f, 0.2f, t)) - d.dir * (half * (d.room ? 0.72f : 1.0f) * ramp(tip, strike, t));
    if (d.hard && d.room) pos += d.dir * (0.38f * ramp(0.0f, strike + 0.25f, t));
    const float hop = d.hard ? 0.16f * std::sin(std::clamp(t / strike, 0.0f, 1.0f) * PI_F) : 0.0f;
    lay_down(Transform3D(turn, pos), q, ramp(strike - 0.10f, strike + 0.22f, t), hop);
}

// Puts the body on the floor and hangs the limbs on it. q: limbs in body space, in the order of RigPart from RIG_ARM_L.
// rest 0..1: from standing on whatever is lowest to lying on the trunk with slack limbs.
void TftdUnitNode::lay_down(Transform3D body, const Quaternion *q, float rest, float hop) {
    const UnitRig &rig = *_rig;
    Transform3D piece[RIG_PARTS];
    auto build = [&]() {
        piece[RIG_TORSO] = Transform3D(body.basis, body.xform(rig.joint[RIG_TORSO]));
        for (int i = RIG_ARM_L; i < RIG_PARTS; ++i) {
            const Vector3 at = is_lower_part(i) ? piece[i - 2].xform(rig.joint[i] - rig.joint[i - 2]) : body.xform(rig.joint[i]);
            piece[i] = Transform3D(body.basis * Basis(q[i - 1]), at);
        }
    };
    if (rest > 0.0f) { // neither shoulders nor hips stay in the air: level the trunk until both ends touch
        const std::vector<Vector3> &hull = rig.hull[RIG_TORSO];
        float lo_y = 1e9f, hi_y = -1e9f;
        for (const Vector3 &p : hull) {
            lo_y = std::min(lo_y, static_cast<float>(p.y));
            hi_y = std::max(hi_y, static_cast<float>(p.y));
        }
        const float middle = (lo_y + hi_y) * 0.5f;
        const Vector3 spine = body.basis.xform(up());
        const Vector3 flat(spine.x, 0.0f, spine.z);
        if (flat.length() > 0.3f) {
            const Vector3 axis = flat.normalized().cross(Vector3(0, -1, 0)); // lowers the shoulders
            auto uneven = [&](float a) {
                const Basis b = Basis(axis, a) * body.basis;
                float upper = 1e9f, lower = 1e9f;
                for (const Vector3 &p : hull) {
                    float &end = p.y > middle ? upper : lower;
                    end = std::min(end, static_cast<float>(b.xform(p).y));
                }
                return upper - lower;
            };
            float lo = -24.0f * DEG, hi = 24.0f * DEG; // uneven() falls from lo to hi
            for (int i = 0; i < 12; ++i) {
                const float mid = (lo + hi) * 0.5f;
                if (uneven(mid) > 0.0f) lo = mid;
                else hi = mid;
            }
            const Basis tilt(axis, (lo + hi) * 0.5f * rest);
            const Vector3 about = body.xform(Vector3(0, middle, 0));
            body = Transform3D(tilt * body.basis, about + tilt.xform(body.origin - about));
        }
    }
    build();
    const float trunk = lowest(RIG_TORSO, piece[RIG_TORSO]);
    float all = trunk;
    for (int i = RIG_ARM_L; i < RIG_PARTS; ++i) {
        if (!rig.hull[i].empty()) all = std::min(all, lowest(i, piece[i]));
    }
    body.origin.y += hop - (all + (trunk - all) * rest);
    build();

    // From the body outward: the lower parts hang on where the upper ones came to lie.
    if (rest > 0.0f) {
        for (int i : {RIG_ARM_L, RIG_ARM_R, RIG_THIGH_L, RIG_THIGH_R}) {
            const bool two = !rig.hull[i + 2].empty();
            const Transform3D before = piece[i];
            piece[i] = sink(i, before, rest, 75.0f * DEG, two ? &piece[i + 2] : nullptr);
            if (two) piece[i + 2] = piece[i] * (before.affine_inverse() * piece[i + 2]);
        }
        for (int i : {RIG_FORE_L, RIG_FORE_R, RIG_SHIN_L, RIG_SHIN_R}) {
            piece[i] = sink(i, piece[i], rest, 60.0f * DEG);
        }
        if (rig.neck) piece[RIG_HEAD] = sink(RIG_HEAD, piece[RIG_HEAD], rest, 38.0f * DEG);
    }

    hang_tail(piece[RIG_TORSO], rest);

    const Transform3D inv = body.affine_inverse();
    _body_pivot->set_transform(body.translated(Vector3(0.0f, _corpse_floor * rest, 0.0f)));
    MeshInstance3D *nodes[7] = {_torso, _left_arm, _right_arm, _left_forearm, _right_forearm, _left_leg, _right_leg};
    for (int i = 0; i < 7; ++i) {
        if (nodes[i]) nodes[i]->set_transform(inv * piece[i]);
    }
    _bend[0] = (piece[RIG_THIGH_L].basis.inverse() * piece[RIG_SHIN_L].basis).get_rotation_quaternion();
    _bend[1] = (piece[RIG_THIGH_R].basis.inverse() * piece[RIG_SHIN_R].basis).get_rotation_quaternion();
    _bend[2] = (body.basis.inverse() * piece[RIG_HEAD].basis).get_rotation_quaternion();
    apply_bends();
}

// Lets the tail drop from a torso placed by `torso`: it bends at the root and along its length until it lies on the floor.
// Out of the floor it bends at once, down to it as far as `rest` (0..1) says.
void TftdUnitNode::hang_tail(const Transform3D &torso, float rest) {
    const Tail &tail = _rig->tail;
    if (tail.length <= 0.0f) return;
    const Vector3 along = torso.basis.xform(tail.dir);
    const Vector3 flat(along.x, 0.0f, along.z);
    const Vector3 level = flat.length() > 0.05f ? flat.normalized().cross(Vector3(0, -1, 0)) : torso.basis.get_column(0);
    _tail_axis = torso.basis.xform_inv(level).normalized();
    // The torso only turns here, so xform_inv is its inverse.
    auto cost = [&](float near, float far) {
        float sum = 0.003f * (near * near + far * far);
        for (const std::vector<Vector3> &bin : tail.hull) {
            if (bin.empty()) continue;
            float low = 1e9f;
            for (const Vector3 &p : bin) low = std::min(low, static_cast<float>(torso.xform(tail.bent(p, _tail_axis, near, far) - _rig->joint[RIG_TORSO]).y));
            sum += low < 0.0f ? 12.0f * low * low : rest * low * low;
        }
        return sum;
    };
    // From where it was a moment ago, so that it moves smoothly.
    float best = cost(_tail_near, _tail_far);
    for (float step : {0.30f, 0.15f, 0.07f, 0.03f, 0.012f}) {
        for (int tries = 0; tries < 6; ++tries) {
            bool better = false;
            for (const auto &[a, b] : {std::pair{step, 0.0f}, {-step, 0.0f}, {0.0f, step}, {0.0f, -step}, {step, -step}, {-step, step}}) {
                const float near = std::clamp(_tail_near + a, -1.9f, 1.9f), far = std::clamp(_tail_far + b, -1.8f, 1.8f);
                const float c = cost(near, far);
                if (c < best - 1e-6f) {
                    best = c;
                    _tail_near = near;
                    _tail_far = far;
                    better = true;
                }
            }
            if (!better) break;
        }
    }
    const Vector3 root = tail.root - _rig->joint[RIG_TORSO];
    const Variant values[4] = {Vector4(root.x, root.y, root.z, tail.length), Vector4(tail.dir.x, tail.dir.y, tail.dir.z, tail.radius),
        _tail_axis, Vector2(_tail_near, _tail_far)};
    static const char *NAMES[4] = {"tail_root", "tail_dir", "tail_axis", "tail_bend"};
    for (MeshInstance3D *part : {_torso, Object::cast_to<MeshInstance3D>(_torso->get_node_or_null(NodePath("Far")))}) {
        for (int i = 0; part && i < 4; ++i) part->set_instance_shader_parameter(NAMES[i], values[i]);
    }
}

// Knees and neck of sculpted models are bent by the shader; skinned bodies have bones for them (update_skeleton).
void TftdUnitNode::apply_bends() {
    if (_skeleton || !_rig) return;
    auto set = [&](MeshInstance3D *part, int owner, int piece, float band, const Quaternion &q) {
        const Vector3 at = _rig->joint[piece] - _rig->joint[owner];
        const Vector4 joint_at(at.x, at.y, at.z, band), turn(q.x, q.y, q.z, q.w);
        part->set_instance_shader_parameter("joint_at", joint_at);
        part->set_instance_shader_parameter("joint_turn", turn);
        if (auto *far = Object::cast_to<MeshInstance3D>(part->get_node_or_null(NodePath("Far")))) {
            far->set_instance_shader_parameter("joint_at", joint_at);
            far->set_instance_shader_parameter("joint_turn", turn);
        }
    };
    if (_rig->knees) { // a negative band: what lies below the joint turns
        set(_left_leg, RIG_THIGH_L, RIG_SHIN_L, -_rig->knee_band, _bend[0]);
        set(_right_leg, RIG_THIGH_R, RIG_SHIN_R, -_rig->knee_band, _bend[1]);
    }
    if (_rig->neck) set(_torso, RIG_TORSO, RIG_HEAD, _rig->neck_band, _bend[2]);
}

void TftdUnitNode::set_part_parameter(const char *name, const Variant &value) {
    for (MeshInstance3D *part : {_torso, _left_arm, _right_arm, _left_leg, _right_leg, _left_forearm, _right_forearm}) {
        if (!part) continue;
        part->set_instance_shader_parameter(name, value);
        if (auto *far = Object::cast_to<MeshInstance3D>(part->get_node_or_null(NodePath("Far")))) far->set_instance_shader_parameter(name, value);
    }
    if (!_skeleton) return;
    for (int i = 0; i < _skeleton->get_child_count(); ++i) {
        if (auto *body = Object::cast_to<MeshInstance3D>(_skeleton->get_child(i))) body->set_instance_shader_parameter(name, value);
    }
}

// The lift fails: a shudder, then it comes down, strikes, and comes to rest.
// Soft hoverers release fluid on impact. Keep it on the unit, outside the
// collapsing body pivot, so the whole pose follows the same inventory item.
static void spill(TftdUnitNode *unit, bool jelly, float age, float floor, float seed, bool shell) {
    if (age < 0.f) return;
    auto *pool = Object::cast_to<Node3D>(unit->get_node_or_null(NodePath("Spill")));
    if (!pool) {
        pool = memnew(Node3D);
        pool->set_name("Spill");
        unit->add_child(pool);
        Ref<StandardMaterial3D> liquid;
        liquid.instantiate();
        liquid->set_flag(BaseMaterial3D::FLAG_ALBEDO_FROM_VERTEX_COLOR, true);
        liquid->set_roughness(.21f);
        liquid->set_cull_mode(BaseMaterial3D::CULL_DISABLED);
        const Color dark = shell ? Color(.075,.16,.025) : jelly ? Color(.036,.055,.17) : Color(.115,.005,.033);
        const Color light = shell ? Color(.53,.79,.075) : jelly ? Color(.11,.51,.54) : Color(.56,.045,.11);
        const Color pulp = shell ? Color(.68,.93,.18) : jelly ? Color(1,.36,.17) : Color(.95,.33,.32);
        Ref<SurfaceTool> st;
        st.instantiate();
        st->begin(Mesh::PRIMITIVE_TRIANGLES);
        auto vertex = [&](const Vector3 &p, const Color &c) {
            st->set_color(c);
            st->set_normal(Vector3(0,1,0));
            st->add_vertex(p);
        };
        // Unequal lobes, a thin coloured rim and a darker pool underneath.
        auto patch = [&](float x,float z,float r,float ratio,float a,float h,Color c,int n) {
            auto point = [&](int i,float scale) {
                const float t = i*2*PI_F/n;
                const float radius = scale*r*(.89f+.11f*std::sin(7*t+a)+.074f*std::sin(13*t+2*a));
                const float u = radius*std::cos(t), v = ratio*radius*std::sin(t);
                return Vector3(x+u*std::cos(a)-v*std::sin(a),h*(1.f-.68f*scale*scale),z+u*std::sin(a)+v*std::cos(a));
            };
            for (int i=0;i<n;++i) {
                vertex(point(0,0),c.darkened(.24f)); vertex(point(i,.86f),c); vertex(point(i+1,.86f),c);
                const Color edge = c.lerp(light,.4f);
                vertex(point(i,.86f),c); vertex(point(i,1),edge); vertex(point(i+1,1),edge);
                vertex(point(i,.86f),c); vertex(point(i+1,1),edge); vertex(point(i+1,.86f),c);
            }
        };
        patch(0,0,.99f,.93f,seed,.037f,dark,72);
        for (int i=0;i<56;++i) {
            const float a = seed + i*2.39996f, k=.5f+.5f*std::sin(i*9.74f+seed);
            const float d = i<14 ? .71f : .78f + .45f*k;
            const float r = i<14 ? .26f+.26f*k : .025f+.063f*(1-k);
            patch(d*std::cos(a),d*std::sin(a),r,i<14?.32f:.76f,a,.046f+.007f*std::cos(a*3),dark.lerp(light,.37f*k),16);
        }
        auto *film=memnew(MeshInstance3D);
        film->set_mesh(st->commit());
        film->set_material_override(liquid);
        film->set_cast_shadows_setting(GeometryInstance3D::SHADOW_CASTING_SETTING_OFF);
        pool->add_child(film);
        Ref<SphereMesh> bead;
        bead.instantiate();
        bead->set_radial_segments(9);
        bead->set_rings(5);
        for (int i=0;i<3;++i) {
            Ref<StandardMaterial3D> mat;
            mat.instantiate();
            mat->set_albedo(i==0 ? pulp : i==1 ? light : dark);
            mat->set_roughness(.22f);
            for (int j=0;j<7;++j) {
                auto *blob=memnew(MeshInstance3D);
                blob->set_mesh(bead);
                blob->set_material_override(mat);
                pool->add_child(blob);
            }
        }
    }
    const float radius = shell ? .82f : jelly ? 2.08f : 1.03f;
    pool->set_position(Vector3(0,floor+.019f,0));
    const float spread = .06f+.94f*(1.f-std::pow(1.f-std::min(1.f,age/.76f),3.f));
    Object::cast_to<Node3D>(pool->get_child(0))->set_scale(Vector3(radius*spread,1,radius*spread));
    for (int i=0;i<21;++i) {
        auto *drop=Object::cast_to<Node3D>(pool->get_child(i+1));
        const float a=seed+i*2.39996f, k=.5f+.5f*std::cos(13.23f*i+seed);
        const float u=std::clamp(age/(.39f+.32f*k),0.f,1.f);
        const float d=radius*(.16f+(.56f+.54f*k)*u*(1.5f-.5f*u));
        const float h=.053f+(shell ? .13f+.27f*k : .32f+.43f*k)*4*u*(1-u);
        const float size=radius*(shell ? .064f : i<7?.19f:.097f)*(1.f-.52f*k);
        drop->set_position(Vector3(d*std::cos(a),h,d*std::sin(a)));
        drop->set_rotation(Vector3(0,-a,0));
        drop->set_scale(Vector3(size*(1.f+.63f*u),size*(1.3f-.92f*u),size*.86f));
    }
}

void TftdUnitNode::die_hovering(float t) {
    const Death &d = _death;
    const bool machine = std::string_view(_type->key) == "BIODRON", jelly = std::string_view(_type->key) == "HALLUCIN";
    const bool large = _type->size == 2;
    const float shudder = std::exp(-t * 5.0f) * std::sin(t * 55.0f);
    const float down = (large ? 1.35f : 0.85f) + std::sqrt(_fall_height) * 0.5f; // touches the floor
    const float u = std::clamp((t - 0.22f) / (down - 0.22f), 0.0f, 1.0f);
    const float fall = large ? ramp(0.0f, 1.0f, u) : u * u;
    const float after = std::clamp((t - down) / 0.35f, 0.0f, 1.0f);
    const float bounce = (machine ? 0.16f : large ? 0.04f : 0.07f) * std::sin(after * PI_F) * (1.0f - 0.4f * after);

    // Keep the soft creatures over the impact point as they collapse.
    const bool brain = std::string_view(_type->key) == "TENTAC";
    const bool ruptures = (jelly || brain) && !has_meta("captured");
    const float lean_end = machine ? 33.0f : jelly ? 7.0f : large ? 24.0f : ruptures ? 3.0f : 74.0f;
    const float sway = large ? 9.0f * std::sin(t * 4.2f) * (1.0f - ramp(0.5f, 1.0f, u)) * ramp(0.0f, 0.3f, t) : 0.0f;
    const float lean = lean_end * ramp(machine ? 0.1f : 0.35f, 1.0f, t / (down + 0.25f)) + sway + shudder * 7.0f;
    const float yaw = d.yaw_from + (machine ? 1.4f : 0.35f) * d.side * ramp(0.0f, down + 0.4f, t) + shudder * 0.10f;
    const float sag = jelly ? 0.48f * ramp(down * 0.5f, d.time, t) : 0.0f;
    const float splay = jelly ? ramp(down - 0.3f, d.time * 0.85f, t) : 0.0f; // the arms give way sideways
    const Basis arms = Basis().scaled(Vector3(1.0f + 0.35f * splay, 1.0f - 0.68f * splay, 1.0f + 0.35f * splay));
    const Basis shape = Basis(up().cross(d.dir).normalized(), lean * DEG) * Basis(up(), yaw) *
        Basis().scaled(Vector3(1.0f + sag * 0.35f, 1.0f - sag, 1.0f + sag * 0.35f));

    // Tentacles trail while it falls and lie slack in the end.
    Transform3D body(shape, Vector3());
    Transform3D leg[2];
    const float loose = jelly ? 0.12f : 1.0f; // its ring of arms would cut through the bell
    for (int i = 0; i < 2; ++i) {
        const float s = i == 0 ? -1.0f : 1.0f;
        const Quaternion slack = limb(s, (large ? 10.0f : 6.0f) * loose, (d.rnd[i] - 0.5f) * 30.0f * loose);
        const Quaternion q = d.from[4 + i].slerp(limb(s, 5.0f * loose, (-18.0f + shudder * 20.0f) * loose), ramp(0.0f, 0.3f, t)).slerp(slack, ramp(down - 0.2f, down + 0.5f, t));
        leg[i] = Transform3D(shape * Basis(q) * arms, body.xform(_rig->joint[RIG_THIGH_L + i]));
    }
    // The body itself comes to lie; tentacles give way, more or less. What hangs under a machine does not.
    float low = lowest(RIG_TORSO, Transform3D(shape, body.xform(_rig->joint[RIG_TORSO])));
    const float trunk = low;
    for (int i = 0; i < 2; ++i) {
        if (!_rig->hull[RIG_THIGH_L + i].empty()) {
            low = std::min(low, trunk + (lowest(RIG_THIGH_L + i, leg[i]) - trunk) * (machine || jelly ? 1.0f : large ? 0.35f : 0.0f));
        }
    }
    body.origin = Vector3(d.start.x, 0.0f, d.start.z).lerp(d.dir * (d.room ? 0.18f : 0.0f), ramp(0.0f, 1.0f, u));
    body.origin.y = (d.start.y + shudder * 0.03f) * (1.0f - fall) - low * fall + bounce;
    const Transform3D inv = body.affine_inverse();
    _body_pivot->set_transform(body.translated(Vector3(0.0f, _corpse_floor * fall, 0.0f)));
    MeshInstance3D *nodes[2] = {_left_leg, _right_leg};
    for (int i = 0; i < 2; ++i) {
        leg[i].origin += body.origin;
        if (fall > 0.0f) leg[i] = sink(RIG_THIGH_L + i, leg[i], ramp(down - 0.1f, down + 0.4f, t), (jelly ? 8.0f : 80.0f) * DEG);
        nodes[i]->set_transform(inv * leg[i]);
    }
    if (ruptures && t >= down) {
        const float burst = ramp(down,down+.36f,t);
        const float spread = ramp(down,down+.72f,t);
        auto flat = _body_pivot->get_transform();
        const Vector3 scale(1.f-.15f*spread, 1.f-.91f*burst, 1.f-.19f*spread);
        flat.basis = flat.basis.scaled(scale);
        flat.origin.x *= 1.f - burst;
        flat.origin.z *= 1.f - burst;
        flat.origin.y = _corpse_floor + (flat.origin.y-_corpse_floor)*scale.y + .038f*burst;
        _body_pivot->set_transform(flat);
        spill(this,jelly,t-down,_corpse_floor,d.rnd[4]*6.28f);
    }
}

// The forelegs give way, then it rolls over on its side with the legs slack.
void TftdUnitNode::die_on_fours(float t) {
    const Death &d = _death;
    const float strike = .77f;
    const float stumble = ramp(0.0f, 0.26f, t) * (1.0f - ramp(0.30f, strike, t));
    const float u = std::clamp((t - 0.35f) / (strike - 0.35f), 0.0f, 1.0f);
    const float after = std::clamp((t - strike) / 0.35f, 0.0f, 1.0f);
    const float roll = std::pow(u, 1.55f) * 87.0f - 4.0f * std::sin(after * PI_F) * (1.0f - after);
    // Tail snaps after the shoulders hit. Leave the head slack on the floor.
    const float lag = std::max(0.f,t-strike);
    const float whip = std::sin(16.f*lag)*std::exp(-5.f*lag)*(1.f-ramp(1.28f,1.65f,t));
    const Vector4 motion(.04f*d.side*stumble, -.17f*stumble, d.side*(.37f*whip-.22f*stumble), -2.f);
    _torso->set_instance_shader_parameter("hand_cut", motion);
    if (auto *far = Object::cast_to<MeshInstance3D>(_torso->get_node_or_null(NodePath("Far"))))
        far->set_instance_shader_parameter("hand_cut", motion);
    const Basis turn = Basis(up(), d.yaw_from) * Basis(Vector3(0, 0, 1), d.side * roll * DEG) * Basis(Vector3(1, 0, 0), -20.0f * stumble * DEG);

    static constexpr float SLACK[4][2] = {{4, 24}, {10, -6}, {6, -22}, {2, 12}}; // out, forward: forelegs, hind legs
    static constexpr int PIECES[4] = {RIG_ARM_L, RIG_ARM_R, RIG_THIGH_L, RIG_THIGH_R};
    static constexpr int FROM[4] = {0, 2, 4, 5};
    Transform3D body(turn, Vector3());
    Transform3D xf[4];
    float trunk = lowest(RIG_TORSO, Transform3D(turn, body.xform(_rig->joint[RIG_TORSO]))), all = trunk;
    for (int i = 0; i < 4; ++i) {
        const float s = i % 2 == 0 ? -1.0f : 1.0f;
        Quaternion q = d.from[FROM[i]].slerp(limb(s, 8.0f, i < 2 ? (i == 0 ? 41.f : 56.f) : (i == 2 ? -14.f : 9.f)), ramp(0.0f, 0.4f, t));
        q = q.slerp(limb(s, SLACK[i][0], SLACK[i][1] + (d.rnd[i] - 0.5f) * 14.0f), ramp(0.5f, strike + 0.2f, t));
        xf[i] = Transform3D(turn * Basis(q), body.xform(_rig->joint[PIECES[i]]));
        all = std::min(all, lowest(PIECES[i], xf[i]));
        // It lies on shoulder and haunch as much as on its ribs.
        for (const Vector3 &p : _rig->hull[PIECES[i]]) {
            const Vector3 r = p - _rig->joint[PIECES[i]];
            if (r.length() < 0.42f) trunk = std::min(trunk, static_cast<float>(xf[i].xform(r).y) + 0.03f);
        }
    }
    const float rest = ramp(0.45f, strike + 0.1f, t);
    // It topples over its feet: the middle of the body stays over the tiles.
    const Vector3 middle = turn.xform(Vector3(0, _body_height * 0.5f, 0));
    body.origin = d.start * (1.0f - ramp(0.0f, 0.3f, t)) - Vector3(middle.x, 0.0f, middle.z) * 0.8f;
    body.origin.y = -(all + (trunk - all) * rest);
    _body_pivot->set_transform(body.translated(Vector3(0.0f, _corpse_floor * rest, 0.0f)));
    hang_tail(Transform3D(turn, body.xform(_rig->joint[RIG_TORSO])), rest);
    const Transform3D inv = body.affine_inverse();
    MeshInstance3D *nodes[4] = {_left_arm, _right_arm, _left_leg, _right_leg};
    for (int i = 0; i < 4; ++i) {
        xf[i].origin += body.origin;
        if (rest > 0.0f) xf[i] = sink(PIECES[i], xf[i], rest, 42.0f * DEG);
        nodes[i]->set_transform(inv * xf[i]);
    }
}

// The magazine goes up: the turret jumps and comes down askew, the hull sinks on one track and burns out.
// A hovering one drops to the bottom and heels over.
void TftdUnitNode::die_as_wreck(float t) {
    const Death &d = _death;
    const float jump = 0.62f, u = std::clamp(t / jump, 0.0f, 1.0f), v = std::clamp((t - jump) / 0.35f, 0.0f, 1.0f);
    const float kick = std::exp(-t * 6.0f) * std::sin(t * 38.0f);
    const float sunk = ramp(0.0f, 0.35f, t);
    const bool hovered = _type->gait == Gait::HoverTank;
    const float down = hovered ? 0.75f + std::sqrt(_fall_height) * 0.5f : 0.35f; // touches the floor
    const float heel = hovered ? 11.0f * ramp(down * 0.4f, down + 0.2f, t) : 4.5f * sunk;
    const Basis turn = Basis(up(), d.yaw_from) * Basis(Vector3(0, 0, 1), d.side * (heel + 2.5f * kick) * DEG) *
        Basis(Vector3(1, 0, 0), (2.2f * sunk + 2.0f * kick) * DEG);
    Transform3D body(turn, d.start);
    float low = lowest(RIG_TORSO, Transform3D(turn, turn.xform(_rig->joint[RIG_TORSO])));
    for (int wheels : {RIG_THIGH_L, RIG_THIGH_R, RIG_FORE_L, RIG_FORE_R}) { // rollers are parts of their own
        if (!_rig->hull[wheels].empty()) low = std::min(low, lowest(wheels, Transform3D(turn, turn.xform(_rig->joint[wheels]))));
    }
    body.origin.y = -low - 0.03f * sunk;
    if (hovered) {
        const float fall = std::clamp((t - 0.12f) / (down - 0.12f), 0.0f, 1.0f), after = std::clamp((t - down) / 0.3f, 0.0f, 1.0f);
        body.origin.y += (static_cast<float>(d.start.y) + low) * (1.0f - fall * fall) + 0.05f * std::sin(after * PI_F);
    }
    _body_pivot->set_transform(body);
    const Vector3 ring = _rig->joint[RIG_ARM_R];
    const float height = 0.95f * 4.0f * u * (1.0f - u) + 0.08f * std::sin(v * PI_F);
    const float land = ramp(0.0f, 1.0f, u);
    const Basis askew = Basis(up(), _turret_yaw + d.side * (0.5f + 0.9f * d.rnd[2]) * land) *
        Basis(Vector3(1, 0, 0), (-11.0f * land - 26.0f * std::sin(u * PI_F)) * DEG) * Basis(Vector3(0, 0, 1), d.side * 7.0f * land * DEG);
    _right_arm->set_transform(Transform3D(askew, ring + Vector3(d.side * 0.20f * land, height - 0.02f * land, 0.16f * land)));
    // Keep the existing scorch marks while the wreck settles.
    const float prior = _torso ? float(_torso->get_instance_shader_parameter("burnt")) : 0.f;
    set_part_parameter("burnt", std::max(prior, .82f * ramp(.05f,1.1f,t)));
}

// Tumbles out of the hands in an arc, strikes the floor, hops once and lies flat.
void TftdUnitNode::drop_weapon(float t) {
    const Death &d = _death;
    const float let_go = d.knees_first ? 0.22f : 0.06f;
    const float u = std::clamp((t - let_go) / 0.58f, 0.0f, 1.0f), v = std::clamp((t - let_go - 0.58f) / 0.22f, 0.0f, 1.0f);
    const Basis flat = Basis(up(), d.weapon_yaw) * Basis(Vector3(0, 0, 1), d.weapon_spin * PI_F * 0.5f);
    auto reach_down = [&](const Basis &b) { // how far its box reaches below its origin
        float low = 1e9f;
        for (int i = 0; i < 8; ++i) low = std::min(low, static_cast<float>(b.xform(d.weapon_box.get_endpoint(i)).y));
        return -low;
    };
    Quaternion q = _weapon_fall_from.basis.get_rotation_quaternion().slerp(flat.get_rotation_quaternion(), ramp(0.0f, 1.0f, u));
    q = Quaternion(d.dir.cross(up()).normalized(), std::sin(u * PI_F) * 0.9f * d.weapon_spin) * q;
    q = Quaternion(flat.xform(Vector3(0, 1, 0)).normalized(), 0.16f * std::sin(v * PI_F) * d.weapon_spin) * q;
    const Basis turn(q.normalized());
    Vector3 pos = _weapon_fall_from.origin.lerp(d.weapon_to, u);
    const float from_y = _weapon_fall_from.origin.y, to_y = reach_down(flat);
    pos.y = from_y + (to_y - from_y) * u * u + 0.45f * u * (1.0f - u) + 0.10f * std::sin(v * PI_F);
    pos.y = std::max(static_cast<float>(pos.y), reach_down(turn)) + d.weapon_floor * u;
    _weapon->set_transform(Transform3D(turn, pos));
}

// For tests and tools: the lowest and the highest point of the body over the floor it lies on.
Vector2 TftdUnitNode::get_body_extent(int only) const {
    if (!_rig || !_body_pivot) return Vector2();
    float low = 1e9f, high = -1e9f;
    const Transform3D body = _body_pivot->get_transform().translated(Vector3(0.0f, _dead || _dying ? -_corpse_floor : 0.0f, 0.0f));
    const MeshInstance3D *nodes[7] = {_torso, _left_arm, _right_arm, _left_forearm, _right_forearm, _left_leg, _right_leg};
    for (int i = 0; i < RIG_PARTS; ++i) {
        const int owner = i < RIG_SHIN_L ? i : i == RIG_HEAD ? RIG_TORSO : i - 2;
        if (!nodes[owner] || _rig->hull[i].empty() || (only >= 0 && i != only)) continue;
        Transform3D xf = body * nodes[owner]->get_transform();
        if (i >= RIG_SHIN_L) xf = xf * Transform3D(Basis(_bend[i - RIG_SHIN_L]), _rig->joint[i] - _rig->joint[owner]);
        for (const Vector3 &p : _rig->hull[i]) {
            const float y = xf.xform(p - _rig->joint[i]).y;
            low = std::min(low, y);
            high = std::max(high, y);
        }
    }
    if (only >= 0) return Vector2(low, high);
    const Transform3D torso = body * _torso->get_transform();
    for (const std::vector<Vector3> &bin : _rig->tail.hull) {
        for (const Vector3 &p : bin) {
            const float y = torso.xform(_rig->tail.bent(p, _tail_axis, _tail_near, _tail_far) - _rig->joint[RIG_TORSO]).y;
            low = std::min(low, y);
            high = std::max(high, y);
        }
    }
    return Vector2(low, high);
}
