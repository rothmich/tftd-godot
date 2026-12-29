"""Wave 3 Alien USO Fleet AAA 4K Remodels (15 tiles: completing UEXT3_10..24).

Targets:
  - UEXT3_10: West hull porthole
  - UEXT3_11..13: Inner hull liner walls (West, Diagonal, North) with glowing amber top slot & chevron ribs
  - UEXT3_14..16: Outer hull vent bands (North, Diagonal, West) with recessed louvres & Rattle bio-vents
  - UEXT3_17, 18, 22, 23, 24: Outer hull armored roof plates & diagonal roof halves with gold grid beams
  - UEXT3_19..21: Outer hull glowing cyan emitter light bands (North, Diagonal, West)
"""

from __future__ import annotations

import math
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
    diag_hull_face,
    face_box,
    face_lathe,
    face_rattle,
    north_hull_face,
    prism_esu,
    pt,
    west_hull_face,
)
from alien_fleet_w2 import (
    add_hull_carapace,
    add_hull_strakes,
    add_oval_porthole,
    add_y_brace_panel,
)


# ==============================================================================
# UEXT3_10 (WEST HULL PORTHOLE)
# ==============================================================================

def build_uext3_10():
    """Alien USO Outer Hull West Porthole Window (x:[0..0.90], y:[0..2.30], z:[0..2])."""
    b = AAABench("UEXT3_10", "Alien USO Outer Hull West Porthole (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    F = west_hull_face()
    add_hull_carapace(b, F)
    add_hull_strakes(b, F, gaps=((0.40, 0.92),))
    add_y_brace_panel(b, F, 0.07, 0.35)
    add_oval_porthole(b, F, fc=0.66, uc=0.53)
    b.export_stage({"category": "alien_exterior", "original": "cache/fidelity/baked/UEXT3_10.glb"})


# ==============================================================================
# UEXT3_11..13 (INNER HULL BIOMECH LINER WALLS: WEST, DIAGONAL, NORTH)
# ==============================================================================

def _build_uext3_inner_wall(key: str, face: HullFace, label_dir: str):
    """Thin sculpted teal biomech hull liner with glowing amber upper slot & raised chevron ribs.
    UEXT3_11 (West):     x:[0.00..0.11], y:[0..2.40], z:[-0.01..2.01]
    UEXT3_12 (Diagonal): x:[-0.06..2.00], y:[0..2.40], z:[-0.06..2.00]
    UEXT3_13 (North):    x:[-0.01..2.01], y:[0..2.40], z:[0.00..0.11]
    Note: HullFace places outer flat surface at d = T_HULL * sc; we offset back using explicit
    local normal coordinate `n_rel` around `-T_HULL * sc` so the thin panel lies right on the wall line!
    """
    b = AAABench(key, f"Alien USO Inner Liner Wall {label_dir} (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))

    # Helper placing thin wall relative to wall line a-b (d_out in tile fractions: -0.045..0.008)
    n0_base = -0.375 * face.sc  # n value that maps to d = 0 on the wall line

    def lbox(name, paint, f0, f1, u0, u1, d0, d1, bevel=0.008):
        return face_box(b, name, paint, face, f0, f1, u0, u1, n0_base + d0, n0_base + d1, bevel=bevel)

    def lbar(name, paint, a_fu, b_fu, d_off, r=0.022):
        p0 = face.pos(a_fu[0], a_fu[1], n0_base + d_off)
        p1 = face.pos(b_fu[0], b_fu[1], n0_base + d_off)
        return b.capsule(name, paint, p0, p1, r, r, segs=10, rings_cap=3)

    # Main beveled teal bioalloy wall plate + armored dark skirting + upper recessed amber light trough
    lbox("Liner_Plate", "alien_hull", 0.00, 1.00, 0.00, 1.00, -0.044, -0.004, bevel=0.009)
    lbox("Liner_Skirting", "alien_survey_dark", 0.00, 1.00, 0.00, 0.055, -0.046, 0.008, bevel=0.007)
    lbox("Liner_Coping", "alien_light", 0.00, 1.00, 0.965, 1.00, -0.046, 0.008, bevel=0.007)
    lbox("Slot_Frame", "alien_deep", 0.10, 0.90, 0.862, 0.946, -0.014, 0.005, bevel=0.005)
    lbox("Slot_Glow_Outer", "alien_copper", 0.14, 0.86, 0.880, 0.928, -0.004, 0.007, bevel=0.004)
    lbox("Slot_Glow_Core", "glow_amber", 0.24, 0.76, 0.886, 0.922, 0.000, 0.011, bevel=0.004)

    # Sculpted Precursor raised light-teal structural rib frame, upper yoke, chevron & braced lower corners
    ribs = [
        ((0.02, 0.06), (0.02, 0.97)), ((0.98, 0.06), (0.98, 0.97)),
        ((0.02, 0.83), (0.98, 0.83)),
        ((0.34, 0.83), (0.34, 0.69)), ((0.34, 0.69), (0.44, 0.60)),
        ((0.66, 0.83), (0.66, 0.69)), ((0.66, 0.69), (0.56, 0.60)), ((0.44, 0.60), (0.56, 0.60)),
        ((0.42, 0.56), (0.04, 0.40)), ((0.58, 0.56), (0.96, 0.40)), ((0.42, 0.56), (0.58, 0.56)),
        ((0.06, 0.36), (0.06, 0.16)), ((0.06, 0.16), (0.14, 0.09)), ((0.14, 0.09), (0.28, 0.07)),
        ((0.94, 0.36), (0.94, 0.16)), ((0.94, 0.16), (0.86, 0.09)), ((0.86, 0.09), (0.72, 0.07)),
    ]
    for i, (ra, rb) in enumerate(ribs):
        lbar(f"Liner_Rib_{i}", "alien_light", ra, rb, -0.002, r=0.024)

    # Subtle recessed center bio-vent accent below the chevron
    face_rattle(b, "alien_bio_vent", "alien_deep", face, 0.50, 0.24, n0_base + 0.002, 0.52 * face.length, 0.34, 0.028)

    b.export_stage({"category": "alien_exterior", "original": f"cache/fidelity/baked/{key}.glb"})


def build_uext3_11():
    _build_uext3_inner_wall("UEXT3_11", HullFace((0.045, 1.0), (0.045, 0.0), (1.0, 0.0), 1.0), "West")


def build_uext3_12():
    _build_uext3_inner_wall("UEXT3_12", HullFace((0.0, 1.0), (1.0, 0.0), (1.0, 1.0), 1.0), "Diagonal")


def build_uext3_13():
    _build_uext3_inner_wall("UEXT3_13", HullFace((1.0, 0.045), (0.0, 0.045), (0.0, 1.0), 1.0), "North")


# ==============================================================================
# UEXT3_14..16 (OUTER HULL VENT BANDS: NORTH, DIAGONAL, WEST)
# ==============================================================================

def _build_uext3_vent_band(key: str, face: HullFace, label_dir: str):
    """Curved armored golden-copper outer hull with deep recessed bronze intake vent & angled louvres."""
    b = AAABench(key, f"Alien USO Outer Hull Vent Band {label_dir} (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))

    f0, f1, u0, u1 = (0.12, 0.88, 0.27, 0.80) if face.length > 1.2 else (0.15, 0.85, 0.27, 0.80)
    depth = 0.105
    nd = depth * face.sc
    add_hull_carapace(b, face, recess=(f0, f1, u0, u1), recess_depth=depth)
    add_hull_strakes(b, face)

    # Recessed dark reactor vent back-plenum + warm inner heat shimmer strip
    face_box(b, "Vent_Back", "alien_belly", face, f0 + 0.02, f1 - 0.02, u0 + 0.02, u1 - 0.02, -nd, -nd + 0.018, bevel=0.004)
    face_box(b, "Vent_Shadow_Side", "alien_survey_dark", face, f1 - 0.075 / face.length, f1 - 0.01, u0 + 0.01, u1 - 0.01, -nd, -0.008, bevel=0.005)
    face_box(b, "Vent_Heat_Core", "glow_amber", face, f0 + 0.08, f1 - 0.10, u0 + 0.10, u1 - 0.10, -nd + 0.012, -nd + 0.024, bevel=0.004)

    # 7 heavy overlapping golden-brass intake louvre blades across the vent aperture
    for i in range(7):
        u_hi = u1 - 0.048 - i * (u1 - u0 - 0.08) / 6.3
        face_box(
            b, f"Vent_Louvre_{i}", "brass",
            face, f0 + 0.025 / face.length, f1 - 0.07 / face.length,
            u_hi - 0.042, u_hi, -nd + 0.018, -0.016, bevel=0.007,
        )
    # Central vertical armored grille divider bar + Rattle bio-vent detail along upper vent lip
    face_box(b, "Vent_Mullion", "alien_copper", face, (f0 + f1) * 0.5 - 0.022 / face.length, (f0 + f1) * 0.5 + 0.022 / face.length, u0 + 0.02, u1 - 0.02, -nd + 0.015, -0.008, bevel=0.006)
    face_rattle(b, "alien_bio_vent", "alien_deep", face, (f0 + f1) * 0.5, u0 + 0.04, -0.010, (f1 - f0) * face.length * 1.4, 0.14, 0.042)

    b.export_stage({"category": "alien_exterior", "original": f"cache/fidelity/baked/{key}.glb"})


def build_uext3_14(): _build_uext3_vent_band("UEXT3_14", north_hull_face(), "North")
def build_uext3_15(): _build_uext3_vent_band("UEXT3_15", diag_hull_face(), "Diagonal")
def build_uext3_16(): _build_uext3_vent_band("UEXT3_16", west_hull_face(), "West")


# ==============================================================================
# UEXT3_19..21 (OUTER HULL GLOWING LIGHT BANDS: NORTH, DIAGONAL, WEST)
# ==============================================================================

def _build_uext3_light_cardinal(key: str, face: HullFace, label_dir: str):
    """Curved armored golden-copper outer hull with recessed glowing cyan dome lamp over slotted housing."""
    b = AAABench(key, f"Alien USO Outer Hull Light Band {label_dir} (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))

    f0, f1, u0, u1 = 0.15, 0.85, 0.27, 0.80
    depth = 0.105
    add_hull_carapace(b, face, recess=(f0, f1, u0, u1), recess_depth=depth)
    add_hull_strakes(b, face)

    # Dark recess backing + lower slotted bronze ballast housing
    face_box(b, "Lamp_Recess_Back", "alien_survey_dark", face, f0 + 0.015, f1 - 0.015, u0 + 0.015, u1 - 0.015, -depth, -depth + 0.018, bevel=0.004)
    face_box(b, "Lamp_Shadow_Wall", "alien_belly", face, f1 - 0.07, f1 - 0.01, u0 + 0.01, u1 - 0.01, -depth, -0.008, bevel=0.005)
    face_box(b, "Lamp_Ballast", "alien_copper", face, f0 + 0.025, f1 - 0.07, u0 + 0.01, 0.42, -depth + 0.012, -0.042, bevel=0.010)
    face_rattle(b, "alien_bio_vent", "alien_deep", face, 0.46, 0.34, -0.040, 0.94, 0.26, 0.036)

    # Circular glowing cyan navigation/searchlight emitter set in Rattle grav-iris collar!
    fc, uc = 0.47, 0.635
    face_rattle(b, "alien_grav_iris", "alien_light", face, fc, uc, -0.052, 0.96, 0.96, 0.068)
    face_lathe(
        b, "Emitter_Dome", "glow_cyan", face, fc, uc,
        [(0.38, -0.072), (0.37, -0.034), (0.28, -0.004), (0.14, 0.012), (0.03, 0.016), (0.03, -0.072)],
        segs=36, sharp=48.0,
    )
    face_lathe(
        b, "Emitter_Hot_Core", "glow_white", face, fc, uc,
        [(0.14, -0.010), (0.12, 0.014), (0.03, 0.020), (0.03, -0.010)],
        segs=20,
    )

    b.export_stage({"category": "alien_exterior", "original": f"cache/fidelity/baked/{key}.glb"})


def build_uext3_19(): _build_uext3_light_cardinal("UEXT3_19", north_hull_face(), "North")
def build_uext3_21(): _build_uext3_light_cardinal("UEXT3_21", west_hull_face(), "West")


def build_uext3_20():
    """Diagonal Outer Hull Glowing Plasma Light Tube Band (x:[0..2.37], y:[0..2.30], z:[0..2.37])."""
    b = AAABench("UEXT3_20", "Alien USO Outer Hull Diagonal Light Band (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    F = diag_hull_face()

    f0, f1, u0, u1 = 0.10, 0.90, 0.27, 0.78
    depth = 0.130
    nd = depth * F.sc
    add_hull_carapace(b, F, recess=(f0, f1, u0, u1), recess_depth=depth)
    add_hull_strakes(b, F)

    g0, g1 = f0 + 0.035 / F.length, f1 - 0.035 / F.length
    face_box(b, "Tube_Back", "alien_survey_dark", F, f0 + 0.01, f1 - 0.01, u0 + 0.01, u1 - 0.01, -nd, -nd + 0.018, bevel=0.004)
    # Heavy horizontal glowing cyan plasma emitter tube + bright core filament + secondary under-tube
    face_box(b, "Main_Plasma_Tube", "glow_cyan", F, g0, g1, 0.46, 0.70, -nd + 0.014, -0.024, bevel=0.036)
    b.capsule("Core_Filament", "glow_white", F.pos(g0 + 0.04, 0.585, -0.016), F.pos(g1 - 0.04, 0.585, -0.016), 0.034, 0.034, segs=14, rings_cap=3)
    face_box(b, "Secondary_Tube", "glow_ice", F, g0, g1, 0.31, 0.40, -nd + 0.014, -0.038, bevel=0.020)

    # Central armored containment clamp + flanking retention collars
    for idx, fc_c in enumerate((0.28, 0.50, 0.72)):
        w_c = 0.030 if idx == 1 else 0.018
        face_box(b, f"Tube_Clamp_{idx}", "alien_deep" if idx == 1 else "alien_copper", F, fc_c - w_c, fc_c + w_c, u0 + 0.01, u1 - 0.01, -nd + 0.01, -0.010, bevel=0.008)
    face_box(b, "Clamp_Cap", "alien_light", F, 0.476, 0.524, 0.44, 0.72, -0.020, -0.002, bevel=0.006)

    b.export_stage({"category": "alien_exterior", "original": "cache/fidelity/baked/UEXT3_20.glb"})


# ==============================================================================
# UEXT3_17, 18, 22, 23, 24 (ARMORED OUTER HULL ROOF PLATES & DIAGONAL HALVES)
# ==============================================================================

def _roof_bolt_row(b: AAABench, tag: str, a_es: tuple[float, float], c_es: tuple[float, float], count: int):
    for i in range(1, count + 1):
        t = i / (count + 1)
        e = a_es[0] + (c_es[0] - a_es[0]) * t
        s = a_es[1] + (c_es[1] - a_es[1]) * t
        b.lathe_z(
            f"Roof_Bolt_{tag}_{i}", "alien_copper",
            [(0.032, 0.056), (0.028, 0.070), (0.012, 0.074)],
            center=pt(e, s, 0.0), segs=12,
        )


def build_uext3_17():
    """Alien USO Armored Roof Plate (pale-cyan plate + N & W raised gold structural beams).
    Baked bounds: x:[0..2], y:[-0.10..0.07], z:[0..2]
    """
    b = AAABench("UEXT3_17", "Alien USO Armored Roof Plate (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    w = 0.16

    # Main armored pale-cyan roof hull deck slab + recessed panel grid grooves
    box_esu(b, "Roof_Slab", "alien_survey_light", 0.00, 0.00, -0.040, 1.00, 1.00, 0.000, bevel=0.014)
    box_esu(b, "Roof_Inset", "alien_light", w + 0.06, w + 0.06, -0.008, 0.94, 0.94, 0.006, bevel=0.008)
    # Raised golden-bronze structural grid beams along North & West edges
    box_esu(b, "Beam_North", "brass", 0.00, 0.00, -0.004, 1.00, w, 0.026, bevel=0.012)
    box_esu(b, "Beam_West", "brass", 0.00, w - 0.004, -0.004, w, 1.00, 0.026, bevel=0.012)
    # Dark blue recessed drainage channels inside the gold beams
    box_esu(b, "Groove_North", "alien_survey_dark", w, w, -0.004, 1.00, w + 0.030, 0.008, bevel=0.004)
    box_esu(b, "Groove_West", "alien_survey_dark", w, w + 0.026, -0.004, w + 0.030, 1.00, 0.008, bevel=0.004)
    # Subtle flush inspection hatch collar in center of roof panel
    b.rattle("bolt_ring", "alien_hull", pt(0.58, 0.58, 0.005), (0.52, 0.52, 0.024))
    _roof_bolt_row(b, "N", (w, w * 0.5), (1.0, w * 0.5), 4)
    _roof_bolt_row(b, "W", (w * 0.5, w), (w * 0.5, 1.0), 4)

    b.export_stage({"category": "alien_exterior", "original": "cache/fidelity/baked/UEXT3_17.glb"})


def build_uext3_18():
    """Alien USO Roof Half North-West (SW-NE diagonal cut, N & W gold beams)."""
    b = AAABench("UEXT3_18", "Alien USO Roof Half NW (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    w, g = 0.16, 0.05

    prism_esu(b, "Roof_NW_Slab", "alien_survey_light", [(0, 0), (1, 0), (0, 1)], -0.040, 0.000, bevel_xy=0.012, bevel_z=0.010)
    prism_esu(b, "Beam_N", "brass", [(0, 0), (1, 0), (1 - w, w), (0, w)], -0.004, 0.026, bevel_xy=0.010, bevel_z=0.008)
    prism_esu(b, "Beam_W", "brass", [(0, w - 0.004), (w, w - 0.004), (w, 1 - w), (0, 1)], -0.004, 0.026, bevel_xy=0.010, bevel_z=0.008)
    prism_esu(b, "Groove_N", "alien_survey_dark", [(w, w), (1 - w, w), (1 - w - g, w + g), (w, w + g)], -0.004, 0.008, bevel_xy=0.005, bevel_z=0.004)
    prism_esu(b, "Groove_W", "alien_survey_dark", [(w, w + g - 0.004), (w + g, w + g - 0.004), (w + g, 1 - w - g), (w, 1 - w)], -0.004, 0.008, bevel_xy=0.005, bevel_z=0.004)
    b.rattle("bolt_ring", "alien_hull", pt(0.36, 0.36, 0.005), (0.38, 0.38, 0.022))
    _roof_bolt_row(b, "N", (w * 0.5, w * 0.5), (1.0 - w * 0.6, w * 0.5), 3)
    _roof_bolt_row(b, "W", (w * 0.5, w * 1.1), (w * 0.5, 1.0 - w * 0.6), 3)

    b.export_stage({"category": "alien_exterior", "original": "cache/fidelity/baked/UEXT3_18.glb"})


def build_uext3_22():
    """Alien USO Roof Half South-East (SW-NE diagonal cut, diagonal gold beam)."""
    b = AAABench("UEXT3_22", "Alien USO Roof Half SE (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    w, g = 0.13, 0.05

    prism_esu(b, "Roof_SE_Slab", "alien_survey_light", [(1, 0), (1, 1), (0, 1)], -0.040, 0.000, bevel_xy=0.012, bevel_z=0.010)
    prism_esu(b, "Beam_Diag", "brass", [(1, 0), (1, w), (w, 1), (0, 1)], -0.004, 0.026, bevel_xy=0.010, bevel_z=0.008)
    prism_esu(b, "Groove_Diag", "alien_survey_dark", [(1, w), (1, w + g), (w + g, 1), (w, 1)], -0.004, 0.008, bevel_xy=0.005, bevel_z=0.004)
    b.rattle("bolt_ring", "alien_hull", pt(0.72, 0.72, 0.005), (0.42, 0.42, 0.022))
    _roof_bolt_row(b, "D", (1.0 - w * 0.3, w * 0.55), (w * 0.55, 1.0 - w * 0.3), 4)

    b.export_stage({"category": "alien_exterior", "original": "cache/fidelity/baked/UEXT3_22.glb"})


def build_uext3_23():
    """Alien USO Roof Half North-East (NW-SE diagonal cut, North gold beam)."""
    b = AAABench("UEXT3_23", "Alien USO Roof Half NE (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    w, g = 0.16, 0.05

    prism_esu(b, "Roof_NE_Slab", "alien_survey_light", [(0, 0), (1, 0), (1, 1)], -0.040, 0.000, bevel_xy=0.012, bevel_z=0.010)
    prism_esu(b, "Beam_N", "brass", [(0, 0), (1, 0), (1, w), (w, w)], -0.004, 0.026, bevel_xy=0.010, bevel_z=0.008)
    prism_esu(b, "Groove_N", "alien_survey_dark", [(w, w), (1, w), (1, w + g), (w + g, w + g)], -0.004, 0.008, bevel_xy=0.005, bevel_z=0.004)
    b.rattle("bolt_ring", "alien_hull", pt(0.72, 0.36, 0.005), (0.38, 0.38, 0.022))
    _roof_bolt_row(b, "N", (w * 0.8, w * 0.5), (0.96, w * 0.5), 4)

    b.export_stage({"category": "alien_exterior", "original": "cache/fidelity/baked/UEXT3_23.glb"})


def build_uext3_24():
    """Alien USO Roof Half South-West (NW-SE diagonal cut, West gold beam)."""
    b = AAABench("UEXT3_24", "Alien USO Roof Half SW (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    w, g = 0.16, 0.05

    prism_esu(b, "Roof_SW_Slab", "alien_survey_light", [(0, 0), (1, 1), (0, 1)], -0.040, 0.000, bevel_xy=0.012, bevel_z=0.010)
    prism_esu(b, "Beam_W", "brass", [(0, 0), (w, w), (w, 1), (0, 1)], -0.004, 0.026, bevel_xy=0.010, bevel_z=0.008)
    prism_esu(b, "Groove_W", "alien_survey_dark", [(w, w), (w + g, w + g), (w + g, 1), (w, 1)], -0.004, 0.008, bevel_xy=0.005, bevel_z=0.004)
    b.rattle("bolt_ring", "alien_hull", pt(0.36, 0.72, 0.005), (0.38, 0.38, 0.022))
    _roof_bolt_row(b, "W", (w * 0.5, w * 0.8), (w * 0.5, 0.96), 4)

    b.export_stage({"category": "alien_exterior", "original": "cache/fidelity/baked/UEXT3_24.glb"})


WAVE3_ITEMS = {
    "UEXT3_10": (build_uext3_10, 1.15, 0xAAAF0310),
    "UEXT3_11": (build_uext3_11, 1.25, 0xAAAF0311),
    "UEXT3_12": (build_uext3_12, 1.20, 0xAAAF0312),
    "UEXT3_13": (build_uext3_13, 1.25, 0xAAAF0313),
    "UEXT3_14": (build_uext3_14, 1.15, 0xAAAF0314),
    "UEXT3_15": (build_uext3_15, 1.10, 0xAAAF0315),
    "UEXT3_16": (build_uext3_16, 1.15, 0xAAAF0316),
    "UEXT3_17": (build_uext3_17, 1.25, 0xAAAF0317),
    "UEXT3_18": (build_uext3_18, 1.25, 0xAAAF0318),
    "UEXT3_19": (build_uext3_19, 1.15, 0xAAAF0319),
    "UEXT3_20": (build_uext3_20, 1.10, 0xAAAF0320),
    "UEXT3_21": (build_uext3_21, 1.15, 0xAAAF0321),
    "UEXT3_22": (build_uext3_22, 1.25, 0xAAAF0322),
    "UEXT3_23": (build_uext3_23, 1.25, 0xAAAF0323),
    "UEXT3_24": (build_uext3_24, 1.25, 0xAAAF0324),
}

RECIPES = WAVE3_ITEMS
