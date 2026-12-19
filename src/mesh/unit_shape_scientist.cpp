#include "mesh/unit_sculpt_more.h"

using namespace godot;

namespace tftd {

// The base's scientists: the civilian's and the passenger's ready-made bodies (human_body.h) in a lab coat to the knees
// over shirt and dark trousers (dressed in human_body.cpp, the coat's details painted by unit_sculpt.gdshader). Their
// joints are those bodies'. Skin and hair are pale here: set_look tints them, as for the aquanauts.
static constexpr Vector3 COAT(0.60f, 0.64f, 0.66f);     // off-white, a little cool
static constexpr Vector3 TROUSERS(0.025f, 0.03f, 0.04f);

const UnitShape &shape_scientist() {
    static const UnitShape s = {
        2.60f,
        {0.335f, 2.00f, -0.069f}, {0.376f, 1.629f, -0.065f}, {0.43f, 1.25f, 0.03f},
        {0.125f, 1.33f, -0.028f}, {0.28f, 1.45f, 0.36f},
        {}, // no sculpted parts
        /* cloth */       COAT,
        /* hard */        TROUSERS,
        /* rubber */      {0.018f, 0.016f, 0.015f},
        /* metal */       {0.45f, 0.47f, 0.50f},
        /* glass */       {0.03f, 0.06f, 0.09f},
        /* lamp */        {0.50f, 0.50f, 0.50f},
        /* skin */        {0.60f, 0.38f, 0.28f},
        /* skin_dark */   {0.48f, 0.28f, 0.19f},
        /* darkskin */    {0.80f, 0.80f, 0.80f},
        /* claw */        {0.85f, 0.85f, 0.83f},
        /* skin_scales */  0.0f
    };
    return s;
}

const UnitShape &shape_scientist_f() {
    static const UnitShape s = {
        2.51f,
        {0.275f, 1.930f, -0.106f}, {0.288f, 1.576f, -0.118f}, {0.366f, 1.191f, -0.033f},
        {0.121f, 1.283f, -0.067f}, {0.26f, 1.40f, 0.34f},
        {},
        /* cloth */       COAT,
        /* hard */        TROUSERS,
        /* rubber */      {0.018f, 0.016f, 0.015f},
        /* metal */       {0.45f, 0.47f, 0.50f},
        /* glass */       {0.03f, 0.06f, 0.09f},
        /* lamp */        {0.50f, 0.50f, 0.50f},
        /* skin */        {0.62f, 0.39f, 0.29f},
        /* skin_dark */   {0.48f, 0.28f, 0.19f},
        /* darkskin */    {0.80f, 0.80f, 0.80f},
        /* claw */        {0.85f, 0.85f, 0.83f},
        /* skin_scales */  0.0f
    };
    return s;
}

} // namespace tftd
