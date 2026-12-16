#pragma once

#include <cstdint>
#include <string>

namespace tftd {

struct UnitType {
    const char *key; // sprite file
    const char *name;
    int faction; // 0 = X-COM, 1 = alien
    int tu;
    int health;
    int reactions;
    int firing_accuracy;
    int front_armor;
    int stand_height; // voxels
    uint8_t loft_id;  // body outline for hits
    const char *item;   // carried model, empty for built-in weapons
    const char *weapon; // key of WEAPON_TYPES
    int melee_skill = 0;
    int strength = 0;
};

// Aliens have the soldier (or terrorist) values of OpenXcom's units.rul and armors.rul.
inline constexpr UnitType UNIT_TYPES[] = {
    {"TDXCOM_0", "Aquanaut",   0, 60, 40, 45, 65, 12, 22, 3, "gauss rifle", "gauss rifle"},
    {"TDXCOM_1", "Aquanaut",   0, 60, 40, 45, 65, 60, 22, 3, "gauss rifle", "gauss rifle"},  // Plastic Aqua-Armour
    {"TDXCOM_2", "Aquanaut",   0, 60, 40, 45, 65, 132, 22, 3, "gauss rifle", "gauss rifle"}, // Ion Armour
    {"AQUA",     "Aquatoid",   1, 54, 30, 63, 52, 4, 16, 2, "sonic-blasta rifle", "sonic-blasta rifle"},
    {"GILLMAN",  "Gillman",    1, 40, 45, 45, 45, 15, 20, 3, "sonic-blasta rifle", "sonic-blasta rifle"},
    {"LOBSTER",  "Lobsterman", 1, 56, 90, 60, 54, 20, 22, 4, "sonic-blasta rifle", "sonic-blasta rifle"},
    {"TASOTHS",  "Tasoth",     1, 56, 125, 80, 54, 20, 22, 3, "sonic-blasta rifle", "sonic-blasta rifle"},
    {"CALCIN",   "Calcinite",  1, 68, 55, 75, 74, 35, 20, 3, "", "calcinite", 85, 110},
    {"DEEPONE",  "DeepOne",    1, 50, 35, 55, 50, 8, 21, 3, "", "deep one"},
};

inline const UnitType *find_unit_type(const std::string &key) {
    for (const UnitType &t : UNIT_TYPES) {
        if (key == t.key) return &t;
    }
    return nullptr;
}

} // namespace tftd
