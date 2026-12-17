#pragma once

#include <string_view>

namespace tftd {

struct WeaponType {
    const char *key;
    int power;          // damage is 0..200% of this, minus armour
    int snap_accuracy;  // percent of the unit's skill
    int snap_tu_pct;    // percent of the unit's full TUs
    int aimed_accuracy;
    int aimed_tu_pct;
    bool melee;         // hits a neighbour; strength takes the place of power
    bool arcing;
};

// Values from OpenXcom's items.rul.
inline constexpr WeaponType WEAPON_TYPES[] = {
    {"gauss rifle",        60,  65,  30, 100, 60, false, false},
    {"sonic-blasta rifle", 95,  75,  40, 110, 60, false, false},
    {"deep one",           100, 75,  30, 110, 60, false, true},
    {"calcinite",          0,   100, 15, 100, 15, true,  false},
    {"claws and tentacles", 0,  100, 15, 100, 15, true,  false},
    {"built-in sonic",     110, 86,  30, 100, 60, false, false}, // Triscene, Bio-Drone
    {"xarquid",            130, 75,  30, 100, 60, false, false},
    {"gas cannon",         60,  60,  30, 90,  80, false, false}, // solid harpoon bolts
    {"unarmed",            0,   0,   100, 0, 100, false, false},
};

inline constexpr const WeaponType *find_weapon_type(std::string_view key) {
    for (const WeaponType &w : WEAPON_TYPES) {
        if (key == w.key) return &w;
    }
    return nullptr;
}

} // namespace tftd
