#pragma once

#include "loaders/tftd_music_synth.h"

#include <array>
#include <cstdint>
#include <string>
#include <vector>

namespace tftd {

struct Tune {
    std::string name;                // as the file calls it
    double length = 0.0;             // seconds
    std::vector<MusicEvent> events;  // sorted by time
};

// The game's General MIDI driver (gmusic.com in SOUND/DRIVERS.CAT) plays each note at its velocity times a level of the
// channel's instrument out of 128, the drums' one of their own: how it balances the GM instruments against each other.
// Read from the player's copy; all 128 (the velocities as written) if it is missing or not as expected.
struct DriverLevels {
    std::array<uint8_t, 128> program;
    uint8_t drums;
};
DriverLevels load_driver_levels(const std::string &drivers_cat);

// SOUND/GM.CAT, with the velocities as the GM driver sends them. Empty if it is missing; a tune that cannot be read is
// empty, but keeps its number.
std::vector<Tune> load_music(const std::string &path, const DriverLevels &levels);

} // namespace tftd
