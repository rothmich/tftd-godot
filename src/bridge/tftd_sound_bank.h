#pragma once

#include <godot_cpp/classes/audio_stream_wav.hpp>
#include <string>
#include <vector>

namespace tftd {

const std::vector<godot::Ref<godot::AudioStreamWAV>> &get_cached_battle_sounds(const std::string &tftd_root);
void clear_sound_cache();

} // namespace tftd
