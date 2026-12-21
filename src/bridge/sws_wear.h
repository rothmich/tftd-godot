#pragma once

#include <algorithm>

namespace tftd {
// Living hulls show light scuffing first. Leave the darkest soot for the wreck.
inline float sws_wear(int hp, int maximum) {
    const float loss = std::clamp(1.f - float(hp) / std::max(1, maximum), 0.f, 1.f);
    return loss * (.08f + .48f * loss);
}
}
