#pragma once

#include <cstdint>
#include <godot_cpp/variant/aabb.hpp>
#include <godot_cpp/variant/vector3.hpp>

namespace tftd {

enum class UnitKind : uint8_t {
    Aquanaut, Aquatoid, GaussRifle, SonicBlasta,
    AquaPlastic, IonArmour, Gillman, Lobsterman, Tasoth, Calcinite, DeepOne,
    Tentaculat, BioDrone, Hallucinoid, Triscene, Xarquid, Coelacanth, Civilian, Sailor, Zombie, Passenger, Tourist,
    Scientist, ScientistF
};

enum class UnitPart : uint8_t { Torso = 0, LeftArm = 1, RightArm = 2, LeftLeg = 3, RightLeg = 4, LeftForearm = 5, RightForearm = 6 };

enum SculptMat : uint8_t {
    CLOTH = 0,
    HARD = 1,
    RUBBER = 2,
    METAL = 3,
    GLASS = 4,
    LAMP = 5,
    SKIN = 6,
    DARKSKIN = 7,
    CLAW = 8
};

struct SculptSample {
    float dist;
    uint8_t mat;
    uint8_t mat2 = 0;  // the next nearest material ...
    float gap = 1.0f;  // ... and how much further away it is: gives clean borders between materials
};

// Units are metres: x = unit's right, y = up from sole, z = forward.
SculptSample sculpt(UnitKind kind, UnitPart part, const godot::Vector3 &p);
godot::AABB sculpt_bounds(UnitKind kind, UnitPart part);
godot::Vector3 sculpt_pivot(UnitKind kind, UnitPart part);

} // namespace tftd
