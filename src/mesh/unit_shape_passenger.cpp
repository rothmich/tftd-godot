#include "mesh/unit_sculpt_more.h"

using namespace godot;

namespace tftd {

// The woman on the beaches and cruise ships (second half of CIVIL_2.PCK): a ready-made body (human_body.h) from
// tools/blender/export_body.py. Only her joints and colours are here; the swimsuit is painted by the shader.
const UnitShape &shape_passenger() {
    static const UnitShape s = {
        2.51f,
        {0.275f, 1.930f, -0.106f}, {0.288f, 1.576f, -0.118f}, {0.366f, 1.191f, -0.033f},
        {0.121f, 1.283f, -0.067f}, {0.26f, 1.40f, 0.34f},
        {}, // no sculpted parts
        /* cloth */       {0.02f, 0.34f, 0.46f},
        /* hard */        {0.02f, 0.20f, 0.30f},
        /* rubber */      {0.03f, 0.03f, 0.03f},
        /* metal */       {0.50f, 0.50f, 0.50f},
        /* glass */       {0.03f, 0.07f, 0.12f},
        /* lamp */        {0.50f, 0.50f, 0.50f},
        /* skin */        {0.60f, 0.36f, 0.25f},
        /* skin_dark */   {0.46f, 0.25f, 0.16f},
        /* darkskin */    {0.42f, 0.27f, 0.09f},
        /* claw */        {0.85f, 0.85f, 0.83f},
        /* skin_scales */  0.0f
    };
    return s;
}

} // namespace tftd
