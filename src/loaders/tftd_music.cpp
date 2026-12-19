#include "loaders/tftd_music.h"

#include <algorithm>
#include <cstring>
#include <fstream>
#include <iterator>

namespace tftd {

namespace {

constexpr double TICKS_PER_BEAT = 24.0;

struct Bytes {
    const uint8_t *at = nullptr;
    size_t size = 0;
};

uint32_t read_u32(const uint8_t *p) {
    return p[0] | (p[1] << 8) | (p[2] << 16) | (static_cast<uint32_t>(p[3]) << 24);
}

struct Tempo {
    uint32_t tick;
    double beats_per_minute;
};

struct Reader {
    std::vector<Bytes> phrases;
    std::vector<MusicEvent> &out; // timed in ticks until the tempo is known
    std::vector<Tempo> &tempi;
    size_t budget = 200000; // a broken file must not call phrases for ever

    // MIDI events with running status, and the file's own: FE n plays phrase n, FD ends one, controller 0 sets the tempo
    // (half the beats per minute; for all tracks), program 7E ends the track. Returns its length in ticks.
    uint32_t play(const Bytes &b, uint8_t channel, uint32_t start, int depth) {
        uint32_t tick = 0;
        uint8_t status = 0;
        size_t q = 0;
        while (q < b.size && budget > 0) {
            --budget;
            uint32_t wait = 0;
            uint8_t c = 0;
            do {
                c = b.at[q++];
                wait = wait << 7 | (c & 127);
            } while (c >= 128 && q < b.size);
            tick += wait;
            if (q >= b.size) break;
            if (b.at[q] >= 128) status = b.at[q++];
            if (status == 0xFE) {
                if (q >= b.size) break;
                const uint8_t n = b.at[q++];
                if (n < phrases.size() && depth < 8) tick += play(phrases[n], channel, start + tick, depth + 1);
                status = 0;
                continue;
            }
            const uint8_t kind = status >> 4;
            if (kind < 8 || kind == 15) break; // FD, FF 2F: the end
            const size_t values = kind == 12 || kind == 13 ? 1 : 2;
            if (q + values > b.size) break;
            const uint8_t a = b.at[q], v = values == 2 ? b.at[q + 1] : uint8_t(0);
            q += values;
            if (kind == 12 && a == 0x7E) break;
            if (kind == 11 && a == 0) {
                if (v) tempi.push_back({start + tick, 2.0 * v});
                continue;
            }
            if (kind != 10 && kind != 13) out.push_back({static_cast<double>(start + tick), kind, channel, a, v});
        }
        return tick;
    }
};

Tune read_tune(const uint8_t *p, size_t size) {
    Tune tune;
    const uint8_t *end = p + size;
    if (size < 3 || p[0] == 0) return tune;
    std::vector<Tempo> tempi{{0, static_cast<double>(p[0])}};
    Reader reader{{}, tune.events, tempi};
    const int phrases = p[1];
    p += 2;
    // Sizes count their own four bytes.
    auto block = [&](Bytes &b) {
        if (end - p < 4) return false;
        const uint32_t n = read_u32(p);
        if (n < 4 || n > static_cast<size_t>(end - p)) return false;
        b = {p + 4, n - 4};
        p += n;
        return true;
    };
    for (int i = 0; i < phrases; ++i) {
        Bytes b;
        if (!block(b)) return {};
        reader.phrases.push_back(b);
    }
    if (p >= end) return {};
    uint32_t ticks = 0;
    for (int tracks = *p++; tracks > 0; --tracks) {
        if (p >= end) return {};
        const uint8_t channel = *p++ & 15;
        Bytes b;
        if (!block(b)) return {};
        ticks = std::max(ticks, reader.play(b, channel, 0, 0));
    }
    // Ticks to seconds through the tempo changes, which hold for every track.
    std::stable_sort(tempi.begin(), tempi.end(), [](const Tempo &a, const Tempo &b) { return a.tick < b.tick; });
    std::vector<double> at(tempi.size(), 0.0); // seconds at each change
    for (size_t i = 1; i < tempi.size(); ++i) {
        at[i] = at[i - 1] + (tempi[i].tick - tempi[i - 1].tick) * 60.0 / (tempi[i - 1].beats_per_minute * TICKS_PER_BEAT);
    }
    auto seconds = [&](double tick) {
        size_t i = tempi.size() - 1;
        while (i > 0 && tempi[i].tick > tick) --i;
        return at[i] + (tick - tempi[i].tick) * 60.0 / (tempi[i].beats_per_minute * TICKS_PER_BEAT);
    };
    for (MusicEvent &e : tune.events) e.time = seconds(e.time);
    tune.length = seconds(ticks);
    std::stable_sort(tune.events.begin(), tune.events.end(), [](const MusicEvent &a, const MusicEvent &b) { return a.time < b.time; });
    return tune;
}

} // namespace

std::vector<Tune> load_music(const std::string &path) {
    std::vector<Tune> tunes;
    std::ifstream in(path, std::ios::binary);
    const std::vector<uint8_t> d((std::istreambuf_iterator<char>(in)), std::istreambuf_iterator<char>());
    if (d.size() < 8) return tunes;
    const size_t count = read_u32(d.data()) / 8;
    if (count * 8 > d.size()) return tunes;
    for (size_t i = 0; i < count; ++i) {
        const size_t at = read_u32(&d[i * 8]), size = read_u32(&d[i * 8 + 4]); // without the name
        Tune tune;
        if (at < d.size()) {
            const size_t name = d[at], body = at + 1 + name;
            if (body <= d.size() && size <= d.size() - body) {
                tune = read_tune(&d[body], size);
                tune.name.assign(reinterpret_cast<const char *>(&d[at + 1]), name);
                tune.name.resize(std::strlen(tune.name.c_str()));
            }
        }
        tunes.push_back(std::move(tune));
    }
    return tunes;
}

} // namespace tftd
