#pragma once

#include <random>

namespace tftd {

// A whole number from lo to hi, both included.
inline int roll(int lo, int hi) {
    static std::mt19937 gen{std::random_device{}()};
    return hi <= lo ? lo : std::uniform_int_distribution<int>(lo, hi)(gen);
}

} // namespace tftd
