#pragma once

#include <godot_cpp/classes/audio_stream_wav.hpp>
#include <string>

namespace tftd {

int battle_sound_count(const std::string &tftd_root);
godot::Ref<godot::AudioStreamWAV> get_battle_sound(const std::string &tftd_root, int entry, bool enhanced);
void clear_sound_cache();

} // namespace tftd
