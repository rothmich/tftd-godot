// Standalone C++20 checks for TFTD damage and directional armour.
#include "game/unit_armor.h"
#include "game/unit_types.h"
#include <cassert>
#include <iostream>

int main() {
    using namespace tftd;
    for (const auto &u : UNIT_TYPES) {
        const auto &profile = armor_profile(u.key);
        assert(profile.front == u.front_armor);
        if (u.faction != 2) assert(profile.key != "CIVIL_1");
    }
    for (int facing = 0; facing < 8; ++facing) {
        constexpr int dx[]{0,1,1,1,0,-1,-1,-1}, dy[]{-1,-1,0,1,1,1,0,-1};
        constexpr Plate expected[3][8]{
            {Front,Front,Right,Rear,Rear,Rear,Left,Front},
            {Front,Front,Right,Rear,Rear,Rear,Left,Front},
            {Front,Right,Right,Right,Rear,Left,Left,Left}};
        for (int i=0; i<8; ++i) for (int r=0; r<3; ++r)
            assert(impact_plate(dx[i],dy[i],facing,r) == expected[r][(i+8-facing)%8]);
    }
    int checks = 0;
    for (const auto &p : armor_profiles) for (int scale : {40,70,100,110,120}) {
        const auto initial = p.plates(scale);
        for (int side=0; side<5; ++side) for (int type=0; type<9; ++type) {
            for (int power=0; power<=315; ++power) {
                auto plates = initial;
                const int damage = penetrate(p, plates, side, type, power);
                assert(damage == std::max(0, power*p.modifier[type]/100 - initial[side]));
                for (int j=0; j<5; ++j) {
                    if (j != side || !damage || type == 5 || type == 1 || type == 8)
                        assert(plates[j] == initial[j]);
                    else assert(plates[j] == std::max(0, initial[j]-1-damage/10));
                }
                ++checks;
            }
        }
    }
    auto &lobster = armor_profile("LOBSTER");
    auto plates = lobster.plates();
    assert(penetrate(lobster,plates,Front,0,90)==0);
    assert(penetrate(lobster,plates,Front,4,142)==51);
    assert(plates[Front]==14);
    assert(penetrate(lobster,plates,Front,4,142)==57);
    assert(penetrate(lobster,plates,Right,6,80)==140);
    assert(armor_profile("TANK01J").modified(200,5)==0);
    assert(armor_profile("TDXCOM_2F").modified(10,1)==0);
    std::cout << "PASS " << checks << " armour checks and all eight facings\n";
}
