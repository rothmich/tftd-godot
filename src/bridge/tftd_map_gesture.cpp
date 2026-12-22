// Who makes the rude gesture (see tftd_unit_gesture.cpp): after each look round, every person of the squad who has an
// alien in view that he never had in view before rolls once for it; about one time in four he shakes his fist at it.
// The roll comes from the battle's seed, the turn and who and what, so a battle played again gives the same ones.
#include "bridge/tftd_map_node.h"
#include "game/line_of_sight.h"

#include <godot_cpp/core/class_db.hpp>

using namespace godot;

void TftdMapNode::bind_gesture_methods() {
    ClassDB::bind_method(D_METHOD("set_debug_gesture", "mode"), &TftdMapNode::set_debug_gesture);
}

void TftdMapNode::set_debug_gesture(int mode) {
    _debug_gesture = mode;
    if (mode == 1) {
        for (TftdUnitNode *u : _units) u->forget_sightings();
    }
}

static uint32_t mix(uint32_t h) {
    h ^= h >> 16;
    h *= 0x7feb352dU;
    h ^= h >> 15;
    h *= 0x846ca68bU;
    h ^= h >> 16;
    return h;
}

void TftdMapNode::note_new_sightings() {
    if (_debug_gesture == 0) return;
    std::vector<tftd::UnitVoxelBox> boxes;
    for (size_t i = 0; i < _units.size(); ++i) {
        TftdUnitNode *alien = _units[i];
        if (alien->get_faction() != 1 || !alien->is_alive() || !alien->is_visible()) continue; // nobody sees it
        for (size_t j = 0; j < _units.size(); ++j) {
            TftdUnitNode *v = _units[j];
            if (v->get_faction() != 0 || !v->is_alive() || !v->is_human()) continue;
            const uint64_t id = alien->get_instance_id();
            if (v->has_sighted(id)) continue;
            if (boxes.empty()) boxes = unit_boxes();
            if (hidden_by_dark(v, boxes[i].tile) ||
                !tftd::unit_sees_unit(_map_data, _mcd_table, _loftemps, boxes[j], v->get_facing(), boxes[i])) continue;
            if (!v->first_sight_of(id)) continue;
            const uint32_t h = mix(static_cast<uint32_t>(_battle_seed) * 0x9e3779b9U ^ mix(static_cast<uint32_t>(_turn_number) * 131U +
                static_cast<uint32_t>(j) * 977U + static_cast<uint32_t>(i) * 7919U));
            if (_debug_gesture == 1 || (h & 3U) == 0U) {
                v->play_gesture(alien->get_global_position() + Vector3(0.0f, 1.0f, 0.0f));
            }
        }
    }
}
