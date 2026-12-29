"""Wave 1 Alien USO Fleet AAA 4K Remodels (14 tiles: completing UINT2, UINT3, and UFOBITS).

Targets:
  - UINT2 (3 remaining): UINT2_01, UINT2_03, UINT2_08
  - UINT3 (7 remaining): UINT3_03, UINT3_04, UINT3_06, UINT3_07, UINT3_08, UINT3_09, UINT3_10
  - UFOBITS (all 4):     UFOBITS_00, UFOBITS_01, UFOBITS_02, UFOBITS_03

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
    BAKED,
    TX,
    TZ,
    bar_esu,
    box_esu,
    has_rattle,
    jagged_plate_esu,
    pipe_esu,
    prism_esu,
    pt,
    shard_esu,
)


# ==============================================================================
# UINT2 REMAINING (3 WRECKED MACHINERY TILES)
# ==============================================================================

def build_uint2_01():
    """Destroyed Alien Ion Power Column (jagged reactor stump, broken copper fins & plasma embers).
    Baked bounds: x:[0.12..1.96], y_up:[0.00..0.74], z:[0.08..1.92]
    """
    b = AAABench("UINT2_01", "Alien Ion Power Column Wrecked (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    cx, cy = 1.0, -1.0
    rng = random.Random(201)

    # Heavy octagonal plinth (matching intact UINT2_00) + scorched core basin
    b.lathe_z(
        "Wreck_Plinth", "alien_survey_dark",
        [(0.86, 0.00), (0.86, 0.11), (0.78, 0.14), (0.64, 0.14), (0.64, 0.00)],
        center=(cx, cy, 0.0), segs=8, sharp=28.0,
    )
    b.rattle("alien_rib_collar", "alien_deep", (cx, cy, 0.14), (1.36, 1.36, 0.12))
    b.lathe_z(
        "Scorched_Core", "hull_void",
        [(0.58, 0.02), (0.58, 0.16), (0.36, 0.30), (0.14, 0.36), (0.04, 0.36)],
        center=(cx, cy, 0.0), segs=24,
    )
    # Fractured Rattle coil ring tilted inside the broken crater + glowing dying plasma embers
    b.rattle("alien_coil_ring", "alien_copper", (cx - 0.06, cy + 0.04, 0.28), (0.98, 0.98, 0.14), rot=(14, -10, 22))
    for i, (ox, oy, oz, rad) in enumerate([
        (-0.18, 0.10, 0.30, 0.065), (0.16, -0.12, 0.28, 0.058),
        (0.04, 0.20, 0.26, 0.050), (-0.12, -0.18, 0.24, 0.054),
    ]):
        b.sphere_sculpt(f"Core_Ember_{i}", "glow_amber" if i % 2 == 0 else "glow_cyan", (cx + ox, cy + oy, oz), (rad, rad * 1.1, rad * 0.7), segs=16, rings_v=10)

    # Ring of 10 ragged sheared-off alien bioalloy drum staves around the crater rim
    for i in range(10):
        ang = i * math.tau / 10.0 + 0.15
        h = rng.uniform(0.18, 0.44)
        px = cx + 0.68 * math.cos(ang)
        py = cy + 0.68 * math.sin(ang)
        b.block(
            f"Drum_Stump_{i}", "alien_hull" if i % 2 == 0 else "alien_deep",
            (px, py, 0.12 + h * 0.5), (0.10, 0.32, h),
            bevel=0.02, rot=(rng.uniform(-12, 12), rng.uniform(-12, 12), math.degrees(ang)),
        )

    # Two snapped bronze heat-radiator stanchion fins still protruding (NW and SE) with glowing orange cells
    for idx, (ang_deg, h_fin) in enumerate([(135.0, 0.68), (-45.0, 0.50)]):
        ang = math.radians(ang_deg)
        fx, fy = cx + 0.74 * math.cos(ang), cy + 0.74 * math.sin(ang)
        b.block(f"Snapped_Fin_{idx}", "alien_copper", (fx, fy, 0.05 + h_fin * 0.5), (0.38, 0.18, h_fin), bevel=0.025, rot=(0, 0, ang_deg))
        for j in range(2):
            b.block(f"Fin_Cell_{idx}_{j}", "glow_amber", (cx + 0.80 * math.cos(ang), cy + 0.80 * math.sin(ang), 0.18 + j * 0.16), (0.18, 0.21, 0.055), bevel=0.01, rot=(0, 0, ang_deg))

    # Fallen radiator fin lying flat toward SE corner (extends x to ~1.92, z to ~1.88)
    b.block("Fallen_Fin", "alien_copper", (1.54, -1.52, 0.075), (0.64, 0.22, 0.11), bevel=0.02, rot=(6, -4, -42))
    for j in range(3):
        off = -0.18 + j * 0.18
        b.block(f"Fallen_Cell_{j}", "glow_amber", (1.54 + off * 0.74, -1.52 + off * 0.67, 0.135), (0.10, 0.14, 0.03), bevel=0.008, rot=(6, -4, -42))

    # Torn copper power cables arcing out of the blown reactor core
    for k in range(3):
        ang = k * 2.1 + 0.4
        b.tube(
            f"Torn_Conduit_{k}", "alien_copper",
            [
                (cx + 0.22 * math.cos(ang), cy + 0.22 * math.sin(ang), 0.26),
                (cx + 0.46 * math.cos(ang + 0.2), cy + 0.46 * math.sin(ang + 0.2), 0.48),
                (cx + 0.68 * math.cos(ang + 0.4), cy + 0.68 * math.sin(ang + 0.4), 0.18),
            ],
            radius=0.034, segs=10,
        )

    # Scattered cap plates & armor shards around perimeter (strictly inside [0.16..1.92] x [-1.88..-0.14])
    for i, (se, ss, p) in enumerate([
        (0.24, 0.64, "alien_survey_dark"), (0.76, 0.28, "alien_light"),
        (0.32, 0.24, "alien_hull"), (0.52, 0.84, "alien_survey_dark"),
        (0.18, 0.42, "alien_copper"), (0.86, 0.56, "alien_deep"),
    ]):
        shard_esu(b, rng, f"Debris_{i}", p, se, ss, 0.01, 0.11, 0.08, 0.035, tilt_deg=22.0)

    b.export_stage({"category": "alien_interior", "original": "project/meshes/terrain/UINT2_01.glb"})


def build_uint2_03():
    """Destroyed Alien Conduit/Dish Column (low sheared stump, cracked dome shell & fallen sensor mast).
    Baked bounds: x:[0.16..1.84], y_up:[0.00..0.45], z:[0.08..1.92]
    """
    b = AAABench("UINT2_03", "Alien Column Wrecked (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    cx, cy = 1.0, -1.0
    rng = random.Random(203)

    # Low bolted octagonal foot & scorched center heap
    b.rattle("bolt_ring", "alien_survey_dark", (cx, cy, 0.06), (1.56, 1.56, 0.12))
    b.lathe_z(
        "Wreck_Heap", "alien_deep",
        [(0.64, 0.04), (0.58, 0.14), (0.38, 0.24), (0.14, 0.28), (0.04, 0.28)],
        center=(cx, cy, 0.0), segs=24,
    )

    # Sheared jagged rim of column casing
    for i in range(9):
        ang = i * math.tau / 9.0 + 0.2
        h = rng.uniform(0.14, 0.34)
        px = cx + 0.66 * math.cos(ang)
        py = cy + 0.66 * math.sin(ang)
        b.block(
            f"Stump_Wall_{i}", "alien_hull" if i % 2 == 0 else "alien_light",
            (px, py, 0.08 + h * 0.5), (0.09, 0.34, h),
            bevel=0.02, rot=(rng.uniform(-16, 16), rng.uniform(-16, 16), math.degrees(ang)),
        )

    # Cracked dark-blue dome collar pieces fallen behind (NW quadrant)
    for i in range(4):
        ang = math.radians(115 + i * 32)
        b.block(
            f"Cap_Shell_{i}", "alien_survey_dark",
            (cx + 0.58 * math.cos(ang), cy + 0.58 * math.sin(ang), 0.16),
            (0.16, 0.32, 0.24), bevel=0.03,
            rot=(rng.uniform(-22, 22), rng.uniform(-22, 22), math.degrees(ang)),
        )

    # Fallen sensor transceiver mast lying diagonally toward SE (z up to 0.42m) with still-glowing lime beacons!
    b.capsule("Fallen_Mast_Root", "alien_light", (0.86, -0.86, 0.28), (1.28, -1.32, 0.20), 0.12, 0.095, segs=18)
    b.capsule("Fallen_Mast_Tip", "alien_hull", (1.24, -1.28, 0.21), (1.62, -1.72, 0.10), 0.085, 0.055, segs=18)
    b.rattle("alien_coil_ring", "alien_copper", (1.16, -1.18, 0.24), (0.34, 0.34, 0.10), rot=(72, 12, -45))
    b.sphere_sculpt("Mast_Lamp_Tip", "glow_lime", (1.64, -1.74, 0.11), (0.085, 0.085, 0.085), segs=18, rings_v=12)
    b.sphere_sculpt("Mast_Lamp_Mid", "glow_cyan", (1.18, -1.20, 0.34), (0.070, 0.070, 0.065), segs=16, rings_v=10)

    # Broken debris & twisted copper conduit around the perimeter
    b.tube("Wreck_Pipe", "alien_copper", [(0.68, -0.78, 0.18), (0.48, -0.96, 0.36), (0.36, -1.26, 0.12)], radius=0.038, segs=12)
    for i, (se, ss, p) in enumerate([
        (0.24, 0.30, "alien_hull"), (0.76, 0.24, "alien_deep"),
        (0.28, 0.78, "alien_light"), (0.78, 0.64, "alien_survey_dark"),
        (0.50, 0.14, "alien_copper"), (0.46, 0.86, "alien_hull"),
    ]):
        shard_esu(b, rng, f"Debris_{i}", p, se, ss, 0.01, 0.10, 0.07, 0.032, tilt_deg=24.0)

    b.export_stage({"category": "alien_interior", "original": "project/meshes/terrain/UINT2_03.glb"})


def build_uint2_08():
    """Destroyed Alien Navigation/Command Console (burst pale-cyan casing, spilled internals & glowing embers).
    Baked bounds: x:[-0.08..1.96], y_up:[0.00..0.82], z:[0.12..1.98]
    """
    b = AAABench("UINT2_08", "Alien Console Wrecked (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    rng = random.Random(208)

    # Low cracked pedestal bed & scorched under-chassis
    prism_esu(
        b, "Wreck_Bed", "alien_survey_dark",
        [(0.04, 0.38), (0.28, 0.18), (0.82, 0.16), (0.95, 0.30), (0.95, 0.88), (0.58, 0.96), (0.04, 0.94)],
        0.00, 0.055, bevel_xy=0.02, bevel_z=0.015,
    )
    # Broken buckled outer console skirting along front (S) and east sides
    box_esu(b, "Rim_Front_W", "alien_light", 0.03, 0.86, 0.00, 0.48, 0.97, 0.09, bevel=0.018, rot=(-10, 0, 0))
    box_esu(b, "Rim_Front_E", "alien_hull", 0.50, 0.88, 0.00, 0.96, 0.98, 0.08, bevel=0.018, rot=(-16, 4, 0))
    box_esu(b, "Rim_East", "alien_light", 0.88, 0.24, 0.00, 0.97, 0.86, 0.08, bevel=0.018, rot=(0, -12, 0))

    # Jagged standing corner stumps (SW and NE) + tall jagged rear casing shard reaching y=0.80m!
    box_esu(b, "Corner_SW", "alien_survey_light", 0.00, 0.84, 0.00, 0.10, 0.97, 0.22, bevel=0.018)
    box_esu(b, "Corner_NE", "alien_light", 0.86, 0.16, 0.00, 0.96, 0.28, 0.24, bevel=0.018)
    # Tall jagged back-left shard (reaches z = 0.80m = u=0.333)
    prism_esu(b, "Back_Shard_Base", "alien_light", [(0.14, 0.30), (0.28, 0.26), (0.30, 0.38), (0.16, 0.42)], 0.02, 0.20, bevel_xy=0.012)
    prism_esu(b, "Back_Shard_Mid", "alien_survey_light", [(0.16, 0.31), (0.25, 0.28), (0.27, 0.36), (0.18, 0.39)], 0.18, 0.30, bevel_xy=0.010, rot=(6, -8, 4))
    prism_esu(b, "Back_Shard_Tip", "alien_survey_light", [(0.18, 0.32), (0.23, 0.30), (0.24, 0.35), (0.19, 0.37)], 0.28, 0.335, bevel_xy=0.006, rot=(10, -12, 8))

    # Tipped shattered console bezel & Rattle diagnostic frame + spilled dark-blue processor modules
    b.rattle("alien_console_bezel", "alien_survey_dark", (1.28, -1.06, 0.22), (0.58, 0.46, 0.10), rot=(16, -22, 28))
    b.rattle("alien_bio_vent", "alien_deep", (0.48, -1.46, 0.16), (0.56, 0.30, 0.09), rot=(-18, 14, -24))
    for i, (me, ms, mw, md, mh) in enumerate([
        (0.38, 0.50, 0.18, 0.14, 0.11),
        (0.58, 0.64, 0.16, 0.12, 0.09),
        (0.28, 0.68, 0.14, 0.11, 0.08),
        (0.52, 0.36, 0.15, 0.11, 0.10),
    ]):
        shard_esu(b, rng, f"Core_Module_{i}", "alien_belly" if i % 2 == 0 else "alien_deep", me, ms, 0.04, mw, md, mh, tilt_deg=18.0)

    # Torn copper cable harnesses & live sparking orange/cyan embers
    for k, pts_c in enumerate([
        [(0.34, 0.46, 0.10), (0.48, 0.56, 0.20), (0.64, 0.72, 0.08)],
        [(0.58, 0.40, 0.10), (0.44, 0.64, 0.18), (0.26, 0.76, 0.07)],
        [(0.24, 0.44, 0.14), (0.36, 0.52, 0.24), (0.50, 0.48, 0.12)],
    ]):
        pipe_esu(b, f"Torn_Cable_{k}", "alien_copper", pts_c, radius_m=0.028, segs=10)

    for i, (ee, es, eu, col) in enumerate([
        (0.32, 0.56, 0.14, "glow_amber"), (0.54, 0.50, 0.16, "glow_amber"),
        (0.62, 0.68, 0.12, "glow_cyan"), (0.44, 0.72, 0.11, "glow_amber"),
        (0.72, 0.56, 0.13, "glow_red"),
    ]):
        b.sphere_sculpt(f"Console_Ember_{i}", col, pt(ee, es, eu), (0.048, 0.048, 0.042), segs=14, rings_v=10)

    for i, (se, ss, p) in enumerate([
        (0.14, 0.22, "alien_light"), (0.76, 0.38, "alien_hull"),
        (0.80, 0.76, "alien_survey_light"), (0.12, 0.58, "alien_deep"),
    ]):
        shard_esu(b, rng, f"Panel_Frag_{i}", p, se, ss, 0.03, 0.12, 0.09, 0.032, tilt_deg=26.0)

    b.export_stage({"category": "alien_interior", "original": "project/meshes/terrain/UINT2_08.glb"})


# ==============================================================================
# UINT3 REMAINING (7 INTERIOR DOOR/POST/SPARKLE TILES)
# ==============================================================================

def _build_uint3_door_open(key: str, west: bool):
    """Retracted Alien Bulkhead Pressure Door Sill (matches UINT3_02 / UINT3_05 threshold!).
    North (UINT3_03): x:[-0.06..2.00], y:[0.00..0.13], z:[0.00..0.26]
    West  (UINT3_06): x:[0.00..0.26],  y:[0.00..0.13], z:[-0.06..2.00]
    """
    label = f"Alien Bulkhead Door Open {'West' if west else 'North'} (AAA 4K)"
    b = AAABench(key, label)
    b.set_node("Hull", (0.0, 0.0, 0.0))

    def sbox(name, paint, a0, d0, u0, a1, d1, u1, bevel=0.010):
        if west:
            return box_esu(b, name, paint, d0, a0, u0, d1, a1, u1, bevel=bevel)
        return box_esu(b, name, paint, a0, d0, u0, a1, d1, u1, bevel=bevel)

    # Heavy armored threshold plate matching closed door sill
    sbox("Sill_Base", "alien_survey_dark", -0.028, 0.002, 0.000, 0.998, 0.128, 0.030, bevel=0.012)
    # Rear locking rail + recessed pneumatic track channel + glowing alien teal/cyan pressure lip
    sbox("Rail_Back", "alien_deep", -0.025, 0.002, 0.026, 0.995, 0.024, 0.052, bevel=0.006)
    sbox("Track_Bed", "hull_void", -0.020, 0.024, 0.024, 0.990, 0.096, 0.038, bevel=0.004)
    sbox("Track_Guide", "alien_belly", -0.015, 0.036, 0.034, 0.985, 0.084, 0.046, bevel=0.004)
    sbox("Sill_Lip", "alien_light", -0.025, 0.094, 0.026, 0.995, 0.128, 0.053, bevel=0.007)
    # Recessed glowing threshold status strip along inner lip
    sbox("Threshold_Glow", "glow_cyan", 0.08, 0.114, 0.036, 0.90, 0.129, 0.050, bevel=0.004)
    # 5 heavy machined bronze door-track roller bearings + clamping end stops
    for i, a in enumerate((0.10, 0.30, 0.50, 0.70, 0.90)):
        sbox(f"Track_Roller_{i}", "alien_copper", a - 0.022, 0.036, 0.040, a + 0.022, 0.082, 0.055, bevel=0.006)
    for idx, a in enumerate((-0.01, 0.98)):
        sbox(f"End_Stop_{idx}", "steel", a - 0.014, 0.010, 0.028, a + 0.014, 0.118, 0.054, bevel=0.006)

    b.export_stage({"category": "alien_interior", "original": f"project/meshes/terrain/{key}.glb"})


def build_uint3_03():
    _build_uint3_door_open("UINT3_03", west=False)


def build_uint3_06():
    _build_uint3_door_open("UINT3_06", west=True)


def _build_uint3_door_wreck(key: str, west: bool):
    """Wrecked Alien Bulkhead Pressure Door (blown-out bronze door plates & bent ribs along wall line).
    North (UINT3_04): x:[0.16..1.93], y:[0.00..0.24], z:[-0.05..0.62]
    West  (UINT3_07): x:[-0.08..0.66], y:[0.00..0.24], z:[0.21..1.90]
    """
    label = f"Alien Bulkhead Door Wrecked {'West' if west else 'North'} (AAA 4K)"
    b = AAABench(key, label)
    b.set_node("Hull", (0.0, 0.0, 0.0))
    rng = random.Random(307 if west else 304)

    def place_es(a, d):
        return (d, a) if west else (a, d)

    # Cracked scorched threshold sill remnant
    e0, s0 = place_es(0.10, 0.00)
    e1, s1 = place_es(0.95, 0.14)
    box_esu(b, "Broken_Sill", "alien_survey_dark", e0, s0, 0.00, e1, s1, 0.028, bevel=0.008)

    # High pile of torn interlocking bronze bulkhead door halves near west/north end
    hero_shards = [
        (0.17, 0.08, 0.16, 0.11, 0.090, "alien_copper"),
        (0.26, 0.16, 0.15, 0.11, 0.072, "brass"),
        (0.21, 0.03, 0.14, 0.09, 0.098, "alien_hull"),
        (0.36, 0.11, 0.15, 0.10, 0.064, "alien_copper"),
        (0.48, 0.07, 0.14, 0.09, 0.052, "alien_deep"),
        (0.60, 0.13, 0.14, 0.10, 0.048, "alien_copper"),
        (0.74, 0.06, 0.13, 0.08, 0.044, "brass"),
        (0.86, 0.05, 0.12, 0.08, 0.038, "alien_survey_dark"),
    ]
    for i, (a, d, wa, wd, hu, paint) in enumerate(hero_shards):
        ee, ss = place_es(a, d)
        se, sd = (wd, wa) if west else (wa, wd)
        shard_esu(b, rng, f"Door_Plate_{i}", paint, ee, ss, 0.01, se, sd, hu, tilt_deg=18.0)

    # Scattered smaller debris & scorched slag along spread (narrows toward far end, matching baked bounds!)
    mats = ["alien_copper", "alien_deep", "alien_survey_dark", "brass", "alien_hull"]
    for i in range(14):
        a = rng.uniform(0.14, 0.94)
        spread = 0.07 + 0.22 * min(1.0, max(0.0, (1.0 - a) / 0.45))
        d = rng.uniform(0.01, spread)
        ee, ss = place_es(a, d)
        shard_esu(b, rng, f"Door_Frag_{i}", mats[i % len(mats)], ee, ss, 0.005, rng.uniform(0.06, 0.11), rng.uniform(0.05, 0.08), rng.uniform(0.022, 0.045), tilt_deg=24.0)

    # Shattered half of the Rattle grav-iris lock lying tilted in the debris + glowing dead lock core
    le, ls = place_es(0.28, 0.14)
    b.rattle("alien_grav_iris", "alien_copper", pt(le, ls, 0.05), (0.48, 0.48, 0.07), rot=(18, -14, 35))
    ge, gs = place_es(0.28, 0.14)
    b.sphere_sculpt("Broken_Lock_Core", "glow_amber", pt(ge, gs, 0.065), (0.06, 0.06, 0.04), segs=14, rings_v=10)

    # Three bent metallic door reinforcing ribs arcing out of the heap
    for idx, (a, d) in enumerate(((0.30, 0.06), (0.54, 0.12), (0.76, 0.04))):
        pts_rib = [
            (*place_es(a, d), 0.014),
            (*place_es(a + 0.08, d + 0.05), 0.062),
            (*place_es(a + 0.16, d + 0.02), 0.016),
        ]
        pipe_esu(b, f"Bent_Rib_{idx}", "alien_light", pts_rib, radius_m=0.022, segs=10)

    b.export_stage({"category": "alien_interior", "original": f"project/meshes/terrain/{key}.glb"})


def build_uint3_04():
    _build_uint3_door_wreck("UINT3_04", west=False)


def build_uint3_07():
    _build_uint3_door_wreck("UINT3_07", west=True)


def build_uint3_08():
    """Alien Ion Energy Sparkles / Loose Zrbite Plasma Anomaly Field.
    Exact baked bounds: x:[0.149..1.793], y_up:[0.331..1.911], z:[0.175..1.831]
    """
    b = AAABench("UINT3_08", "Alien Ion Energy Sparkles Anomaly (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))

    # Build a dramatic 3D cluster of glowing bioluminescent Zrbite plasma star-glints,
    # faceted energy crystals, and ionized cyan/violet/white discharge arcs spanning exact baked volume!
    def star_glint(idx: int, x: float, y: float, z: float, r: float, core_p: str = "glow_white", ray_p: str = "glow_cyan"):
        b.sphere_sculpt(f"Glint_Core_{idx}", core_p, (x, y, z), (r * 0.34, r * 0.34, r * 0.34), segs=16, rings_v=10)
        # 3 orthogonal slender tapered diamond energy rays forming a crisp 6-pointed energy star
        b.lathe_z(f"Glint_V_{idx}", ray_p, [(0.008, -r), (r * 0.16, 0.0), (0.008, r)], center=(x, y, z), segs=8, sharp=18.0)
        b.lathe_z(f"Glint_H1_{idx}", ray_p, [(0.008, -r * 0.82), (r * 0.14, 0.0), (0.008, r * 0.82)], center=(x, y, z), segs=8, rot=(90, 0, 45), sharp=18.0)
        b.lathe_z(f"Glint_H2_{idx}", ray_p, [(0.008, -r * 0.82), (r * 0.14, 0.0), (0.008, r * 0.82)], center=(x, y, z), segs=8, rot=(90, 0, -45), sharp=18.0)

    # Star bursts positioned to respect exact bounds x:[0.16..1.78], y_b:[-1.82..-0.18], z_b:[0.34..1.90]
    glints = [
        (0.96, -0.34, 0.62, 0.24, "glow_white", "glow_cyan"),
        (1.56, -0.32, 0.86, 0.21, "glow_white", "glow_ice"),
        (0.34, -0.62, 0.54, 0.20, "glow_white", "glow_cyan"),
        (0.42, -1.32, 0.72, 0.22, "glow_white", "glow_violet"),
        (1.48, -1.56, 0.68, 0.22, "glow_white", "glow_cyan"),
        (0.76, -1.04, 1.46, 0.24, "glow_white", "glow_ice"),
        (1.36, -0.78, 1.66, 0.22, "glow_white", "glow_cyan"),
        (0.62, -1.62, 1.24, 0.19, "glow_white", "glow_violet"),
    ]
    for i, (gx, gy, gz, gr, cp, rp) in enumerate(glints):
        star_glint(i, gx, gy, gz, gr, cp, rp)

    # Sweeping ionized plasma energy filaments arcing cleanly between the star bursts
    arcs = [
        ("glow_cyan", [(0.34, -0.62, 0.54), (0.64, -0.44, 0.72), (0.96, -0.34, 0.62), (1.28, -0.30, 0.78), (1.56, -0.32, 0.86)]),
        ("glow_ice", [(0.42, -1.32, 0.72), (0.62, -1.62, 1.24), (0.98, -1.64, 1.02), (1.48, -1.56, 0.68)]),
        ("glow_violet", [(0.76, -1.04, 1.46), (1.06, -0.88, 1.72), (1.36, -0.78, 1.66)]),
        ("glow_cyan", [(0.96, -0.34, 0.62), (0.86, -0.72, 1.08), (0.76, -1.04, 1.46)]),
        ("glow_ice", [(1.48, -1.56, 0.68), (1.52, -1.16, 1.20), (1.36, -0.78, 1.66)]),
    ]
    for i, (col, pts_arc) in enumerate(arcs):
        b.tube(f"Plasma_Arc_{i}", col, pts_arc, radius=0.020, segs=10)

    # Floating glowing energy motes framing the exact outer extents cleanly
    motes = [
        (0.19, -0.44, 0.96, 0.040, "glow_cyan"),
        (1.75, -0.58, 1.12, 0.040, "glow_ice"),
        (1.18, -1.78, 0.52, 0.042, "glow_cyan"),
        (0.82, -0.22, 1.28, 0.038, "glow_violet"),
        (1.12, -1.02, 1.87, 0.042, "glow_white"),
        (0.92, -1.18, 0.37, 0.040, "glow_cyan"),
    ]
    for i, (mx, my, mz, mr, mc) in enumerate(motes):
        b.sphere_sculpt(f"Ion_Mote_{i}", mc, (mx, my, mz), (mr, mr, mr), segs=14, rings_v=10)

    b.export_stage({"category": "alien_interior", "original": "project/meshes/terrain/UINT3_08.glb"})


def _build_uint3_corner_post(key: str, ne: bool):
    """Slim Sculpted Alien Interior Wall Corner Stanchion Post (NE or SW).
    UINT3_09 (NE): x:[1.86..2.00], y:[0.00..2.16], z:[0.00..0.14]
    UINT3_10 (SW): x:[0.00..0.14], y:[0.00..2.16], z:[1.86..2.00]
    """
    label = f"Alien Interior Corner Post {'NE' if ne else 'SW'} (AAA 4K)"
    b = AAABench(key, label)
    b.set_node("Hull", (0.0, 0.0, 0.0))

    e0, s0, e1, s1 = (0.935, 0.000, 1.000, 0.065) if ne else (0.000, 0.935, 0.065, 1.000)
    ec, sc = (e0 + e1) * 0.5, (s0 + s1) * 0.5
    top_u = 0.90  # 2.16m

    # Beveled biomech alloy structural shaft + armored plinth base & upper cap collar
    box_esu(b, "Post_Foot", "alien_survey_dark", e0 - 0.003, s0 - 0.003 if not ne else s0, 0.00, e1 + (0.0 if ne else 0.003), s1 + (0.003 if ne else 0.0), 0.05, bevel=0.010)
    box_esu(b, "Post_Shaft", "alien_hull", e0 + 0.002, s0 + 0.002, 0.04, e1 - 0.002, s1 - 0.002, top_u - 0.04, bevel=0.016)
    box_esu(b, "Post_Cap", "alien_light", e0 - 0.002, s0 - 0.002 if not ne else s0, top_u - 0.05, e1 + (0.0 if ne else 0.002), s1 + (0.002 if ne else 0.0), top_u, bevel=0.012)

    # Sculpted copper & dark-alloy collar rings at base, mid-height, and crown
    for idx, uc in enumerate((0.06, 0.45, top_u - 0.06)):
        b.rattle("alien_rib_collar", "alien_copper" if idx == 1 else "alien_deep", pt(ec, sc, uc), (0.142, 0.142, 0.075))

    # Recessed vertical glowing telemetry strip & flanking dark ribs down exposed interior faces
    if ne:
        box_esu(b, "Face_Rib_W", "alien_deep", e0 - 0.004, s0 + 0.015, 0.10, e0 + 0.005, s1 - 0.015, top_u - 0.10, bevel=0.004)
        box_esu(b, "Face_Glow_W", "glow_cyan", e0 - 0.006, s0 + 0.024, 0.14, e0 + 0.002, s1 - 0.024, top_u - 0.14, bevel=0.003)
        box_esu(b, "Face_Rib_S", "alien_deep", e0 + 0.015, s1 - 0.005, 0.10, e1 - 0.015, s1 + 0.004, top_u - 0.10, bevel=0.004)
        box_esu(b, "Face_Glow_S", "glow_cyan", e0 + 0.024, s1 - 0.002, 0.14, e1 - 0.024, s1 + 0.006, top_u - 0.14, bevel=0.003)
    else:
        box_esu(b, "Face_Rib_E", "alien_deep", e1 - 0.005, s0 + 0.015, 0.10, e1 + 0.004, s1 - 0.015, top_u - 0.10, bevel=0.004)
        box_esu(b, "Face_Glow_E", "glow_cyan", e1 - 0.002, s0 + 0.024, 0.14, e1 + 0.006, s1 - 0.024, top_u - 0.14, bevel=0.003)
        box_esu(b, "Face_Rib_N", "alien_deep", e0 + 0.015, s0 - 0.004, 0.10, e1 - 0.015, s0 + 0.005, top_u - 0.10, bevel=0.004)
        box_esu(b, "Face_Glow_N", "glow_cyan", e0 + 0.024, s0 - 0.006, 0.14, e1 - 0.024, s0 + 0.002, top_u - 0.14, bevel=0.003)

    b.export_stage({"category": "alien_interior", "original": f"project/meshes/terrain/{key}.glb"})


def build_uint3_09():
    _build_uint3_corner_post("UINT3_09", ne=True)


def build_uint3_10():
    _build_uint3_corner_post("UINT3_10", ne=False)


# ==============================================================================
# UFOBITS (ALL 4 CORNER BIO-STRUCTURAL CONTAINMENT PYLONS)
# ==============================================================================

def _build_ufobits_pylon(key: str, cx: float, cy: float, label_corner: str, seed_idx: int):
    """Tapered Alien Biomech Structural Containment Corner Pylon (height 0.16..2.40m).
    Exact baked bounds:
      UFOBITS_00 (NW): x:[-0.02..0.54], y:[0.16..2.40], z:[-0.04..0.54] -> center (0.26, -0.25)
      UFOBITS_01 (NE): x:[1.48..2.04],  y:[0.16..2.40], z:[-0.04..0.54] -> center (1.76, -0.25)
      UFOBITS_02 (SE): x:[1.48..2.04],  y:[0.16..2.40], z:[1.46..2.04]  -> center (1.76, -1.75)
      UFOBITS_03 (SW): x:[-0.02..0.54], y:[0.16..2.40], z:[1.46..2.04]  -> center (0.26, -1.75)
    """
    b = AAABench(key, f"Alien USO Biomech Structural Pylon {label_corner} (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))

    # Tapered organic-biomech stepped pressure column (z = 0.16..2.40, r = 0.275 -> 0.155)
    b.lathe_z(
        "Pylon_Plinth", "alien_survey_dark",
        [(0.275, 0.16), (0.275, 0.30), (0.255, 0.42), (0.230, 0.48), (0.230, 0.16)],
        center=(cx, cy, 0.0), segs=12, sharp=30.0,
    )
    b.lathe_z(
        "Pylon_Core", "alien_hull",
        [
            (0.220, 0.44), (0.205, 0.84), (0.180, 1.24),
            (0.210, 1.56), (0.200, 1.88), (0.170, 2.12),
            (0.150, 2.26), (0.095, 2.38), (0.065, 2.40),
        ],
        center=(cx, cy, 0.0), segs=32, flutes=8, flute_amp=0.05,
    )

    # Precision Rattle alien collars, magnetic coil ring & glowing crown emitter
    b.rattle("alien_rib_collar", "alien_light", (cx, cy, 0.50), (0.52, 0.52, 0.14))
    b.rattle("alien_coil_ring", "alien_copper", (cx, cy, 1.26), (0.44, 0.44, 0.14))
    b.rattle("alien_rib_collar", "alien_light", (cx, cy, 1.96), (0.42, 0.42, 0.14))
    b.rattle("alien_emitter_crown", "alien_deep", (cx, cy, 2.24), (0.34, 0.34, 0.24))

    # Glowing recessed energy rings + luminous top cap beacon
    for idx, (rz, rr, col) in enumerate([
        (0.64, 0.215, "glow_cyan"),
        (1.42, 0.212, "glow_violet" if seed_idx % 2 else "glow_cyan"),
        (2.10, 0.175, "glow_cyan"),
    ]):
        b.lathe_z(
            f"Energy_Ring_{idx}", col,
            [(rr * 0.92, rz - 0.03), (rr, rz), (rr * 0.92, rz + 0.03)],
            center=(cx, cy, 0.0), segs=28,
        )
    b.sphere_sculpt("Crown_Core", "glow_white", (cx, cy, 2.34), (0.075, 0.075, 0.060), segs=18, rings_v=12)

    # 6 curved spiral-swept biomech tendon/conduit ribs hugging the tapered shaft (matching abyss pylon silhouette!)
    for k in range(6):
        ang0 = k * math.tau / 6.0 + seed_idx * 0.2
        b.tube(
            f"Biomech_Rib_{k}", "alien_copper" if k % 2 == 0 else "alien_deep",
            [
                (cx + 0.260 * math.cos(ang0), cy + 0.260 * math.sin(ang0), 0.22),
                (cx + 0.235 * math.cos(ang0 + 0.14), cy + 0.235 * math.sin(ang0 + 0.14), 0.88),
                (cx + 0.220 * math.cos(ang0 + 0.28), cy + 0.220 * math.sin(ang0 + 0.28), 1.56),
                (cx + 0.165 * math.cos(ang0 + 0.36), cy + 0.165 * math.sin(ang0 + 0.36), 2.16),
            ],
            radius=[0.030, 0.026, 0.022, 0.016], segs=10,
        )

    b.export_stage({"category": "alien_interior", "original": f"project/meshes/terrain/{key}.glb"})


def build_ufobits_00():
    _build_ufobits_pylon("UFOBITS_00", 0.26, -0.25, "NW", 0)


def build_ufobits_01():
    _build_ufobits_pylon("UFOBITS_01", 1.76, -0.25, "NE", 1)


def build_ufobits_02():
    _build_ufobits_pylon("UFOBITS_02", 1.76, -1.75, "SE", 2)


def build_ufobits_03():
    _build_ufobits_pylon("UFOBITS_03", 0.26, -1.75, "SW", 3)


WAVE1_ITEMS = {
    "UINT2_01": (build_uint2_01, 1.25, 0xAAAF0101),
    "UINT2_03": (build_uint2_03, 1.25, 0xAAAF0102),
    "UINT2_08": (build_uint2_08, 1.25, 0xAAAF0103),
    "UINT3_03": (build_uint3_03, 1.35, 0xAAAF0104),
    "UINT3_04": (build_uint3_04, 1.35, 0xAAAF0105),
    "UINT3_06": (build_uint3_06, 1.35, 0xAAAF0106),
    "UINT3_07": (build_uint3_07, 1.35, 0xAAAF0107),
    "UINT3_08": (build_uint3_08, 1.20, 0xAAAF0108),
    "UINT3_09": (build_uint3_09, 1.40, 0xAAAF0109),
    "UINT3_10": (build_uint3_10, 1.40, 0xAAAF0110),
    "UFOBITS_00": (build_ufobits_00, 1.25, 0xAAAF0111),
    "UFOBITS_01": (build_ufobits_01, 1.25, 0xAAAF0112),
    "UFOBITS_02": (build_ufobits_02, 1.25, 0xAAAF0113),
    "UFOBITS_03": (build_ufobits_03, 1.25, 0xAAAF0114),
}

RECIPES = WAVE1_ITEMS
