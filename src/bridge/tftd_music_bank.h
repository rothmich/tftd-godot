#pragma once

#include <godot_cpp/classes/audio_stream_wav.hpp>
#include <string>

namespace tftd {

// A tune of the player's GM.CAT, played by our own orchestra. Recording it takes a while and happens on a thread of its
// own: empty until it is done, so ask again. Asking for another tune gives up the one being recorded.
godot::Ref<godot::AudioStreamWAV> get_music(const std::string &tftd_root, int tune);
void clear_music_cache();

} // namespace tftd
