#pragma once

#include <cstdint>
#include <string>
#include <string_view>

namespace tftd {

enum class Gait : uint8_t { Walk, Hover, AllFours, Tracks, HoverTank };

inline constexpr bool gait_flies(Gait g) { return g == Gait::Hover || g == Gait::HoverTank; }
inline constexpr bool gait_has_turret(Gait g) { return g == Gait::Tracks || g == Gait::HoverTank; }

struct UnitType {
    const char *key; // sprite file; CIVIL_1T and CIVIL_2F are the second halves of CIVIL_1 and CIVIL_2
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

// Aquanauts outside a campaign (Battle Only) melee 30 and strength 30, the middle of a recruit's 20-40; a campaign
// or skirmish soldier brings his own.
// Aliens have the soldier (or terrorist) values of OpenXcom's units.rul and armors.rul.
inline constexpr UnitType UNIT_TYPES[] = {
    {"TDXCOM_0", "Aquanaut",   0, 60, 40, 45, 65, 12, 22, 3, "gauss rifle", "gauss rifle", 30, 30},
    {"TDXCOM_1", "Aquanaut",   0, 60, 40, 45, 65, 60, 22, 3, "gauss rifle", "gauss rifle", 30, 30},  // Plastic Aqua-Armour
    {"TDXCOM_2", "Aquanaut",   0, 60, 40, 45, 65, 132, 22, 3, "gauss rifle", "gauss rifle", 30, 30}, // Ion Armour
    // The women of the squad: the same values, other models.
    {"TDXCOM_0F", "Aquanaut", 0, 60, 40, 45, 65, 12, 22, 3, "gauss rifle", "gauss rifle", 30, 30},
    {"TDXCOM_1F", "Aquanaut", 0, 60, 40, 45, 65, 60, 22, 3, "gauss rifle", "gauss rifle", 30, 30},
    {"TDXCOM_2F", "Aquanaut", 0, 60, 40, 45, 65, 132, 22, 3, "gauss rifle", "gauss rifle", 30, 30},
    {"AQUA",     "Aquatoid",   1, 54, 30, 63, 52, 4, 16, 2, "sonic-blasta rifle", "sonic-blasta rifle"},
    {"GILLMAN",  "Gillman",    1, 40, 45, 45, 45, 15, 20, 3, "sonic-blasta rifle", "sonic-blasta rifle"},
    {"LOBSTER",  "Lobsterman", 1, 56, 90, 60, 54, 20, 22, 4, "sonic-blasta rifle", "sonic-blasta rifle"},
    {"TASOTHS",  "Tasoth",     1, 56, 125, 80, 54, 20, 22, 3, "sonic-blasta rifle", "sonic-blasta rifle"},
    {"CALCIN",   "Calcinite",  1, 68, 55, 75, 74, 35, 20, 3, "", "calcinite", 85, 110},
    {"DEEPONE",  "DeepOne",    1, 50, 35, 55, 50, 8, 21, 3, "", "deep one"},
    {"TENTAC",   "Tentaculat", 1, 99, 96, 90, 50, 45, 22, 2, "", "claws and tentacles", 80, 100, 1, Gait::Hover, "ZOMBIE"},
    {"BIODRON",  "BioDrone",   1, 80, 140, 40, 90, 25, 17, 2, "", "built-in sonic", 0, 120, 1, Gait::Hover},
    {"ZOMBIE",   "Zombie",     1, 40, 84, 40, 0, 4, 18, 2, "", "claws and tentacles", 80, 120, 1, Gait::Walk, "", "TENTAC"},
    {"HALLUCIN", "Hallucinoid", 1, 62, 120, 90, 80, 35, 23, 92, "", "stinging tentacles", 90, 90, 2, Gait::Hover},
    {"TRISCEN",  "Triscene",   1, 72, 158, 69, 80, 120, 23, 92, "", "built-in sonic", 80, 120, 2, Gait::AllFours},
    {"XARQUID",  "Xarquid",    1, 40, 114, 50, 65, 50, 23, 92, "", "xarquid", 50, 70, 2, Gait::Hover},
    {"TANK01",   "Coelacanth", 0, 70, 90, 20, 60, 90, 16, 92, "", "gas cannon", 0, 60, 2, Gait::Tracks},
    {"TANK01J",  "Coelacanth/Aqua Jet", 0, 70, 90, 20, 60, 90, 16, 92, "", "aqua jet", 0, 60, 2, Gait::Tracks},
    // TANK01.PCK holds the Displacer as well: hull, sonic turret (S) and torpedo turret (P).
    {"TANK01S",  "Displacer Sonic", 0, 100, 90, 30, 60, 130, 16, 92, "", "displacer sonic", 0, 60, 2, Gait::HoverTank},
    {"TANK01P",  "Displacer PWT", 0, 100, 90, 30, 60, 130, 16, 92, "", "displacer torpedo", 0, 60, 2, Gait::HoverTank},
    {"CIVIL_1",  "Civilian",   2, 35, 30, 30, 30, 0, 22, 3, "", "unarmed", 0, 20},
    {"CIVIL_2",  "Sailor",     2, 35, 30, 30, 30, 0, 22, 3, "", "unarmed", 0, 20},
    {"CIVIL_2F", "Passenger",  2, 35, 30, 30, 30, 0, 22, 3, "", "unarmed", 0, 20},
    {"CIVIL_1T", "Tourist",    2, 35, 30, 30, 30, 0, 22, 3, "", "unarmed", 0, 20},
    // The base's staff, never in a battle (TftdUnitNode::make): a man and a woman in lab coats.
    {"SCIENTIST",  "Scientist", 2, 35, 30, 30, 30, 0, 22, 3, "", "unarmed", 0, 20},
    {"SCIENTISTF", "Scientist", 2, 35, 30, 30, 30, 0, 22, 3, "", "unarmed", 0, 20},
};

// The four men and four women of the original's portraits: skin and hair, as factors (linear) of the pale ones in the mesh.
struct Look {
    float skin[3];
    float hair[3];
};
inline constexpr Look LOOKS[2][4] = {
    {{{1.00f, 0.95f, 0.92f}, {0.62f, 0.33f, 0.12f}}, {{0.27f, 0.19f, 0.15f}, {0.035f, 0.03f, 0.03f}},
     {{0.92f, 0.82f, 0.74f}, {0.16f, 0.09f, 0.05f}}, {{0.98f, 0.90f, 0.86f}, {0.45f, 0.43f, 0.40f}}},
    {{{1.02f, 0.97f, 0.94f}, {0.65f, 0.26f, 0.09f}}, {{1.00f, 0.95f, 0.90f}, {0.90f, 0.62f, 0.26f}},
     {{0.30f, 0.21f, 0.16f}, {0.035f, 0.03f, 0.03f}}, {{0.90f, 0.78f, 0.68f}, {0.14f, 0.08f, 0.05f}}},
};

inline const UnitType *find_unit_type(const std::string &key) {
    for (const UnitType &t : UNIT_TYPES) {
        if (key == t.key) return &t;
    }
    return nullptr;
}

// Numbers of the battle set, from OpenXcom's units.rul; -1: silent (or, for moving, plain footsteps).
struct UnitSounds {
    int death = -1;
    int move = -1;
};

inline constexpr UnitSounds unit_sounds(std::string_view key) {
    if (key.substr(0, 7) == "TDXCOM_") return {48, -1};
    if (key == "AQUA")     return {50, -1};
    if (key == "GILLMAN")  return {51, -1};
    if (key == "LOBSTER")  return {53, 63};
    if (key == "TASOTHS")  return {54, -1};
    if (key == "CALCIN")   return {55, -1};
    if (key == "DEEPONE")  return {56, -1};
    if (key == "TENTAC")   return {52, 64};
    if (key == "BIODRON")  return {57, 66};
    if (key == "ZOMBIE")   return {-1, -1};
    if (key == "HALLUCIN") return {59, 65};
    if (key == "TRISCEN")  return {58, 62};
    if (key == "XARQUID")  return {60, 65};
    if (key == "TANK01" || key == "TANK01J")   return {57, 12};
    if (key == "TANK01S" || key == "TANK01P") return {57, 66};
    if (key == "CIVIL_1" || key == "CIVIL_2" || key == "CIVIL_2F" || key == "CIVIL_1T") return {48, -1};
    if (key == "SCIENTIST" || key == "SCIENTISTF") return {48, -1};
    return {-1, -1};
}

} // namespace tftd
