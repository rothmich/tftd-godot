#pragma once

#include <string_view>

namespace tftd {

// What a shot looks like; the pictures are in project/scripts/shot_effects.gd.
enum class Shot { None, Gauss, Sonic, Harpoon, Acid, Claw, Torpedo };

struct WeaponType {
    const char *key;
    int power;          // damage is 0..200% of this, minus armour
    int snap_accuracy;  // percent of the unit's skill
    int snap_tu_pct;    // percent of the unit's full TUs
    int aimed_accuracy;
    int aimed_tu_pct;
    bool melee;         // hits a neighbour; strength takes the place of power
    bool arcing;
    int fire_sound = -1; // of the battle set, see sample_entry()
    int hit_sound = -1;
    Shot shot = Shot::None;
    int blast_radius = 0; // tiles; power is then the middle of the explosion, 50..150 % of what is left of it hurts
    int waypoints = 0;    // steered from tile to tile over up to this many
};

// Steered shots drift the same whoever sends them off (OpenXcom's Projectile).
inline constexpr int GUIDED_ACCURACY = 60;

// Values from OpenXcom's items.rul. No time units: the unit cannot shoot in that way.
inline constexpr WeaponType WEAPON_TYPES[] = {
    {"gauss rifle",        60,  65,  30, 100, 60, false, false, 34, 31, Shot::Gauss},
    {"sonic-blasta rifle", 95,  75,  40, 110, 60, false, false, 36, 31, Shot::Sonic},
    {"deep one",           100, 75,  30, 110, 60, false, true, 40, 41, Shot::Acid},
    {"calcinite",          0,   100, 15, 100, 15, true,  false, 16, -1, Shot::Claw},
    {"claws and tentacles", 0,  100, 15, 100, 15, true,  false, 42, -1, Shot::Claw},
    {"stinging tentacles", 0,  100, 15, 100, 15, true,  false, 26, -1, Shot::Claw}, // Hallucinoid
    {"built-in sonic",     110, 86,  30, 100, 60, false, false, 36, 31, Shot::Sonic}, // Triscene, Bio-Drone
    {"xarquid",            130, 75,  30, 100, 60, false, false, 37, 31, Shot::Sonic},
    {"gas cannon",         60,  60,  30, 90,  80, false, false, 24, 21, Shot::Harpoon}, // solid harpoon bolts
    {"displacer sonic",    110, 86,  30, 100, 60, false, false, 36, 31, Shot::Sonic},
    {"displacer torpedo",  140, 0,   0,  60,  66, false, false, 26, 29, Shot::Torpedo, 11, 9}, // pulse wave torpedo
    {"unarmed",            0,   0,   100, 0, 100, false, false},
};

inline constexpr const WeaponType *find_weapon_type(std::string_view key) {
    for (const WeaponType &w : WEAPON_TYPES) {
        if (key == w.key) return &w;
    }
    return nullptr;
}

} // namespace tftd
