"""Wave 4 Alien USO Fleet AAA 4K Remodels (19 tiles: UINT1_00..18).

Targets:
  - UINT1_00, 02: Interior bulkhead walls with amber lamp strips & corner post (West, North)
  - UINT1_01, 03: Shot-down bulkhead wall stubs with bent plates & scorch (West, North)
  - UINT1_04:     Interior NW corner chamfered pillar with port windows
  - UINT1_05, 06: Interior bronze deck plate (intact concentric boss & wrecked cracked slabs)
  - UINT1_07, 08: Interior walls with glowing amber vertical plasma grille slots (West, North)
  - UINT1_09, 10: Interior walls with luminous framed light panels & corner posts (West, North)
  - UINT1_11, 12: Interior plain stepped-rib walls extending into deck (West, North)
  - UINT1_13, 14: Diagonal half deck plates (NW half with lip & SE half with bronze kerb)
  - UINT1_15:     Interior bronze grav-lift floor emitter pad with glowing concentric rings
  - UINT1_16:     Panelled bronze deck plate with sunken cross plates & perimeter lamps
  - UINT1_17, 18: Interior diagonal SW-NE bulkhead wall (intact chevron/lamps & wrecked stump)
"""

from __future__ import annotations

import math
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from aaa_forge import AAABench
from alien_fleet_common import (
    TX,
    TZ,
    HullFace,
    bar_esu,
    box_esu,
    face_box,
    face_rattle,
    has_rattle,
    jagged_plate_esu,
    pipe_esu,
    prism_esu,
    pt,
    shard_esu,
)


# ==============================================================================
# SHARED INTERIOR WALL ARCHITECTURAL HELPERS (UINT1_00..03, 07..12)
# ==============================================================================

WALL_T = 0.072  # 0.144m interior wall face thickness


def _wall_helpers(b: AAABench, north: bool):
    def wbox(name, paint, a0, d0, u0, a1, d1, u1, bevel=0.010, rot=None):
        if north:
            return box_esu(b, name, paint, a0, d0, u0, a1, d1, u1, bevel=bevel, rot=rot)
        return box_esu(b, name, paint, d0, a0, u0, d1, a1, u1, bevel=bevel, rot=rot)

    def wrun(name, paint, prof_du, a0, a1, sharp=36.0):
        def pos(a, d, u):
            return pt(a, d, u) if north else pt(d, a, u)

        bf = min(0.008, abs(a1 - a0) * 0.08)
        rings = [
            [pos(a, d, u) for d, u in prof_du]
            for a in (a0, a0 + bf, a1 - bf, a1)
        ]
        return b.skin(name, paint, rings, sharp=sharp)

    def wrattle(shape, paint, ac, dc, uc, w_along_m, h_up_m, depth_m):
        p = pt(ac, dc, uc) if north else pt(dc, ac, uc)
        # North wall faces +s -> Blender -Y -> rot=(90, 0, 0) puts local +Z along -Y!
        # West wall faces +e -> Blender +X -> rot=(90, 0, 90) puts local +Z along +X!
        z_rot = 0.0 if north else 90.0
        return b.rattle(shape, paint, p, (w_along_m, h_up_m, depth_m), rot=(90.0, 0.0, z_rot))

    return wbox, wrun, wrattle


def _wall_shell(b: AAABench, north: bool, plinth: bool = True, bottom_u: float = 0.0, post: bool = False):
    wbox, wrun, wrattle = _wall_helpers(b, north)

    # Main beveled teal bioalloy wall bulkhead + sculpted upper coping + chamfered deck plinth
    wbox("Wall_Slab", "alien_hull", 0.000, 0.000, bottom_u, 1.000, WALL_T, 1.000, bevel=0.010)
    wrun(
        "Wall_Coping", "alien_light",
        [(0.002, 0.938), (WALL_T + 0.022, 0.938), (WALL_T + 0.022, 0.976), (WALL_T + 0.004, 1.000), (0.002, 1.000)],
        0.000, 1.000,
    )
    wbox("Coping_Seam", "alien_survey_dark", 0.005, WALL_T - 0.002, 0.902, 0.995, WALL_T + 0.009, 0.926, bevel=0.004)

    if plinth:
        wrun(
            "Wall_Plinth", "alien_light",
            [(0.002, 0.000), (0.208, 0.000), (0.208, 0.026), (WALL_T + 0.012, 0.112), (0.002, 0.112)],
            0.000, 1.000,
        )
        wbox("Plinth_Seam", "alien_survey_dark", 0.005, WALL_T - 0.002, 0.110, 0.995, WALL_T + 0.009, 0.128, bevel=0.004)

    # Far-end vertical interlocking bulkhead rib + corner shadow groove
    wbox("End_Trim", "alien_light", 0.962, 0.000, bottom_u + 0.004, 1.000, WALL_T + 0.015, 0.938, bevel=0.008)
    wbox("Corner_Seam", "alien_deep", 0.004, WALL_T - 0.002, bottom_u + 0.006, 0.034, WALL_T + 0.008, 0.936, bevel=0.004)

    if post:
        # Heavy corner lamp stanchion protruding inward to d=0.25 (0.50m bound!)
        wbox("Corner_Post", "alien_deep", 0.000, 0.000, 0.000, 0.072, 0.248, 0.942, bevel=0.012)
        wbox("Post_Trim_A", "alien_light", 0.068, 0.014, 0.036, 0.082, 0.048, 0.920, bevel=0.006)
        wbox("Post_Trim_B", "alien_light", 0.068, 0.208, 0.036, 0.082, 0.242, 0.920, bevel=0.006)
        for i in range(6):
            u = 0.13 + i * 0.128
            wbox(f"Post_Lamp_{i}", "glow_amber" if i % 2 == 0 else "alien_survey_dark", 0.070, 0.084, u, 0.088, 0.172, u + 0.074, bevel=0.005)

    return wbox, wrun, wrattle


def _wall_rib(wbox, name, a0, u0, a1, u1, paint="alien_light"):
    if u1 - u0 < a1 - a0:
        um = (u0 + u1) * 0.5
        u0, u1 = um - 0.016, um + 0.016
    else:
        am = (a0 + a1) * 0.5
        a0, a1 = am - 0.016, am + 0.016
    return wbox(name, paint, a0, WALL_T - 0.004, u0, a1, WALL_T + 0.018, u1, bevel=0.007)


def _build_uint1_wall_lamps(key: str, north: bool):
    """Interior Bulkhead Wall with Upper Amber Lamp Row & Corner Lamp Post (UINT1_00 W, UINT1_02 N)."""
    b = AAABench(key, f"Alien Interior Lamp Wall {'North' if north else 'West'} (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    wbox, _, wrattle = _wall_shell(b, north, plinth=True, post=True)

    # Recessed upper amber lamp strip channel + 6 glowing beacons
    wbox("Lamp_Channel", "alien_survey_dark", 0.10, WALL_T - 0.004, 0.796, 0.92, WALL_T + 0.009, 0.880, bevel=0.004)
    for i in range(6):
        a = 0.13 + i * 0.13
        wbox(f"Top_Lamp_{i}", "glow_amber", a, WALL_T + 0.002, 0.814, a + 0.088, WALL_T + 0.019, 0.862, bevel=0.006)
    _wall_rib(wbox, "Rib_Under_Lamps", 0.10, 0.780, 0.92, 0.795)

    # Stepped Precursor structural relief ribs + Rattle bio-vent recessed panel
    _wall_rib(wbox, "Rib_V1", 0.62, 0.55, 0.635, 0.78)
    _wall_rib(wbox, "Rib_H1", 0.62, 0.55, 0.95, 0.565)
    _wall_rib(wbox, "Rib_H2", 0.08, 0.40, 0.62, 0.415)
    _wall_rib(wbox, "Rib_V2", 0.28, 0.13, 0.295, 0.40)
    _wall_rib(wbox, "Rib_Low", 0.08, 0.21, 0.96, 0.225)
    wrattle("alien_bio_vent", "alien_deep", 0.36, WALL_T + 0.008, 0.58, 0.82, 0.46, 0.036)
    if has_rattle("alien_hull_rib"):
        wrattle("alien_hull_rib", "alien_light", 0.78, WALL_T + 0.008, 0.40, 0.56, 0.30, 0.036)

    # Small warm amber guide lamps embedded in the chamfered plinth
    for idx, a in enumerate((0.20, 0.48, 0.80)):
        wbox(f"Plinth_Lamp_{idx}", "glow_amber", a, WALL_T + 0.035, 0.024, a + 0.078, WALL_T + 0.088, 0.086, bevel=0.006)

    b.export_stage({"category": "alien_interior", "original": f"cache/fidelity/baked/{key}.glb"})


def build_uint1_00(): _build_uint1_wall_lamps("UINT1_00", north=False)
def build_uint1_02(): _build_uint1_wall_lamps("UINT1_02", north=True)


def _build_uint1_wall_stub(key: str, north: bool):
    """Shot-down Interior Bulkhead Wall Stub (UINT1_01 W, UINT1_03 N).
    UINT1_01: x:[0..0.42], y:[0..0.48], z:[0..2.00]
    UINT1_03: x:[0..2.00], y:[0..0.48], z:[0..0.42]
    """
    b = AAABench(key, f"Alien Interior Wall Wreck Stub {'North' if north else 'West'} (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    rng = random.Random(103 if north else 101)
    wbox, wrun, _ = _wall_helpers(b, north)

    # Intact chamfered plinth along deck line + scorched seam
    wrun(
        "Stub_Plinth", "alien_light",
        [(0.002, 0.000), (0.208, 0.000), (0.208, 0.026), (WALL_T + 0.012, 0.112), (0.002, 0.112)],
        0.000, 1.000,
    )
    wbox("Plinth_Seam", "alien_survey_dark", 0.005, WALL_T - 0.002, 0.110, 0.995, WALL_T + 0.008, 0.126, bevel=0.004)
    # Snapped corner post stump rising to u=0.20 (0.48m exact!)
    wbox("Post_Stump", "alien_deep", 0.000, 0.000, 0.000, 0.082, 0.195, 0.198, bevel=0.010)

    # 8 jagged torn vertical bulkhead wall segments along the stub, higher near corner end
    heights = [0.192, 0.175, 0.145, 0.165, 0.125, 0.150, 0.118, 0.135]
    for i, hu in enumerate(heights):
        a0 = 0.06 + i * 0.115
        a1 = min(0.995, a0 + 0.122)
        wbox(f"Torn_Slab_{i}", "alien_hull" if i % 2 == 0 else "alien_deep", a0, 0.002, 0.08, a1, WALL_T, hu, bevel=0.008)
        wbox(f"Scorch_Top_{i}", "alien_survey_dark", a0 + 0.01, 0.006, hu - 0.018, a1 - 0.01, WALL_T + 0.004, hu + 0.004, bevel=0.004)

    # Bent outward torn armor plate + snapped copper interior cable + hot ember nodes
    rot_bent = (22, 0, 8) if north else (0, -22, -8)
    wbox("Bent_Armor_Plate", "alien_light", 0.42, WALL_T, 0.04, 0.70, WALL_T + 0.09, 0.165, bevel=0.008, rot=rot_bent)
    p_c = [(0.30, 0.04, 0.13), (0.38, 0.14, 0.16), (0.46, 0.18, 0.04)]
    if not north:
        p_c = [(d, a, u) for a, d, u in p_c]
    pipe_esu(b, "Torn_Cable", "alien_copper", p_c, radius_m=0.022, segs=10)
    for idx, a in enumerate((0.24, 0.56, 0.78)):
        ep = pt(a, 0.11, 0.14) if north else pt(0.11, a, 0.14)
        b.sphere_sculpt(f"Stub_Ember_{idx}", "glow_amber", ep, (0.036, 0.036, 0.032), segs=12, rings_v=8)

    b.export_stage({"category": "alien_interior", "original": f"cache/fidelity/baked/{key}.glb"})


def build_uint1_01(): _build_uint1_wall_stub("UINT1_01", north=False)
def build_uint1_03(): _build_uint1_wall_stub("UINT1_03", north=True)


def build_uint1_04():
    """Interior NW Corner Chamfered Structural Pillar with Glowing Blue Ports (x:[0..0.47], y:[0..2.45], z:[0..0.47])."""
    b = AAABench("UINT1_04", "Alien Interior NW Corner Pillar (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))

    W, c = 0.22, 0.032
    base_poly = [(0, 0), (W - c, 0), (W, c), (W, W - c), (W - c, W), (0, W)]
    collar_poly = [(0, 0), (W + 0.015 - c, 0), (W + 0.015, c), (W + 0.015, W + 0.015 - c), (W + 0.015 - c, W + 0.015), (0, W + 0.015)]

    prism_esu(b, "Pillar_Shaft", "alien_hull", base_poly, 0.02, 0.99, bevel_xy=0.010, bevel_z=0.008)
    prism_esu(b, "Pillar_Collar", "alien_light", collar_poly, 0.00, 0.095, bevel_xy=0.012, bevel_z=0.010)
    prism_esu(b, "Pillar_Cap", "alien_light", collar_poly, 0.945, 1.020, bevel_xy=0.012, bevel_z=0.010)

    # Recessed dark horizontal structural seam bands
    for idx, u in enumerate((0.125, 0.30, 0.88)):
        box_esu(b, f"Seam_E_{idx}", "alien_survey_dark", W - 0.004, 0.008, u, W + 0.008, W - c, u + 0.015, bevel=0.004)
        box_esu(b, f"Seam_S_{idx}", "alien_survey_dark", 0.008, W - 0.004, u, W - c, W + 0.008, u + 0.015, bevel=0.004)

    # 3 recessed luminous cyan diagnostic view-ports up both exposed East & South faces
    for idx, u in enumerate((0.38, 0.55, 0.72)):
        lo, hi = 0.072, 0.148
        box_esu(b, f"Port_Frame_E_{idx}", "alien_light", W - 0.004, lo - 0.016, u - 0.016, W + 0.014, hi + 0.016, u + 0.106, bevel=0.006)
        box_esu(b, f"Port_Glow_E_{idx}", "glow_cyan" if idx == 1 else "glow_ice", W + 0.006, lo, u, W + 0.018, hi, u + 0.090, bevel=0.004)
        box_esu(b, f"Port_Frame_S_{idx}", "alien_light", lo - 0.016, W - 0.004, u - 0.016, hi + 0.016, W + 0.014, u + 0.106, bevel=0.006)
        box_esu(b, f"Port_Glow_S_{idx}", "glow_cyan" if idx == 1 else "glow_ice", lo, W + 0.006, u, hi, W + 0.018, u + 0.090, bevel=0.004)

    b.export_stage({"category": "alien_interior", "original": "cache/fidelity/baked/UINT1_04.glb"})


def build_uint1_05():
    """Alien Interior Bronze Deck Plate (subtle concentric biomech floor medallion & N/W seams).
    Baked bounds: x:[0..2], y:[-0.10..0.01], z:[0..2]
    """
    b = AAABench("UINT1_05", "Alien Interior Deck Plate (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    cx, cy = 1.0, -1.0

    # Warm bronze beveled alien floor slab (z = -0.096..0.000)
    box_esu(b, "Deck_Plate", "alien_copper", 0.00, 0.00, -0.040, 1.00, 1.00, 0.000, bevel=0.014)
    # Interlocking dark alloy floor-grid seams along North & West edges
    box_esu(b, "Seam_N", "alien_survey_dark", 0.004, 0.002, -0.004, 0.996, 0.018, 0.004, bevel=0.003)
    box_esu(b, "Seam_W", "alien_survey_dark", 0.002, 0.016, -0.004, 0.018, 0.996, 0.004, bevel=0.003)
    # Subtle concentric raised floor medallion with dark recessed ring & warm center emitter dot
    b.lathe_z("Deck_Ring_Dark", "alien_survey_dark", [(0.82, -0.01), (0.82, 0.005), (0.72, 0.005), (0.72, -0.01)], center=(cx, cy, 0.0), segs=40, loop=True)
    b.lathe_z("Deck_Boss_Outer", "alien_copper", [(0.68, -0.01), (0.68, 0.004), (0.44, 0.006), (0.04, 0.006), (0.04, -0.01)], center=(cx, cy, 0.0), segs=40)
    b.lathe_z("Deck_Boss_Inner", "brass", [(0.42, -0.006), (0.42, 0.008), (0.22, 0.009), (0.04, 0.009), (0.04, -0.006)], center=(cx, cy, 0.0), segs=32)
    b.lathe_z("Deck_Core_Node", "glow_amber", [(0.14, 0.000), (0.14, 0.010), (0.04, 0.011), (0.04, 0.000)], center=(cx, cy, 0.0), segs=24)

    b.export_stage({"category": "alien_interior", "original": "cache/fidelity/baked/UINT1_05.glb"})


def build_uint1_06():
    """Wrecked Alien Interior Bronze Deck Plate (cracked sunken tilted slabs, scorch & glowing cracks).
    Baked bounds: x:[0..2], y:[-0.12..0.05], z:[0..2.02]
    """
    b = AAABench("UINT1_06", "Alien Interior Deck Plate Wrecked (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))

    # Dark blasted sub-deck underplate
    box_esu(b, "Sub_Deck", "hull_void", 0.00, 0.00, -0.050, 1.00, 1.00, -0.026, bevel=0.006)
    # 6 fractured, slightly sunken & tilted bronze deck plate slabs
    slabs = [
        ([(0.01, 0.01), (0.45, 0.01), (0.39, 0.29), (0.01, 0.35)], 0.000, (0, 0, 0)),
        ([(0.48, 0.01), (0.99, 0.01), (0.99, 0.41), (0.62, 0.35), (0.43, 0.30)], -0.006, (3, -2, 0)),
        ([(0.01, 0.38), (0.39, 0.33), (0.55, 0.57), (0.29, 0.69), (0.01, 0.65)], -0.011, (-4, 3, 0)),
        ([(0.43, 0.34), (0.61, 0.39), (0.99, 0.45), (0.99, 0.71), (0.58, 0.59)], 0.000, (2, 2, 0)),
        ([(0.01, 0.69), (0.29, 0.73), (0.39, 0.99), (0.01, 0.99)], -0.004, (2, -3, 0)),
        ([(0.33, 0.73), (0.58, 0.63), (0.99, 0.75), (0.99, 0.99), (0.43, 0.99)], -0.008, (-3, -2, 0)),
    ]
    for i, (pts_s, sink, rot) in enumerate(slabs):
        prism_esu(b, f"Deck_Slab_{i}", "alien_copper" if i % 2 == 0 else "copper", pts_s, -0.042 + sink, sink, bevel_xy=0.010, bevel_z=0.007, rot=rot)

    # Dark scorched blast craters & molten orange metal embers glowing through the deck fractures
    for i, (se, ss, sr) in enumerate([(0.42, 0.18, 0.18), (0.22, 0.52, 0.16), (0.72, 0.54, 0.16), (0.56, 0.78, 0.15)]):
        b.lathe_z(f"Scorch_Mark_{i}", "alien_survey_dark", [(sr, -0.008), (sr, 0.005), (0.04, 0.006), (0.04, -0.008)], center=pt(se, ss, 0.0), segs=18)
    for i, (he, hs) in enumerate([(0.08, 0.66), (0.92, 0.45), (0.42, 0.96), (0.52, 0.88), (0.41, 0.32)]):
        b.sphere_sculpt(f"Hot_Crack_{i}", "glow_amber", pt(he, hs, -0.006), (0.055, 0.055, 0.025), segs=14, rings_v=8)
    # Torn curled bronze plate fragment sticking slightly up (z max ~0.045m)
    box_esu(b, "Torn_Plate_Up", "brass", 0.62, 0.62, -0.002, 0.78, 0.74, 0.018, bevel=0.006, rot=(10, -8, 18))

    b.export_stage({"category": "alien_interior", "original": "cache/fidelity/baked/UINT1_06.glb"})


def _build_uint1_wall_slot(key: str, north: bool):
    """Interior Bulkhead Wall with Upright Glowing Amber Plasma Grille Slot (UINT1_07 W, UINT1_08 N)."""
    b = AAABench(key, f"Alien Interior Plasma Slot Wall {'North' if north else 'West'} (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    wbox, _, wrattle = _wall_shell(b, north, plinth=True, post=False)

    # Raised armored slot frame + recessed glowing amber plasma emitter column + horizontal grille bars
    _wall_rib(wbox, "Slot_Frm_B", 0.36, 0.34, 0.64, 0.37)
    _wall_rib(wbox, "Slot_Frm_T", 0.36, 0.82, 0.64, 0.85)
    _wall_rib(wbox, "Slot_Frm_L", 0.36, 0.34, 0.39, 0.85)
    _wall_rib(wbox, "Slot_Frm_R", 0.61, 0.34, 0.64, 0.85)
    wbox("Slot_Recess", "alien_survey_dark", 0.39, WALL_T - 0.022, 0.37, 0.61, WALL_T + 0.005, 0.82, bevel=0.004)
    wbox("Slot_Plasma_Glow", "glow_amber", 0.43, WALL_T - 0.012, 0.42, 0.57, WALL_T + 0.012, 0.79, bevel=0.008)
    for idx, ug in enumerate((0.50, 0.60, 0.70)):
        wbox(f"Slot_Grille_{idx}", "alien_deep", 0.41, WALL_T + 0.004, ug, 0.59, WALL_T + 0.022, ug + 0.020, bevel=0.005)

    # Flanking stepped wall ribs & subtle Rattle vent grilles
    _wall_rib(wbox, "Rib_Top", 0.03, 0.88, 0.96, 0.895)
    _wall_rib(wbox, "Rib_Right", 0.64, 0.45, 0.95, 0.465)
    _wall_rib(wbox, "Rib_Left", 0.06, 0.33, 0.36, 0.345)
    _wall_rib(wbox, "Rib_Low", 0.03, 0.21, 0.96, 0.225)
    _wall_rib(wbox, "Rib_V_L", 0.24, 0.13, 0.26, 0.33)
    _wall_rib(wbox, "Rib_V_R", 0.93, 0.22, 0.95, 0.88)
    wrattle("alien_bio_vent", "alien_deep", 0.20, WALL_T + 0.008, 0.60, 0.46, 0.42, 0.032)
    wrattle("alien_bio_vent", "alien_deep", 0.79, WALL_T + 0.008, 0.66, 0.44, 0.38, 0.032)

    b.export_stage({"category": "alien_interior", "original": f"cache/fidelity/baked/{key}.glb"})


def build_uint1_07(): _build_uint1_wall_slot("UINT1_07", north=False)
def build_uint1_08(): _build_uint1_wall_slot("UINT1_08", north=True)


def _build_uint1_wall_light(key: str, north: bool):
    """Interior Bulkhead Wall with Massive Luminous Framed Light Panel & Corner Post (UINT1_09 W, UINT1_10 N)."""
    b = AAABench(key, f"Alien Interior Luminous Panel Wall {'North' if north else 'West'} (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    wbox, _, _ = _wall_shell(b, north, plinth=True, post=True)

    # Heavy beveled light-panel frame + stepped luminous amber-to-white nested glowing panes!
    _wall_rib(wbox, "Panel_Frm_B", 0.09, 0.20, 0.93, 0.24)
    _wall_rib(wbox, "Panel_Frm_T", 0.09, 0.81, 0.93, 0.85)
    _wall_rib(wbox, "Panel_Frm_L", 0.09, 0.20, 0.13, 0.85)
    _wall_rib(wbox, "Panel_Frm_R", 0.89, 0.20, 0.93, 0.85)
    wbox("Pane_Back", "alien_copper", 0.13, WALL_T - 0.006, 0.24, 0.89, WALL_T + 0.006, 0.81, bevel=0.005)
    wbox("Pane_Outer_Glow", "glow_amber", 0.18, WALL_T + 0.002, 0.29, 0.84, WALL_T + 0.012, 0.76, bevel=0.006)
    wbox("Pane_Core_Glow", "glow_white", 0.30, WALL_T + 0.008, 0.39, 0.72, WALL_T + 0.018, 0.66, bevel=0.006)
    # Armored diagnostic cross-mullion collars framing the glowing panel
    for idx, a in enumerate((0.28, 0.74)):
        wbox(f"Pane_Clamp_{idx}", "alien_deep", a - 0.016, WALL_T + 0.004, 0.22, a + 0.016, WALL_T + 0.022, 0.83, bevel=0.005)
    _wall_rib(wbox, "Rib_Low", 0.08, 0.125, 0.96, 0.142)

    b.export_stage({"category": "alien_interior", "original": f"cache/fidelity/baked/{key}.glb"})


def build_uint1_09(): _build_uint1_wall_light("UINT1_09", north=False)
def build_uint1_10(): _build_uint1_wall_light("UINT1_10", north=True)


def _build_uint1_wall_plain(key: str, north: bool):
    """Plain Stepped-Ribbed Alien Interior Wall extending slightly below deck (UINT1_11 W, UINT1_12 N).
    Baked bounds: y:[-0.19..2.40], thin x or z:[0..0.18]
    """
    b = AAABench(key, f"Alien Interior Plain Bulkhead Wall {'North' if north else 'West'} (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    wbox, _, wrattle = _wall_shell(b, north, plinth=False, bottom_u=-0.08, post=False)

    # Classic stepped Precursor bulkhead trim ribs & recessed conduit grooves
    _wall_rib(wbox, "Rib_Top", 0.03, 0.88, 0.96, 0.895)
    _wall_rib(wbox, "Rib_V1", 0.42, 0.55, 0.435, 0.82)
    _wall_rib(wbox, "Rib_H1", 0.42, 0.82, 0.92, 0.835)
    _wall_rib(wbox, "Rib_H2", 0.10, 0.55, 0.42, 0.565)
    _wall_rib(wbox, "Rib_V2", 0.10, 0.35, 0.115, 0.55)
    _wall_rib(wbox, "Rib_H3", 0.10, 0.35, 0.55, 0.365)
    _wall_rib(wbox, "Rib_V3", 0.88, 0.04, 0.895, 0.42)
    _wall_rib(wbox, "Rib_H4", 0.55, 0.42, 0.88, 0.435)
    _wall_rib(wbox, "Rib_Low", 0.03, 0.02, 0.96, 0.035)
    # Recessed dark technical accent channels + subtle Rattle bio-vent
    wbox("Seam_Hi", "alien_survey_dark", 0.45, WALL_T - 0.002, 0.785, 0.90, WALL_T + 0.008, 0.805, bevel=0.003)
    wbox("Seam_Mid", "alien_survey_dark", 0.13, WALL_T - 0.002, 0.515, 0.40, WALL_T + 0.008, 0.535, bevel=0.003)
    if has_rattle("alien_hull_rib"):
        wrattle("alien_hull_rib", "alien_deep", 0.66, WALL_T + 0.008, 0.66, 0.76, 0.38, 0.028)
    else:
        wrattle("alien_bio_vent", "alien_deep", 0.66, WALL_T + 0.008, 0.62, 0.62, 0.34, 0.028)

    b.export_stage({"category": "alien_interior", "original": f"cache/fidelity/baked/{key}.glb"})


def build_uint1_11(): _build_uint1_wall_plain("UINT1_11", north=False)
def build_uint1_12(): _build_uint1_wall_plain("UINT1_12", north=True)


# ==============================================================================
# UINT1_13..16 (DIAGONAL HALF DECKS, GRAV-LIFT FLOOR PAD, PANELLED DECK)
# ==============================================================================

def build_uint1_13():
    """Alien Interior NW Half-Deck Plate (SW-NE diagonal cut, raised lip, dark grooves & amber lamps)."""
    b = AAABench("UINT1_13", "Alien Interior Deck Half NW (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))

    prism_esu(b, "Deck_NW", "alien_copper", [(0, 0), (1, 0), (0, 1)], -0.040, 0.000, bevel_xy=0.012, bevel_z=0.010)
    box_esu(b, "Seam_N", "alien_survey_dark", 0.004, 0.002, -0.004, 0.98, 0.016, 0.004, bevel=0.003)
    box_esu(b, "Seam_W", "alien_survey_dark", 0.002, 0.016, -0.004, 0.016, 0.98, 0.004, bevel=0.003)
    # Raised beveled bronze lip along diagonal + dual dark recessed channels
    prism_esu(b, "Diag_Lip", "brass", [(1.0, 0.0), (0.0, 1.0), (0.0, 0.90), (0.90, 0.0)], -0.004, 0.022, bevel_xy=0.008, bevel_z=0.007)
    prism_esu(b, "Groove_Outer", "alien_survey_dark", [(0.86, 0.0), (0.0, 0.86), (0.0, 0.80), (0.80, 0.0)], -0.004, 0.006, bevel_xy=0.004, bevel_z=0.003)
    prism_esu(b, "Groove_Inner", "alien_deep", [(0.70, 0.0), (0.0, 0.70), (0.0, 0.65), (0.65, 0.0)], -0.004, 0.006, bevel_xy=0.004, bevel_z=0.003)
    # Warm amber guide beacons set in the diagonal lip & NW corner + recessed flush deck port
    b.rattle("bolt_ring", "alien_survey_dark", pt(0.26, 0.26, 0.004), (0.34, 0.34, 0.020))
    b.lathe_z("Center_Beacon", "glow_amber", [(0.10, 0.00), (0.092, 0.052), (0.05, 0.080), (0.02, 0.088)], center=pt(0.45, 0.45, 0.0), segs=20)
    b.lathe_z("Corner_Beacon", "glow_amber", [(0.06, 0.00), (0.052, 0.036), (0.02, 0.052)], center=pt(0.08, 0.08, 0.0), segs=16)

    b.export_stage({"category": "alien_interior", "original": "cache/fidelity/baked/UINT1_13.glb"})


def build_uint1_14():
    """Alien Interior SE Half-Deck Edge Plate (SW-NE diagonal cut, bronze kerb & sunken sub-plates)."""
    b = AAABench("UINT1_14", "Alien Interior Deck Edge SE (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))

    prism_esu(b, "Deck_SE", "alien_copper", [(1, 0), (1, 1), (0, 1)], -0.040, 0.000, bevel_xy=0.012, bevel_z=0.010)
    prism_esu(b, "Diag_Kerb", "brass", [(0.0, 1.0), (0.05, 1.0), (1.0, 0.05), (1.0, 0.0)], -0.004, 0.028, bevel_xy=0.008, bevel_z=0.008)
    prism_esu(b, "Kerb_Glow_Slot", "glow_amber", [(0.04, 0.98), (0.065, 0.98), (0.98, 0.065), (0.98, 0.04)], 0.024, 0.034, bevel_xy=0.004, bevel_z=0.003)

    # Sunken darker armored deck sub-panels + micro amber guide studs
    for idx, (e0, s0, w) in enumerate([(0.30, 0.78, 0.17), (0.55, 0.55, 0.17), (0.78, 0.30, 0.17), (0.56, 0.80, 0.16), (0.80, 0.56, 0.16)]):
        box_esu(b, f"Inset_Plate_{idx}", "alien_survey_dark", e0, s0, -0.006, e0 + w, s0 + w, 0.005, bevel=0.006)
    for idx, (le, ls) in enumerate([(0.47, 0.75), (0.75, 0.47), (0.86, 0.86)]):
        b.lathe_z(f"Deck_Stud_{idx}", "glow_amber", [(0.038, 0.0), (0.034, 0.024), (0.014, 0.030)], center=pt(le, ls, 0.0), segs=16)

    b.export_stage({"category": "alien_interior", "original": "cache/fidelity/baked/UINT1_14.glb"})


def build_uint1_15():
    """Alien Interior Grav-Lift Deck Pad (bronze deck plate with glowing concentric emitter rings!).
    Baked bounds: x:[0..2], y:[-0.10..0.10], z:[0..2]
    """
    b = AAABench("UINT1_15", "Alien Interior Grav-Lift Floor Pad (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    cx, cy = 1.0, -1.0

    box_esu(b, "Lift_Deck", "alien_copper", 0.00, 0.00, -0.040, 1.00, 1.00, 0.000, bevel=0.014)
    box_esu(b, "Seam_N", "alien_survey_dark", 0.004, 0.002, -0.004, 0.996, 0.018, 0.005, bevel=0.003)
    box_esu(b, "Seam_W", "alien_survey_dark", 0.002, 0.016, -0.004, 0.018, 0.996, 0.005, bevel=0.003)

    # Outer Rattle machined grav-iris bezel + stepped concentric glowing amber-gold lift emitter discs!
    b.rattle("alien_grav_iris", "brass", (cx, cy, 0.024), (1.92, 1.92, 0.052))
    b.rattle("alien_coil_ring", "alien_copper", (cx, cy, 0.036), (1.42, 1.42, 0.056))
    for idx, (rad, h_m, paint) in enumerate([
        (0.76, 0.058, "brass"),
        (0.56, 0.072, "glow_amber"),
        (0.32, 0.092, "glow_white"),
    ]):
        zb = -0.003 * (idx + 1)
        ri = 0.04 + 0.02 * idx
        b.lathe_z(
            f"Lift_Disc_{idx}", paint,
            [(rad, zb), (rad, h_m - 0.008), (rad - 0.02, h_m), (ri, h_m), (ri, zb)],
            center=(cx, cy, 0.0), segs=36,
        )
    # 4 corner amber guide beacons
    for idx, (ce, cs) in enumerate([(0.08, 0.08), (0.92, 0.08), (0.08, 0.92), (0.92, 0.92)]):
        b.lathe_z(f"Lift_Corner_{idx}", "glow_amber", [(0.072, 0.00), (0.064, 0.032), (0.024, 0.042)], center=pt(ce, cs, 0.0), segs=16)

    b.export_stage({"category": "alien_interior", "original": "cache/fidelity/baked/UINT1_15.glb"})


def build_uint1_16():
    """Alien Interior Panelled Bronze Deck Plate (sunken cross sub-plates & perimeter amber lamps)."""
    b = AAABench("UINT1_16", "Alien Interior Panelled Deck Plate (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))

    box_esu(b, "Deck_Plate", "alien_copper", 0.00, 0.00, -0.040, 1.00, 1.00, 0.000, bevel=0.014)
    box_esu(b, "Seam_N", "alien_survey_dark", 0.004, 0.002, -0.004, 0.996, 0.018, 0.005, bevel=0.003)
    box_esu(b, "Seam_W", "alien_survey_dark", 0.002, 0.016, -0.004, 0.018, 0.996, 0.005, bevel=0.003)
    # 4 sunken darker quadrant panels forming an armored cross channel
    for idx, (e0, s0, e1, s1) in enumerate([
        (0.10, 0.10, 0.43, 0.43), (0.57, 0.10, 0.90, 0.43),
        (0.10, 0.57, 0.43, 0.90), (0.57, 0.57, 0.90, 0.90),
    ]):
        box_esu(b, f"Quad_Inset_{idx}", "alien_survey_dark", e0, s0, -0.008, e1, s1, 0.006, bevel=0.007)
    # Center flush armored latch boss + perimeter amber edge guide lamps
    b.rattle("bolt_ring", "brass", pt(0.50, 0.50, 0.012), (0.28, 0.28, 0.026))
    for idx, (le, ls) in enumerate([
        (0.05, 0.95), (0.95, 0.05), (0.78, 0.96), (0.68, 0.96), (0.96, 0.78), (0.96, 0.68), (0.94, 0.94),
    ]):
        box_esu(b, f"Edge_Lamp_{idx}", "glow_amber", le - 0.032, ls - 0.022, -0.002, le + 0.032, ls + 0.022, 0.010, bevel=0.005)

    b.export_stage({"category": "alien_interior", "original": "cache/fidelity/baked/UINT1_16.glb"})


# ==============================================================================
# UINT1_17 & UINT1_18 (INTERIOR DIAGONAL WALL SW-NE INTACT & WRECKED)
# ==============================================================================

def build_uint1_17():
    """Alien Interior Diagonal Bulkhead Wall SW-NE facing SE (chevron ribs, amber strip & end lamp pillars).
    Baked bounds: x:[-0.12..2.12], y:[0..2.40], z:[-0.12..2.12]
    """
    b = AAABench("UINT1_17", "Alien Interior Diagonal Bulkhead Wall (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))

    # Diagonal line from SW (0, 1) to NE (1, 0), facing SE (+1, +1)
    F = HullFace((0.0, 1.0), (1.0, 0.0), (1.0, 1.0), 1.0)
    n0 = -0.375  # d=0 on wall line

    def dbox(name, paint, t0, t1, u0, u1, d0, d1, bevel=0.010):
        # Convert diagonal offset (where original P(t,n) had n_vec = (0.5, 0.5) => length sqrt(0.5))
        return face_box(b, name, paint, F, t0, t1, u0, u1, n0 + d0 * 0.7071, n0 + d1 * 0.7071, bevel=bevel)

    # Main bulkhead body + pale top cap + glowing amber upper light bar + vertical framing ribs
    dbox("Diag_Bulkhead", "alien_hull", 0.00, 1.00, 0.00, 0.94, -0.12, 0.05, bevel=0.014)
    dbox("Diag_Cap", "alien_light", 0.00, 1.00, 0.935, 1.00, -0.12, 0.065, bevel=0.012)
    dbox("Diag_Glow_Strip", "glow_amber", 0.11, 0.89, 0.890, 0.936, 0.044, 0.068, bevel=0.006)
    dbox("Diag_Frame_W", "alien_light", 0.10, 0.135, 0.17, 0.936, 0.042, 0.074, bevel=0.008)
    dbox("Diag_Frame_E", "alien_light", 0.865, 0.90, 0.17, 0.936, 0.042, 0.074, bevel=0.008)

    # Central sculpted chevron crest + boss & Rattle centerpiece
    dbox("Chevron_Boss", "alien_light", 0.40, 0.60, 0.65, 0.81, 0.042, 0.082, bevel=0.010)
    face_rattle(b, "alien_console_bezel", "alien_deep", F, 0.50, 0.73, n0 + 0.058, 0.44, 0.34, 0.045)
    for side in (0, 1):
        tm = (lambda t: t) if side == 0 else (lambda t: 1.0 - t)
        b.capsule(f"Chev_Hi_{side}", "alien_light", F.pos(tm(0.42), 0.70, n0 + 0.048), F.pos(tm(0.14), 0.50, n0 + 0.048), 0.042, 0.038, segs=12, rings_cap=3)
        b.capsule(f"Chev_Lo_{side}", "alien_light", F.pos(tm(0.48), 0.60, n0 + 0.048), F.pos(tm(0.14), 0.37, n0 + 0.048), 0.042, 0.038, segs=12, rings_cap=3)
        b.capsule(f"Chev_Up_{side}", "alien_light", F.pos(tm(0.42), 0.78, n0 + 0.048), F.pos(tm(0.36), 0.90, n0 + 0.048), 0.034, 0.030, segs=10, rings_cap=3)
    # Recessed lower center Rattle bio-vent
    face_rattle(b, "alien_bio_vent", "alien_deep", F, 0.50, 0.32, n0 + 0.045, 0.92, 0.36, 0.042)

    # Lower armored plinth studded with amber & cyan guide lamps
    dbox("Diag_Plinth", "alien_light", 0.04, 0.96, 0.00, 0.155, 0.045, 0.195, bevel=0.012)
    for idx, (t, col) in enumerate([
        (0.17, "glow_amber"), (0.38, "glow_cyan"), (0.44, "glow_amber"),
        (0.56, "glow_amber"), (0.62, "glow_cyan"), (0.83, "glow_amber"),
    ]):
        dbox(f"Plinth_Lamp_{idx}", col, t - 0.020, t + 0.020, 0.04, 0.108, 0.185, 0.214, bevel=0.005)

    # Twin end lamp pillars (dark navy with amber lamps alternating with bronze spacer blocks)
    for pi, (t0, t1) in enumerate([(0.00, 0.10), (0.90, 1.00)]):
        dbox(f"End_Pillar_{pi}", "alien_survey_dark", t0, t1, 0.16, 0.94, 0.045, 0.088, bevel=0.010)
        tc = (t0 + t1) * 0.5
        for li, u in enumerate((0.22, 0.40, 0.58, 0.76)):
            dbox(f"End_Lamp_{pi}_{li}", "glow_amber", tc - 0.028, tc + 0.028, u - 0.034, u + 0.034, 0.078, 0.106, bevel=0.005)
            dbox(f"End_Spacer_{pi}_{li}", "alien_copper", tc - 0.028, tc + 0.028, u + 0.044, u + 0.108, 0.078, 0.100, bevel=0.005)

    b.export_stage({"category": "alien_interior", "original": "cache/fidelity/baked/UINT1_17.glb"})


def build_uint1_18():
    """Wrecked Alien Interior Diagonal Bulkhead Wall (low jagged stump & fallen rim plates).
    Baked bounds: x:[-0.10..2.06], y:[0..0.46], z:[-0.10..2.06]
    """
    b = AAABench("UINT1_18", "Alien Interior Diagonal Wall Wrecked (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    rng = random.Random(118)
    F = HullFace((0.0, 1.0), (1.0, 0.0), (1.0, 1.0), 1.0)
    n0 = -0.375

    def dbox(name, paint, t0, t1, u0, u1, d0, d1, bevel=0.010):
        return face_box(b, name, paint, F, t0, t1, u0, u1, n0 + d0 * 0.7071, n0 + d1 * 0.7071, bevel=bevel)

    # Low cracked diagonal plinth & scorched bulkhead stub
    dbox("Wreck_Base", "alien_survey_dark", 0.02, 0.98, 0.00, 0.075, -0.10, 0.16, bevel=0.010)
    # 8 ragged sheared diagonal bulkhead wall stumps (max height ~0.44m = u=0.183)
    stump_h = [0.180, 0.140, 0.165, 0.120, 0.155, 0.175, 0.130, 0.170]
    for i, hu in enumerate(stump_h):
        t0 = 0.02 + i * 0.12
        dbox(f"Diag_Stump_{i}", "alien_hull" if i % 2 == 0 else "alien_deep", t0, t0 + 0.118, 0.04, hu, -0.09, 0.05, bevel=0.008)

    # Fallen pale cap fragments, bent copper ribs & glowing debris along both sides of the diagonal
    for i in range(12):
        t = rng.uniform(0.08, 0.92)
        d = rng.uniform(-0.18, 0.24)
        pe, ps, _ = F.esu(t, 0.0, n0 + d * 0.7071)
        paint = ["alien_light", "alien_hull", "alien_deep", "alien_survey_dark", "alien_copper"][i % 5]
        shard_esu(b, rng, f"Diag_Shard_{i}", paint, pe, ps, 0.008, rng.uniform(0.08, 0.15), rng.uniform(0.06, 0.11), rng.uniform(0.025, 0.055), tilt_deg=24.0)

    for idx, t in enumerate((0.26, 0.54, 0.78)):
        b.sphere_sculpt(f"Diag_Ember_{idx}", "glow_amber", F.pos(t, 0.12, n0 + 0.03), (0.045, 0.045, 0.035), segs=12, rings_v=8)

    b.export_stage({"category": "alien_interior", "original": "cache/fidelity/baked/UINT1_18.glb"})


WAVE4_ITEMS = {
    "UINT1_00": (build_uint1_00, 1.15, 0xAAAF0400),
    "UINT1_01": (build_uint1_01, 1.30, 0xAAAF0401),
    "UINT1_02": (build_uint1_02, 1.15, 0xAAAF0402),
    "UINT1_03": (build_uint1_03, 1.30, 0xAAAF0403),
    "UINT1_04": (build_uint1_04, 1.30, 0xAAAF0404),
    "UINT1_05": (build_uint1_05, 1.25, 0xAAAF0405),
    "UINT1_06": (build_uint1_06, 1.25, 0xAAAF0406),
    "UINT1_07": (build_uint1_07, 1.15, 0xAAAF0407),
    "UINT1_08": (build_uint1_08, 1.15, 0xAAAF0408),
    "UINT1_09": (build_uint1_09, 1.15, 0xAAAF0409),
    "UINT1_10": (build_uint1_10, 1.15, 0xAAAF0410),
    "UINT1_11": (build_uint1_11, 1.20, 0xAAAF0411),
    "UINT1_12": (build_uint1_12, 1.20, 0xAAAF0412),
    "UINT1_13": (build_uint1_13, 1.25, 0xAAAF0413),
    "UINT1_14": (build_uint1_14, 1.25, 0xAAAF0414),
    "UINT1_15": (build_uint1_15, 1.25, 0xAAAF0415),
    "UINT1_16": (build_uint1_16, 1.25, 0xAAAF0416),
    "UINT1_17": (build_uint1_17, 1.10, 0xAAAF0417),
    "UINT1_18": (build_uint1_18, 1.25, 0xAAAF0418),
}

RECIPES = WAVE4_ITEMS
