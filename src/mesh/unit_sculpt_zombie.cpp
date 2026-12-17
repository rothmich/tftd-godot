#include "mesh/unit_sculpt_more.h"

using namespace godot;

namespace tftd {

// The zombie is a ready-made body (human_body.h), starved, hunched and dressed in rags by tools/blender/export_body.py.
// Nothing is sculpted on top; only his joints and colours are here.
SculptSample sculpt_zombie(UnitPart, const Vector3 &) {
    return {10.0f, SKIN};
}

const UnitShape &shape_zombie() {
    static const UnitShape s = {
        2.54f,
        {0.318f, 1.974f, 0.089f}, {0.359f, 1.615f, 0.183f}, {0.412f, 1.402f, 0.521f},
        {0.125f, 1.33f, -0.028f}, {0.28f, 1.45f, 0.42f},
        {}, // no sculpted parts
        /* cloth */       {0.25f, 0.11f, 0.04f},
        /* hard */        {0.03f, 0.05f, 0.11f},
        /* rubber */      {0.03f, 0.03f, 0.02f},
        /* metal */       {0.38f, 0.36f, 0.32f},
        /* glass */       {0.02f, 0.02f, 0.03f},
        /* lamp */        {0.42f, 0.42f, 0.24f},
        /* skin */        {0.16f, 0.22f, 0.11f},
        /* skin_dark */   {0.07f, 0.14f, 0.07f},
        /* darkskin */    {0.03f, 0.04f, 0.03f},
        /* claw */        {0.60f, 0.58f, 0.42f},
        /* skin_scales */  0.0f
    };
    return s;
}

} // namespace tftd
