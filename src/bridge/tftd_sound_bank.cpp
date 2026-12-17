#include "bridge/tftd_sound_bank.h"
#include "loaders/tftd_sound.h"

#include <cstring>
#include <godot_cpp/variant/packed_byte_array.hpp>
#include <godot_cpp/variant/utility_functions.hpp>

using namespace godot;

namespace tftd {

namespace {
std::string g_cached_root;
bool g_loaded_once = false;
std::vector<Ref<AudioStreamWAV>> g_cached_streams;
} // namespace

const std::vector<Ref<AudioStreamWAV>> &get_cached_battle_sounds(const std::string &tftd_root) {
    if (g_loaded_once && g_cached_root == tftd_root) {
        return g_cached_streams;
    }

    g_cached_streams.clear();
    g_cached_root = tftd_root;
    g_loaded_once = true;

    const std::string cat_path = tftd_root + "/SOUND/SAMPLE.CAT";
    const auto entries = load_sample_cat(cat_path);
    if (entries.empty()) {
        UtilityFunctions::push_warning("TFTD sound bank missing or empty: ", cat_path.c_str());
        return g_cached_streams;
    }

    g_cached_streams.resize(entries.size());
    for (size_t i = 0; i < entries.size(); ++i) {
        if (entries[i].empty()) continue;

        Ref<AudioStreamWAV> wav;
        wav.instantiate();
        wav->set_format(AudioStreamWAV::FORMAT_8_BITS);
        wav->set_mix_rate(11025);
        wav->set_stereo(false);

        PackedByteArray bytes;
        bytes.resize(static_cast<int64_t>(entries[i].size()));
        std::memcpy(bytes.ptrw(), entries[i].data(), entries[i].size());
        wav->set_data(bytes);

        g_cached_streams[i] = wav;
    }

    return g_cached_streams;
}

void clear_sound_cache() {
    g_cached_streams.clear();
    g_cached_root.clear();
    g_loaded_once = false;
}

} // namespace tftd
