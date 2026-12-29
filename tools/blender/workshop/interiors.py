"""Editable Blender assemblies for the interiors collection."""

import math

from aaa_forge import AAABench


def _stasis_pedestal(b: AAABench, breached: bool = False):
    """Shared AAA alien biomech stasis pod pedestal (Blender tile x:[0..2], y:[-2..0], z:[0..1.72])."""
    cx, cy = 1.0, -1.0
    # Stepped beveled armored cryo-pedestal base (z = 0.0..0.82)
    b.block("Pedestal_Plinth", "alien_survey_dark", (cx, cy, 0.10), (1.88, 1.88, 0.20), bevel=0.06)
    b.block("Pedestal_Body", "alien_hull", (cx, cy, 0.44), (1.76, 1.78, 0.56), bevel=0.10)
    b.block("Pedestal_Rim", "alien_light", (cx, cy, 0.76), (1.84, 1.84, 0.14), bevel=0.05)

    # Four bolted corner stabilizer feet & armored bumper knees
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.block(f"Foot_{sx}_{sy}", "alien_deep", (cx + sx * 0.86, cy + sy * 0.86, 0.18), (0.26, 0.26, 0.36), bevel=0.06)
            b.block(f"Foot_Pad_{sx}_{sy}", "steel", (cx + sx * 0.86, cy + sy * 0.86, 0.04), (0.30, 0.30, 0.08), bevel=0.02)

    # Recessed side diagnostic panels, Rattle bio-vents & cryo-coolant copper manifolds
    for s in (-1, 1):
        b.rattle("alien_bio_vent", "alien_deep", (cx + s * 0.90, cy, 0.44), (1.12, 0.42, 0.14), rot=(0, 90, 0))
        b.block(f"Side_Status_{s}", "glow_amber" if breached else "glow_cyan", (cx + s * 0.92, cy, 0.68), (0.04, 0.76, 0.06), bevel=0.015)
        b.tube(
            f"Cryo_Pipe_{s}", "alien_copper",
            [(cx + s * 0.74, cy - 0.76, 0.14), (cx + s * 0.88, cy - 0.76, 0.48), (cx + s * 0.82, cy - 0.55, 0.78)],
            radius=0.042, segs=12,
        )

    # Front & rear Rattle console diagnostic bezels with glowing biometric readout
    for sy in (-1, 1):
        b.rattle("alien_console_bezel", "alien_survey_dark", (cx, cy + sy * 0.91, 0.46), (0.56, 0.42, 0.12), rot=(90, 0, 0))
        b.block(f"Bio_Screen_{sy}", "glow_red" if breached else "glow_cyan", (cx, cy + sy * 0.93, 0.46), (0.34, 0.04, 0.22), bevel=0.01)

    # Inner illuminated cryo-bed cradle trough
    b.block("Cryo_Bed", "alien_belly", (cx, cy, 0.85), (1.42, 1.56, 0.12), bevel=0.04)
    b.block("Cryo_Glow_Bed", "glow_violet" if breached else "glow_ice", (cx, cy, 0.90), (1.16, 1.38, 0.06), bevel=0.02)

    # Three heavy Rattle CSG arched containment clamps overarching the glass stasis dome
    for iy, yoff in enumerate((-0.56, 0.0, 0.56)):
        b.rattle("alien_pod_clamp", "alien_light", (cx, cy + yoff, 0.84), (1.56, 1.56, 0.18), rot=(90, 0, 0))


def build_uint1_25():
    """Intact Alien Stasis Pod with crystal-clear pressure-glass canopy & suspended energy cradle."""
    b = AAABench("UINT1_25", "Alien Stasis Pod Intact")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    _stasis_pedestal(b, breached=False)

    cx, cy = 1.0, -1.0
    # Inner glowing stasis field generator discs at head & foot of cradle
    for sy in (-1, 1):
        b.rattle("alien_coil_ring", "alien_copper", (cx, cy + sy * 0.66, 1.24), (0.76, 0.76, 0.12), rot=(90, 0, 0))
        b.lathe_y(f"Field_Lens_{sy}", "glow_cyan", [(cy + sy * 0.62, 0.24), (cy + sy * 0.68, 0.20), (cy + sy * 0.70, 0.06)], center=(cx, 0.0, 1.24), segs=24)

    # Suspended inner translucent stasis embryo / bio-containment core silhouette inside the glass
    b.sphere_sculpt("Stasis_Inner_Core", "alien_deep", (cx, cy, 1.20), (0.32, 0.54, 0.22), segs=32, rings_v=18)
    b.tube("Stasis_Halo_1", "glow_cyan", [(cx + 0.36 * math.cos(i * math.tau / 28), cy - 0.24, 1.20 + 0.28 * math.sin(i * math.tau / 28)) for i in range(29)], radius=0.018, segs=10)
    b.tube("Stasis_Halo_2", "glow_cyan", [(cx + 0.36 * math.cos(i * math.tau / 28), cy + 0.24, 1.20 + 0.28 * math.sin(i * math.tau / 28)) for i in range(29)], radius=0.018, segs=10)

    # Curved watertight double-walled translucent stasis pressure-glass canopy (z max = 1.72m)
    b.lathe_y(
        "Stasis_Canopy_Glass", "alien_pod_glass",
        [(-0.72, 0.54), (-0.64, 0.68), (-0.42, 0.74), (0.42, 0.74), (0.64, 0.68), (0.72, 0.54)],
        center=(cx, cy, 0.96), segs=44, scale_xz=(1.0, 1.02),
    )

    b.export_stage({"category": "alien_interior"})


def build_uint1_26():
    """Breached Alien Stasis Pod with sculpted organic alien flesh specimen spilling out."""
    b = AAABench("UINT1_26", "Alien Stasis Pod Specimen Breached")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    _stasis_pedestal(b, breached=True)

    cx, cy = 1.0, -1.0
    # Retracted rear half of the stasis canopy (open in front to reveal the alien specimen!)
    b.lathe_y(
        "Stasis_Canopy_Open", "alien_pod_glass",
        [(0.05, 0.72), (0.45, 0.72), (0.65, 0.66), (0.74, 0.52)],
        center=(cx, cy, 0.94), segs=40, scale_xz=(0.98, 0.90),
    )

    # Anatomically sculpted organic alien bio-mass & bulbous chrysalis specimen spilling forward (-Y -> glTF +Z up to 2.35!)
    def bio_deform(px, py, pz, ux, uy, uz):
        lumpy = 1.0 + 0.14 * math.sin(ux * 6.0 + uy * 5.0) * math.cos(uz * 7.0) + 0.08 * math.sin(uy * 11.0)
        return px * lumpy, py * lumpy, pz * lumpy

    b.sphere_sculpt("Specimen_Main", "alien_flesh", (cx, cy - 0.15, 1.18), (0.52, 0.72, 0.34), deform_fn=bio_deform, segs=40, rings_v=24)
    b.sphere_sculpt("Specimen_Spill", "alien_flesh", (cx - 0.08, cy - 0.85, 0.96), (0.38, 0.44, 0.28), deform_fn=bio_deform, segs=32, rings_v=20)
    b.sphere_sculpt("Specimen_Lobe_L", "alien_flesh", (cx + 0.36, cy - 0.42, 1.08), (0.28, 0.34, 0.24), deform_fn=bio_deform, segs=28, rings_v=16)
    b.sphere_sculpt("Specimen_Lobe_R", "alien_flesh", (cx - 0.34, cy - 0.52, 1.12), (0.26, 0.32, 0.22), deform_fn=bio_deform, segs=28, rings_v=16)

    # Bioluminescent glowing alien nerve sacs & curling bio-tendrils spilling over the front lip
    for i, (tx, ty, tz, rad) in enumerate([
        (cx - 0.16, cy - 0.65, 1.24, 0.085), (cx + 0.22, cy - 0.52, 1.26, 0.075),
        (cx + 0.04, cy - 1.05, 1.04, 0.092), (cx - 0.28, cy - 0.92, 0.92, 0.068),
    ]):
        b.sphere_sculpt(f"Bio_Node_{i}", "glow_violet" if i % 2 == 0 else "glow_cyan", (tx, ty, tz), (rad, rad * 1.1, rad * 0.85), segs=20, rings_v=12)
    for s in (-1, 1):
        b.tube(
            f"Bio_Tendril_{s}", "alien_flesh",
            [
                (cx + s * 0.24, cy - 0.45, 1.16),
                (cx + s * 0.38, cy - 0.88, 1.05),
                (cx + s * 0.28, cy - 1.18, 0.72),
                (cx + s * 0.18, cy - 1.28, 0.36),
            ],
            radius=[0.075, 0.062, 0.048, 0.028], segs=14,
        )

    b.export_stage({"category": "alien_interior"})


def build_uint2_00():
    """Alien Ion Power Column (floor-to-ceiling plasma reactor pillar, h=2.48m)."""
    b = AAABench("UINT2_00", "Alien Ion Power Column")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    cx, cy = 1.0, -1.0

    # Stepped octagonal armored plinth & ceiling crown flange
    b.lathe_z("Base_Plinth", "alien_survey_dark", [(0.86, 0.00), (0.86, 0.18), (0.76, 0.28), (0.68, 0.32), (0.68, 0.00)], center=(cx, cy, 0.0), segs=8, sharp=28.0)
    b.lathe_z("Top_Crown", "alien_survey_dark", [(0.68, 2.16), (0.76, 2.22), (0.86, 2.32), (0.86, 2.48), (0.68, 2.48)], center=(cx, cy, 0.0), segs=8, sharp=28.0)
    b.rattle("alien_rib_collar", "alien_light", (cx, cy, 0.34), (1.42, 1.42, 0.22))
    b.rattle("alien_rib_collar", "alien_light", (cx, cy, 2.14), (1.42, 1.42, 0.22))

    # Central glowing turquoise-cyan vertical plasma core shaft + energy rings
    b.lathe_z("Plasma_Core", "glow_cyan", [(0.34, 0.26), (0.38, 0.65), (0.34, 1.24), (0.38, 1.82), (0.34, 2.22)], center=(cx, cy, 0.0), segs=36)
    b.lathe_z("Plasma_Glass_Tube", "alien_pod_glass", [(0.47, 0.32), (0.47, 2.16), (0.43, 2.16), (0.43, 0.32)], center=(cx, cy, 0.0), segs=40, loop=True)

    # Stacked Rattle CSG crystal cages & copper magnetic inductor coils
    b.rattle("alien_crystal_cage", "alien_hull", (cx, cy, 1.24), (1.18, 1.18, 1.66))
    for cz in (0.64, 1.04, 1.44, 1.84):
        b.rattle("alien_coil_ring", "alien_copper", (cx, cy, cz), (1.28, 1.28, 0.16))

    # Four massive exterior armored stanchion ribs with glowing diagnostic vertical strips
    for k in range(4):
        ang = k * math.pi * 0.5 + math.pi * 0.25
        px, py = cx + 0.68 * math.cos(ang), cy + 0.68 * math.sin(ang)
        b.block(f"Stanchion_{k}", "alien_deep", (px, py, 1.24), (0.24, 0.30, 1.98), bevel=0.05, rot=(0, 0, math.degrees(ang)))
        b.block(f"Stanchion_Glow_{k}", "glow_ice", (cx + 0.80 * math.cos(ang), cy + 0.80 * math.sin(ang), 1.24), (0.04, 0.08, 1.38), bevel=0.01, rot=(0, 0, math.degrees(ang)))

    b.export_stage({"category": "alien_interior"})


def build_uint2_05():
    """Alien Navigation Console (iconic sculpted bridge helm with glowing holographic display)."""
    b = AAABench("UINT2_05", "Alien Navigation Console")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    # Bounds: x:[0.14..2.12], z_up:[0..1.73], y_blender:[-1.97..-0.30]
    cx, cy = 1.08, -1.14

    # Swept sculpted alien console pedestal base
    b.block("Nav_Base", "alien_survey_dark", (cx, cy, 0.12), (1.76, 1.46, 0.24), bevel=0.07)
    b.block("Nav_Column", "alien_hull", (cx, cy + 0.08, 0.62), (1.52, 1.06, 0.86), bevel=0.14)
    # Angled upper bridge helm hood & recessed workstation deck
    b.block("Nav_Desk", "alien_light", (cx, cy - 0.10, 1.06), (1.74, 1.32, 0.22), bevel=0.08, rot=(14, 0, 0))
    b.block("Nav_Hood", "alien_deep", (cx, cy + 0.28, 1.42), (1.68, 0.62, 0.56), bevel=0.12, rot=(-16, 0, 0))

    # Main glowing bathymetry / star-navigation curved panoramic display screen
    b.block("Nav_Main_Screen", "glow_cyan", (cx, cy + 0.08, 1.42), (1.32, 0.06, 0.38), bevel=0.02, rot=(-16, 0, 0))
    # Secondary flanking tactical displays
    for s in (-1, 1):
        b.block(f"Nav_Side_Screen_{s}", "glow_amber", (cx + s * 0.64, cy - 0.12, 1.18), (0.34, 0.28, 0.04), bevel=0.01, rot=(14, 0, s * -12))
    # Central Rattle hexagonal alien control interface bezel + sculpted tactile control orb!
    b.rattle("alien_console_bezel", "alien_survey_dark", (cx, cy - 0.24, 1.16), (0.62, 0.52, 0.10), rot=(14, 0, 0))
    b.sphere_sculpt("Control_Orb", "glow_violet", (cx, cy - 0.24, 1.22), (0.14, 0.14, 0.12), segs=24, rings_v=14)

    # Rear cooling vents & side armored conduit harnesses
    b.rattle("alien_bio_vent", "alien_survey_dark", (cx, cy + 0.62, 0.64), (1.06, 0.44, 0.14), rot=(90, 0, 0))
    for s in (-1, 1):
        b.tube(f"Nav_Conduit_{s}", "alien_copper", [(cx + s * 0.78, cy + 0.35, 0.18), (cx + s * 0.84, cy + 0.12, 0.72), (cx + s * 0.78, cy + 0.18, 1.22)], radius=0.048, segs=12)

    b.export_stage({"category": "alien_interior"})


def build_uint2_07():
    """Alien Control Desk (wide twin-terminal alien command console, h=1.29m)."""
    b = AAABench("UINT2_07", "Alien Command Control Desk")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    # Bounds: x:[0..1.96], z_up:[0..1.296], y_blender:[-1.96..-0.44]
    cx, cy = 0.98, -1.20

    # Twin sculpted cantilevered pedestal legs & central conduit spine
    b.block("Desk_Plinth", "alien_survey_dark", (cx, cy, 0.09), (1.84, 1.32, 0.18), bevel=0.06)
    for s in (-1, 1):
        b.block(f"Desk_Leg_{s}", "alien_deep", (cx + s * 0.68, cy + 0.06, 0.52), (0.38, 1.02, 0.76), bevel=0.09)
        b.rattle("alien_bio_vent", "alien_survey_dark", (cx + s * 0.88, cy + 0.06, 0.52), (0.64, 0.36, 0.10), rot=(0, 90, 0))
    b.block("Desk_Core", "alien_hull", (cx, cy + 0.18, 0.56), (1.06, 0.64, 0.68), bevel=0.10)

    # Wide bevelled slanted console top with twin Rattle alien terminal bezels & glowing displays
    b.block("Desk_Top", "alien_light", (cx, cy - 0.02, 1.02), (1.88, 1.36, 0.24), bevel=0.09, rot=(12, 0, 0))
    for s in (-1, 1):
        b.rattle("alien_console_bezel", "alien_survey_dark", (cx + s * 0.46, cy - 0.06, 1.16), (0.68, 0.56, 0.10), rot=(12, 0, 0))
        b.block(f"Desk_Display_{s}", "glow_cyan" if s < 0 else "glow_lime", (cx + s * 0.46, cy - 0.06, 1.18), (0.42, 0.34, 0.04), bevel=0.01, rot=(12, 0, 0))
    # Raised rear telemetry ridge with status lights
    b.block("Desk_Rear_Ridge", "alien_deep", (cx, cy + 0.52, 1.20), (1.76, 0.24, 0.18), bevel=0.05)
    for i in range(6):
        b.block(f"Desk_Key_{i}", "glow_amber" if i % 3 == 0 else "glow_cyan", (cx - 0.62 + i * 0.25, cy + 0.40, 1.21), (0.14, 0.05, 0.06), bevel=0.01)

    b.export_stage({"category": "alien_interior"})


def build_uint2_10():
    """Alien Magnetic Coil Drum (stacked industrial energy induction capacitor, h=2.43m)."""
    b = AAABench("UINT2_10", "Alien Magnetic Coil Drum")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    cx, cy = 0.99, -0.99

    b.rattle("bolt_ring", "alien_survey_dark", (cx, cy, 0.12), (1.88, 1.88, 0.24))
    b.rattle("alien_rib_collar", "alien_light", (cx, cy, 2.26), (1.78, 1.78, 0.30))
    b.lathe_z("Drum_Core", "alien_belly", [(0.62, 0.16), (0.66, 1.22), (0.62, 2.26)], center=(cx, cy, 0.0), segs=40)

    # 6 massive stacked Rattle slotted magnetic induction coil rings with glowing plasma gaps
    for i in range(6):
        cz = 0.42 + i * 0.31
        b.rattle("alien_coil_ring", "alien_copper" if i % 2 == 0 else "alien_hull", (cx, cy, cz), (1.72, 1.72, 0.22))
        if i < 5:
            b.lathe_z(f"Coil_Glow_{i}", "glow_cyan", [(0.74, cz + 0.12), (0.78, cz + 0.155), (0.74, cz + 0.19)], center=(cx, cy, 0.0), segs=36)

    # 4 vertical heavy busbar stanchions clamping the coil stack
    for k in range(4):
        ang = k * math.pi * 0.5
        b.block(f"Busbar_{k}", "alien_light", (cx + 0.86 * math.cos(ang), cy + 0.86 * math.sin(ang), 1.22), (0.18, 0.24, 2.12), bevel=0.04, rot=(0, 0, math.degrees(ang)))

    b.export_stage({"category": "alien_interior"})


def build_uint3_00():
    """Alien Crystal Power Source — THE iconic TFTD Zrbite Ion Reactor Core (h=2.90m)."""
    b = AAABench("UINT3_00", "Alien Zrbite Crystal Power Source")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    cx, cy = 1.0, -1.0

    # Heavy octagonal alien reactor pedestal with Rattle grav-iris emitter well
    b.lathe_z("Core_Pedestal", "alien_survey_dark", [(0.96, 0.00), (0.96, 0.24), (0.86, 0.42), (0.76, 0.52), (0.76, 0.00)], center=(cx, cy, 0.0), segs=8, sharp=26.0)
    b.rattle("alien_grav_iris", "alien_light", (cx, cy, 0.52), (1.68, 1.68, 0.18))
    b.rattle("alien_rib_collar", "alien_copper", (cx, cy, 2.66), (1.56, 1.56, 0.28))
    b.lathe_z("Core_Cap", "alien_survey_dark", [(0.82, 2.74), (0.64, 2.86), (0.34, 2.90), (0.34, 2.72)], center=(cx, cy, 0.0), segs=8, sharp=26.0)

    # Towering faceted glowing alien Zrbite crystal cluster levitating inside the reactor core!
    b.lathe_z(
        "Zrbite_Primary_Crystal", "glow_cyan",
        [(0.02, 0.64), (0.44, 0.96), (0.52, 1.58), (0.36, 2.18), (0.02, 2.52)],
        center=(cx, cy, 0.0), segs=6, sharp=18.0,
    )
    for k in range(6):
        ang = k * math.tau / 6.0
        b.lathe_z(
            f"Zrbite_Shard_{k}", "glow_violet" if k % 2 else "glow_white",
            [(0.02, 0.72), (0.16, 1.05), (0.18, 1.55), (0.02, 1.98)],
            center=(cx + 0.34 * math.cos(ang), cy + 0.34 * math.sin(ang), 0.0),
            segs=5, rot=(10 * math.sin(ang), -10 * math.cos(ang), math.degrees(ang)), sharp=18.0,
        )

    # Outer Rattle CSG hexagonal containment spire + magnetic focus coils + 6 collector pylons
    b.rattle("alien_crystal_cage", "alien_hull", (cx, cy, 1.60), (1.44, 1.44, 2.02))
    for cz in (0.98, 1.60, 2.22):
        b.rattle("alien_coil_ring", "alien_copper", (cx, cy, cz), (1.62, 1.62, 0.16))
    for k in range(6):
        ang = k * math.tau / 6.0 + math.pi / 6.0
        b.tube(
            f"Collector_Conduit_{k}", "alien_light",
            [
                (cx + 0.88 * math.cos(ang), cy + 0.88 * math.sin(ang), 0.22),
                (cx + 0.92 * math.cos(ang), cy + 0.92 * math.sin(ang), 1.60),
                (cx + 0.76 * math.cos(ang), cy + 0.76 * math.sin(ang), 2.66),
            ],
            radius=0.068, segs=12,
        )

    b.export_stage({"category": "alien_interior"})


def build_uint2_02():
    """Alien Conduit Column (heavy armored fluid & plasma transfer manifold, h=2.47m)."""
    b = AAABench("UINT2_02", "Alien Conduit Manifold Column")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    cx, cy = 1.0, -1.0

    b.rattle("bolt_ring", "alien_survey_dark", (cx, cy, 0.12), (1.76, 1.76, 0.24))
    b.rattle("bolt_ring", "alien_survey_dark", (cx, cy, 2.35), (1.76, 1.76, 0.24), rot=(180, 0, 0))
    b.lathe_z("Conduit_Spine", "alien_hull", [(0.42, 0.20), (0.48, 0.72), (0.44, 1.24), (0.48, 1.76), (0.42, 2.26)], center=(cx, cy, 0.0), segs=36)

    for cz in (0.58, 1.24, 1.90):
        b.rattle("alien_rib_collar", "alien_light", (cx, cy, cz), (1.44, 1.44, 0.22))
        b.lathe_z(f"Manifold_Glow_{cz:.1f}", "glow_cyan", [(0.56, cz - 0.14), (0.60, cz - 0.11), (0.56, cz - 0.08)], center=(cx, cy, 0.0), segs=32)

    # 6 heavy curved copper & titanium plasma transfer pipes orbiting the central spine
    for k in range(6):
        ang = k * math.tau / 6.0
        r_mid = 0.76 if k % 2 == 0 else 0.64
        paint = "alien_copper" if k % 2 == 0 else "alien_deep"
        b.tube(
            f"Transfer_Pipe_{k}", paint,
            [
                (cx + 0.56 * math.cos(ang), cy + 0.56 * math.sin(ang), 0.16),
                (cx + r_mid * math.cos(ang), cy + r_mid * math.sin(ang), 0.62),
                (cx + r_mid * math.cos(ang + 0.12), cy + r_mid * math.sin(ang + 0.12), 1.24),
                (cx + r_mid * math.cos(ang), cy + r_mid * math.sin(ang), 1.86),
                (cx + 0.56 * math.cos(ang), cy + 0.56 * math.sin(ang), 2.30),
            ],
            radius=0.075, segs=14,
        )

    b.export_stage({"category": "alien_interior"})


def build_uint2_04():
    """Alien Hydro-Telemetry Dish Column (parabolic alien sensor array pedestal, h=1.98m)."""
    b = AAABench("UINT2_04", "Alien Telemetry Dish Column")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    cx, cy = 1.0, -1.0

    # Stepped octagonal base & fluted rotor pedestal
    b.lathe_z("Dish_Base", "alien_survey_dark", [(0.88, 0.00), (0.88, 0.20), (0.72, 0.36), (0.56, 0.44), (0.56, 0.00)], center=(cx, cy, 0.0), segs=8, sharp=28.0)
    b.rattle("alien_rib_collar", "alien_light", (cx, cy, 0.52), (1.28, 1.28, 0.20))
    b.lathe_z("Dish_Drum", "alien_hull", [(0.44, 0.56), (0.52, 0.88), (0.48, 1.18), (0.36, 1.32)], center=(cx, cy, 0.0), segs=36, flutes=12, flute_amp=0.04)
    b.rattle("alien_coil_ring", "alien_copper", (cx, cy, 1.06), (1.16, 1.16, 0.18))

    # Wide parabolic sculpted alien sensor receiver bowl (z = 1.30..1.86, r = 0.90m)
    b.lathe_z(
        "Sensor_Bowl", "alien_light",
        [
            (0.30, 1.28), (0.58, 1.38), (0.82, 1.58), (0.91, 1.76), (0.86, 1.82),
            (0.76, 1.66), (0.52, 1.48), (0.24, 1.42), (0.24, 1.28),
        ],
        center=(cx, cy, 0.0), segs=48, loop=True,
    )
    b.rattle("alien_grav_iris", "alien_survey_dark", (cx, cy, 1.54), (1.14, 1.14, 0.14))
    # Central glowing transceiver spire rising to z = 1.97m
    b.lathe_z("Transceiver_Spire", "alien_copper", [(0.16, 1.42), (0.14, 1.68), (0.08, 1.84), (0.04, 1.94)], center=(cx, cy, 0.0), segs=24)
    b.sphere_sculpt("Transceiver_Orb", "glow_cyan", (cx, cy, 1.86), (0.13, 0.13, 0.12), segs=24, rings_v=14)
    for k in range(3):
        ang = k * math.tau / 3.0
        b.capsule(
            f"Dish_Strut_{k}", "alien_deep",
            (cx + 0.78 * math.cos(ang), cy + 0.78 * math.sin(ang), 1.66),
            (cx + 0.10 * math.cos(ang), cy + 0.10 * math.sin(ang), 1.84),
            0.028, 0.022, segs=10,
        )

    b.export_stage({"category": "alien_interior"})


def build_uint2_06():
    """Alien Opened Maintenance Console (tilted service hood revealing glowing alien cores & cables!)."""
    b = AAABench("UINT2_06", "Alien Opened Service Console")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    # Bounds: x:[-0.02..1.96], z_up:[0..1.909], y_blender:[-1.86..-0.18]
    cx, cy = 0.98, -1.02

    b.block("Open_Base", "alien_survey_dark", (cx, cy, 0.12), (1.84, 1.48, 0.24), bevel=0.06)
    b.block("Open_Chassis", "alien_hull", (cx, cy + 0.08, 0.62), (1.72, 1.18, 0.84), bevel=0.10)
    b.block("Open_Bay_Well", "hull_void", (cx, cy - 0.04, 0.96), (1.42, 0.92, 0.34), bevel=0.04)

    # Exposed alien circuit cores, glowing Zrbite power cells & copper cabling inside opened bay!
    for i in range(4):
        px = cx - 0.48 + i * 0.32
        b.rattle("alien_coil_ring", "alien_copper", (px, cy - 0.04, 1.06), (0.28, 0.28, 0.24))
        b.lathe_z(f"Cell_Core_{i}", "glow_cyan" if i % 2 == 0 else "glow_amber", [(0.08, 0.94), (0.09, 1.18), (0.06, 1.24)], center=(px, cy - 0.04, 0.0), segs=18)
    for s in (-1, 1):
        b.tube(
            f"Service_Cable_{s}", "alien_copper",
            [(cx + s * 0.56, cy + 0.22, 1.08), (cx + s * 0.72, cy - 0.28, 1.26), (cx + s * 0.66, cy - 0.54, 0.78), (cx + s * 0.58, cy - 0.44, 0.36)],
            radius=0.036, segs=12,
        )

    # Hinged armored service lid propped wide open at 52 degrees (z up to 1.88m)
    b.block("Hinged_Hood", "alien_light", (cx, cy + 0.34, 1.48), (1.76, 0.94, 0.16), bevel=0.06, rot=(-52, 0, 0))
    b.rattle("alien_console_bezel", "alien_survey_dark", (cx, cy + 0.28, 1.46), (0.72, 0.54, 0.10), rot=(-52, 0, 0))
    b.block("Hood_Screen", "glow_violet", (cx, cy + 0.26, 1.45), (0.48, 0.32, 0.04), bevel=0.01, rot=(-52, 0, 0))
    # Twin hydraulic/pneumatic lid support struts
    for s in (-1, 1):
        b.capsule(f"Hood_Strut_{s}", "steel", (cx + s * 0.74, cy - 0.22, 0.98), (cx + s * 0.74, cy + 0.08, 1.62), 0.024, 0.020, segs=12)

    b.export_stage({"category": "alien_interior"})


def build_uint2_09():
    """Alien Biometric Monitor Station (tall dual-screen alien observation terminal, h=1.78m)."""
    b = AAABench("UINT2_09", "Alien Biometric Monitor Station")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    # Bounds: x:[0.18..1.82], z_up:[0..1.783], y_blender:[-1.279..-0.50]
    cx, cy = 1.00, -0.89

    b.block("Mon_Plinth", "alien_survey_dark", (cx, cy, 0.10), (1.56, 0.72, 0.20), bevel=0.05)
    for s in (-1, 1):
        b.block(f"Mon_Pillar_{s}", "alien_deep", (cx + s * 0.58, cy, 0.88), (0.24, 0.44, 1.48), bevel=0.06)
        b.rattle("alien_bio_vent", "alien_survey_dark", (cx + s * 0.71, cy, 0.86), (0.34, 0.68, 0.08), rot=(0, 90, 0))
    b.block("Mon_Crossbar", "alien_hull", (cx, cy, 0.64), (1.16, 0.36, 0.28), bevel=0.06)

    # Tall sculpted armored monitor bezel housing twin illuminated alien biometric displays
    b.block("Mon_Housing", "alien_light", (cx, cy, 1.28), (1.52, 0.48, 0.88), bevel=0.09)
    b.block("Mon_Upper_Screen", "glow_cyan", (cx, cy - 0.23, 1.42), (1.18, 0.04, 0.34), bevel=0.015)
    b.block("Mon_Lower_Screen", "glow_lime", (cx - 0.26, cy - 0.23, 1.06), (0.62, 0.04, 0.22), bevel=0.012)
    b.rattle("alien_console_bezel", "alien_survey_dark", (cx + 0.34, cy - 0.22, 1.06), (0.42, 0.32, 0.08), rot=(90, 0, 0))
    b.block("Mon_Status_Orb", "glow_amber", (cx + 0.34, cy - 0.24, 1.06), (0.14, 0.04, 0.14), bevel=0.02)
    b.block("Mon_Top_Hood", "alien_deep", (cx, cy - 0.06, 1.72), (1.56, 0.56, 0.12), bevel=0.04)

    b.export_stage({"category": "alien_interior"})


def build_uint1_37():
    """Alien Crystal Lamp Pillar (towering bioluminescent alien deck beacon, h=3.08m)."""
    b = AAABench("UINT1_37", "Alien Crystal Lamp Beacon")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    cx, cy = 1.0, -1.0

    b.lathe_z("Lamp_Base", "alien_survey_dark", [(0.62, 0.00), (0.62, 0.18), (0.48, 0.36), (0.36, 0.48), (0.36, 0.00)], center=(cx, cy, 0.0), segs=8, sharp=26.0)
    b.rattle("alien_rib_collar", "alien_light", (cx, cy, 0.46), (0.92, 0.92, 0.18))
    b.lathe_z("Lamp_Shaft", "alien_hull", [(0.24, 0.44), (0.28, 1.15), (0.22, 1.92), (0.30, 2.18)], center=(cx, cy, 0.0), segs=24, flutes=8, flute_amp=0.06)
    b.rattle("alien_coil_ring", "alien_copper", (cx, cy, 2.16), (0.82, 0.82, 0.14))

    # Glowing faceted alien bioluminescent lamp crystal inside Rattle crystal cage (z = 2.20..3.06m)
    b.rattle("alien_crystal_cage", "alien_light", (cx, cy, 2.60), (0.76, 0.76, 0.78))
    b.lathe_z("Lamp_Crystal", "glow_white", [(0.02, 2.24), (0.24, 2.48), (0.26, 2.74), (0.14, 2.96), (0.02, 3.06)], center=(cx, cy, 0.0), segs=6, sharp=18.0)
    for k in range(4):
        ang = k * math.pi * 0.5
        b.block(f"Lamp_Fin_{k}", "alien_deep", (cx + 0.32 * math.cos(ang), cy + 0.32 * math.sin(ang), 1.32), (0.12, 0.14, 1.56), bevel=0.03, rot=(0, 0, math.degrees(ang)))

    b.export_stage({"category": "alien_interior"})


def build_uint3_01():
    """Alien Grav-Lift / Light Pad (iconic alien USO floor elevator emitter pad, h=0.74m)."""
    b = AAABench("UINT3_01", "Alien Grav-Lift Emitter Pad")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    cx, cy = 1.0, -1.0

    # Heavy beveled octagonal deck collar & outer containment bumper
    b.lathe_z("Pad_Base", "alien_survey_dark", [(0.98, 0.00), (0.98, 0.16), (0.90, 0.30), (0.82, 0.34), (0.82, 0.00)], center=(cx, cy, 0.0), segs=8, sharp=26.0)
    b.rattle("alien_grav_iris", "alien_light", (cx, cy, 0.32), (1.72, 1.72, 0.16))
    b.rattle("alien_coil_ring", "alien_copper", (cx, cy, 0.38), (1.32, 1.32, 0.14))
    # Glowing cyan grav-lift emitter core lens + 4 perimeter projector pylons rising to z=0.72m
    b.lathe_z("Lift_Lens", "glow_cyan", [(0.02, 0.42), (0.58, 0.40), (0.62, 0.30), (0.02, 0.30)], center=(cx, cy, 0.0), segs=36)
    b.lathe_z("Lift_Core", "glow_white", [(0.02, 0.46), (0.28, 0.44), (0.28, 0.36), (0.02, 0.36)], center=(cx, cy, 0.0), segs=24)
    for k in range(4):
        ang = k * math.pi * 0.5 + math.pi * 0.25
        px, py = cx + 0.84 * math.cos(ang), cy + 0.84 * math.sin(ang)
        b.block(f"Lift_Pylon_{k}", "alien_hull", (px, py, 0.44), (0.24, 0.24, 0.54), bevel=0.05, rot=(0, 0, math.degrees(ang)))
        b.sphere_sculpt(f"Lift_Node_{k}", "glow_cyan", (px, py, 0.70), (0.09, 0.09, 0.06), segs=18, rings_v=10)

    b.export_stage({"category": "alien_interior"})


def _alien_door(b: AAABench, along_x: bool):
    """Armored alien USO sliding bulkhead pressure door (either North along X or West along -Y)."""
    # North (UINT3_02): x:[-0.06..2.0], z_up:[0..2.388], gltf z:[-0.004..0.274] -> blender y:[-0.274..0.004]
    # West  (UINT3_05): gltf x:[-0.004..0.274], z_up:[0..2.388], gltf z:[-0.06..2.0] -> blender y:[-2.0..0.06]
    rot_z = 0.0 if along_x else 90.0
    cx = 0.98 if along_x else 0.135
    cy = -0.135 if along_x else -0.98

    def place(lx, ly, lz):
        if along_x:
            return (cx + lx, cy + ly, lz)
        # Rotate +90 deg around Z: (lx, ly) -> (-ly, lx)
        return (cx - ly, cy + lx, lz)

    # Heavy beveled alien bulkhead door surround jambs & overhead lintel
    b.block("Door_Lintel", "alien_survey_dark", place(0.0, 0.0, 2.24), (2.02, 0.26, 0.28), bevel=0.05, rot=(0, 0, rot_z))
    b.block("Door_Threshold", "alien_survey_dark", place(0.0, 0.0, 0.08), (2.02, 0.26, 0.16), bevel=0.04, rot=(0, 0, rot_z))
    for s in (-1, 1):
        b.block(f"Door_Jamb_{s}", "alien_deep", place(s * 0.88, 0.0, 1.18), (0.26, 0.26, 2.08), bevel=0.05, rot=(0, 0, rot_z))
        # Sliding armored door leaf half with beveled interlocking zig-zag seam!
        b.block(f"Door_Leaf_{s}", "alien_hull", place(s * 0.40, 0.0, 1.18), (0.78, 0.16, 1.98), bevel=0.04, rot=(0, 0, rot_z))
        b.block(f"Door_Rib_T_{s}", "alien_light", place(s * 0.42, 0.0, 1.66), (0.64, 0.20, 0.18), bevel=0.03, rot=(0, 0, rot_z))
        b.block(f"Door_Rib_B_{s}", "alien_light", place(s * 0.42, 0.0, 0.68), (0.64, 0.20, 0.18), bevel=0.03, rot=(0, 0, rot_z))

    # Central Rattle CSG pneumatic alien iris lock seal + glowing cyan biometric lock indicators on BOTH faces
    for side in (-1, 1):
        b.rattle("alien_grav_iris", "alien_copper", place(0.0, side * 0.09, 1.18), (0.68, 0.68, 0.08), rot=(90, 0, rot_z))
        b.block(f"Lock_Core_{side}", "glow_cyan", place(0.0, side * 0.12, 1.18), (0.22, 0.04, 0.22), bevel=0.015, rot=(0, 0, rot_z))
        b.block(f"Header_Beacon_{side}", "glow_lime", place(0.0, side * 0.12, 2.24), (0.56, 0.04, 0.06), bevel=0.015, rot=(0, 0, rot_z))


def build_uint3_02():
    b = AAABench("UINT3_02", "Alien Bulkhead Pressure Door North")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    _alien_door(b, along_x=True)
    b.export_stage({"category": "alien_interior"})


def build_uint3_05():
    b = AAABench("UINT3_05", "Alien Bulkhead Pressure Door West")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    _alien_door(b, along_x=False)
    b.export_stage({"category": "alien_interior"})


# Model key, builder, surface detail scale and reproducible bake seed.
RECIPES = {
    "UINT1_25": (build_uint1_25, 1.25, 0xAAA40001),
    "UINT1_26": (build_uint1_26, 1.25, 0xAAA40002),
    "UINT1_37": (build_uint1_37, 1.1, 0xAAA60005),
    "UINT2_00": (build_uint2_00, 1.1, 0xAAA40003),
    "UINT2_02": (build_uint2_02, 1.15, 0xAAA60001),
    "UINT2_04": (build_uint2_04, 1.2, 0xAAA60002),
    "UINT2_05": (build_uint2_05, 1.25, 0xAAA40004),
    "UINT2_06": (build_uint2_06, 1.25, 0xAAA60003),
    "UINT2_07": (build_uint2_07, 1.35, 0xAAA40005),
    "UINT2_09": (build_uint2_09, 1.3, 0xAAA60004),
    "UINT2_10": (build_uint2_10, 1.1, 0xAAA40006),
    "UINT3_00": (build_uint3_00, 1.0, 0xAAA40007),
    "UINT3_01": (build_uint3_01, 1.3, 0xAAA70004),
    "UINT3_02": (build_uint3_02, 1.15, 0xAAA90001),
    "UINT3_05": (build_uint3_05, 1.15, 0xAAA90002),
}
