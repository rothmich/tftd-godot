#pragma once

#include <atomic>
#include <cstdint>
#include <memory>
#include <vector>

namespace tftd {

// Input MIDI-like event; sorted by time (seconds).
// kind: 8 = note off, 9 = note on (b == 0 also means off),
//       11 = controller (a = cc, b = value), 12 = program change (a = program),
//       14 = pitch bend (a = low 7 bits, b = high 7 bits, +/-2 semitones).
// channel 0..15; channel 9 = GM percussion.
struct MusicEvent {
    double time;
    uint8_t kind;
    uint8_t channel;
    uint8_t a;
    uint8_t b;
};

struct MusicPcm {
    int rate = 44100;
    std::vector<int16_t> frames; // interleaved stereo L, R
};

// Logical orchestral instrument roles. Swap any entry inside make_synth_instrument()
// to replace a synthesized instrument with a recorded sample engine without touching
// event scheduling, mixing, reverb, or mastering.
enum class InstrumentId : uint8_t {
    Piano = 0,
    Harp,
    Timpani,
    StringEnsemble,
    Horn,
    Trombone,
    Contrabass,
    Cello,
    SynthVoice,
    Pizzicato,
    Clarinet,
    Trumpet,
    BowedGlass,
    Oboe,
    Violin,
    Percussion,
    Count
};

// Minimal instrument contract shared by synthesized and sample-backed engines.
// Implementations must avoid heap allocation inside render().
class IInstrument {
public:
    virtual ~IInstrument() = default;
    virtual void set_note_length(float /*seconds*/) {} // of the next note_on: the player knows what is coming
    virtual void note_on(uint8_t note, uint8_t velocity) = 0;
    virtual void note_off(uint8_t note) = 0;
    virtual void set_pitch_bend(float semitones) = 0;
    virtual void set_modulation(float amount01) = 0;
    virtual void render(float *left, float *right, int frames) = 0;
    virtual bool is_active() const = 0;
    virtual void reset() = 0;
};

// Maps a 0-based GM program number and MIDI channel to the nearest InstrumentId.
InstrumentId gm_program_to_instrument(uint8_t program, uint8_t channel);

// Default orchestral left-to-right stereo pan (-1 left .. +1 right) used when CC10 is absent.
float default_instrument_pan(InstrumentId id);

// Factory for the built-in physical/synthesized orchestra.
std::unique_ptr<IInstrument> make_synth_instrument(InstrumentId id, int sample_rate, uint32_t seed);

class Orchestra;

// Instruments the orchestra has recordings of are played from them, the others synthesized.
// Renders sorted MusicEvent data to interleaved stereo 16-bit PCM at 44100 Hz.
// If loop is true, output is exactly length seconds with ring-out folded onto the beginning.
// If loop is false, output is length + 5 seconds with natural ring-out.
// Returns an empty MusicPcm if cancelled via *stop or if length <= 0.
MusicPcm render_music(
    const std::vector<MusicEvent> &events,
    double length,
    bool loop,
    uint32_t seed,
    const std::atomic<bool> *stop,
    Orchestra *orchestra = nullptr
);

} // namespace tftd
