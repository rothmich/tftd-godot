// Sounds of the battle, from the player's own SAMPLE.CAT.
#include "bridge/tftd_map_node.h"
#include "bridge/tftd_music_bank.h"
#include "bridge/tftd_sound_bank.h"
#include "loaders/tftd_sound.h"

#include <godot_cpp/classes/audio_effect_hard_limiter.hpp>
#include <godot_cpp/classes/audio_effect_low_pass_filter.hpp>
#include <godot_cpp/classes/audio_server.hpp>
#include <godot_cpp/classes/camera3d.hpp>
#include <godot_cpp/classes/viewport.hpp>

using namespace godot;

void TftdMapNode::ensure_battle_bus() const {
    AudioServer *as = AudioServer::get_singleton();
    if (!as) return;

    int bus_idx = as->get_bus_index("Battle");
    if (bus_idx < 0) {
        bus_idx = as->get_bus_count();
        as->add_bus(bus_idx);
        as->set_bus_name(bus_idx, "Battle");
        as->set_bus_send(bus_idx, "Master");

        Ref<AudioEffectLowPassFilter> lp;
        lp.instantiate();
        lp->set_cutoff(9000.0f);
        lp->set_resonance(0.5f);
        lp->set_db(AudioEffectFilter::FILTER_12DB);
        as->add_bus_effect(bus_idx, lp, 0);

        Ref<AudioEffectHardLimiter> limiter;
        limiter.instantiate();
        limiter->set_ceiling_db(-1.0f);
        as->add_bus_effect(bus_idx, limiter, 1);
    }

    as->set_bus_effect_enabled(bus_idx, 0, _depth > 0); // muffled under water
}

void TftdMapNode::set_sound_enhanced(bool v) {
    _sound_enhanced = v;
}

bool TftdMapNode::get_sound_enhanced() const {
    return _sound_enhanced;
}

Ref<AudioStreamWAV> TftdMapNode::get_battle_music() const {
    if (_tftd_root.empty()) return {};
    return tftd::get_music(_tftd_root, _depth > 0 ? 18 : 19); // "Tactical game - aquatic", "- on dry ground"
}

int TftdMapNode::get_sound_count() const {
    if (_tftd_root.empty()) return 0;
    return tftd::battle_sound_count(_tftd_root);
}

Ref<AudioStreamWAV> TftdMapNode::get_sound_stream(int entry, bool enhanced) const {
    if (_tftd_root.empty()) return Ref<AudioStreamWAV>();
    return tftd::get_battle_sound(_tftd_root, entry, enhanced);
}

int TftdMapNode::play_sound(int sound, const Vector3 &world_pos) {
    if (_tftd_root.empty()) return -1;
    const int entry = tftd::sample_entry(sound, _depth);
    if (entry < 0) return -1;

    Ref<AudioStreamWAV> stream = tftd::get_battle_sound(_tftd_root, entry, _sound_enhanced);
    if (!stream.is_valid()) return -1;

    ensure_battle_bus();

    if (_sfx_pool.empty()) {
        constexpr int POOL_SIZE = 12;
        _sfx_pool.reserve(POOL_SIZE);
        for (int i = 0; i < POOL_SIZE; ++i) {
            auto *p = memnew(AudioStreamPlayer3D);
            p->set_unit_size(25.0f);
            p->set_max_distance(0.0f);
            p->set_max_db(-4.0f); // no boost close to the camera, and room for several at once
            p->set_panning_strength(0.6f);
            p->set_attenuation_filter_cutoff_hz(20500.0f);
            add_child(p);
            _sfx_pool.push_back(p);
        }
    }

    AudioStreamPlayer3D *chosen = nullptr;
    for (AudioStreamPlayer3D *p : _sfx_pool) {
        if (!p->is_playing()) {
            chosen = p;
            break;
        }
    }
    if (!chosen) {
        chosen = _sfx_pool[_sfx_cursor++ % _sfx_pool.size()];
    }

    // The orthographic camera is parked far above the board for clipping. Pan by
    // screen position at a stable listening distance, independent of deck height.
    Vector3 audible = world_pos;
    if (auto *camera = get_viewport() ? get_viewport()->get_camera_3d() : nullptr;
            camera && camera->get_projection() == Camera3D::PROJECTION_ORTHOGONAL) {
        Vector3 local = camera->to_local(world_pos);
        local.z = -40.0f;
        audible = camera->to_global(local);
    }
    chosen->set_global_position(audible);
    chosen->set_bus(_sound_enhanced ? "Battle" : "Master"); // the originals stay untouched
    chosen->set_stream(stream);
    chosen->play();
    return entry;
}

int TftdMapNode::tile_footstep(const Vector3i &tile) const {
    if (tile.x < 0 || tile.x >= _map_data.cols ||
        tile.y < 0 || tile.y >= _map_data.rows ||
        tile.z < 0 || tile.z >= _map_data.levels) {
        return -1;
    }
    const tftd::MapTile &mt = _map_data.at(tile.x, tile.y, tile.z);
    int f = -1;
    if (mt.floor != 0 && mt.floor < _mcd_table.size()) {
        f = static_cast<int>(_mcd_table[mt.floor].rec.footstep);
    }
    if (mt.object != 0 && mt.object < _mcd_table.size()) {
        const tftd::McdRecord &obj = _mcd_table[mt.object].rec;
        if (obj.big_wall <= 1 && obj.footstep >= 0 && (obj.t_level < 0 || f < 0 || obj.footstep > 0)) {
            f = static_cast<int>(obj.footstep);
        }
    }
    if (f < 0 && tile.z > 0) {
        const auto &below = _map_data.at(tile.x, tile.y, tile.z - 1);
        if (below.object && below.object < _mcd_table.size()) {
            const auto &support = _mcd_table[below.object].rec;
            if (support.t_level <= -24) return support.footstep;
        }
    }
    return f;
}

void TftdMapNode::_on_unit_footfall(int phase, TftdUnitNode *unit) {
    if (!unit || !unit->is_visible() || !unit->is_alive()) {
        return;
    }
    const int move_sfx = tftd::unit_sounds(unit->get_type().key).move;
    if (move_sfx >= 0) {
        if (phase == 0) {
            play_sound(move_sfx, unit->get_global_position());
        }
        return;
    }

    const auto gait = unit->get_type().gait;
    if (gait == tftd::Gait::Walk || gait == tftd::Gait::AllFours) {
        const int f = tile_footstep(unit->footfall_tile());
        if (f >= 0 && f < 24) {
            play_sound(f * 2 + phase, unit->get_global_position());
        }
    }
}
