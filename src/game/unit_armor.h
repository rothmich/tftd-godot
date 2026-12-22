#pragma once

#include <algorithm>
#include <array>
#include <string_view>

namespace tftd {

// OpenXcom standard/xcom2/armors.rul. Indices omit DT_NONE to match
// TFTD OBDATA.DAT. The last two columns are Deep One acid and smoke.
enum Plate { Front, Right, Rear, Left, Under };
using Plates = std::array<int, 5>;
struct ArmorProfile {
    std::string_view key;
    int front, side, rear, under;
    // AP, incendiary, HE, gauss, sonic, stun, melee, acid, smoke (%)
    std::array<int, 9> modifier;

    constexpr Plates plates(int percent = 100) const {
        Plates out{front, side, rear, side, under};
        for (int &v : out) v = v * percent / 100;
        return out;
    }
    constexpr int modified(int power, int type) const {
        return type >= 0 && type < int(modifier.size()) ? power * modifier[type] / 100 : power;
    }
};

inline constexpr ArmorProfile armor_profiles[] = {
    {"TDXCOM_0", 12, 8, 5, 2, {100, 100, 100, 100, 100, 100, 160, 150, 100}},
    {"TDXCOM_1", 60, 35, 30, 25, {90, 80, 100, 80, 100, 100, 120, 110, 100}},
    {"TDXCOM_2", 132, 70, 100, 55, {80, 0, 80, 70, 90, 100, 110, 100, 0}},
    {"MAGNETIC", 142, 80, 110, 65, {80, 0, 80, 70, 90, 100, 110, 100, 0}},
    {"AQUA", 4, 3, 2, 2, {100, 100, 100, 100, 100, 100, 160, 150, 100}},
    {"DEEPONE", 8, 6, 4, 12, {90, 90, 80, 90, 110, 100, 120, 0, 100}},
    {"GILLMAN", 15, 12, 14, 12, {100, 100, 100, 100, 110, 100, 120, 0, 100}},
    {"TASOTHS", 20, 20, 20, 10, {80, 40, 90, 70, 120, 110, 90, 0, 110}},
    {"CALCIN", 35, 35, 35, 10, {100, 90, 100, 90, 110, 100, 80, 0, 100}},
    {"TENTAC", 45, 25, 15, 5, {80, 100, 150, 90, 110, 110, 110, 0, 110}},
    {"LOBSTER", 20, 20, 15, 10, {20, 30, 30, 30, 50, 110, 200, 0, 110}},
    {"LOBSTER_SPECIALIST", 20, 20, 18, 10, {20, 30, 30, 30, 50, 110, 200, 0, 110}},
    {"LOBSTER_COMMANDER", 22, 22, 20, 12, {20, 30, 30, 30, 50, 110, 200, 0, 110}},
    {"XARQUID", 50, 50, 50, 5, {100, 60, 60, 70, 90, 90, 145, 0, 90}},
    {"BIODRON", 25, 15, 10, 5, {100, 60, 60, 70, 90, 90, 145, 0, 90}},
    {"HALLUCIN", 35, 35, 35, 25, {60, 170, 70, 80, 100, 100, 60, 0, 100}},
    {"TRISCEN", 120, 110, 110, 8, {90, 90, 90, 80, 90, 90, 110, 0, 90}},
    {"TANK01", 90, 75, 60, 60, {95, 40, 80, 60, 100, 0, 80, 120, 0}},
    {"TANK01S", 130, 130, 130, 100, {95, 40, 80, 60, 100, 0, 80, 120, 0}},
    {"CIVIL_1", 0, 0, 0, 0, {100, 100, 100, 100, 100, 100, 160, 150, 100}},
    {"CIVIL_1T", 0, 0, 0, 0, {100, 100, 100, 100, 100, 100, 160, 150, 100}},
    {"CIVIL_2", 0, 0, 0, 0, {100, 100, 100, 100, 100, 100, 160, 150, 100}},
    {"CIVIL_2F", 0, 0, 0, 0, {100, 100, 100, 100, 100, 100, 160, 150, 100}},
    {"ZOMBIE", 4, 4, 4, 4, {90, 90, 90, 80, 90, 90, 110, 0, 90}},
};

constexpr const ArmorProfile &armor_profile(std::string_view key) {
    if (key.starts_with("TDXCOM_")) key = key.substr(0, 8);
    if (key == "TANK01J") key = "TANK01";
    if (key == "TANK01P") key = "TANK01S";
    for (const auto &p : armor_profiles) if (p.key == key) return p;
    return armor_profiles[19]; // unarmoured staff
}

// OpenXcom BattleUnit::damage. The relative vector points toward the
// impact, in map coordinates. A diagonal favours front/rear two to one.
constexpr Plate impact_plate(int x, int y, int facing, int diagonal_roll) {
    const int ax = x < 0 ? -x : x, ay = y < 0 ? -y : y;
    const int direction = ay > 2*ax ? (y > 0 ? 4 : 0) :
        ax > 2*ay ? (x < 0 ? 6 : 2) : x < 0 ? (y > 0 ? 5 : 7) : (y > 0 ? 3 : 1);
    switch ((direction + 8 - facing) % 8) {
        case 1: return diagonal_roll < 2 ? Front : Right;
        case 2: return Right;
        case 3: return diagonal_roll < 2 ? Rear : Right;
        case 4: return Rear;
        case 5: return diagonal_roll < 2 ? Rear : Left;
        case 6: return Left;
        case 7: return diagonal_roll < 2 ? Front : Left;
        default: return Front;
    }
}

constexpr int penetrate(const ArmorProfile &profile, Plates &plates, int side, int type, int power) {
    const int through = std::max(0, profile.modified(power, type) - plates[side]);
    if (through && type != 1 && type != 5 && type != 8)
        plates[side] = std::max(0, plates[side] - through / 10 - 1);
    return through;
}

} // namespace tftd
