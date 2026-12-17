#pragma once

#include "loaders/tftd_music_synth.h"

#include <cstddef>
#include <cstdint>
#include <memory>
#include <vector>

namespace tftd {

// The recorded instruments of project/sounds/orchestra.bin (tools/make_orchestra.py).
class Orchestra {
public:
    struct Zone { // one recorded note
        uint8_t instrument, held, layer, take, channels;
        uint8_t first_step[2];
        float tone; // MIDI pitch it was played at
        float gain; // evens out how loud the takes were recorded
        uint32_t frames, loop_start, loop_end, offset;
        std::vector<int16_t> audio[2]; // unpacked when first needed
    };

    bool load(std::vector<uint8_t> file); // false: not such a file
    bool has(InstrumentId id) const;
    int rate() const { return _rate; }
    // All of one instrument, unpacked. Not for two threads at once.
    std::vector<const Zone *> zones(InstrumentId id);
    void release(); // drops what was unpacked; no instrument may be left

private:
    std::vector<uint8_t> _file;
    size_t _data = 0;
    int _rate = 0;
    std::vector<Zone> _zones;
};

std::unique_ptr<IInstrument> make_recorded_instrument(Orchestra &orchestra, InstrumentId id, int sample_rate);

} // namespace tftd
