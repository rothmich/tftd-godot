#include "bridge/tftd_music_bank.h"
#include "loaders/tftd_music.h"
#include "loaders/tftd_orchestra.h"

#include <atomic>
#include <cstring>
#include <godot_cpp/classes/file_access.hpp>
#include <godot_cpp/variant/packed_byte_array.hpp>
#include <godot_cpp/variant/utility_functions.hpp>
#include <map>
#include <thread>
#include <vector>

using namespace godot;

namespace tftd {

namespace {
std::string g_root;
std::vector<Tune> g_tunes;
std::map<int, Ref<AudioStreamWAV>> g_streams;
Orchestra g_orchestra; // only touched by the worker while one runs

std::thread g_worker;
std::atomic<bool> g_stop{false}, g_done{false};
int g_recording = -1;
MusicPcm g_pcm;

void stop_worker() {
    g_stop = true;
    if (g_worker.joinable()) g_worker.join();
    g_stop = false;
    g_done = false;
    g_recording = -1;
    g_pcm = {};
}

Ref<AudioStreamWAV> stream_of(const MusicPcm &pcm) {
    PackedByteArray bytes;
    bytes.resize(static_cast<int64_t>(pcm.frames.size() * sizeof(int16_t)));
    std::memcpy(bytes.ptrw(), pcm.frames.data(), pcm.frames.size() * sizeof(int16_t));
    Ref<AudioStreamWAV> wav;
    wav.instantiate();
    wav->set_format(AudioStreamWAV::FORMAT_16_BITS);
    wav->set_mix_rate(pcm.rate);
    wav->set_stereo(true);
    wav->set_data(bytes);
    wav->set_loop_mode(AudioStreamWAV::LOOP_FORWARD);
    wav->set_loop_begin(0);
    wav->set_loop_end(static_cast<int>(pcm.frames.size() / 2));
    return wav;
}
} // namespace

Ref<AudioStreamWAV> get_music(const std::string &tftd_root, int tune) {
    if (g_root != tftd_root) {
        clear_music_cache();
        g_root = tftd_root;
        g_tunes = load_music(tftd_root + "/SOUND/GM.CAT", load_driver_levels(tftd_root + "/SOUND/DRIVERS.CAT"));
        if (g_tunes.empty()) UtilityFunctions::push_warning("No music: SOUND/GM.CAT is missing or unreadable.");
    }
    if (tune < 0 || tune >= static_cast<int>(g_tunes.size()) || g_tunes[tune].events.empty()) return {};
    if (const auto it = g_streams.find(tune); it != g_streams.end()) return it->second;

    if (g_recording == tune) {
        if (!g_done) return {};
        g_worker.join();
        const Ref<AudioStreamWAV> stream = stream_of(g_pcm);
        stop_worker();
        g_streams[tune] = stream;
        return stream;
    }
    stop_worker();
    static bool loaded = false;
    if (!loaded) {
        loaded = true;
        const PackedByteArray file = FileAccess::get_file_as_bytes("res://sounds/orchestra.bin");
        if (!g_orchestra.load(std::vector<uint8_t>(file.ptr(), file.ptr() + file.size()))) {
            UtilityFunctions::push_warning("sounds/orchestra.bin is missing or damaged: the music is synthesized.");
        }
    }
    g_recording = tune;
    g_worker = std::thread([tune] {
        g_pcm = render_music(g_tunes[tune].events, g_tunes[tune].length, true, static_cast<uint32_t>(tune + 1), &g_stop, &g_orchestra);
        g_orchestra.release();
        g_done = true;
    });
    return {};
}

void clear_music_cache() {
    stop_worker();
    g_streams.clear();
    g_tunes.clear();
    g_root.clear();
}

} // namespace tftd
