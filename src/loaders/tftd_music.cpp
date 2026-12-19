#include "loaders/tftd_music.h"

#include <algorithm>
#include <array>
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
    const DriverLevels &levels;
    std::array<uint8_t, 16> program{};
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
            if (kind == 12) program[channel] = a & 127;
            // As the driver sends it: a velocity of 0 is then a note off.
            const uint8_t level = channel == 9 ? levels.drums : levels.program[program[channel]];
            const uint8_t b = kind == 9 ? static_cast<uint8_t>(v * level >> 7) : v;
            if (kind != 10 && kind != 13) out.push_back({static_cast<double>(start + tick), kind, channel, a, b});
        }
        return tick;
    }
};

Tune read_tune(const uint8_t *p, size_t size, const DriverLevels &levels) {
    Tune tune;
    const uint8_t *end = p + size;
    if (size < 3 || p[0] == 0) return tune;
    std::vector<Tempo> tempi{{0, static_cast<double>(p[0])}};
    Reader reader{{}, tune.events, tempi, levels};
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

std::vector<uint8_t> read_file(const std::string &path) {
    std::ifstream in(path, std::ios::binary);
    return std::vector<uint8_t>((std::istreambuf_iterator<char>(in)), std::istreambuf_iterator<char>());
}

} // namespace

DriverLevels load_driver_levels(const std::string &drivers_cat) {
    DriverLevels levels; // as the tunes say
    levels.program.fill(128);
    levels.drums = 128;
    const std::vector<uint8_t> d = read_file(drivers_cat);
    if (d.size() < 8) return levels;
    // An offset and a size per entry; an entry is its name's length, the name and the program.
    const size_t count = read_u32(d.data()) / 8;
    if (count * 8 > d.size()) return levels;
    for (size_t i = 0; i < count; ++i) {
        const size_t at = read_u32(&d[i * 8]), size = read_u32(&d[i * 8 + 4]);
        if (at >= d.size() || at + 1 + d[at] > d.size()) continue;
        const std::string name(reinterpret_cast<const char *>(&d[at + 1]), d[at]);
        if (name.compare(0, 10, "gmusic.com") != 0) continue;
        const size_t body = at + 1 + d[at];
        if (size > d.size() - body) return levels;
        const uint8_t *p = &d[body];
        // cbw; mov bx, ax; mov al, [bx + table]: the table, loaded at 100h. imul ax, ax, n; sar ax, 7: the drums' level.
        size_t table = 0;
        int drums = -1;
        for (size_t q = 0; q + 11 <= size; ++q) {
            if (!table && p[q] == 0x98 && p[q + 1] == 0x8B && p[q + 2] == 0xD8 && p[q + 3] == 0x8A && p[q + 4] == 0x87) {
                table = p[q + 5] | p[q + 6] << 8;
            }
            if (drums < 0 && p[q] == 0x6B && p[q + 1] == 0xC0 && p[q + 3] == 0xC1 && p[q + 4] == 0xF8 && p[q + 5] == 0x07) drums = p[q + 2];
        }
        if (table < 0x100 || table - 0x100 + 128 > size || drums <= 0 || drums > 128) return levels;
        DriverLevels found;
        found.drums = static_cast<uint8_t>(drums);
        for (int n = 0; n < 128; ++n) {
            found.program[n] = p[table - 0x100 + n];
            if (found.program[n] == 0 || found.program[n] > 128) return levels;
        }
        return found;
    }
    return levels;
}

std::vector<Tune> load_music(const std::string &path, const DriverLevels &levels) {
    std::vector<Tune> tunes;
    const std::vector<uint8_t> d = read_file(path);
    if (d.size() < 8) return tunes;
    const size_t count = read_u32(d.data()) / 8;
    if (count * 8 > d.size()) return tunes;
    for (size_t i = 0; i < count; ++i) {
        const size_t at = read_u32(&d[i * 8]), size = read_u32(&d[i * 8 + 4]); // without the name
        Tune tune;
        if (at < d.size()) {
            const size_t name = d[at], body = at + 1 + name;
            if (body <= d.size() && size <= d.size() - body) {
                tune = read_tune(&d[body], size, levels);
                tune.name.assign(reinterpret_cast<const char *>(&d[at + 1]), name);
                tune.name.resize(std::strlen(tune.name.c_str()));
            }
        }
        tunes.push_back(std::move(tune));
    }
    return tunes;
}

} // namespace tftd
