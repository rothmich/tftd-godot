#pragma once

#include <string_view>

namespace tftd {

// What a shot looks like; the pictures are in project/scripts/shot_effects.gd.
enum class Shot { None, Gauss, Sonic, Harpoon, Acid, Claw, Torpedo };

struct WeaponType {
    const char *key;
    int power;          // unit damage rolls 50..150% before resistance and armour
    int snap_accuracy;  // percent of the unit's skill
    int snap_tu_pct;    // percent of the unit's full TUs
    int aimed_accuracy;
    int aimed_tu_pct;
    bool melee;         // hits a neighbour; innate attacks use strength when power is zero
    bool arcing;
    int fire_sound = -1; // of the battle set, see sample_entry()
    int hit_sound = -1;
    Shot shot = Shot::None;
    int blast_radius = 0; // tiles; power is then the middle of the explosion, 50..150 % of what is left of it hurts
    int waypoints = 0;    // steered from tile to tile over up to this many
    int damage_type = -1; // items.h's DamageType; -1: by the look of the shot (terrain_damage_type)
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
    {"aqua jet",           85,  55,  45, 115, 75, false, false, 23, 29, Shot::Torpedo, 4, 0, 2},
    {"displacer sonic",    110, 86,  30, 100, 60, false, false, 36, 31, Shot::Sonic},
    {"displacer torpedo",  140, 0,   0,  60,  66, false, false, 26, 29, Shot::Torpedo, 7, 9, 2}, // pulse wave torpedo: HE, radius power / 20
    {"unarmed",            0,   0,   100, 0, 100, false, false},
};

inline constexpr const WeaponType *find_weapon_type(std::string_view key) {
    for (const WeaponType &w : WEAPON_TYPES) {
        if (key == w.key) return &w;
    }
    return nullptr;
}

// The damage type of a weapon, as the game's damage tables count them (0 AP, 1 phosphor, 2 HE, 3 gauss, 4 sonic, 5 stun,
// 6 melee).
inline constexpr int terrain_damage_type(const WeaponType &w) {
    if (w.damage_type >= 0) return w.damage_type;
    switch (w.shot) {
        case Shot::Gauss: return 3;
        case Shot::Sonic: return 4;
        case Shot::Claw: return 6;
        case Shot::Torpedo: return 2;
        default: return 0;
    }
}

} // namespace tftd
