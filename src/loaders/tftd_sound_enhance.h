#pragma once

#include <cstdint>
#include <vector>

namespace tftd {

struct EnhancedSound {
    std::vector<int16_t> samples; // mono, its place in the stereo picture comes from the 3D player
    int rate = 44100;
};

// Strips an IFF 8SVX header if present and returns the raw BODY slice (or the full input).
std::vector<uint8_t> strip_8svx_header(const std::vector<uint8_t> &pcm8);

// Enhances an 8-bit signed 11025 Hz PCM sound to 16-bit 44100 Hz in memory.
EnhancedSound enhance_sound(const std::vector<uint8_t> &pcm8, uint32_t seed);

} // namespace tftd
