// Sounds of the battle, from the player's own SAMPLE.CAT.
#include "bridge/tftd_map_node.h"

#include "bridge/tftd_sound_bank.h"
#include "loaders/tftd_sound.h"

using namespace godot;

int TftdMapNode::get_sound_count() const {
    if (_tftd_root.empty()) return 0;
    return static_cast<int>(tftd::get_cached_battle_sounds(_tftd_root).size());
}

int TftdMapNode::play_sound(int sound, const Vector3 &world_pos) {
    if (_tftd_root.empty()) return -1;
    const int entry = tftd::sample_entry(sound, _depth);
    if (entry < 0) return -1;

    const auto &bank = tftd::get_cached_battle_sounds(_tftd_root);
    if (entry >= static_cast<int>(bank.size()) || !bank[entry].is_valid()) {
        return -1;
    }

    if (_sfx_pool.empty()) {
        constexpr int POOL_SIZE = 12;
        _sfx_pool.reserve(POOL_SIZE);
        for (int i = 0; i < POOL_SIZE; ++i) {
            auto *p = memnew(AudioStreamPlayer3D);
            p->set_unit_size(25.0f);
            p->set_max_distance(0.0f);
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

    chosen->set_global_position(world_pos);
    chosen->set_stream(bank[entry]);
    chosen->play();
    return entry;
}

int TftdMapNode::tile_footstep(const Vector3i &tile) const {
    if (tile.x < 0 || tile.x >= _map_data.cols ||
        tile.y < 0 || tile.y >= _map_data.rows ||
        tile.z < 0 || tile.z >= _map_data.levels) {
        return 0;
    }
    const tftd::MapTile &mt = _map_data.at(tile.x, tile.y, tile.z);
    int f = 0;
    if (mt.floor != 0 && mt.floor < _mcd_table.size()) {
        f = static_cast<int>(_mcd_table[mt.floor].rec.footstep);
    }
    if (mt.object != 0 && mt.object < _mcd_table.size()) {
        const tftd::McdRecord &obj = _mcd_table[mt.object].rec;
        if (obj.big_wall <= 1 && obj.footstep > 0) {
            f = static_cast<int>(obj.footstep);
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
        const int f = tile_footstep(unit->get_grid_pos());
        if (f > 0) {
            play_sound(f * 2 + phase, unit->get_global_position());
        }
    }
}
