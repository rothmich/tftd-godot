#include "mesh/unit_sculpt_more.h"

using namespace godot;

namespace tftd {

// The pot-bellied man of the beaches and cruise ships (second half of CIVIL_1.PCK): a ready-made body (human_body.h)
// with sun cap and sunglasses from tools/blender/export_body.py. Only his joints and colours are here; the shorts are
// painted by the shader.
const UnitShape &shape_tourist() {
    static const UnitShape s = {
        2.46f,
        {0.315f, 1.880f, -0.065f}, {0.395f, 1.538f, -0.061f}, {0.489f, 1.182f, 0.029f},
        {0.117f, 1.250f, -0.027f}, {0.30f, 1.40f, 0.42f},
        {}, // no sculpted parts
        /* cloth */       {0.018f, 0.080f, 0.250f},
        /* hard */        {0.36f, 0.31f, 0.14f},
        /* rubber */      {0.02f, 0.02f, 0.025f},
        /* metal */       {0.50f, 0.50f, 0.50f},
        /* glass */       {0.00f, 0.26f, 0.42f},
        /* lamp */        {0.50f, 0.50f, 0.50f},
        /* skin */        {0.50f, 0.22f, 0.09f},
        /* skin_dark */   {0.40f, 0.18f, 0.08f},
        /* darkskin */    {0.09f, 0.05f, 0.02f},
        /* claw */        {0.85f, 0.85f, 0.83f},
        /* skin_scales */  0.0f
    };
    return s;
}

} // namespace tftd
