#pragma once

#include "loaders/tftd_music_synth.h"

#include <string>
#include <vector>

namespace tftd {

struct Tune {
    std::string name;                // as the file calls it
    double length = 0.0;             // seconds
    std::vector<MusicEvent> events;  // sorted by time
};

// SOUND/GM.CAT. Empty if it is missing; a tune that cannot be read is empty, but keeps its number.
std::vector<Tune> load_music(const std::string &path);

} // namespace tftd
