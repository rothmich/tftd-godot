#include "bridge/tftd_sound_bank.h"
#include "loaders/tftd_sound.h"
#include "loaders/tftd_sound_enhance.h"

#include <atomic>
#include <cstring>
#include <godot_cpp/variant/packed_byte_array.hpp>
#include <godot_cpp/variant/utility_functions.hpp>
#include <memory>
#include <mutex>
#include <thread>
#include <vector>

using namespace godot;

namespace tftd {

namespace {
std::string g_cached_root;
bool g_loaded_once = false;
std::vector<std::vector<uint8_t>> g_raw_entries;
std::vector<Ref<AudioStreamWAV>> g_raw_streams;
std::vector<Ref<AudioStreamWAV>> g_enh_streams;

// All sounds are cleaned up by a thread while the battle starts (two to three seconds);
// one that is wanted earlier is made at once.
struct Cleaned {
    std::once_flag once;
    EnhancedSound sound;
};
std::unique_ptr<Cleaned[]> g_cleaned;
std::thread g_worker;
std::atomic<bool> g_stop{false};

const EnhancedSound &cleaned(size_t entry) {
    Cleaned &c = g_cleaned[entry];
    std::call_once(c.once, [&] { c.sound = enhance_sound(g_raw_entries[entry], static_cast<uint32_t>(entry + 1) * 2654435761u); });
    return c.sound;
}

void stop_worker() {
    g_stop = true;
    if (g_worker.joinable()) g_worker.join();
    g_stop = false;
}

void ensure_loaded(const std::string &tftd_root) {
    if (g_loaded_once && g_cached_root == tftd_root) {
        return;
    }
    stop_worker();
    g_raw_entries.clear();
    g_raw_streams.clear();
    g_enh_streams.clear();
    g_cached_root = tftd_root;
    g_loaded_once = true;

    const std::string cat_path = tftd_root + "/SOUND/SAMPLE.CAT";
    g_raw_entries = load_sample_cat(cat_path);
    if (g_raw_entries.empty()) {
        UtilityFunctions::push_warning("TFTD sound bank missing or empty: ", cat_path.c_str());
        return;
    }

    g_raw_streams.resize(g_raw_entries.size());
    g_enh_streams.resize(g_raw_entries.size());
    g_cleaned = std::make_unique<Cleaned[]>(g_raw_entries.size());
    g_worker = std::thread([] {
        for (size_t i = 0; i < g_raw_entries.size() && !g_stop; ++i) cleaned(i);
    });
}
} // namespace

int battle_sound_count(const std::string &tftd_root) {
    ensure_loaded(tftd_root);
    return static_cast<int>(g_raw_entries.size());
}

Ref<AudioStreamWAV> get_battle_sound(const std::string &tftd_root, int entry, bool enhanced) {
    ensure_loaded(tftd_root);
    if (entry < 0 || entry >= static_cast<int>(g_raw_entries.size())) {
        return Ref<AudioStreamWAV>();
    }
    if (g_raw_entries[entry].empty()) {
        return Ref<AudioStreamWAV>();
    }

    if (!enhanced) {
        if (!g_raw_streams[entry].is_valid()) {
            const auto &raw = g_raw_entries[entry];
            Ref<AudioStreamWAV> wav;
            wav.instantiate();
            wav->set_format(AudioStreamWAV::FORMAT_8_BITS);
            wav->set_mix_rate(11025);
            wav->set_stereo(false);

            PackedByteArray bytes;
            bytes.resize(static_cast<int64_t>(raw.size()));
            std::memcpy(bytes.ptrw(), raw.data(), raw.size());
            wav->set_data(bytes);
            g_raw_streams[entry] = wav;
        }
        return g_raw_streams[entry];
    }

    if (!g_enh_streams[entry].is_valid()) {
        const EnhancedSound &enh = cleaned(entry);
        if (enh.samples.empty()) return Ref<AudioStreamWAV>();
        PackedByteArray bytes;
        bytes.resize(static_cast<int64_t>(enh.samples.size() * sizeof(int16_t)));
        std::memcpy(bytes.ptrw(), enh.samples.data(), enh.samples.size() * sizeof(int16_t));

        Ref<AudioStreamWAV> wav;
        wav.instantiate();
        wav->set_format(AudioStreamWAV::FORMAT_16_BITS);
        wav->set_mix_rate(enh.rate);
        wav->set_stereo(false);
        wav->set_data(bytes);
        g_enh_streams[entry] = wav;
    }
    return g_enh_streams[entry];
}

void clear_sound_cache() {
    stop_worker();
    g_cleaned.reset();
    g_raw_entries.clear();
    g_raw_streams.clear();
    g_enh_streams.clear();
    g_cached_root.clear();
    g_loaded_once = false;
}

} // namespace tftd
