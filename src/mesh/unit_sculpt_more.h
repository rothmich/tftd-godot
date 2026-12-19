#pragma once

#include "mesh/unit_sculpt.h"

#include <godot_cpp/variant/aabb.hpp>
#include <godot_cpp/variant/vector3.hpp>

namespace tftd {

// Part order for UnitShape::bounds[7]:
// 0=Torso, 1=LeftArm, 2=RightArm, 3=LeftForearm, 4=RightForearm, 5=LeftLeg, 6=RightLeg
struct UnitShape {
    float height;
    godot::Vector3 shoulder; // Right side
    godot::Vector3 elbow;    // Right side
    godot::Vector3 palm;     // Right side
    godot::Vector3 hip;      // Right side
    godot::Vector3 hold;     // Where the right hand holds a rifle, in front of the belly
    godot::AABB bounds[7];

    // Linear RGB colours per material
    godot::Vector3 cloth;
    godot::Vector3 hard;
    godot::Vector3 rubber;
    godot::Vector3 metal;
    godot::Vector3 glass;
    godot::Vector3 lamp;
    godot::Vector3 skin;
    godot::Vector3 skin_dark; // Blotches
    godot::Vector3 darkskin;
    godot::Vector3 claw;
    float skin_scales = 0.0f; // 0 = fine bumps only, 1 = scaly
};

// Aliens, one file each: unit_sculpt_<name>.cpp
SculptSample sculpt_aquatoid(UnitPart part, const godot::Vector3 &p);
SculptSample sculpt_gillman(UnitPart part, const godot::Vector3 &p);
SculptSample sculpt_deepone(UnitPart part, const godot::Vector3 &p);
SculptSample sculpt_tasoth(UnitPart part, const godot::Vector3 &p);
SculptSample sculpt_lobsterman(UnitPart part, const godot::Vector3 &p);
SculptSample sculpt_calcinite(UnitPart part, const godot::Vector3 &p);

const UnitShape &shape_aquatoid();
const UnitShape &shape_gillman();
const UnitShape &shape_deepone();
const UnitShape &shape_tasoth();
const UnitShape &shape_lobsterman();
const UnitShape &shape_calcinite();

// Armours
SculptSample sculpt_aquaplastic(UnitPart part, const godot::Vector3 &p);
SculptSample sculpt_ionarmour(UnitPart part, const godot::Vector3 &p);

const UnitShape &shape_aquaplastic();
const UnitShape &shape_ionarmour();

// Units that are not built like a person. LeftLeg and RightLeg are the two halves of what hangs down (tentacles),
// LeftForearm is a transparent shell, RightArm of the Coelacanth is its turret, and `hold` is the muzzle.
SculptSample sculpt_tentaculat(UnitPart part, const godot::Vector3 &p);
SculptSample sculpt_biodrone(UnitPart part, const godot::Vector3 &p);
SculptSample sculpt_hallucinoid(UnitPart part, const godot::Vector3 &p);
SculptSample sculpt_triscene(UnitPart part, const godot::Vector3 &p);
SculptSample sculpt_xarquid(UnitPart part, const godot::Vector3 &p);
SculptSample sculpt_coelacanth(UnitPart part, const godot::Vector3 &p);

const UnitShape &shape_tentaculat();
const UnitShape &shape_biodrone();
const UnitShape &shape_hallucinoid();
const UnitShape &shape_triscene();
const UnitShape &shape_xarquid();
const UnitShape &shape_coelacanth();

// People
SculptSample sculpt_civilian(UnitPart part, const godot::Vector3 &p);
SculptSample sculpt_sailor(UnitPart part, const godot::Vector3 &p);
SculptSample sculpt_zombie(UnitPart part, const godot::Vector3 &p);

const UnitShape &shape_civilian();
const UnitShape &shape_passenger();
const UnitShape &shape_tourist();
const UnitShape &shape_scientist();
const UnitShape &shape_scientist_f();
const UnitShape &shape_sailor();
const UnitShape &shape_zombie();

// The shape of one of the units above, or nullptr for any other kind.
const UnitShape *shape_of(UnitKind kind);

} // namespace tftd
