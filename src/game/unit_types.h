#pragma once

#include <cstdint>
#include <string>

namespace tftd {

enum class Gait : uint8_t { Walk, Hover, AllFours, Tracks };

struct UnitType {
    const char *key; // sprite file
    const char *name;
    int faction; // 0 = X-COM, 1 = alien, 2 = civilian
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
    int size = 1;         // 2: stands on 2 x 2 tiles, its tile is the north-west one
    Gait gait = Gait::Walk;
    const char *victim_becomes = ""; // a soldier it wounds by hand rises again as this type
    const char *leaves = "";         // what comes out of the body when it dies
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
    {"TENTAC",   "Tentaculat", 1, 99, 96, 90, 50, 45, 22, 2, "", "claws and tentacles", 80, 100, 1, Gait::Hover, "ZOMBIE"},
    {"BIODRON",  "BioDrone",   1, 80, 140, 40, 90, 25, 17, 2, "", "built-in sonic", 0, 120, 1, Gait::Hover},
    {"ZOMBIE",   "Zombie",     1, 40, 84, 40, 0, 4, 18, 2, "", "claws and tentacles", 80, 120, 1, Gait::Walk, "", "TENTAC"},
    {"HALLUCIN", "Hallucinoid", 1, 62, 120, 90, 80, 35, 23, 92, "", "claws and tentacles", 90, 90, 2, Gait::Hover},
    {"TRISCEN",  "Triscene",   1, 72, 158, 69, 80, 120, 23, 92, "", "built-in sonic", 80, 120, 2, Gait::AllFours},
    {"XARQUID",  "Xarquid",    1, 40, 114, 50, 65, 50, 23, 92, "", "xarquid", 50, 70, 2, Gait::Hover},
    {"TANK01",   "Coelacanth", 0, 70, 90, 20, 60, 90, 16, 92, "", "gas cannon", 0, 60, 2, Gait::Tracks},
    {"CIVIL_1",  "Civilian",   2, 35, 30, 30, 30, 0, 22, 3, "", "unarmed", 0, 20},
    {"CIVIL_2",  "Sailor",     2, 35, 30, 30, 30, 0, 22, 3, "", "unarmed", 0, 20},
};

inline const UnitType *find_unit_type(const std::string &key) {
    for (const UnitType &t : UNIT_TYPES) {
        if (key == t.key) return &t;
    }
    return nullptr;
}

} // namespace tftd
