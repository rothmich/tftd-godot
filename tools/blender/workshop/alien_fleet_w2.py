"""Wave 2 Alien USO Fleet AAA 4K Remodels (19 tiles: all 9 UEXT2 + UEXT3_00..09).

Targets:
  - UEXT2 (all 9): UEXT2_00..08 (outer hull grav-lift hatch + outer bulkhead doors open/closed/lit)
  - UEXT3 (first 10): UEXT3_00..09 (curved armored outer hull straight/diagonal, couplers,
    hull wreckage, and porthole hull stretches)

All outer hull pieces share the exact HULL_PROFILE (T=0.375, DIAG=sqrt(0.5)) so straight
stretches, 45-deg diagonals, coupler posts, and doors lock together seamlessly in combat!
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
    DIAG_SCALE,
    HULL_PROFILE,
    T_HULL,
    TX,
    TZ,
    HullFace,
    bar_esu,
    box_esu,
    diag_hull_face,
    face_box,
    face_lathe,
    face_rattle,
    has_rattle,
    jagged_plate_esu,
    north_hull_face,
    pipe_esu,
    prism_esu,
    pt,
    shard_esu,
    shrink_profile,
    sweep_hull_section,
    west_hull_face,
)


# ==============================================================================
# SHARED OUTER HULL ARCHITECTURAL HELPERS (UEXT2 & UEXT3)
# ==============================================================================

SEAM_F = 0.008  # dark recessed expansion joint at tile ends


def add_hull_carapace(
    b: AAABench,
    face: HullFace,
    recess: tuple[float, float, float, float] | None = None,
    recess_depth: float = 0.095,
    include_seams: bool = True,
):
    """Build the curved golden-copper USO outer hull carapace along `face`.
    Optionally carves a clean watertight recessed bay `(f0, f1, u0, u1)` with bronze lining.
    """
    sf = SEAM_F / face.length if include_seams else 0.0
    if include_seams:
        core_prof = shrink_profile(HULL_PROFILE, 0.016, 0.014)
        sweep_hull_section(b, "Hull_Seam_A", "alien_survey_dark", face, core_prof, 0.0, sf + 0.004, bevel_f=0.002)
        sweep_hull_section(b, "Hull_Seam_B", "alien_survey_dark", face, core_prof, 1.0 - sf - 0.004, 1.0, bevel_f=0.002)

    if recess is None:
        sweep_hull_section(b, "Hull_Carapace", "brass", face, HULL_PROFILE, sf, 1.0 - sf, bevel_f=0.010, sharp=38.0)
        return

    f0, f1, u0, u1 = recess
    # Left & right full-section hull cheeks flanking the recessed bay
    sweep_hull_section(b, "Hull_Cheek_L", "brass", face, HULL_PROFILE, sf, f0 + 0.003, bevel_f=0.008, sharp=38.0)
    sweep_hull_section(b, "Hull_Cheek_R", "brass", face, HULL_PROFILE, f1 - 0.003, 1.0 - sf, bevel_f=0.008, sharp=38.0)
    # Recessed center section (notched inward by recess_depth between u0..u1)
    upper_tail = HULL_PROFILE[6:] if u1 >= 0.795 else HULL_PROFILE[5:]
    notched = (
        HULL_PROFILE[:4]
        + [
            (T_HULL, 0.240),
            (T_HULL, u0),
            (T_HULL - recess_depth, u0),
            (T_HULL - recess_depth, u1),
            (T_HULL, u1),
        ]
        + upper_tail
    )
    sweep_hull_section(b, "Hull_Recess_Body", "brass", face, notched, f0, f1, bevel_f=0.006, sharp=36.0)

    # Heavy beveled dark-copper recess frame lining
    nd = recess_depth * face.sc
    lf = 0.026 / face.length
    face_box(b, "Recess_Lining_L", "alien_copper", face, f0 - 0.004 / face.length, f0 + lf, u0 - 0.005, u1 + 0.005, -nd, 0.006, bevel=0.008)
    face_box(b, "Recess_Lining_R", "alien_copper", face, f1 - lf, f1 + 0.004 / face.length, u0 - 0.005, u1 + 0.005, -nd, 0.006, bevel=0.008)
    face_box(b, "Recess_Lining_B", "alien_copper", face, f0, f1, u0 - 0.006, u0 + 0.032, -nd, 0.006, bevel=0.008)
    face_box(b, "Recess_Lining_T", "alien_copper", face, f0, f1, u1 - 0.032, u1 + 0.006, -nd, 0.006, bevel=0.008)


def add_hull_strakes(b: AAABench, face: HullFace, gaps: tuple[tuple[float, float], ...] = ()):
    """Add lower chine rail, upper shoulder bumper strake, Rattle hull ribs & end armor clamps."""
    sf = SEAM_F / face.length
    spans = [(sf + 0.006, 1.0 - sf - 0.006)]
    for g0, g1 in gaps:
        spans = [
            s for a, c in spans
            for s in ((a, min(c, g0)), (max(a, g1), c))
            if s[1] - s[0] > 0.04
        ]
    for idx, (u0, u1, paint) in enumerate([(0.228, 0.264, "alien_copper"), (0.798, 0.834, "alien_copper")]):
        for si, (a, c) in enumerate(spans):
            face_box(b, f"Strake_Rail_{idx}_{si}", paint, face, a, c, u0, u1, -0.020, 0.012, bevel=0.010)
            # Subtle dark seam groove just beneath/above strake
            gu0, gu1 = (u1 + 0.002, u1 + 0.012) if idx == 0 else (u0 - 0.012, u0 - 0.002)
            face_box(b, f"Strake_Groove_{idx}_{si}", "alien_survey_dark", face, a + 0.01, c - 0.01, gu0, gu1, -0.008, 0.005, bevel=0.004)

    # Shoulder armor spine caps along upper curve (u=0.885)
    n_caps = max(3, int(round(face.length * 4)))
    for i in range(n_caps):
        f = (i + 0.5) / n_caps
        if any(g0 - 0.03 < f < g1 + 0.03 for g0, g1 in gaps):
            continue
        face_box(b, f"Shoulder_Clamp_{i}", "alien_copper", face, f - 0.035 / face.length, f + 0.035 / face.length, 0.862, 0.910, face.n_of(0.320) - 0.018, face.n_of(0.355), bevel=0.008)

    # End bulkhead vertical reinforcement flanges (clean bevelled vertical ribs at tile ends)
    for side_i, f_pos in enumerate((0.042 / face.length, 1.0 - 0.042 / face.length)):
        if any(g0 - 0.02 < f_pos < g1 + 0.02 for g0, g1 in gaps):
            continue
        face_box(b, f"End_Flange_{side_i}", "alien_copper", face, f_pos - 0.024 / face.length, f_pos + 0.024 / face.length, 0.265, 0.795, -0.008, 0.014, bevel=0.008)
        face_box(b, f"End_Clamp_B_{side_i}", "brass", face, f_pos - 0.032 / face.length, f_pos + 0.032 / face.length, 0.30, 0.36, -0.004, 0.020, bevel=0.006)
        face_box(b, f"End_Clamp_T_{side_i}", "brass", face, f_pos - 0.032 / face.length, f_pos + 0.032 / face.length, 0.70, 0.76, -0.004, 0.020, bevel=0.006)


def add_y_brace_panel(b: AAABench, face: HullFace, f0: float, f1: float, u0: float = 0.295, u1: float = 0.760, tag: str = ""):
    """Classic TFTD sunk armor panel with sculpted Y-brace spine, central Rattle boss & dark frame."""
    g = 0.018
    lf = g / face.length
    # Dark framing border channels (L/R cleanly inset between B & T to avoid coplanar corner junctions)
    face_box(b, f"Pnl_Frm_B{tag}", "alien_survey_dark", face, f0, f1, u0, u0 + g * 1.1, -0.008, 0.005, bevel=0.004)
    face_box(b, f"Pnl_Frm_T{tag}", "alien_survey_dark", face, f0, f1, u1 - g * 1.1, u1, -0.008, 0.005, bevel=0.004)
    face_box(b, f"Pnl_Frm_L{tag}", "alien_survey_dark", face, f0, f0 + lf, u0 + g * 1.18, u1 - g * 1.18, -0.007, 0.0045, bevel=0.004)
    face_box(b, f"Pnl_Frm_R{tag}", "alien_survey_dark", face, f1 - lf, f1, u0 + g * 1.18, u1 - g * 1.18, -0.007, 0.0045, bevel=0.004)
    # Recessed inner bronze plate
    face_box(b, f"Pnl_Plate{tag}", "alien_copper", face, f0 + lf * 0.9, f1 - lf * 0.9, u0 + g, u1 - g, -0.012, 0.002, bevel=0.005)

    # Sculpted Y-brace struts radiating from central hub
    fm = (f0 + f1) * 0.5
    um = u0 + (u1 - u0) * 0.48
    ins = 0.06 / face.length
    p_hub = face.pos(fm, um, 0.010)
    p_bot = face.pos(fm, u0 + 0.035, 0.010)
    p_tl = face.pos(f0 + ins, u1 - 0.045, 0.010)
    p_tr = face.pos(f1 - ins, u1 - 0.045, 0.010)
    b.capsule(f"Y_Stem{tag}", "brass", p_bot, p_hub, 0.042, 0.048, segs=12, rings_cap=3)
    b.capsule(f"Y_Arm_L{tag}", "brass", p_hub, p_tl, 0.044, 0.036, segs=12, rings_cap=3)
    b.capsule(f"Y_Arm_R{tag}", "brass", p_hub, p_tr, 0.044, 0.036, segs=12, rings_cap=3)

    # Central Rattle machined boss lock hub + Precursor arch rib framing upper panel
    hub_r = min(0.28, (f1 - f0) * face.length * 0.42)
    face_rattle(b, "bolt_ring", "brass", face, fm, um, 0.012, hub_r, hub_r, 0.048)
    span_m = (f1 - f0) * face.length * TX
    if has_rattle("alien_hull_rib") and span_m >= 0.85:
        arch_w = min(1.08, span_m * 0.72)
        face_rattle(b, "alien_hull_rib", "alien_copper", face, fm, u1 - 0.14, 0.010, arch_w, arch_w * 0.46, 0.042)
    # Small subtle glowing sensor node nestled in the hub center
    b.sphere_sculpt(f"Y_Node{tag}", "alien_light", face.pos(fm, um, 0.016), (0.045, 0.045, 0.045), segs=14, rings_v=10)


# ==============================================================================
# UEXT2 (ALL 9 OUTER HULL HATCH & PRESSURE DOOR TILES)
# ==============================================================================

def build_uext2_00():
    """Alien USO Hull Grav-Lift Hatch Pad (gold deck plate dished into Rattle iris & glowing cyan lens).
    Baked bounds: x:[0.00..2.00], y:[-0.10..0.04], z:[0.00..2.00]
    """
    b = AAABench("UEXT2_00", "Alien USO Hull Grav-Lift Hatch Pad (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    cx, cy = 1.0, -1.0

    # Heavy beveled golden-copper exterior hatch plate (z = -0.096..0.000)
    box_esu(b, "Hatch_Plate", "brass", 0.00, 0.00, -0.040, 1.00, 1.00, 0.000, bevel=0.014)
    # Corner interlocking deck seams & armored corner latches
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.block(f"Hatch_Corner_{sx}_{sy}", "alien_copper", (cx + sx * 0.84, cy + sy * 0.84, 0.004), (0.24, 0.24, 0.022), bevel=0.006)
    # Outer bronze dished collar + Rattle grav-iris pressure seal bezel
    b.lathe_z(
        "Hatch_Collar", "alien_copper",
        [(0.96, -0.04), (0.96, 0.012), (0.90, 0.016), (0.86, 0.004), (0.86, -0.04)],
        center=(cx, cy, 0.0), segs=48, sharp=34.0,
    )
    b.rattle("alien_grav_iris", "alien_survey_dark", (cx, cy, 0.016), (1.76, 1.76, 0.042))
    # Deep-blue armored viewport glass lens + dual glowing cyan illumination bands showing from below!
    b.lathe_z(
        "Hatch_Lens_Base", "canopy_glass",
        [(0.74, -0.02), (0.74, 0.006), (0.58, 0.014), (0.04, 0.018), (0.04, -0.02)],
        center=(cx, cy, 0.0), segs=44,
    )
    for idx, sy_off in enumerate((-0.36, 0.36)):
        b.block(f"Lens_Glow_Band_{idx}", "glow_cyan", (cx, cy + sy_off, 0.014), (1.22, 0.22, 0.016), bevel=0.006)
    b.block("Lens_Center_Rib", "alien_deep", (cx, cy, 0.018), (1.38, 0.09, 0.018), bevel=0.005)

    b.export_stage({"category": "alien_exterior", "original": "cache/fidelity/baked/UEXT2_00.glb"})


def _build_uext2_door_closed(key: str, west: bool, lit: bool):
    """Alien USO Outer Hull Sliding Pressure Door (Closed: full curved HULL leaf + jamb or lit end-window).
    UEXT2_01 (N):     x:[0.00..2.00], y:[0.00..2.30], z:[0.00..0.78]
    UEXT2_03 (W):     x:[0.00..0.78], y:[0.00..2.30], z:[0.00..2.00]
    UEXT2_05 (W lit): x:[0.00..0.78], y:[0.00..2.30], z:[0.00..2.02]
    UEXT2_07 (N lit): x:[0.00..2.02], y:[0.00..2.30], z:[0.00..0.78]
    """
    side_lbl = "West" if west else "North"
    lit_lbl = " Lit" if lit else ""
    b = AAABench(key, f"Alien USO Outer Door {side_lbl}{lit_lbl} Closed (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))

    # Note: in original UEXT2, north runs a=0..1 along +e (west->east), west runs a=0..1 along +s (north->south)!
    face = HullFace((0.0, 0.0), (0.0, 1.0), (1.0, 0.0), 1.0) if west else HullFace((0.0, 0.0), (1.0, 0.0), (0.0, 1.0), 1.0)
    a_end = 1.000 if lit else 0.962

    # Main curved golden-copper sliding armor bulkhead leaf
    sweep_hull_section(b, "Door_Leaf", "brass", face, HULL_PROFILE, 0.002, a_end, bevel_f=0.010, sharp=38.0)

    # Horizontal recessed armor seam grooves + reinforced copper locking rails + Rattle door/rib detail
    for idx, u0 in enumerate((0.435, 0.620)):
        face_box(b, f"Leaf_Seam_{idx}", "alien_survey_dark", face, 0.03, a_end - 0.03, u0, u0 + 0.018, -0.010, 0.008, bevel=0.004)
    face_box(b, "Leaf_Chine_Rail", "alien_copper", face, 0.02, a_end - 0.02, 0.24, 0.285, -0.018, 0.012, bevel=0.008)
    face_box(b, "Leaf_Shoulder_Rail", "alien_copper", face, 0.02, a_end - 0.02, 0.77, 0.815, -0.018, 0.012, bevel=0.008)

    # Central Rattle biomech door frame + pneumatic alien grav-iris lock medallion on outer face
    if has_rattle("alien_door_frame"):
        face_rattle(b, "alien_door_frame", "alien_copper", face, a_end * 0.5, 0.52, 0.008, 1.24, 1.08, 0.048)
    face_rattle(b, "alien_grav_iris", "alien_deep", face, a_end * 0.5, 0.53, 0.010, 0.64, 0.64, 0.048)
    face_box(b, "Door_Status_Strip", "glow_cyan" if lit else "glow_amber", face, a_end * 0.34, a_end * 0.66, 0.515, 0.545, 0.006, 0.018, bevel=0.005)

    if not lit:
        # Receiving armored jamb at far end (a=0.962..1.000): dark navy on North, alien teal on West
        jamb_paint = "alien_hull" if west else "alien_survey_dark"
        jamb_prof = [(d * 0.97, u) for d, u in HULL_PROFILE]
        sweep_hull_section(b, "Door_Jamb", jamb_paint, face, jamb_prof, 0.960, 1.000, bevel_f=0.005, sharp=36.0)
    else:
        # Illuminated cyan bulkhead end-window mounted on the far edge face (a=1.00)
        # Window sits in d:[0.12..0.255], u:[0.39..0.79] protruding slightly past a=1.00 -> matches 2.02m bound!
        if west:
            box_esu(b, "End_Win_Frame", "alien_survey_dark", 0.115, 0.988, 0.395, 0.260, 1.008, 0.785, bevel=0.008)
            box_esu(b, "End_Win_Glass", "canopy_glass", 0.135, 0.996, 0.425, 0.240, 1.011, 0.575, bevel=0.004)
            box_esu(b, "End_Win_Glow", "glow_cyan", 0.135, 0.996, 0.590, 0.240, 1.012, 0.755, bevel=0.004)
        else:
            box_esu(b, "End_Win_Frame", "alien_survey_dark", 0.988, 0.115, 0.395, 1.008, 0.260, 0.785, bevel=0.008)
            box_esu(b, "End_Win_Glass", "canopy_glass", 0.996, 0.135, 0.425, 1.011, 0.240, 0.575, bevel=0.004)
            box_esu(b, "End_Win_Glow", "glow_cyan", 0.996, 0.135, 0.590, 1.012, 0.240, 0.755, bevel=0.004)

    b.export_stage({"category": "alien_exterior", "original": f"cache/fidelity/baked/{key}.glb"})


def _build_uext2_door_open_jamb(key: str, west: bool):
    """Open Outer Hull Door Jamb Only (UEXT2_02 North / UEXT2_04 West).
    UEXT2_02: x:[1.92..2.00], y:[0.00..2.30], z:[0.00..0.73]
    UEXT2_04: x:[0.00..0.73], y:[0.00..2.30], z:[1.92..2.00]
    """
    side_lbl = "West" if west else "North"
    b = AAABench(key, f"Alien USO Outer Door {side_lbl} Open Jamb (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))

    face = HullFace((0.0, 0.0), (0.0, 1.0), (1.0, 0.0), 1.0) if west else HullFace((0.0, 0.0), (1.0, 0.0), (0.0, 1.0), 1.0)
    jamb_paint = "alien_hull" if west else "alien_survey_dark"
    jamb_prof = [(d * 0.97, u) for d, u in HULL_PROFILE]
    groove_prof = [(d * 0.97, u) for d, u in shrink_profile(HULL_PROFILE, 0.12, 0.10)]

    sweep_hull_section(b, "Open_Jamb", jamb_paint, face, jamb_prof, 0.962, 1.000, bevel_f=0.005, sharp=36.0)
    sweep_hull_section(b, "Seal_Groove", "alien_belly", face, groove_prof, 0.958, 0.966, bevel_f=0.002, sharp=32.0)

    # Glowing status lock LEDs recessed in the jamb sealing face
    for idx, uz in enumerate((0.36, 0.56, 0.74)):
        if west:
            box_esu(b, f"Jamb_Lock_{idx}", "glow_cyan" if idx == 1 else "alien_copper", 0.16, 0.956, uz, 0.24, 0.968, uz + 0.045, bevel=0.004)
        else:
            box_esu(b, f"Jamb_Lock_{idx}", "glow_cyan" if idx == 1 else "alien_copper", 0.956, 0.16, uz, 0.968, 0.24, uz + 0.045, bevel=0.004)

    b.export_stage({"category": "alien_exterior", "original": f"cache/fidelity/baked/{key}.glb"})


def _build_uext2_door_open_lit(key: str, west: bool):
    """Open Outer Hull Lit Door Retracted Cap (UEXT2_06 West / UEXT2_08 North).
    UEXT2_06: x:[0.00..0.75], y:[0.00..2.30], z:[0.00..0.27]
    UEXT2_08: x:[0.00..0.27], y:[0.00..2.30], z:[0.00..0.75]
    """
    side_lbl = "West" if west else "North"
    b = AAABench(key, f"Alien USO Outer Door {side_lbl} Lit Open (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))

    face = HullFace((0.0, 0.0), (0.0, 1.0), (1.0, 0.0), 1.0) if west else HullFace((0.0, 0.0), (1.0, 0.0), (0.0, 1.0), 1.0)
    # Sea-green armored bioalloy perimeter seal collar + golden recessed end bulkhead
    sweep_hull_section(b, "Seal_Collar", "alien_hull", face, HULL_PROFILE, 0.000, 0.114, bevel_f=0.008, sharp=36.0)
    sweep_hull_section(b, "Leaf_End_Cap", "brass", face, shrink_profile(HULL_PROFILE, 0.03, 0.02), 0.104, 0.128, bevel_f=0.004, sharp=34.0)
    # Outer face rib strips + glowing end viewport window
    face_box(b, "Collar_Rib_B", "alien_light", face, 0.015, 0.100, 0.24, 0.28, -0.010, 0.010, bevel=0.006)
    face_box(b, "Collar_Rib_T", "alien_light", face, 0.015, 0.100, 0.77, 0.81, -0.010, 0.010, bevel=0.006)
    if west:
        box_esu(b, "Open_Win_Frame", "alien_survey_dark", 0.060, 0.118, 0.395, 0.200, 0.136, 0.785, bevel=0.006)
        box_esu(b, "Open_Win_Glass", "canopy_glass", 0.080, 0.126, 0.425, 0.180, 0.138, 0.575, bevel=0.004)
        box_esu(b, "Open_Win_Glow", "glow_cyan", 0.080, 0.126, 0.590, 0.180, 0.140, 0.755, bevel=0.004)
    else:
        box_esu(b, "Open_Win_Frame", "alien_survey_dark", 0.118, 0.060, 0.395, 0.136, 0.200, 0.785, bevel=0.006)
        box_esu(b, "Open_Win_Glass", "canopy_glass", 0.126, 0.080, 0.425, 0.138, 0.180, 0.575, bevel=0.004)
        box_esu(b, "Open_Win_Glow", "glow_cyan", 0.126, 0.080, 0.590, 0.140, 0.180, 0.755, bevel=0.004)

    b.export_stage({"category": "alien_exterior", "original": f"cache/fidelity/baked/{key}.glb"})


def build_uext2_01(): _build_uext2_door_closed("UEXT2_01", west=False, lit=False)
def build_uext2_02(): _build_uext2_door_open_jamb("UEXT2_02", west=False)
def build_uext2_03(): _build_uext2_door_closed("UEXT2_03", west=True, lit=False)
def build_uext2_04(): _build_uext2_door_open_jamb("UEXT2_04", west=True)
def build_uext2_05(): _build_uext2_door_closed("UEXT2_05", west=True, lit=True)
def build_uext2_06(): _build_uext2_door_open_lit("UEXT2_06", west=True)
def build_uext2_07(): _build_uext2_door_closed("UEXT2_07", west=False, lit=True)
def build_uext2_08(): _build_uext2_door_open_lit("UEXT2_08", west=False)


# ==============================================================================
# UEXT3 FIRST HALF (UEXT3_00..09: OUTER HULL WALLS, COUPLERS, WRECKAGE, PORTHOLES)
# ==============================================================================

def build_uext3_00():
    """Alien USO Outer Hull North Stretch (x:[0..2], y:[0..2.30], z:[0..0.80])."""
    b = AAABench("UEXT3_00", "Alien USO Outer Hull North (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    F = north_hull_face()
    add_hull_carapace(b, F)
    add_hull_strakes(b, F)
    add_y_brace_panel(b, F, 0.10, 0.90)
    b.export_stage({"category": "alien_exterior", "original": "cache/fidelity/baked/UEXT3_00.glb"})


def build_uext3_01():
    """Alien USO Outer Hull Diagonal SW-NE facing SE (x:[0..2.37], y:[0..2.30], z:[0..2.37])."""
    b = AAABench("UEXT3_01", "Alien USO Outer Hull Diagonal SE (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    F = diag_hull_face()
    add_hull_carapace(b, F)
    add_hull_strakes(b, F)
    add_y_brace_panel(b, F, 0.07, 0.48, tag="_A")
    add_y_brace_panel(b, F, 0.52, 0.93, tag="_B")
    b.export_stage({"category": "alien_exterior", "original": "cache/fidelity/baked/UEXT3_01.glb"})


def build_uext3_02():
    """Alien USO Outer Hull West Stretch (x:[0..0.80], y:[0..2.30], z:[0..2])."""
    b = AAABench("UEXT3_02", "Alien USO Outer Hull West (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    F = west_hull_face()
    add_hull_carapace(b, F)
    add_hull_strakes(b, F)
    add_y_brace_panel(b, F, 0.10, 0.90)
    b.export_stage({"category": "alien_exterior", "original": "cache/fidelity/baked/UEXT3_02.glb"})


def _build_uext3_coupler(key: str, ne: bool):
    """Alien USO Hull Corner Coupler Post (NE: UEXT3_03, SW: UEXT3_04).
    UEXT3_03 (NE): x:[1.62..2.38], y:[0.00..2.30], z:[0.00..0.83]
    UEXT3_04 (SW): x:[0.00..0.83], y:[0.00..2.30], z:[1.62..2.38]
    """
    b = AAABench(key, f"Alien USO Hull Corner Coupler {'NE' if ne else 'SW'} (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))

    P = (1.0, 0.0) if ne else (0.0, 1.0)
    g = (1.0, 0.0) if ne else (0.0, 1.0)  # along edge
    o = (0.0, 1.0) if ne else (1.0, 0.0)  # outward from edge

    def C(x: float, d: float, u: float) -> tuple[float, float, float]:
        return pt(P[0] + g[0] * x + o[0] * d, P[1] + g[1] * x + o[1] * d, u)

    # 1. Swept golden-copper corner hull wedge filling the joint between straight and diagonal stretches
    corner_rings = []
    for d, u in HULL_PROFILE:
        dd = max(d, 0.012)
        corner_rings.append([
            C(0.0, 0.002, u),
            C(-dd * 0.5, dd * 0.5, u),
            C(0.0, dd, u),
            C(dd * 0.5, dd * 0.5, u),
        ])
    b.skin("Coupler_Hull_Corner", "brass", corner_rings, sharp=36.0)

    # 2. Proud sea-green biomech armored coupler collar wrapping over the hull joint (foot to crown!)
    BAND = [
        (0.020, 0.000), (0.165, 0.045), (0.285, 0.095), (0.360, 0.145),
        (0.400, 0.232), (0.400, 0.808), (0.384, 0.862), (0.340, 0.912),
        (0.250, 0.947), (0.120, 0.960), (0.020, 0.960),
    ]
    W = 0.068
    band_rings = [
        [C(x, d, u) for d, u in BAND]
        for x in (-W, -W + 0.008, W - 0.008, W)
    ]
    b.skin("Coupler_Biomech_Band", "alien_hull", band_rings, sharp=34.0)

    # 3. Sculpted horizontal cooling ribs & recessed glowing cyan bio-vent slots up the coupler face
    def cbox(name, paint, x0, x1, d0, d1, u0, u1, bevel=0.008):
        p0 = (P[0] + g[0] * x0 + o[0] * d0, P[1] + g[1] * x0 + o[1] * d0)
        p1 = (P[0] + g[0] * x1 + o[0] * d1, P[1] + g[1] * x1 + o[1] * d1)
        return box_esu(b, name, paint, p0[0], p0[1], u0, p1[0], p1[1], u1, bevel=bevel)

    for i in range(7):
        u = 0.265 + i * 0.078
        cbox(f"Coupler_Rib_{i}", "alien_light", -W - 0.012, W + 0.012, T_HULL - 0.025, T_HULL + 0.042, u, u + 0.026, bevel=0.007)
        if i < 6:
            cbox(f"Coupler_Slot_{i}", "glow_cyan" if i % 2 == 0 else "alien_survey_dark", -0.032, 0.032, T_HULL + 0.018, T_HULL + 0.038, u + 0.034, u + 0.062, bevel=0.004)

    # 4. Heavy top crown cap & armored ground foot
    cbox("Coupler_Crown", "alien_light", -W - 0.016, W + 0.016, 0.010, 0.315, 0.922, 0.960, bevel=0.010)
    cbox("Coupler_Foot", "alien_deep", -W - 0.014, W + 0.014, 0.030, 0.215, 0.000, 0.045, bevel=0.008)

    b.export_stage({"category": "alien_exterior", "original": f"cache/fidelity/baked/{key}.glb"})


def build_uext3_03(): _build_uext3_coupler("UEXT3_03", ne=True)
def build_uext3_04(): _build_uext3_coupler("UEXT3_04", ne=False)


def build_uext3_05():
    """Alien USO Outer Hull Wreckage (torn golden hull plates, dark inner panels, standing stumps & spars).
    Baked bounds: x:[-0.06..2.00], y:[0.00..0.71], z:[-0.02..2.03]
    """
    b = AAABench("UEXT3_05", "Alien USO Outer Hull Wreckage (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    rng = random.Random(305)

    # Low scorched debris base mounds across the tile
    prism_esu(b, "Debris_Mound_A", "alien_survey_dark", [(0.05, 0.08), (0.94, 0.05), (0.92, 0.56), (0.12, 0.52)], 0.00, 0.045, bevel_xy=0.02)
    prism_esu(b, "Debris_Mound_B", "alien_belly", [(0.08, 0.48), (0.92, 0.50), (0.95, 0.95), (0.04, 0.94)], 0.00, 0.038, bevel_xy=0.02)

    # Jagged standing torn hull stumps along north & west edges (highest ~0.70m at E/W corners!)
    stumps = [
        ("Stump_NE", "alien_copper", [(0.68, 0.01), (0.95, 0.01), (0.95, 0.09), (0.68, 0.09)], 0.00, 0.285, (8, -6, 0)),
        ("Stump_N", "alien_survey_dark", [(0.34, 0.00), (0.58, 0.00), (0.58, 0.07), (0.34, 0.07)], 0.00, 0.155, (-6, 8, 0)),
        ("Stump_SW", "brass", [(0.01, 0.66), (0.09, 0.66), (0.09, 0.96), (0.01, 0.96)], 0.00, 0.235, (-8, 10, 0)),
        ("Stump_W", "alien_deep", [(0.00, 0.34), (0.07, 0.34), (0.07, 0.58), (0.00, 0.58)], 0.00, 0.140, (6, -8, 0)),
    ]
    for name, paint, pts_s, u0, u1, rot in stumps:
        prism_esu(b, name, paint, pts_s, u0, u1, bevel_xy=0.012, rot=rot)

    # Shattered Rattle hull hardware half-buried in the wreckage + glowing hot plasma fracture embers
    b.rattle("alien_bio_vent", "alien_copper", (1.28, -0.78, 0.14), (0.68, 0.34, 0.09), rot=(18, -22, 34))
    b.rattle("alien_rib_collar", "brass", (0.62, -1.36, 0.13), (0.56, 0.56, 0.10), rot=(-14, 24, 15))
    for i, (ee, es, eu) in enumerate([(0.72, 0.22, 0.08), (0.28, 0.68, 0.09), (0.54, 0.48, 0.10)]):
        b.sphere_sculpt(f"Wreck_Ember_{i}", "glow_amber", pt(ee, es, eu), (0.055, 0.055, 0.040), segs=14, rings_v=10)

    # 22 sculpted jagged torn gold/bronze/navy hull armor plates strewn across the tile
    mats = ["brass", "alien_survey_dark", "alien_copper", "alien_hull", "alien_deep", "brass", "alien_copper"]
    for i in range(22):
        e = rng.uniform(0.06, 0.94)
        s = rng.uniform(0.06, 0.94)
        jagged_plate_esu(
            b, rng, f"Hull_Shard_{i}", mats[i % len(mats)],
            e, s, rng.uniform(0.005, 0.055),
            radius_tile=rng.uniform(0.075, 0.135),
            thick_u=rng.uniform(0.022, 0.042),
            tilt_deg=24.0, sides=5,
        )

    # 5 bent structural hull spars / torn copper conduits jutting out of the pile
    for i, (p0, p1) in enumerate([
        ((0.20, 0.22, 0.03), (0.54, 0.34, 0.14)),
        ((0.76, 0.24, 0.04), (0.48, 0.56, 0.12)),
        ((0.24, 0.78, 0.03), (0.58, 0.66, 0.13)),
        ((0.64, 0.76, 0.03), (0.88, 0.52, 0.10)),
        ((0.40, 0.16, 0.04), (0.62, 0.14, 0.18)),
    ]):
        bar_esu(b, f"Bent_Spar_{i}", "alien_copper" if i % 2 == 0 else "alien_light", p0, p1, 0.028, 0.024, segs=10)

    b.export_stage({"category": "alien_exterior", "original": "cache/fidelity/baked/UEXT3_05.glb"})


def build_uext3_06():
    """Alien USO Outer Hull Diagonal NW-SE thick SW (x:[-0.37..2.00], y:[0..2.30], z:[0..2.37])."""
    b = AAABench("UEXT3_06", "Alien USO Outer Hull Diagonal SW (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    F = HullFace((0.0, 0.0), (1.0, 1.0), (-1.0, 1.0), DIAG_SCALE)
    add_hull_carapace(b, F)
    add_hull_strakes(b, F)
    add_y_brace_panel(b, F, 0.08, 0.48, tag="_A")
    add_y_brace_panel(b, F, 0.52, 0.92, tag="_B")
    b.export_stage({"category": "alien_exterior", "original": "cache/fidelity/baked/UEXT3_06.glb"})


def build_uext3_07():
    """Alien USO Outer Hull Diagonal NW-SE thick NE (x:[0..2.37], y:[0..2.30], z:[-0.37..2.00])."""
    b = AAABench("UEXT3_07", "Alien USO Outer Hull Diagonal NE (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    F = HullFace((0.0, 0.0), (1.0, 1.0), (1.0, -1.0), DIAG_SCALE)
    add_hull_carapace(b, F)
    add_hull_strakes(b, F)
    add_y_brace_panel(b, F, 0.08, 0.48, tag="_A")
    add_y_brace_panel(b, F, 0.52, 0.92, tag="_B")
    b.export_stage({"category": "alien_exterior", "original": "cache/fidelity/baked/UEXT3_07.glb"})


def add_oval_porthole(b: AAABench, face: HullFace, fc: float = 0.66, uc: float = 0.53):
    """Tall armored oval viewport porthole with Rattle collar, brass bezel ring & glowing domed glass."""
    r = 0.42
    sq = 1.78
    # Outer beveled bronze mounting flange & bright golden clamp ring
    face_lathe(
        b, "Porthole_Collar", "alien_copper", face, fc, uc,
        [(r + 0.09, -0.03), (r + 0.09, 0.024), (r + 0.04, 0.038), (r - 0.04, 0.038), (r - 0.04, -0.03)],
        segs=40, squash_z=sq, sharp=34.0,
    )
    face_rattle(b, "alien_coil_ring", "brass", face, fc, uc, 0.022, (r + 0.06) * 2.0, (r + 0.06) * 2.0 * sq, 0.095)
    # Recessed inner glowing cyan pressure-halo behind the domed viewport glass
    face_lathe(
        b, "Porthole_Inner_Glow", "glow_ice", face, fc, uc,
        [(r * 0.86, 0.012), (r * 0.86, 0.028), (0.04, 0.028), (0.04, 0.012)],
        segs=36, squash_z=sq, sharp=38.0,
    )
    # Domed deep-blue pressure viewport glass (solid watertight dome bulging smoothly to n=+0.068)
    face_lathe(
        b, "Porthole_Glass_Dome", "canopy_glass", face, fc, uc,
        [(r * 0.88, 0.004), (r * 0.86, 0.030), (r * 0.66, 0.056), (r * 0.36, 0.070), (0.04, 0.074), (0.04, 0.004)],
        segs=40, squash_z=sq, sharp=48.0,
    )


def build_uext3_08():
    """Alien USO Outer Hull North Porthole Window (x:[0..2], y:[0..2.30], z:[0..0.90])."""
    b = AAABench("UEXT3_08", "Alien USO Outer Hull North Porthole (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    F = north_hull_face()
    add_hull_carapace(b, F)
    add_hull_strakes(b, F, gaps=((0.40, 0.92),))
    add_y_brace_panel(b, F, 0.07, 0.35)
    add_oval_porthole(b, F, fc=0.66, uc=0.53)
    b.export_stage({"category": "alien_exterior", "original": "cache/fidelity/baked/UEXT3_08.glb"})


def build_uext3_09():
    """Alien USO Outer Hull Diagonal Great Circular Porthole (x:[0..2.37], y:[0..2.30], z:[0..2.37])."""
    b = AAABench("UEXT3_09", "Alien USO Outer Hull Diagonal Porthole (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    F = diag_hull_face()
    add_hull_carapace(b, F)
    add_hull_strakes(b, F, gaps=((0.17, 0.83),))

    # Great circular armored viewport porthole centered at (f=0.50, u=0.52)
    fc, uc = 0.50, 0.52
    face_lathe(
        b, "Diag_Port_Collar", "alien_copper", F, fc, uc,
        [(0.94, -0.04), (0.94, 0.014), (0.86, 0.026), (0.76, 0.026), (0.76, -0.04)],
        segs=48, sharp=34.0,
    )
    face_rattle(b, "alien_coil_ring", "brass", F, fc, uc, 0.022, 1.82, 1.82, 0.110)
    face_lathe(
        b, "Diag_Port_Halo", "glow_cyan", F, fc, uc,
        [(0.74, 0.008), (0.74, 0.024), (0.64, 0.026), (0.04, 0.026), (0.04, 0.008)],
        segs=40, sharp=38.0,
    )
    face_lathe(
        b, "Diag_Port_Glass", "canopy_glass", F, fc, uc,
        [(0.76, 0.000), (0.72, 0.020), (0.54, 0.036), (0.28, 0.044), (0.04, 0.046), (0.04, 0.000)],
        segs=44, sharp=48.0,
    )
    b.export_stage({"category": "alien_exterior", "original": "cache/fidelity/baked/UEXT3_09.glb"})


WAVE2_ITEMS = {
    "UEXT2_00": (build_uext2_00, 1.25, 0xAAAF0200),
    "UEXT2_01": (build_uext2_01, 1.15, 0xAAAF0201),
    "UEXT2_02": (build_uext2_02, 1.35, 0xAAAF0202),
    "UEXT2_03": (build_uext2_03, 1.15, 0xAAAF0203),
    "UEXT2_04": (build_uext2_04, 1.35, 0xAAAF0204),
    "UEXT2_05": (build_uext2_05, 1.15, 0xAAAF0205),
    "UEXT2_06": (build_uext2_06, 1.35, 0xAAAF0206),
    "UEXT2_07": (build_uext2_07, 1.15, 0xAAAF0207),
    "UEXT2_08": (build_uext2_08, 1.35, 0xAAAF0208),
    "UEXT3_00": (build_uext3_00, 1.15, 0xAAAF0300),
    "UEXT3_01": (build_uext3_01, 1.10, 0xAAAF0301),
    "UEXT3_02": (build_uext3_02, 1.15, 0xAAAF0302),
    "UEXT3_03": (build_uext3_03, 1.25, 0xAAAF0303),
    "UEXT3_04": (build_uext3_04, 1.25, 0xAAAF0304),
    "UEXT3_05": (build_uext3_05, 1.25, 0xAAAF0305),
    "UEXT3_06": (build_uext3_06, 1.10, 0xAAAF0306),
    "UEXT3_07": (build_uext3_07, 1.10, 0xAAAF0307),
    "UEXT3_08": (build_uext3_08, 1.15, 0xAAAF0308),
    "UEXT3_09": (build_uext3_09, 1.10, 0xAAAF0309),
}

RECIPES = WAVE2_ITEMS
