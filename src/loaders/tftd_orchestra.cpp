#include "loaders/tftd_orchestra.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstring>

namespace tftd {

namespace {

constexpr int STEPS[89] = {7, 8, 9, 10, 11, 12, 13, 14, 16, 17, 19, 21, 23, 25, 28, 31, 34, 37, 41, 45, 50, 55, 60, 66, 73, 80, 88, 97, 107, 118,
    130, 143, 157, 173, 190, 209, 230, 253, 279, 307, 337, 371, 408, 449, 494, 544, 598, 658, 724, 796, 876, 963, 1060, 1166, 1282, 1411, 1552,
    1707, 1878, 2066, 2272, 2499, 2749, 3024, 3327, 3660, 4026, 4428, 4871, 5358, 5894, 6484, 7132, 7845, 8630, 9493, 10442, 11487, 12635, 13899,
    15289, 16818, 18500, 20350, 22385, 24623, 27086, 29794, 32767};
constexpr int TURN[8] = {-1, -1, -1, -1, 2, 4, 6, 8};

// IMA ADPCM, low half of each byte first.
std::vector<int16_t> unpack(const uint8_t *p, uint32_t frames, int index) {
    std::vector<int16_t> out(frames);
    int value = 0;
    for (uint32_t i = 0; i < frames; ++i) {
        const int code = (p[i / 2] >> (i % 2 * 4)) & 15, step = STEPS[index];
        int delta = step >> 3;
        if (code & 4) delta += step;
        if (code & 2) delta += step >> 1;
        if (code & 1) delta += step >> 2;
        value = std::clamp(value + (code & 8 ? -delta : delta), -32768, 32767);
        index = std::clamp(index + TURN[code & 7], 0, 88);
        out[i] = static_cast<int16_t>(value);
    }
    return out;
}

constexpr float BOWED_FROM = 0.3f; // seconds: shorter notes are played short (spiccato, staccato)
constexpr int LOUD_FROM = 88;      // velocity of the louder recordings

// The balance between the instruments, all recorded equally loud.
float level_of(InstrumentId id) {
    switch (id) {
        case InstrumentId::Harp: return 1.25f;
        case InstrumentId::Pizzicato: return 1.1f;
        case InstrumentId::Timpani: return 1.1f;
        case InstrumentId::Percussion: return 0.28f; // noise carries further than its level says
        case InstrumentId::StringEnsemble: return 0.75f; // a full section, held: 3.5 dB above the brass at the same velocity at 1
        case InstrumentId::Oboe:
        case InstrumentId::Clarinet:
        case InstrumentId::Violin: return 0.8f;
        default: return 1.0f;
    }
}

class RecordedInstrument final : public IInstrument {
public:
    RecordedInstrument(Orchestra &orchestra, InstrumentId id, int rate)
        : _id(id), _zones(orchestra.zones(id)), _rate(static_cast<float>(rate)), _source_rate(static_cast<float>(orchestra.rate())), _level(level_of(id)) {}

    void set_note_length(float seconds) override { _length = seconds; }

    void note_on(uint8_t note, uint8_t velocity) override {
        const Orchestra::Zone *zone = choose(note, velocity);
        if (!zone) return;
        Voice *v = &_voices[0];
        for (Voice &w : _voices) {
            if (w.zone && w.note == note && !rings()) w.fade = fade_of(0.05f); // played again
            if (!w.zone) v = &w;
            else if (v->zone && w.gain < v->gain) v = &w;
        }
        const float loud = velocity / 127.0f;
        *v = {};
        v->zone = zone;
        v->note = note;
        v->pitch = _id == InstrumentId::Percussion ? 0.0f : note - zone->tone;
        v->gain = zone->gain * _level * loud * loud;
        // Softer playing is also duller; half of that is in the softer recordings already.
        const float cutoff = 1800.0f + 13000.0f * loud * loud;
        v->open = 1.0f - std::exp(-6.2831853f * cutoff / _rate);
    }

    void note_off(uint8_t note) override {
        for (Voice &v : _voices) {
            if (!v.zone || v.note != note || v.fade < 1.0f || rings()) continue;
            v.fade = fade_of(v.zone->held ? 0.22f : 0.5f);
        }
    }

    void set_pitch_bend(float semitones) override { _bend_to = semitones; }
    void set_modulation(float amount) override { _modulation = amount; }

    void render(float *left, float *right, int frames) override {
        // The bend glides over about 20 ms; vibrato beyond the player's own only where the tune asks for it.
        _bend += (_bend_to - _bend) * (1.0f - std::exp(-frames / (0.02f * _rate)));
        _wobble = std::fmod(_wobble + 6.2831853f * 5.2f * frames / _rate, 6.2831853f);
        const float bend = _bend + std::sin(_wobble) * _modulation * 0.12f;
        for (Voice &v : _voices) {
            if (!v.zone) continue;
            const Orchestra::Zone &z = *v.zone;
            const double step = std::exp2((v.pitch + bend) / 12.0f) * _source_rate / _rate;
            for (int i = 0; i < frames; ++i) {
                if (z.loop_end && v.at >= z.loop_end) v.at -= z.loop_end - z.loop_start;
                if (!z.loop_end && v.at >= z.frames - 2) {
                    v.zone = nullptr;
                    break;
                }
                const float l = read(z, 0, v.at), r = z.channels > 1 ? read(z, 1, v.at) : l;
                v.low[0] += (l - v.low[0]) * v.open;
                v.low[1] += (r - v.low[1]) * v.open;
                left[i] += v.low[0] * v.gain;
                right[i] += v.low[1] * v.gain;
                v.gain *= v.fade;
                v.at += step;
            }
            if (v.gain < 1e-5f) v.zone = nullptr;
        }
    }

    bool is_active() const override {
        return std::any_of(_voices.begin(), _voices.end(), [](const Voice &v) { return v.zone != nullptr; });
    }
    void reset() override { _voices.fill({}); }

private:
    struct Voice {
        const Orchestra::Zone *zone = nullptr;
        uint8_t note = 0;
        float pitch = 0.0f, gain = 0.0f, fade = 1.0f, open = 1.0f;
        float low[2] = {};
        double at = 0.0;
    };

    InstrumentId _id;
    std::vector<const Orchestra::Zone *> _zones;
    float _rate, _source_rate, _level;
    float _length = 1.0f, _bend = 0.0f, _bend_to = 0.0f, _modulation = 0.0f, _wobble = 0.0f;
    unsigned _takes = 0;
    std::array<Voice, 32> _voices{};

    // Struck and plucked: rings out by itself.
    bool rings() const {
        return _id == InstrumentId::Harp || _id == InstrumentId::Timpani || _id == InstrumentId::Pizzicato || _id == InstrumentId::Percussion;
    }
    float fade_of(float seconds) const { return std::exp(-4.6f / (seconds * _rate)); } // to a hundredth

    // The recording nearest in pitch, of the right kind and loudness; takes alternate so that repeats do not sound machine-made.
    const Orchestra::Zone *choose(uint8_t note, uint8_t velocity) {
        const bool held = _length >= BOWED_FROM;
        const int layer = velocity >= LOUD_FROM ? 1 : 0;
        const Orchestra::Zone *best = nullptr;
        float best_score = 1e9f;
        const unsigned take = _takes++;
        for (const Orchestra::Zone *z : _zones) {
            const float off = std::abs(note - z->tone);
            if (_id == InstrumentId::Percussion && off > 0.5f) continue;
            const float score = off + (z->held != (held ? 1 : 0) ? 100.0f : 0.0f) + (z->layer != layer ? 0.4f : 0.0f) + (z->take != take % 2 ? 0.2f : 0.0f);
            if (score < best_score) {
                best_score = score;
                best = z;
            }
        }
        return best;
    }

    // Cubic between four samples.
    static float read(const Orchestra::Zone &z, int channel, double at) {
        const std::vector<int16_t> &a = z.audio[channel];
        const size_t i = static_cast<size_t>(at);
        const float t = static_cast<float>(at - i);
        const float p = a[i ? i - 1 : 0], q = a[i], r = a[std::min(i + 1, a.size() - 1)], s = a[std::min(i + 2, a.size() - 1)];
        return (q + 0.5f * t * (r - p + t * (2.0f * p - 5.0f * q + 4.0f * r - s + t * (3.0f * (q - r) + s - p)))) * (1.0f / 32768.0f);
    }
};

} // namespace

bool Orchestra::load(std::vector<uint8_t> file) {
    constexpr size_t HEAD = 12, ENTRY = 32;
    _zones.clear();
    if (file.size() < HEAD || std::memcmp(file.data(), "ORC1", 4) != 0) return false;
    uint32_t head[2];
    std::memcpy(head, &file[4], 8);
    _rate = static_cast<int>(head[0]);
    if (head[1] > (file.size() - HEAD) / ENTRY) return false;
    _data = HEAD + head[1] * ENTRY;
    for (uint32_t i = 0; i < head[1]; ++i) {
        const uint8_t *p = &file[HEAD + i * ENTRY];
        Zone z{};
        z.instrument = p[0];
        z.held = p[1] == 0;
        z.layer = p[2];
        z.take = p[3];
        z.channels = p[4];
        z.first_step[0] = std::min<uint8_t>(p[5], 88);
        z.first_step[1] = std::min<uint8_t>(p[6], 88);
        std::memcpy(&z.tone, p + 8, 8);
        std::memcpy(&z.frames, p + 16, 16);
        const uint64_t bytes = static_cast<uint64_t>((z.frames + 1) / 2) * z.channels;
        if (z.channels < 1 || z.channels > 2 || z.frames < 4 || z.loop_end > z.frames || (z.loop_end && z.loop_start >= z.loop_end) ||
            z.offset + bytes > file.size() - _data) {
            _zones.clear();
            return false;
        }
        _zones.push_back(std::move(z));
    }
    _file = std::move(file);
    return true;
}

bool Orchestra::has(InstrumentId id) const {
    return std::any_of(_zones.begin(), _zones.end(), [&](const Zone &z) { return z.instrument == static_cast<uint8_t>(id); });
}

std::vector<const Orchestra::Zone *> Orchestra::zones(InstrumentId id) {
    std::vector<const Zone *> out;
    for (Zone &z : _zones) {
        if (z.instrument != static_cast<uint8_t>(id)) continue;
        for (int c = 0; c < z.channels && z.audio[c].empty(); ++c) {
            z.audio[c] = unpack(&_file[_data + z.offset + c * ((z.frames + 1) / 2)], z.frames, z.first_step[c]);
        }
        out.push_back(&z);
    }
    return out;
}

void Orchestra::release() {
    for (Zone &z : _zones) {
        for (auto &a : z.audio) std::vector<int16_t>().swap(a);
    }
}

std::unique_ptr<IInstrument> make_recorded_instrument(Orchestra &orchestra, InstrumentId id, int sample_rate) {
    return std::make_unique<RecordedInstrument>(orchestra, id, sample_rate);
}

} // namespace tftd
