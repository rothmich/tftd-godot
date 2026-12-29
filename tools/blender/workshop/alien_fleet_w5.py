"""Wave 5 Alien USO Fleet AAA 4K Remodels (19 tiles: completing UINT1_19..24, 27..36, 38..40).

Targets:
  - UINT1_19..22: Diagonal NW-SE inner wall end caps with sloping louvred fins (West/East, intact & wrecked)
  - UINT1_23, 24: Iconic Alien Power Globe Sphere (intact glowing pressure-glass orb & shattered fleshy wreck)
  - UINT1_27..32: Alien USO frost-cyan biomechanical staircases (lower/upper N & W, plus wrecked upper flights)
  - UINT1_33..36: Stairwell balustrades (West, North) & corner posts (intact & wrecked)
  - UINT1_38:     Shattered Alien Crystal Lamp Wreck (matches intact AAA UINT1_37!)
  - UINT1_39, 40: NW-SE half-deck corner plates (NE & SW) with glowing amber diagonal conduit seams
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
    bar_esu,
    box_esu,
    jagged_plate_esu,
    pipe_esu,
    prism_esu,
    pt,
    shard_esu,
)


# ==============================================================================
# UINT1_19..22 (DIAGONAL NW-SE WALL ENDS WITH SLOPING LOUVRED FINS & WRECKS)
# ==============================================================================

def _build_uint1_wall_end(key: str, east_fin: bool):
    """Diagonal NW-SE bulkhead end piece with dark lamp post and sloping louvred biomech fin.
    UINT1_19 (West/SW fin): x:[-0.06..2.08], y:[0..2.40], z:[-0.12..2.00]
    UINT1_21 (East/NE fin): x:[-0.19..1.97], y:[0..2.40], z:[0.00..2.13]
    """
    b = AAABench(key, f"Alien Interior Diagonal Wall End {'East' if east_fin else 'West'} (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))

    def D(a, m):
        return (a + m * 0.5, a - m * 0.5)

    m0, m1, a1 = (-0.19, -0.01, 0.95) if east_fin else (-0.06, 0.12, 0.95)
    prism_esu(b, "End_Bulkhead", "alien_hull", [D(0.02, m0), D(a1, m0), D(a1, m1), D(0.02, m1)], 0.00, 0.94, bevel_xy=0.012)
    prism_esu(b, "End_Cap", "alien_light", [D(0.00, m0 - 0.01), D(a1, m0 - 0.01), D(a1, m1 + 0.01), D(0.00, m1 + 0.01)], 0.94, 1.00, bevel_xy=0.012)
    # Armored dark-blue end post with pale trim & glowing amber warning beacons (distinct Z/diag bounds to prevent touching junctions)
    prism_esu(b, "End_Post", "alien_survey_dark", [D(a1 + 0.004, m0 + 0.082), D(a1 + 0.036, m0 + 0.082), D(a1 + 0.036, m1 - 0.002), D(a1 + 0.004, m1 - 0.002)], 0.002, 0.938, bevel_xy=0.008)
    prism_esu(b, "Post_Trim", "alien_deep", [D(a1 + 0.005, m0 + 0.002), D(a1 + 0.025, m0 + 0.002), D(a1 + 0.025, m0 + 0.078), D(a1 + 0.005, m0 + 0.078)], 0.004, 0.936, bevel_xy=0.006)
    ml0, ml1 = (-0.085, -0.035) if east_fin else (0.035, 0.085)
    for idx, u in enumerate((0.35, 0.60)):
        prism_esu(b, f"Post_Lamp_{idx}", "glow_amber", [D(a1 + 0.030, ml0), D(a1 + 0.046, ml0), D(a1 + 0.046, ml1), D(a1 + 0.030, ml1)], u, u + 0.046, bevel_xy=0.004, bevel_z=0.004)

    # Sloping-topped louvred biomech cooling fin closing the wall's end
    if not east_fin:
        e0, e1, s0, s1 = 0.63, 0.93, 0.90, 0.98
        top = lambda e: 0.60 + (e - e0) / (e1 - e0) * 0.22
        def fpts(ea, eb, sa, sb, u_lo_fn, u_hi_fn):
            corners = [(ea, sa), (eb, sa), (eb, sb), (ea, sb)]
            return [[pt(e, s, u_lo_fn(e)) for e, s in corners], [pt(e, s, u_hi_fn(e)) for e, s in corners]]
        b.skin("Fin_Back", "alien_hull", fpts(e0, e1, s0, s1 - 0.02, lambda _: 0.02, top), sharp=34.0)
        b.skin("Fin_Edge", "alien_light", fpts(e0, e0 + 0.035, s0, s1, lambda _: 0.00, lambda e: top(e) + 0.012), sharp=34.0)
        b.skin("Fin_Top", "alien_light", fpts(e0, e1, s0, s1, lambda e: top(e) - 0.032, lambda e: top(e) + 0.015), sharp=34.0)
        box_esu(b, "Fin_Foot", "alien_survey_dark", e0, s0, 0.00, e1, s1, 0.065, bevel=0.008)
        for i in range(6):
            u = 0.11 + i * 0.082
            box_esu(b, f"Fin_Louvre_{i}", "alien_light" if i % 2 == 0 else "alien_copper", e0 + 0.035, s1 - 0.025, u, e1, s1 + 0.008, u + 0.038, bevel=0.006)
    else:
        e0, e1, s0, s1 = 0.70, 0.95, 0.90, 0.98
        top = lambda e: 0.56 + (e - e0) / (e1 - e0) * 0.29
        def fpts_e(ea, eb, sa, sb, u_lo_fn, u_hi_fn):
            corners = [(sa, ea), (sa, eb), (sb, eb), (sb, ea)]
            return [[pt(x, y, u_lo_fn(y)) for x, y in corners], [pt(x, y, u_hi_fn(y)) for x, y in corners]]
        b.skin("Fin_Back", "alien_hull", fpts_e(e0, e1, s0, s1 - 0.02, lambda _: 0.02, top), sharp=34.0)
        b.skin("Fin_Edge", "alien_light", fpts_e(e0, e0 + 0.035, s0, s1, lambda _: 0.00, lambda e: top(e) + 0.012), sharp=34.0)
        b.skin("Fin_Top", "alien_light", fpts_e(e0, e1, s0, s1, lambda e: top(e) - 0.032, lambda e: top(e) + 0.015), sharp=34.0)
        box_esu(b, "Fin_Foot", "alien_survey_dark", s0, e0, 0.00, s1, e1, 0.065, bevel=0.008)
        for i in range(6):
            u = 0.11 + i * 0.082
            box_esu(b, f"Fin_Louvre_{i}", "alien_light" if i % 2 == 0 else "alien_copper", s1 - 0.025, e0 + 0.035, u, s1 + 0.008, e1, u + 0.038, bevel=0.006)

    b.export_stage({"category": "alien_interior", "original": f"cache/fidelity/baked/{key}.glb"})


def _build_uint1_wall_end_wreck(key: str, east_fin: bool):
    """Wrecked Diagonal NW-SE Bulkhead End (UINT1_20 West, UINT1_22 East).
    UINT1_20: x:[0.00..2.08], y:[0..1.60], z:[-0.06..1.97]
    UINT1_22: x:[-0.13..1.97], y:[0..1.60], z:[0.07..2.15]
    """
    b = AAABench(key, f"Alien Interior Diagonal Wall End Wrecked {'East' if east_fin else 'West'} (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    rng = random.Random(122 if east_fin else 120)

    def D(a, m):
        return (a + m * 0.5, a - m * 0.5)

    m0, m1 = (-0.19, -0.01) if east_fin else (-0.06, 0.12)
    # Tallest jagged stump standing at SE end (u up to 0.66 -> y=1.58m!) tapering down along diagonal
    stump_segs = [
        (0.06, 0.30, 0.16),
        (0.28, 0.54, 0.28),
        (0.52, 0.76, 0.44),
        (0.74, 0.95, 0.655),
    ]
    for i, (a0, a1, hu) in enumerate(stump_segs):
        prism_esu(b, f"Bulkhead_Stump_{i}", "alien_hull" if i % 2 == 0 else "alien_deep", [D(a0, m0), D(a1, m0), D(a1, m1), D(a0, m1)], 0.00, hu, bevel_xy=0.010)
    # Snapped dark end post at a=0.95 (height ~0.62 -> 1.49m)
    prism_esu(b, "Post_Stump", "alien_survey_dark", [D(0.95, m0 + 0.06), D(0.99, m0 + 0.06), D(0.99, m1), D(0.95, m1)], 0.00, 0.60, bevel_xy=0.008)

    # Torn bottom remnant of the louvred fin
    if not east_fin:
        box_esu(b, "Fin_Stump", "alien_hull", 0.64, 0.90, 0.00, 0.93, 0.97, 0.34, bevel=0.010)
        for i in range(3):
            box_esu(b, f"Torn_Louvre_{i}", "alien_light", 0.67, 0.955, 0.09 + i * 0.08, 0.92, 0.985, 0.125 + i * 0.08, bevel=0.005, rot=(0, rng.uniform(-10, 10), 0))
    else:
        box_esu(b, "Fin_Stump", "alien_hull", 0.90, 0.68, 0.00, 0.97, 0.95, 0.34, bevel=0.010)
        for i in range(3):
            box_esu(b, f"Torn_Louvre_{i}", "alien_light", 0.955, 0.70, 0.09 + i * 0.08, 0.985, 0.94, 0.125 + i * 0.08, bevel=0.005, rot=(rng.uniform(-10, 10), 0, 0))

    # Fallen armor shards & glowing broken conduit along the diagonal foot
    for i in range(8):
        a = rng.uniform(0.18, 0.90)
        m = rng.uniform(-0.22, 0.22)
        pe, ps = D(a, m)
        shard_esu(b, rng, f"End_Debris_{i}", "alien_light" if i % 2 == 0 else "alien_survey_dark", pe, ps, 0.008, 0.11, 0.08, 0.038, tilt_deg=24.0)
    b.sphere_sculpt("Wreck_Ember", "glow_amber", pt(*D(0.84, (m0 + m1) * 0.5), 0.42), (0.048, 0.048, 0.045), segs=12, rings_v=8)

    b.export_stage({"category": "alien_interior", "original": f"cache/fidelity/baked/{key}.glb"})


def build_uint1_19(): _build_uint1_wall_end("UINT1_19", east_fin=False)
def build_uint1_20(): _build_uint1_wall_end_wreck("UINT1_20", east_fin=False)
def build_uint1_21(): _build_uint1_wall_end("UINT1_21", east_fin=True)
def build_uint1_22(): _build_uint1_wall_end_wreck("UINT1_22", east_fin=True)


# ==============================================================================
# UINT1_23 & UINT1_24 (ICONIC ALIEN POWER GLOBE SPHERE INTACT & SMASHED!)
# ==============================================================================

def build_uint1_23():
    """Alien Power Sphere Globe (translucent blue glass orb with glowing nebula core on gold stem & twin brackets).
    Baked bounds: x:[0.21..1.86], y:[0..2.20], z:[0.25..1.86]
    """
    b = AAABench("UINT1_23", "Alien Power Sphere Containment Globe (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    cx, cy = 1.0, -1.0

    # Stepped bronze emitter dish with glowing orange base ring & Rattle grav-iris collar!
    b.lathe_z("Dish_Glow_Foot", "glow_amber", [(0.74, 0.00), (0.76, 0.07), (0.72, 0.10), (0.58, 0.10), (0.58, 0.00)], center=(cx, cy, 0.0), segs=36)
    b.lathe_z("Dish_Bronze", "alien_copper", [(0.72, 0.09), (0.68, 0.22), (0.62, 0.28), (0.48, 0.28), (0.48, 0.09)], center=(cx, cy, 0.0), segs=36)
    b.rattle("alien_grav_iris", "brass", (cx, cy, 0.27), (1.28, 1.28, 0.10))
    b.rattle("alien_coil_ring", "alien_copper", (cx, cy, 0.64), (0.66, 0.66, 0.14))

    # Glowing golden induction stem + dark navy pressure collar cradling the great sphere
    b.lathe_z("Globe_Stem", "glow_amber", [(0.22, 0.26), (0.14, 0.36), (0.12, 0.56), (0.18, 0.64), (0.04, 0.64)], center=(cx, cy, 0.0), segs=28)
    b.lathe_z("Globe_Collar", "alien_survey_dark", [(0.26, 0.60), (0.29, 0.70), (0.22, 0.76), (0.06, 0.76)], center=(cx, cy, 0.0), segs=32)

    # Inner glowing cyan/violet energy core + orbiting plasma ring visible inside the translucent glass sphere!
    gz = 1.44
    b.sphere_sculpt("Inner_Plasma_Core", "glow_cyan", (cx, cy, gz), (0.34, 0.34, 0.34), segs=28, rings_v=16)
    b.tube(
        "Plasma_Orbit_Ring", "glow_violet",
        [(cx + 0.48 * math.cos(i * math.tau / 28), cy + 0.48 * math.sin(i * math.tau / 28) * 0.85, gz + 0.24 * math.sin(i * math.tau / 28)) for i in range(29)],
        radius=0.026, segs=10,
    )
    # Great translucent pressurized blue alien glass sphere (radius 0.74m -> top at z=2.18m!)
    b.sphere_sculpt("Power_Globe_Glass", "alien_pod_glass", (cx, cy, gz), (0.74, 0.74, 0.74), segs=44, rings_v=26)

    # Twin sculpted gold containment field brackets standing at SW and NE corners curving toward the globe
    for idx, ((fe, fs), (ie, is_)) in enumerate([((0.18, 0.86), (0.28, 0.76)), ((0.86, 0.18), (0.76, 0.28))]):
        box_esu(b, f"Bracket_Foot_{idx}", "brass", fe - 0.055, fs - 0.055, 0.00, fe + 0.055, fs + 0.055, 0.062, bevel=0.014)
        box_esu(b, f"Bracket_Collar_{idx}", "alien_copper", fe - 0.040, fs - 0.040, 0.058, fe + 0.040, fs + 0.040, 0.085, bevel=0.008)
        pipe_esu(
            b, f"Bracket_Rod_{idx}", "brass",
            [(fe, fs, 0.07), (fe, fs, 0.52), (fe + (ie - fe) * 0.35, fs + (is_ - fs) * 0.35, 0.64), (ie, is_, 0.66)],
            radius_m=[0.040, 0.036, 0.034, 0.030], segs=14,
        )
        b.sphere_sculpt(f"Bracket_Emitter_{idx}", "glow_cyan", pt(ie, is_, 0.66), (0.058, 0.058, 0.058), segs=16, rings_v=10)

    b.export_stage({"category": "alien_interior", "original": "cache/fidelity/baked/UINT1_23.glb"})


def build_uint1_24():
    """Shattered Alien Power Sphere Wreck (collapsed blue glass, organic alien flesh spill & snapped brackets).
    Baked bounds: x:[0.03..1.89], y:[-0.05..1.07], z:[0.12..1.92]
    """
    b = AAABench("UINT1_24", "Alien Power Sphere Wrecked (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    cx, cy = 1.0, -1.0
    rng = random.Random(124)

    # Cracked bronze emitter dish & dying amber base glow
    b.lathe_z("Wreck_Dish_Glow", "glow_amber", [(0.74, 0.00), (0.76, 0.07), (0.72, 0.10), (0.58, 0.10), (0.58, 0.00)], center=(cx, cy, 0.0), segs=32)
    b.lathe_z("Wreck_Dish", "alien_copper", [(0.72, 0.09), (0.68, 0.22), (0.62, 0.28), (0.48, 0.28), (0.48, 0.09)], center=(cx, cy, 0.0), segs=32)
    b.rattle("alien_coil_ring", "brass", (cx - 0.08, cy + 0.06, 0.30), (1.06, 1.06, 0.12), rot=(14, -12, 18))

    # Collapsed shattered blue-glass dome mass over the dish + strewn perimeter glass shards matching baked bounds!
    b.sphere_sculpt("Glass_Collapse_Main", "alien_pod_glass", (0.88, -1.12, 0.30), (0.68, 0.66, 0.26), segs=32, rings_v=18)
    for i in range(10):
        ang = rng.uniform(0.0, math.tau)
        rad = rng.uniform(0.18, 0.66)
        jagged_plate_esu(
            b, rng, f"Glass_Shard_{i}", "alien_escort_pale" if i % 2 == 0 else "alien_pod_glass",
            0.50 + rad * 0.5 * math.cos(ang), 0.50 + rad * 0.5 * math.sin(ang),
            rng.uniform(0.02, 0.18), radius_tile=rng.uniform(0.06, 0.11), thick_u=0.018, tilt_deg=28.0, sides=4,
        )
    # Outer scattered glass fragments matching exact baked footprint x:[0.08..1.89], z:[0.12..1.98]
    for i, (ge, gs) in enumerate([(0.08, 0.62), (0.58, 0.10), (0.42, 0.94), (0.88, 0.82)]):
        jagged_plate_esu(b, rng, f"Outer_Glass_{i}", "alien_escort_pale", ge, gs, 0.006, radius_tile=0.055, thick_u=0.014, tilt_deg=18.0, sides=4)

    # Anatomically sculpted organic mauve/violet alien specimen innards spilling out to SE!
    def bio_lump(px, py, pz, ux, uy, uz):
        k = 1.0 + 0.15 * math.sin(ux * 7.0 + uy * 5.0) * math.cos(uz * 6.0)
        return px * k, py * k, pz * k

    for idx, (be, bs, bu, rad) in enumerate([
        (0.58, 0.46, 0.18, 0.28), (0.64, 0.54, 0.22, 0.22), (0.72, 0.42, 0.16, 0.19),
        (0.76, 0.58, 0.13, 0.17), (0.54, 0.38, 0.20, 0.17), (0.82, 0.44, 0.10, 0.15),
    ]):
        b.sphere_sculpt(f"Bio_Innards_{idx}", "alien_flesh", pt(be, bs, bu), (rad, rad * 1.08, rad * 0.68), deform_fn=bio_lump, segs=22, rings_v=14)
    for idx, (ne, ns, nu) in enumerate([(0.62, 0.48, 0.25), (0.72, 0.52, 0.20), (0.58, 0.38, 0.22)]):
        b.sphere_sculpt(f"Bio_Sac_{idx}", "glow_violet" if idx % 2 == 0 else "glow_cyan", pt(ne, ns, nu), (0.065, 0.065, 0.052), segs=14, rings_v=10)

    # Snapped bent gold containment brackets at SW & NE (reaching z=1.04m matching baked 1.07m!)
    for idx, ((fe, fs), (de, ds), h_u) in enumerate([((0.18, 0.86), (0.08, 0.03), 0.30), ((0.86, 0.18), (-0.08, 0.02), 0.34)]):
        box_esu(b, f"Snapped_Foot_{idx}", "brass", fe - 0.055, fs - 0.055, 0.00, fe + 0.055, fs + 0.055, 0.062, bevel=0.012)
        pipe_esu(b, f"Snapped_Rod_{idx}", "brass", [(fe, fs, 0.06), (fe, fs, h_u), (fe + de, fs - ds, h_u + 0.11)], radius_m=0.036, segs=12)

    b.export_stage({"category": "alien_interior", "original": "cache/fidelity/baked/UINT1_24.glb"})


# ==============================================================================
# UINT1_27..32 (FROST-CYAN BIOMECH ALIEN STAIRCASES: LOWER/UPPER N & W + WRECKS)
# ==============================================================================

STAIR_RISE = 0.095
STAIR_DEPTH = 0.200


def _stair_box(b: AAABench, rising: str, name, paint, a0, b0, a1, b1, u0, u1, bevel=0.010):
    if rising == "n":
        e0, e1, s0, s1 = b0, b1, 1.0 - a1, 1.0 - a0
    else:
        e0, e1, s0, s1 = 1.0 - a1, 1.0 - a0, b0, b1
    return box_esu(b, name, paint, e0, s0, u0, e1, s1, u1, bevel=bevel)


def _build_uint1_stair(key: str, rising: str, first_step: int, custom_rise: float | None = None):
    """5-step frost-cyan biomechanical alien staircase with glowing side strake slots & bright nosings."""
    dir_lbl = "North" if rising == "n" else "West"
    pos_lbl = "Upper" if first_step > 0 else "Lower"
    b = AAABench(key, f"Alien USO Biomech Stair {pos_lbl} Climbing {dir_lbl} (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))

    rise = custom_rise or STAIR_RISE
    u_base_off = 0.11 - rise if custom_rise else 0.0

    for i in range(5):
        a0, a1 = i * STAIR_DEPTH, (i + 1) * STAIR_DEPTH
        t = u_base_off + (first_step + i + 1) * rise
        # Solid structural step carriage + luminous frost-cyan beveled tread slab + crisp illuminated nosing bar
        # Offset adjacent panels so their faces do not overlap.
        _stair_box(b, rising, f"Step_Body_{i}", "alien_escort", a0 + 0.002, 0.000, a1 - 0.002, 0.978, 0.000, t - 0.016, bevel=0.008)
        _stair_box(b, rising, f"Step_Tread_{i}", "alien_survey_light", a0 + 0.005, 0.000, a1 - 0.002, 0.978, t - 0.020, t, bevel=0.010)
        _stair_box(b, rising, f"Step_Nosing_{i}", "alien_light", a0 + 0.001, 0.001, a0 + 0.028, 0.977, t - 0.022, t + 0.005, bevel=0.007)
        # Non-slip grip strips recessed across each tread
        for gi, bp in enumerate((0.14, 0.44, 0.74)):
            _stair_box(b, rising, f"Tread_Grip_{i}_{gi}", "alien_deep", a0 + 0.085, bp, a0 + 0.135, bp + 0.14, t - 0.002, t + 0.006, bevel=0.003)

        # Open flank: dark-blue armored side cheek + twin vertical cyan strake ribs + glowing indicator slot!
        _stair_box(b, rising, f"Side_Cheek_{i}", "alien_survey_dark", a0 + 0.002, 0.979, a1 - 0.002, 0.994, 0.000, t, bevel=0.005)
        for ri, r_off in enumerate((0.012, 0.112)):
            _stair_box(b, rising, f"Side_Rib_{i}_{ri}", "alien_escort_pale", a0 + r_off, 0.984, a0 + r_off + 0.058, 1.004, 0.000, t + 0.006, bevel=0.006)
        # Glowing step guide light on open flank
        if t > 0.16:
            _stair_box(b, rising, f"Side_Lamp_{i}", "glow_cyan", a0 + 0.074, 0.988, a0 + 0.106, 1.002, t - 0.085, t - 0.032, bevel=0.004)

    if first_step > 0:
        # Back vertical bulkhead panel under first upper step
        _stair_box(b, rising, "Upper_Back_Plate", "alien_survey_dark", 0.000, 0.000, 0.018, 0.980, 0.000, first_step * rise, bevel=0.006)

    b.export_stage({"category": "alien_interior", "original": f"cache/fidelity/baked/{key}.glb"})


def build_uint1_27(): _build_uint1_stair("UINT1_27", rising="n", first_step=0, custom_rise=0.1025)
def build_uint1_29(): _build_uint1_stair("UINT1_29", rising="n", first_step=5)
def build_uint1_31(): _build_uint1_stair("UINT1_31", rising="w", first_step=0)
def build_uint1_32(): _build_uint1_stair("UINT1_32", rising="w", first_step=5)


def _build_uint1_stair_wreck(key: str, rising: str):
    """Wrecked Upper Alien Stair Flight (UINT1_28 North, UINT1_30 West).
    Baked bounds: y:[0..1.34] (u~0.55)
    """
    b = AAABench(key, f"Alien USO Stair Upper Wrecked {'North' if rising == 'n' else 'West'} (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    rng = random.Random(130 if rising == "w" else 128)

    def ab_to_es(a, bp):
        return (bp, 1.0 - a) if rising == "n" else (1.0 - a, bp)

    # Dark blasted structural core mass (half level high)
    _stair_box(b, rising, "Stair_Core", "alien_survey_dark", 0.00, 0.00, 1.00, 0.98, 0.00, 0.39, bevel=0.014)

    # Broken fractured dark-alloy stair deck slabs heaped over core
    for i in range(3):
        for j in range(3):
            a = 0.16 + i * 0.32 + rng.uniform(-0.04, 0.04)
            bp = 0.16 + j * 0.30 + rng.uniform(-0.04, 0.04)
            ee, ss = ab_to_es(a, bp)
            shard_esu(b, rng, f"Core_Slab_{i}_{j}", "alien_deep" if (i + j) % 2 == 0 else "alien_belly", ee, ss, 0.36, 0.24, 0.22, rng.uniform(0.04, 0.08), tilt_deg=14.0)

    # Glowing cyan fractured energy lines running through the ruptured stair core
    for idx, ((a0, b0), (a1, b1)) in enumerate([
        ((0.12, 0.18), (0.76, 0.62)), ((0.30, 0.86), (0.64, 0.44)), ((0.54, 0.12), (0.92, 0.38)),
    ]):
        e0, s0 = ab_to_es(a0, b0)
        e1, s1 = ab_to_es(a1, b1)
        bar_esu(b, f"Core_Crack_{idx}", "glow_cyan", (e0, s0, 0.435), (e1, s1, 0.430), 0.022, 0.018, segs=10)

    # Torn pale frost-cyan tread plates dangling at the edges
    for idx, (a, bp) in enumerate([(0.88, 0.14), (0.90, 0.48), (0.86, 0.80), (0.54, 0.08)]):
        ee, ss = ab_to_es(a, bp)
        shard_esu(b, rng, f"Torn_Tread_{idx}", "alien_survey_light", ee, ss, 0.41, 0.14, 0.12, 0.028, tilt_deg=22.0)

    # Standing open side flank with unevenly snapped light-blue vertical ribs (reaching u=0.55 -> 1.32m!)
    _stair_box(b, rising, "Side_Plate", "alien_deep", 0.00, 0.978, 1.00, 0.994, 0.00, 0.465, bevel=0.006)
    rib_h = [0.54, 0.49, 0.55, 0.48, 0.52, 0.55, 0.50, 0.53, 0.49, 0.54]
    for n, h in enumerate(rib_h):
        a = n * 0.10 + 0.014
        _stair_box(b, rising, f"Snapped_Rib_{n}", "alien_escort_pale", a, 0.984, a + 0.068, 1.004, 0.00, h, bevel=0.006)

    b.export_stage({"category": "alien_interior", "original": f"cache/fidelity/baked/{key}.glb"})


def build_uint1_28(): _build_uint1_stair_wreck("UINT1_28", rising="n")
def build_uint1_30(): _build_uint1_stair_wreck("UINT1_30", rising="w")


# ==============================================================================
# UINT1_33..36 (STAIRWELL RAILINGS & CORNER POSTS INTACT / WRECKED)
# ==============================================================================

def _build_uint1_rail(key: str, north: bool):
    """Half-Height Alien Stairwell Balustrade Railing (UINT1_33 West, UINT1_34 North).
    UINT1_33: x:[0..0.29], y:[0..1.16], z:[0..2.00]
    UINT1_34: x:[0..2.00], y:[0..1.16], z:[0..0.29]
    """
    b = AAABench(key, f"Alien Stairwell Railing {'North' if north else 'West'} (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))

    def rbox(name, paint, d0, l0, d1, l1, u0, u1, bevel=0.008):
        if north:
            return box_esu(b, name, paint, l0, d0, u0, l1, d1, u1, bevel=bevel)
        return box_esu(b, name, paint, d0, l0, u0, d1, l1, u1, bevel=bevel)

    def rrun(name, paint, prof_du, l0, l1, sharp=36.0):
        def pos(d, l, u):
            return pt(l, d, u) if north else pt(d, l, u)
        bf = 0.008
        rings = [[pos(d, l, u) for d, u in prof_du] for l in (l0, l0 + bf, l1 - bf, l1)]
        return b.skin(name, paint, rings, sharp=sharp)

    # Sloped bright kick plate + armored steel deck lip + paneled balustrade body + rounded handrail
    rrun("Rail_Kick", "alien_light", [(0.002, 0.000), (0.122, 0.000), (0.122, 0.018), (0.052, 0.180), (0.002, 0.180)], 0.00, 1.00)
    rbox("Rail_Deck_Lip", "steel", 0.105, 0.00, 0.145, 1.00, 0.000, 0.018, bevel=0.005)
    rbox("Rail_Wall", "alien_hull", 0.000, 0.00, 0.048, 1.00, 0.120, 0.450, bevel=0.008)
    rrun("Rail_Top", "alien_light", [(0.000, 0.440), (0.062, 0.440), (0.072, 0.460), (0.062, 0.482), (0.000, 0.484)], 0.00, 1.00)
    rbox("Rail_End_Rib", "alien_light", 0.000, 0.055, 0.068, 0.102, 0.000, 0.452, bevel=0.008)

    # 3 framed recessed balustrade bays with Rattle bio-vent grilles & glowing cyan top edge trim!
    z_rot = 0.0 if north else 90.0
    for n in range(3):
        l0 = 0.11 + n * 0.295
        lc = l0 + 0.125
        rbox(f"Bay_Frame_{n}", "alien_light", 0.044, l0, 0.056, l0 + 0.25, 0.155, 0.422, bevel=0.005)
        rbox(f"Bay_Inset_{n}", "alien_survey_dark", 0.048, l0 + 0.025, 0.060, l0 + 0.225, 0.180, 0.396, bevel=0.004)
        p_v = pt(lc, 0.060, 0.288) if north else pt(0.060, lc, 0.288)
        b.rattle("alien_bio_vent", "alien_deep", p_v, (0.36, 0.26, 0.024), rot=(90.0, 0.0, z_rot))
        rbox(f"Bay_Accent_{n}", "glow_cyan", 0.052, l0 + 0.06, 0.064, l0 + 0.19, 0.402, 0.418, bevel=0.003)

    b.export_stage({"category": "alien_interior", "original": f"cache/fidelity/baked/{key}.glb"})


def build_uint1_33(): _build_uint1_rail("UINT1_33", north=False)
def build_uint1_34(): _build_uint1_rail("UINT1_34", north=True)


def build_uint1_35():
    """Alien Stairwell Corner Post Intact (x:[0..0.38], y:[0..1.35], z:[0..0.38])."""
    b = AAABench("UINT1_35", "Alien Stairwell Corner Post (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    w, top = 0.19, 0.55

    box_esu(b, "Post_Foot", "alien_survey_dark", 0.004, 0.004, 0.00, w - 0.004, w - 0.004, 0.045, bevel=0.010)
    box_esu(b, "Post_Shaft", "alien_hull", 0.006, 0.006, 0.04, w - 0.006, w - 0.006, top - 0.04, bevel=0.014)
    box_esu(b, "Post_Cap", "alien_light", 0.000, 0.000, top - 0.048, w, w, top, bevel=0.012)
    box_esu(b, "Post_Beacon", "glow_cyan", 0.045, 0.045, top - 0.004, w - 0.045, w - 0.045, top + 0.015, bevel=0.006)
    b.rattle("alien_rib_collar", "alien_copper", pt(w * 0.5, w * 0.5, 0.055), (0.37, 0.37, 0.065))

    for idx, u in enumerate((0.14, 0.27, 0.40)):
        box_esu(b, f"Slot_E_{idx}", "alien_survey_dark", w - 0.014, 0.065, u, w - 0.001, 0.125, u + 0.068, bevel=0.004)
        box_esu(b, f"Slot_S_{idx}", "alien_survey_dark", 0.065, w - 0.014, u, 0.125, w - 0.001, u + 0.068, bevel=0.004)
        box_esu(b, f"Slot_W_{idx}", "alien_survey_dark", 0.001, 0.065, u, 0.014, 0.125, u + 0.068, bevel=0.004)
        box_esu(b, f"Slot_N_{idx}", "alien_survey_dark", 0.065, 0.001, u, 0.125, 0.014, u + 0.068, bevel=0.004)

    b.export_stage({"category": "alien_interior", "original": "cache/fidelity/baked/UINT1_35.glb"})


def build_uint1_36():
    """Alien Stairwell Corner Post Wrecked (snapped jagged at u~0.28 -> y=0.68m)."""
    b = AAABench("UINT1_36", "Alien Stairwell Corner Post Wrecked (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    w = 0.19

    box_esu(b, "Post_Foot", "alien_survey_dark", 0.006, 0.006, 0.00, w - 0.004, w - 0.004, 0.045, bevel=0.010)
    b.rattle("alien_rib_collar", "alien_copper", pt(w * 0.5, w * 0.5, 0.052), (0.36, 0.36, 0.062))
    box_esu(b, "Post_Stump", "alien_hull", 0.008, 0.008, 0.04, w - 0.006, w - 0.006, 0.215, bevel=0.012)
    box_esu(b, "Slot_E_Rem", "alien_survey_dark", w - 0.014, 0.065, 0.11, w - 0.001, 0.125, 0.175, bevel=0.004)
    # 3 jagged sheared shards crowning the snapped stump up to 0.68m (u=0.283)
    prism_esu(b, "Break_A", "alien_light", [(0.015, 0.015), (0.11, 0.015), (0.09, 0.11), (0.015, 0.10)], 0.20, 0.285, bevel_xy=0.008, rot=(8, -6, 0))
    prism_esu(b, "Break_B", "alien_deep", [(0.09, 0.02), (0.18, 0.02), (0.18, 0.17), (0.10, 0.16)], 0.19, 0.255, bevel_xy=0.008, rot=(-6, 10, 0))
    b.sphere_sculpt("Post_Spark", "glow_cyan", pt(0.09, 0.09, 0.235), (0.036, 0.036, 0.032), segs=12, rings_v=8)

    b.export_stage({"category": "alien_interior", "original": "cache/fidelity/baked/UINT1_36.glb"})


# ==============================================================================
# UINT1_38 (SHATTERED ALIEN CRYSTAL LAMP WRECK — MATCHES INTACT AAA UINT1_37!)
# ==============================================================================

def build_uint1_38():
    """Shattered Alien Crystal Lamp Beacon Wreck (tilted bronze base, snapped stem & glowing crystal shards).
    Baked bounds: x:[0.16..1.91], y:[-0.04..0.89], z:[0.23..1.61]
    """
    b = AAABench("UINT1_38", "Alien Crystal Lamp Beacon Wrecked (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    cx, cy = 1.0, -1.0
    rng = random.Random(138)

    # Knocked-askew octagonal base & Rattle collar matching intact UINT1_37
    b.lathe_z(
        "Lamp_Base_Wreck", "alien_survey_dark",
        [(0.62, 0.00), (0.62, 0.12), (0.48, 0.20), (0.32, 0.24), (0.06, 0.24)],
        center=(cx, cy, 0.0), segs=8, rot=(4.0, -3.5, 0.0), sharp=26.0,
    )
    b.rattle("alien_coil_ring", "alien_copper", (cx, cy, 0.24), (0.88, 0.88, 0.16), rot=(4.0, -3.5, 0.0))
    # Ring of surviving amber indicator lamps round base
    for i in range(8):
        if i in (2, 5):
            continue
        ang = i * math.tau / 8.0 + 0.3
        b.sphere_sculpt(f"Base_Light_{i}", "glow_amber", (cx + 0.48 * math.cos(ang), cy + 0.48 * math.sin(ang), 0.13), (0.042, 0.042, 0.028), segs=12, rings_v=8)

    # Snapped fluted shaft stem + jagged fractured top prongs rising to z=0.86m!
    b.lathe_z("Stem_Stump", "alien_hull", [(0.20, 0.22), (0.16, 0.44), (0.15, 0.68), (0.06, 0.68)], center=(cx, cy, 0.0), segs=20, flutes=8, flute_amp=0.06)
    for k in range(4):
        ang = k * math.pi * 0.5 + 0.4
        px, py = cx + 0.11 * math.cos(ang), cy + 0.11 * math.sin(ang)
        h_s = 0.20 if k % 2 == 0 else 0.14
        b.block(f"Stem_Prong_{k}", "alien_light", (px, py, 0.66 + h_s * 0.5), (0.08, 0.06, h_s), bevel=0.012, rot=(rng.uniform(-12, 12), rng.uniform(-12, 12), math.degrees(ang)))

    # Shattered glowing crystal splinters heaped on the base & strewn across the deck!
    # Also place 3 outer flung crystal shards matching exact baked bounds x:[0.16..1.91], z:[0.23..1.61]
    outer_shards = [(0.24, -0.82, 0.05), (1.84, -0.94, 0.05), (1.12, -0.30, 0.05)]
    for oi, (ox, oy, oz) in enumerate(outer_shards):
        b.lathe_z(
            f"Outer_Crystal_{oi}", "glow_amber" if oi % 2 else "glow_white",
            [(0.012, -0.09), (0.048, -0.02), (0.040, 0.03), (0.010, 0.09)],
            center=(ox, oy, oz), segs=5, rot=(82, 12 * oi, 45 * oi), sharp=18.0,
        )
    for i in range(18):
        ang = rng.uniform(0.0, math.tau)
        rad = rng.uniform(0.18, 0.54) if i < 12 else rng.uniform(0.56, 0.78)
        sx = cx + rad * math.cos(ang)
        sy = cy + rad * math.sin(ang)
        # Keep strictly within baked z:[0.23..1.61] -> y_blender:[-1.60..-0.24]
        sy = max(-1.56, min(-0.28, sy))
        sz = (0.16 + 0.14 * (1.0 - min(rad, 0.55) / 0.55)) if i < 12 else 0.04
        L = rng.uniform(0.12, 0.22)
        paint = ["glow_white", "glow_amber", "glow_cyan", "alien_light"][i % 4]
        b.lathe_z(
            f"Crystal_Shard_{i}", paint,
            [(0.012, -L * 0.5), (L * 0.26, -L * 0.1), (L * 0.22, L * 0.15), (0.010, L * 0.5)],
            center=(sx, sy, sz), segs=5,
            rot=(rng.uniform(58, 108), rng.uniform(-20, 20), rng.uniform(0, 360)),
            sharp=18.0,
        )

    b.export_stage({"category": "alien_interior", "original": "cache/fidelity/baked/UINT1_38.glb"})


# ==============================================================================
# UINT1_39 & UINT1_40 (NW-SE HALF DECK CORNER PLATES NE & SW)
# ==============================================================================

def _build_uint1_deck_corner(key: str, ne: bool):
    """Half-Deck Corner Plate cut along NW-SE diagonal (UINT1_39 NE, UINT1_40 SW)."""
    b = AAABench(key, f"Alien Interior Deck Corner {'NE' if ne else 'SW'} (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))

    def es(e, s):
        return (e, s) if ne else (s, e)

    prism_esu(b, "Corner_Plate", "alien_copper", [es(0.0, 0.0), es(1.0, 0.0), es(1.0, 1.0)], -0.040, 0.000, bevel_xy=0.010, bevel_z=0.008)
    # Outer edge seam + cut diagonal lip
    a_s, b_s = es(0.005, 0.002), es(0.995, 0.016)
    box_esu(b, "Edge_Seam", "alien_survey_dark", a_s[0], a_s[1], -0.004, b_s[0], b_s[1], 0.005, bevel=0.003)
    prism_esu(b, "Cut_Lip", "alien_deep", [es(0.01, 0.00), es(1.00, 0.99), es(1.00, 0.968), es(0.032, 0.00)], -0.004, 0.006, bevel_xy=0.004, bevel_z=0.003)

    # Cross-channels square to the diagonal cut + glowing amber energy conduit running from center to outer corner!
    prism_esu(b, "Dark_Channel", "alien_survey_dark", [es(0.22, 0.22), es(0.28, 0.28), es(0.55, 0.00), es(0.45, 0.00)], -0.004, 0.006, bevel_xy=0.004, bevel_z=0.003)
    prism_esu(b, "Glow_Groove", "alien_survey_dark", [es(0.46, 0.46), es(0.93, 0.00), es(1.00, 0.07), es(0.54, 0.54)], -0.004, 0.006, bevel_xy=0.004, bevel_z=0.003)
    prism_esu(b, "Glow_Conduit", "glow_amber", [es(0.48, 0.48), es(0.97, 0.00), es(1.00, 0.03), es(0.52, 0.52)], 0.000, 0.010, bevel_xy=0.004, bevel_z=0.003)
    # Raised bronze armored tie-studs along outer edge + flush deck inspection port
    p_port = es(0.72, 0.28)
    b.rattle("bolt_ring", "alien_survey_dark", pt(p_port[0], p_port[1], 0.004), (0.34, 0.34, 0.020))
    for i in range(1, 5):
        e_r, s_r = es(i / 5.0 + 0.04, 0.04)
        b.lathe_z(f"Edge_Bolt_{i}", "brass", [(0.030, 0.00), (0.026, 0.016), (0.010, 0.020)], center=pt(e_r, s_r, 0.0), segs=12)

    b.export_stage({"category": "alien_interior", "original": f"cache/fidelity/baked/{key}.glb"})


def build_uint1_39(): _build_uint1_deck_corner("UINT1_39", ne=True)
def build_uint1_40(): _build_uint1_deck_corner("UINT1_40", ne=False)


WAVE5_ITEMS = {
    "UINT1_19": (build_uint1_19, 1.15, 0xAAAF0519),
    "UINT1_20": (build_uint1_20, 1.25, 0xAAAF0520),
    "UINT1_21": (build_uint1_21, 1.15, 0xAAAF0521),
    "UINT1_22": (build_uint1_22, 1.25, 0xAAAF0522),
    "UINT1_23": (build_uint1_23, 1.15, 0xAAAF0523),
    "UINT1_24": (build_uint1_24, 1.25, 0xAAAF0524),
    "UINT1_27": (build_uint1_27, 1.20, 0xAAAF0527),
    "UINT1_28": (build_uint1_28, 1.20, 0xAAAF0528),
    "UINT1_29": (build_uint1_29, 1.15, 0xAAAF0529),
    "UINT1_30": (build_uint1_30, 1.20, 0xAAAF0530),
    "UINT1_31": (build_uint1_31, 1.20, 0xAAAF0531),
    "UINT1_32": (build_uint1_32, 1.15, 0xAAAF0532),
    "UINT1_33": (build_uint1_33, 1.25, 0xAAAF0533),
    "UINT1_34": (build_uint1_34, 1.25, 0xAAAF0534),
    "UINT1_35": (build_uint1_35, 1.35, 0xAAAF0535),
    "UINT1_36": (build_uint1_36, 1.35, 0xAAAF0536),
    "UINT1_38": (build_uint1_38, 1.25, 0xAAAF0538),
    "UINT1_39": (build_uint1_39, 1.25, 0xAAAF0539),
    "UINT1_40": (build_uint1_40, 1.25, 0xAAAF0540),
}

RECIPES = WAVE5_ITEMS
