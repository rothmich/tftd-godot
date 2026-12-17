#pragma once

#include <cstdint>
#include <string>
#include <vector>

namespace tftd {

// Loads all raw signed 8-bit mono 11025 Hz PCM entries from SOUND/SAMPLE.CAT.
// Returns an empty vector if the file is missing or malformed.
std::vector<std::vector<uint8_t>> load_sample_cat(const std::string &path);

// Maps a TFTD tactical sound number to its SAMPLE.CAT entry index for the given depth.
// Returns -1 when the sound number has no mapping.
inline int sample_entry(int sound, int depth) {
    if (sound >= 0 && sound <= 47) {
        return (depth > 0) ? sound : (49 + sound);
    }
    if (sound >= 48 && sound <= 66) {
        return 99 + (sound - 48);
    }
    if (sound == 67) {
        return (depth > 0) ? 48 : 122;
    }
    return -1;
}

} // namespace tftd
