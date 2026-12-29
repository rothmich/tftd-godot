"""Editable Blender assemblies for the fleet collection."""

import math

import numpy as np

from aaa_forge import AAABench


def _ramp(x: float, a: float, b: float, v0: float = 0.0, v1: float = 1.0) -> float:
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return v0 + (v1 - v0) * (t * t * (3.0 - 2.0 * t))


def _lev_outline(t: float, half_w: float = 12.60, half_l: float = 12.34) -> tuple[float, float]:
    """Superellipse manta-disc planform matching UP003 & Craft_LEVIATHAN bounds."""
    c, s = math.cos(t), math.sin(t)
    p = 2.0 if s >= 0.0 else 2.0 + 2.6 * ((-s) ** 0.7)
    x = half_w * math.copysign(abs(c) ** (2.0 / p), c)
    y = half_l * math.copysign(abs(s) ** (2.0 / p), s)
    if s > 0.0:
        x *= 1.0 + 0.04 * (math.sin(2.0 * t) ** 2)
    return x, y


def build_leviathan():
    b = AAABench("Craft_LEVIATHAN", "X-COM Leviathan Flagship")
    b.set_node("Hull", (0.0, 0.0, 0.0))

    # Exact Blender bounds: x in [-13.39, 12.701], y in [-12.441, 12.474], z in [-3.197, 2.644]
    # Note: Markers Engine_1..4 at (±8.06, 4.68, -3.198) and (±5.98, -7.80, -3.198),
    # Hardpoint_1/2 at (±2.405, 0.0, -3.146).
    N = 112
    base_pts = [_lev_outline(math.tau * i / N) for i in range(N)]

    def scaled_ring(scale_xy: float, z: float, dome_lift: float = 0.0):
        ring = []
        for x, y in base_pts:
            # Subtle central camber lift on dorsal dome
            r_norm = min(1.0, math.hypot(x / 12.6, y / 12.34))
            dz = dome_lift * (1.0 - r_norm * r_norm)
            ring.append((x * scale_xy, y * scale_xy, z + dz))
        return ring

    # --- Sculpted Manta-Disc Main Alien-Alloy Super-Hull ---
    hull_stations = [
        (0.32, -3.02, 0.00),
        (0.68, -2.99, 0.00),
        (0.88, -2.86, 0.00),
        (0.95, -2.42, 0.00),
        (0.995, -1.96, 0.00),  # lower rim lip
        (1.000, -1.42, 0.00),  # tall armored equatorial rim band
        (0.980, -1.16, 0.00),  # recessed equatorial seam trench
        (0.980, -0.94, 0.00),
        (1.000, -0.68, 0.00),  # upper rim shoulder
        (0.965, -0.25, 0.08),
        (0.860,  0.42, 0.16),
        (0.680,  1.10, 0.18),
        (0.460,  1.54, 0.12),
        (0.220,  1.78, 0.04),
    ]
    b.skin("Leviathan_Disc", "alien_hull", [scaled_ring(s, z, d) for s, z, d in hull_stations], sharp=34.0)

    # Recessed glowing cyan equatorial seam strip tracing the outer perimeter
    seam_rings = [scaled_ring(0.986, -1.11), scaled_ring(0.993, -1.05), scaled_ring(0.986, -0.99)]
    b.skin("Equatorial_Seam", "alien_seam", seam_rings, sharp=26.0)

    # --- Signature Raised Delta Command Crest & Panoramic Bridge Gallery (z max = 2.63m <= 2.644m) ---
    crest_stations = [
        # (y, base_hw, top_hw, z_bot, z_top)
        (-9.4, 1.35, 0.35, 0.25, 1.15),
        (-6.2, 2.85, 0.85, 0.85, 1.88),
        (-2.4, 3.85, 1.35, 1.25, 2.48),
        ( 1.2, 3.60, 1.25, 1.35, 2.63),
        ( 4.6, 2.55, 0.85, 1.10, 2.28),
        ( 7.6, 1.35, 0.38, 0.55, 1.48),
        ( 9.8, 0.55, 0.15, 0.05, 0.65),
    ]
    crest_rings = []
    for y, bhw, thw, zb, zt in crest_stations:
        crest_rings.append([
            (0.0, y, zt), (thw, y, zt - 0.10), (bhw * 0.85, y, zb + 0.32),
            (bhw, y, zb), (-bhw, y, zb), (-bhw * 0.85, y, zb + 0.32), (-thw, y, zt - 0.10),
        ])
    b.skin("Delta_Command_Crest", "alien_light", crest_rings, sharp=28.0)

    # Recessed forward panoramic command bridge viewport & dark armored mullions
    b.block("Bridge_Coaming", "alien_deep", (0.0, 5.45, 1.98), (3.65, 1.85, 0.44), bevel=0.14, rot=(18, 0, 0))
    b.block("Bridge_Glass", "canopy_glass", (0.0, 5.88, 1.98), (3.25, 1.25, 0.30), bevel=0.10, rot=(19, 0, 0))
    for mx in (-1.15, -0.38, 0.38, 1.15):
        b.block(f"Bridge_Mullion_{mx:.2f}", "alien_light", (mx, 5.95, 2.04), (0.11, 1.22, 0.28), bevel=0.03, rot=(19, 0, 0))
    # Subtle glowing tactical bridge deck strip inside the front window
    b.block("Bridge_HUD_Glow", "glow_cyan", (0.0, 5.75, 1.95), (2.40, 0.25, 0.08), bevel=0.02, rot=(18, 0, 0))

    # Forward flush bow window strip & sensor emitter + twin emerald-green bow nav beacons
    b.block("Bow_Window_Recess", "alien_deep", (0.0, 10.65, 0.08), (4.65, 1.25, 0.36), bevel=0.12, rot=(12, 0, 0))
    b.block("Bow_Window_Glass", "canopy_glass", (0.0, 10.85, 0.12), (4.20, 0.95, 0.22), bevel=0.07, rot=(12, 0, 0))
    b.rattle("alien_emitter_crown", "alien_light", (0.0, 12.18, -1.05), (1.15, 1.15, 0.56), rot=(90, 0, 0))
    b.lathe_y("Bow_Emitter_Lens", "glow_cyan", [(12.05, 0.34), (12.40, 0.28), (12.44, 0.08)], center=(0.0, 0.0, -1.05), segs=32)
    b.block("Bow_Nav_Green", "glow_lime", (3.65, 11.72, -1.02), (0.68, 0.26, 0.22), bevel=0.06, rot=(0, 0, -18), mirror_x=True)

    # Dorsal Rattle CSG Rescue/Boarding Airlock Docking Collar + Layered Wing Armor Plates
    b.rattle("dock_collar", "alien_light", (0.0, -3.95, 2.15), (2.45, 2.45, 0.42))
    # Twin swept dorsal stabilizer ribs & gill-vent cooling louvers
    for rx, ry, rz, yaw in [(5.8, 3.2, 0.72, -26), (7.4, -2.5, 0.54, -8), (6.2, -7.8, 0.28, 16)]:
        b.block(f"Dorsal_Armor_{int(ry)}", "alien_light", (rx, ry, rz), (3.45, 2.85, 0.34), bevel=0.12, rot=(4, 10, yaw), mirror_x=True)
        b.rattle("alien_bio_vent", "alien_deep", (rx + 0.45, ry, rz + 0.16), (2.15, 0.95, 0.24), rot=(4, 10, yaw + 90), mirror_x=True)
    # Aft stern hydro-exhaust banks
    for sx in (-4.4, -2.2, 2.2, 4.4):
        b.rattle("hull_vent_louvre", "alien_deep", (sx, -12.15, -1.08), (1.75, 0.48, 0.62), rot=(90, 0, 0))

    # --- Port-Quarter Sensor/Weapon Blister Pod (extends to x = -13.36m matching original!) ---
    b.lathe_y(
        "Port_Blister_Pod", "alien_deep",
        [(-9.45, 0.55), (-8.65, 1.05), (-6.85, 1.18), (-4.95, 0.98), (-3.85, 0.45)],
        center=(-12.15, 0.0, -1.05), segs=36, scale_xz=(1.02, 0.78),
    )
    b.rattle("alien_emitter_crown", "alien_light", (-12.15, -3.88, -1.05), (0.86, 0.86, 0.58), rot=(90, 0, 0))
    b.lathe_y("Port_Blister_Glow", "glow_cyan", [(-4.05, 0.26), (-3.68, 0.22), (-3.64, 0.06)], center=(-12.15, 0.0, -1.05), segs=24)
    b.block("Port_Blister_Strut", "alien_hull", (-11.35, -6.75, -1.05), (1.85, 3.85, 0.82), bevel=0.18)

    # --- Four Ventral Grav-Drive Shrouds aligned to Engine_1..4 (z = -3.198m) ---
    for idx, (ex, ey) in enumerate([(-8.060, 4.680), (8.060, 4.680), (-5.980, -7.800), (5.980, -7.800)], 1):
        ez = -2.96
        b.lathe_z(
            f"Grav_Well_{idx}", "alien_belly",
            [(2.18, ez + 0.58), (2.26, ez + 0.14), (2.06, ez - 0.18), (1.72, ez - 0.18), (1.65, ez + 0.35)],
            center=(ex, ey, 0.0), segs=48, loop=True,
        )
        b.rattle("alien_grav_iris", "alien_light", (ex, ey, ez - 0.10), (3.85, 3.85, 0.30))
        b.rattle("alien_coil_ring", "alien_copper", (ex, ey, ez - 0.14), (2.82, 2.82, 0.22))
        b.lathe_z(
            f"Grav_Halo_{idx}", "glow_ice",
            [(0.04, ez - 0.16), (1.18, ez - 0.15), (1.35, ez - 0.06), (1.35, ez + 0.08), (0.04, ez + 0.08)],
            center=(ex, ey, 0.0), segs=40,
        )
        b.lathe_z(
            f"Grav_Core_{idx}", "glow_white",
            [(0.04, ez - 0.21), (0.64, ez - 0.20), (0.64, ez - 0.09), (0.04, ez - 0.09)],
            center=(ex, ey, 0.0), segs=32,
        )

    # --- Swept Ventral Keel Plates & Twin Heavy Weapon Pylons at Hardpoint_1/2 = (±2.405, 0, -3.146) ---
    b.block("Ventral_Keel_Plate", "alien_belly", (0.0, 0.2, -2.96), (4.45, 16.80, 0.34), bevel=0.14)
    b.block("Ventral_Wing_Plate", "alien_belly", (6.20, -1.2, -2.88), (4.85, 9.60, 0.30), bevel=0.14, rot=(0, 0, -14), mirror_x=True)
    for idx, hx in enumerate((2.405, -2.405), 1):
        b.block(f"Pylon_Fairing_{idx}", "alien_deep", (hx, 0.0, -2.86), (1.18, 3.95, 0.56), bevel=0.14)
        b.rattle("pylon_shackle", "steel", (hx, 0.0, -3.03), (2.65, 0.88, 0.32), rot=(0, 0, 90))
        b.tube(
            f"Power_Umbilical_{idx}", "alien_copper",
            [(hx * 0.65, 3.8, -3.02), (hx, 2.2, -3.06), (hx, -2.2, -3.06), (hx * 0.65, -4.2, -3.02)],
            radius=0.11, segs=12,
        )

    b.export_stage({"category": "xcom_craft"})


def _manta_wing(t: float):
    """Exact swept crescent planform matching Manta.py bounds."""
    chord = math.sqrt(max(0.0, 1.0 - t * t)) * (1.0 - 0.36 * t * t)
    lead = 10.0 - 14.14 * t * t + 1.55 * (t ** 10) + 0.06 * chord
    trail = -4.2 + 1.55 * (t ** 10) - 1.35 * chord
    z = -0.44 + 2.15 * (t ** 9)
    thick = 0.048 + 1.33 * chord
    return lead, trail, z, thick


def build_manta():
    b = AAABench("Craft_MANTA", "X-COM Manta Interceptor")
    b.set_node("Hull", (0.0, 0.0, 0.0))

    # Exact Blender bounds: x in [-10.315, 10.315], y in [-5.843, 10.060], z in [-2.470, 1.777]
    # Markers: Engine_1/2 = (±2.34, -5.836, -0.43), Hardpoint_1/2 = (±3.65, -0.20, -1.83)

    # --- Sculpted Swept Crescent Airfoil Lifting Body (span ±10.30m) ---
    ts = np.linspace(-0.996, 0.996, 65)
    wing_rings = []
    n_af = 28
    for s_val in ts:
        x = float(s_val) * 10.28
        t = abs(float(s_val))
        lead, trail, zc, thick = _manta_wing(t)
        chord = max(0.35, lead - trail)
        ring = []
        # NACA-inspired sculpted marine lifting airfoil (upper then lower surface)
        for i in range(n_af):
            u = i / (n_af - 1)  # 0 at leading edge -> 1 at trailing edge
            y = lead - u * chord
            # Airfoil thickness envelope with subtle dorsal chine
            env = math.sin(math.pi * (u ** 0.72))
            zu = zc + thick * 0.62 * env + 0.04 * thick * (1.0 - u)
            ring.append((x, y, zu))
        for i in range(n_af - 2, 0, -1):
            u = i / (n_af - 1)
            y = lead - u * chord
            env = math.sin(math.pi * (u ** 0.78))
            zl = zc - thick * 0.42 * env
            ring.append((x, y, zl))
        wing_rings.append(ring)
    b.skin("Manta_Crescent_Wing", "hull_teal", wing_rings, sharp=36.0)

    # --- Raised Central Sculpted Fuselage Spine & Nose Radome ---
    spine_stations = [
        # (y, hw, z_bot, z_top)
        (-4.65, 1.15, -0.35, 0.72),
        (-2.20, 2.35, -0.55, 1.28),
        ( 0.80, 2.75, -0.65, 1.46),
        ( 3.60, 2.25, -0.52, 1.32),
        ( 6.40, 1.48, -0.32, 0.86),
        ( 8.60, 0.82, -0.15, 0.44),
        ( 9.95, 0.24, -0.05, 0.14),
    ]
    spine_rings = []
    for y, hw, zb, zt in spine_stations:
        spine_rings.append([
            (0.0, y, zt), (hw * 0.46, y, zt - 0.06), (hw * 0.88, y, zb + 0.42 * (zt - zb)),
            (hw, y, zb), (-hw, y, zb), (-hw * 0.88, y, zb + 0.42 * (zt - zb)), (-hw * 0.46, y, zt - 0.06),
        ])
    b.skin("Manta_Fuselage_Spine", "hull_deck", spine_rings, sharp=34.0)

    # Leading-edge titanium armor strakes & control-surface flap fairings (mirrored across X=0)
    for t_pos in (0.28, 0.50, 0.72):
        lead, trail, zc, thick = _manta_wing(t_pos)
        x = t_pos * 10.28
        # Trailing-edge Rattle fin actuator pod seated flush along trailing underside
        b.rattle("fin_actuator", "hull_edge", (x, trail + 0.55, zc - 0.08), (0.32, 1.55, 0.30), mirror_x=True)
    # Recessed dorsal cooling intake grilles nestled cleanly on the thick inner wing shoulders
    for tx, ty, tz in [(3.45, -1.65, 0.38), (5.25, -2.55, 0.22)]:
        b.rattle("hull_vent_louvre", "hull_liner", (tx, ty, tz), (1.25, 0.58, 0.14), rot=(4, 9, -16), mirror_x=True)

    # --- Fighter Cockpit Canopy (Armored frame, roll arches, translucent glass, glowing HUD!) ---
    b.sphere_sculpt("Canopy_Coaming", "hull_edge", (0.0, 3.22, 1.12), (0.94, 1.72, 0.46), segs=40, rings_v=18)
    b.sphere_sculpt("Canopy_Well", "hull_void", (0.0, 3.22, 1.18), (0.78, 1.48, 0.32), segs=32, rings_v=14)
    # Pilot headrest & glowing cyan HUD avionics inside cockpit
    b.block("Pilot_Seat_Headrest", "armor_slate", (0.0, 2.75, 1.32), (0.34, 0.24, 0.36), bevel=0.06)
    b.block("Cockpit_HUD", "glow_cyan", (0.0, 3.92, 1.34), (0.58, 0.18, 0.14), bevel=0.03, rot=(-24, 0, 0))
    # Translucent tinted armored fighter bubble canopy
    b.sphere_sculpt("Canopy_Glass", "visor_aqua", (0.0, 3.24, 1.24), (0.82, 1.54, 0.44), segs=44, rings_v=20)
    # Metallic canopy framing arches
    for cy in (2.35, 3.45, 4.18):
        b.lathe_y(
            f"Canopy_Arch_{cy:.1f}", "hull_liner",
            [(cy - 0.05, 0.84), (cy + 0.05, 0.84), (cy + 0.05, 0.74), (cy - 0.05, 0.74)],
            center=(0.0, 0.0, 1.22), segs=32, scale_xz=(1.02, 0.56), loop=True,
        )

    # Dorsal Rescue Hatch & Forward Nose Sonar Dome
    b.rattle("dock_collar", "hull_edge", (0.0, -0.45, 1.44), (1.35, 1.35, 0.22))
    b.rattle("sonar_dome_ring", "hull_edge", (0.0, 7.65, 0.62), (1.02, 1.02, 0.16), rot=(-18, 0, 0))
    b.sphere_sculpt("Nose_Sonar_Eye", "canopy_glass", (0.0, 7.68, 0.68), (0.36, 0.36, 0.16), segs=28, rings_v=12)

    # Wingtip Recurved Nav Beacons (exact x = ±10.24m, z = 1.66m)
    b.block("Wingtip_Housing", "hull_edge", (10.16, -2.72, 1.58), (0.28, 1.15, 0.24), bevel=0.07, mirror_x=True)
    b.sphere_sculpt("Wingtip_Light", "glow_cyan", (10.22, -2.65, 1.66), (0.11, 0.24, 0.10), segs=20, rings_v=12, mirror_x=True)

    # --- Twin Stern MHD Hydro-Jet Nacelles aligned to Engine_1/2 = (±2.34, -5.836, -0.43) ---
    for idx, ex in enumerate((2.340, -2.340), 1):
        # Armored nacelle fairing integrated into trailing wing root
        b.lathe_y(
            f"Jet_Nacelle_{idx}", "hull_plate",
            [(-5.65, 0.92), (-4.95, 1.16), (-3.20, 1.22), (-1.40, 0.96), (-0.40, 0.52)],
            center=(ex, 0.0, -0.43), segs=40, scale_xz=(1.04, 0.88),
        )
        b.rattle("thruster_shroud", "hull_liner", (ex, -5.48, -0.43), (1.88, 1.68, 0.72), rot=(90, 0, 0))
        b.rattle("stator_ring", "steel", (ex, -5.68, -0.43), (1.54, 1.38, 0.34), rot=(90, 0, 0))
        b.lathe_y(
            f"Jet_Glow_{idx}", "glow_cyan",
            [(-5.42, 0.58), (-5.74, 0.44), (-5.80, 0.14)],
            center=(ex, 0.0, -0.43), segs=32, scale_xz=(1.05, 0.95),
        )
        # Dorsal exhaust louver on top of each nacelle
        b.rattle("hex_grate", "hull_liner", (ex, -3.55, 0.62), (1.05, 1.65, 0.14), rot=(8, 0, 0))

    # --- Twin Underwing Weapon Pylons aligned to Hardpoint_1/2 = (±3.65, -0.20, -1.83) ---
    for idx, hx in enumerate((3.650, -3.650), 1):
        b.block(f"Pylon_Strut_{idx}", "hull_keel", (hx, -0.20, -1.16), (0.48, 2.75, 1.12), bevel=0.12)
        b.rattle("pylon_shackle", "steel", (hx, -0.20, -1.72), (2.25, 0.72, 0.24), rot=(0, 0, 90))

    # --- Twin Forked Ventral Stabilizer Fins (built directly in world X,Y,Z UNDER the belly, z down to -2.45m!) ---
    vfin_rings = [
        [(1.50, -1.25, -0.75), (1.50, -4.90, -0.82), (1.72, -5.38, -2.14), (1.72, -3.40, -2.44)],
        [(1.68, -1.25, -0.75), (1.68, -4.90, -0.82), (1.84, -5.38, -2.14), (1.84, -3.40, -2.44)],
    ]
    b.skin("Ventral_Fin", "hull_keel", vfin_rings, sharp=28.0, mirror_x=True)
    b.block("Ventral_Fin_Tip", "hull_edge", (1.78, -4.35, -2.30), (0.14, 1.85, 0.18), bevel=0.05, mirror_x=True)

    b.export_stage({"category": "xcom_craft"})


def _hh_wing(t: float):
    span = math.sqrt(max(0.0, 1.0 - t ** 4))
    lead = 2.41 + 4.55 * span - 4.0 * t * t
    trail = -1.65 - 7.92 * span
    z = -0.96 + 0.92 * (t ** 4)  # shifted by waterline -0.50m
    thick = 0.09 + 1.76 * span * (1.0 - 0.68 * t * t)
    return lead, trail, z, thick


def build_hammerhead():
    b = AAABench("Craft_HAMMERHEAD", "X-COM Hammerhead Transport")
    b.set_node("Hull", (0.0, 0.0, 0.0))

    # Exact Blender bounds: x in [-13.35, 13.35], y in [-10.099, 10.060], z in [-3.36, 2.89]
    # Markers: Engine_1/2 = (±2.70, -10.089, -0.94), Hardpoint_1 = (0, 2.60, -3.36)

    # --- Broad Swept Pearl-Alloy Lifting Body Wing (span ±13.32m) ---
    ts = np.linspace(-0.996, 0.996, 65)
    wing_rings = []
    n_af = 26
    for s_val in ts:
        x = float(s_val) * 13.30
        t = abs(float(s_val))
        lead, trail, zc, thick = _hh_wing(t)
        chord = max(0.60, lead - trail)
        ring = []
        for i in range(n_af):
            u = i / (n_af - 1)
            y = lead - u * chord
            env = math.sin(math.pi * (u ** 0.72))
            ring.append((x, y, zc + thick * 0.64 * env))
        for i in range(n_af - 2, 0, -1):
            u = i / (n_af - 1)
            y = lead - u * chord
            env = math.sin(math.pi * (u ** 0.78))
            ring.append((x, y, zc - thick * 0.44 * env))
        wing_rings.append(ring)
    b.skin("Hammerhead_Foil", "pearl_hull", wing_rings, sharp=36.0)

    # --- Signature Raised Blunt Hammer-Shaped Forward Command Cabin (y up to +10.02, z up to +2.86) ---
    cabin_ts = np.linspace(-0.985, 0.985, 45)
    cabin_rings = []
    for s_val in cabin_ts:
        x = float(s_val) * 5.86
        t = abs(float(s_val))
        curve = math.sqrt(max(0.0, 1.0 - t ** 4))
        lead = 4.36 + 5.62 * curve
        trail = 4.25 - 7.10 * curve
        zc = -0.14 - 0.50 * t * t
        thick = 0.16 + 2.95 * curve
        chord = max(0.50, lead - trail)
        ring = []
        for i in range(24):
            u = i / 23.0
            y = lead - u * chord
            env = math.sin(math.pi * (u ** 0.65))
            ring.append((x, y, zc + thick * 0.96 * env))
        for i in range(22, 0, -1):
            u = i / 23.0
            y = lead - u * chord
            env = math.sin(math.pi * (u ** 0.80))
            ring.append((x, y, zc - thick * 0.42 * env))
        cabin_rings.append(ring)
    b.skin("Hammerhead_Cabin", "pearl_bright", cabin_rings, sharp=36.0)

    # Wraparound Armored Bridge Panoramic Visor across the blunt bow (y ~ 7.7..9.95, z ~ 0.15)
    b.sphere_sculpt("Visor_Bezel", "hull_edge", (0.0, 7.65, 0.18), (4.48, 2.34, 0.62), segs=56, rings_v=18)
    b.sphere_sculpt("Visor_Glass", "canopy_glass", (0.0, 7.72, 0.18), (4.36, 2.38, 0.46), segs=56, rings_v=16)
    for mx in (-2.4, -1.2, 0.0, 1.2, 2.4):
        ang = math.asin(max(-0.95, min(0.95, mx / 4.4)))
        my = 7.72 + 2.36 * math.cos(ang)
        b.block(f"Bridge_Rib_{mx:.1f}", "hull_edge", (mx, my, 0.18), (0.14, 0.24, 0.58), bevel=0.04, rot=(0, 0, -math.degrees(ang)))

    # Dorsal Troop Hatch (Rattle dock_collar) + Armored Spine Ribs + Flush Intake Grilles
    b.rattle("dock_collar", "hull_edge", (0.0, 2.10, 2.74), (2.25, 2.25, 0.28))
    b.rattle("hex_grate", "hull_liner", (0.0, -3.45, 0.96), (3.45, 2.05, 0.16), rot=(12, 0, 0))
    for t_pos in (0.58, 0.76):
        lead, trail, zc, thick = _hh_wing(t_pos)
        rx = t_pos * 13.30
        b.rattle("hull_vent_louvre", "hull_liner", (rx, (lead + trail) * 0.45, zc + thick * 0.46), (1.85, 0.85, 0.14), rot=(4, 10, 0), mirror_x=True)
        b.rattle("fin_actuator", "hull_edge", (rx, trail + 0.85, zc - 0.18), (0.44, 1.95, 0.40), mirror_x=True)

    # Twin Massive Forward Outboard Hydro-Sensor & Floodlight Pods (x = ±6.78, y = 3.76, z = -1.05)
    for s in (1, -1):
        px = s * 6.78
        b.block(f"Outboard_Pod_{s}", "hull_edge", (px, 3.76, -1.05), (1.62, 4.25, 3.38), bevel=0.58, segs=5)
        b.block(f"Outboard_Trim_{s}", "pearl_belly", (px, 3.45, -1.05), (1.72, 2.85, 0.72), bevel=0.14)
        b.rattle("sonar_dome_ring", "steel", (px, 5.82, -1.05), (1.18, 1.18, 0.24), rot=(90, 0, 0))
        b.block(f"Outboard_Lamp_{s}", "glow_amber", (px, 5.92, -1.05), (0.62, 0.16, 0.38), bevel=0.05)
        b.rattle("hull_vent_louvre", "hull_liner", (px + s * 0.78, 3.65, -1.05), (2.15, 0.92, 0.18), rot=(0, 90, 0))

    # Twin Heavy Stern Hydro-Jet Nacelles aligned to Engine_1/2 = (±2.70, -10.089, -0.94)
    for idx, ex in enumerate((2.700, -2.700), 1):
        b.lathe_y(
            f"HH_Nacelle_{idx}", "pearl_belly",
            [(-9.85, 1.28), (-8.80, 1.62), (-5.80, 1.72), (-3.20, 1.35)],
            center=(ex, 0.0, -0.94), segs=44, scale_xz=(1.08, 0.94),
        )
        b.rattle("thruster_shroud", "hull_liner", (ex, -9.62, -0.94), (2.68, 2.48, 0.95), rot=(90, 0, 0))
        b.rattle("stator_ring", "steel", (ex, -9.90, -0.94), (2.22, 2.06, 0.42), rot=(90, 0, 0))
        b.lathe_y(
            f"HH_Jet_Glow_{idx}", "glow_cyan",
            [(-9.48, 0.84), (-9.98, 0.64), (-10.06, 0.22)],
            center=(ex, 0.0, -0.94), segs=36,
        )

    # Centerline Heavy Ventral Weapon Pylon aligned to Hardpoint_1 = (0, 2.60, -3.36)
    b.block("HH_Keel_Bay", "pearl_belly", (0.0, 2.60, -2.52), (1.85, 5.40, 1.22), bevel=0.22)
    b.rattle("pylon_shackle", "steel", (0.0, 2.60, -3.22), (3.15, 1.08, 0.28), rot=(0, 0, 90))

    b.export_stage({"category": "xcom_craft"})


def _barracuda_station(y: float):
    w = 1.17 + 0.61 * _ramp(y, -3.1, -0.45) - 0.51 * _ramp(y, 0.9, 5.65)
    w *= math.sqrt(max(0.006, 1.0 - (max(0.0, y - 5.6) / 1.41) ** 2))
    top = (1.93 - 0.69 * _ramp(y, 0.5, 7.2)) - 1.61
    low = (0.04 + 0.58 * _ramp(y, 1.0, 7.0) + 0.29 * _ramp(y, -5.0, -6.98)) - 1.61
    return w, top, low


def build_barracuda():
    b = AAABench("Craft_BARRACUDA", "X-COM Barracuda Interceptor")
    b.set_node("Hull", (0.0, 0.0, 0.0))

    # Exact Blender bounds: x in [-5.542, 5.542], y in [-7.082, 7.000], z in [-2.270, 1.115]
    # Markers: Engine_1=(0,-7.09,0.37), Engine_2/3=(±1.80,-5.62,-0.77), Hardpoint_1/2=(±3.10,-3.914,-1.781)

    # --- Sculpted Pressure Hull Fuselage ---
    shape = [
        (0.00, 1.00), (0.57, 1.00), (0.68, 0.98), (0.91, 0.81), (0.985, 0.70), (1.00, 0.66),
        (1.00, 0.60), (0.975, 0.57), (0.975, 0.52), (1.00, 0.50), (0.97, 0.37), (0.73, 0.12),
        (0.52, 0.025), (0.36, 0.00), (0.00, 0.00),
    ]
    ys = list(np.linspace(-6.94, 6.20, 56)) + [6.40, 6.60, 6.76, 6.88, 6.96, 6.99]
    hull_rings = []
    for y in ys:
        w, zt, zb = _barracuda_station(float(y))
        ring = [(w * sx, float(y), zb + (zt - zb) * st) for sx, st in shape]
        ring += [(-w * sx, float(y), zb + (zt - zb) * st) for sx, st in reversed(shape[1:-1])]
        hull_rings.append(ring)
    b.skin("Barracuda_Hull", "hull_teal", hull_rings, sharp=36.0)

    # Glowing amber-gold bow sensor emitter slit & foredeck Rattle sonar dome
    b.block("Bow_Emitter_Strip", "glow_amber", (0.0, 6.94, -0.56), (0.56, 0.12, 0.22), bevel=0.03)
    w_son, z_son, _ = _barracuda_station(5.13)
    b.rattle("sonar_dome_ring", "hull_edge", (0.0, 5.13, z_son + 0.04), (0.86, 0.86, 0.12), rot=(-7.7, 0, 0))
    b.sphere_sculpt("Fore_Sonar_Dome", "canopy_glass", (0.0, 5.13, z_son + 0.07), (0.29, 0.29, 0.12), segs=28, rings_v=12)

    # Twin Longitudinal Ventral Keel Runners & Flood Ports
    b.block("Keel_Runner", "hull_keel", (0.63, -2.50, -1.52), (0.22, 6.95, 0.24), bevel=0.08, mirror_x=True)
    for y in (-4.88, -2.81, -0.74):
        b.rattle("flood_port", "hull_liner", (0.0, y, -1.58), (0.94, 1.72, 0.10))
    for y in (1.70, 3.82):
        w, zt, zb = _barracuda_station(y)
        b.rattle("hull_vent_louvre", "hull_edge", (w * 0.84, y, zt - 0.16 * (zt - zb)), (0.78, 0.34, 0.12), rot=(33, -6, 98), mirror_x=True)

    # --- Tandem Twin Fighter Cockpits (Coaming + Glass + Interior HUD + Seats!) ---
    for idx, (mid, h) in enumerate(((3.39, 0.46), (1.26, 0.54)), 1):
        _, z_deck, _ = _barracuda_station(mid)
        b.sphere_sculpt(f"Coaming_{idx}", "hull_edge", (0.0, mid, z_deck - 0.02), (0.67, 1.06, 0.26), segs=36, rings_v=14)
        b.block(f"Cockpit_HUD_{idx}", "glow_cyan", (0.0, mid + 0.52, z_deck + 0.12), (0.38, 0.10, 0.10), bevel=0.02)
        b.block(f"Seat_Rest_{idx}", "armor_slate", (0.0, mid - 0.38, z_deck + 0.14), (0.28, 0.18, 0.28), bevel=0.05)
        b.sphere_sculpt(f"Canopy_Glass_{idx}", "visor_aqua", (0.0, mid, z_deck + 0.02), (0.56, 0.98, h), segs=40, rings_v=18)
        for off in (-0.42, 0.48):
            b.lathe_y(
                f"Canopy_Arch_{idx}_{off:.1f}", "hull_liner",
                [(mid + off - 0.03, 0.57), (mid + off + 0.03, 0.57), (mid + off + 0.03, 0.50), (mid + off - 0.03, 0.50)],
                center=(0.0, 0.0, z_deck + 0.02), segs=28, scale_xz=(1.0, h / 0.57), loop=True,
            )

    # --- Twin Sculpted Tapered Dorsal Machinery Nacelles & Stern Turbo-Jets (Engine_1 = (0,-7.09,0.37)) ---
    for y0, y1 in ((-6.88, -4.82), (-4.76, -2.84), (-2.78, -0.25)):
        nac_rings = []
        for idx_y in range(11):
            y = y0 + (y1 - y0) * idx_y / 10.0
            f = _ramp(y, -2.15, -0.25)
            outer = 2.18 - 0.62 * f
            top = (2.68 - 0.84 * f) - 1.61
            bot = (1.31 - 0.22 * f) - 1.61
            # Slight bevel at front/rear segment seams
            ins = 0.05 if idx_y in (0, 10) else 0.0
            outline = [
                (0.10, top - 0.16 - ins), (0.24, top - 0.03 - ins), (0.38, top - ins),
                (outer - 0.48 - ins, top - ins), (outer - 0.22 - ins, top - 0.05 - ins),
                (outer - ins, top - 0.30), (outer - ins, bot + 0.24),
                (outer - 0.24 - ins, bot + ins), (0.10, bot + ins),
            ]
            nac_rings.append([(px, y, pz) for px, pz in outline])
        b.skin(f"Nacelle_{int(-y0)}", "hull_deck", nac_rings, sharp=36.0, mirror_x=True)
    for s in (1, -1):
        for gy in (-5.95, -3.82):
            b.rattle("hex_grate", "hull_liner", (s * 1.02, gy, 1.05), (1.14, 1.24, 0.10))
            b.rattle("hull_vent_louvre", "hull_liner", (s * 2.15, gy, 0.38), (1.28, 0.54, 0.10), rot=(0, 90, 0))
        # Twin upper stern ducted propulsors flanking Engine_1
        b.rattle("thruster_shroud", "hull_liner", (s * 0.96, -6.82, 0.37), (1.26, 0.96, 0.44), rot=(90, 0, 0))
        b.rattle("stator_ring", "steel", (s * 0.96, -6.96, 0.37), (1.02, 0.78, 0.22), rot=(90, 0, 0))
        b.lathe_y(f"Upper_Jet_Glow_{s}", "glow_cyan", [(-6.80, 0.34), (-7.02, 0.26), (-7.06, 0.08)], center=(s * 0.96, 0.0, 0.37), segs=28)

    # --- Twin Swept Delta Hydroplanes (span ±5.52m), Hazard Chevrons & Underwing Hardpoints ---
    xs = [1.05, 1.65, 2.45, 3.30, 4.15, 4.85, 5.33]
    wing_rings = []
    for x in xs:
        f = (x - 1.05) / 4.28
        ring = []
        for i in range(21):
            t = i / 20.0
            y = -1.34 - 3.12 * f - t * (4.56 - 2.83 * f)
            z = (0.235 - 0.35 * f - 1.61) + (0.019 + (0.215 - 0.126 * f) * math.sqrt(max(0.0, 4.0 * t * (1.0 - t))) * (1.26 - 0.62 * t))
            ring.append((x, y, z))
        for i in range(19, 0, -1):
            t = i / 20.0
            y = -1.34 - 3.12 * f - t * (4.56 - 2.83 * f)
            z = (0.235 - 0.35 * f - 1.61) - (0.019 + (0.215 - 0.126 * f) * math.sqrt(max(0.0, 4.0 * t * (1.0 - t))) * (1.26 - 0.62 * t))
            ring.append((x, y, z))
        wing_rings.append(ring)
    b.skin("Hydroplane", "hull_deck", wing_rings, sharp=36.0, mirror_x=True)

    # Flush Tactical Yellow/Black Wing Hazard Inlays + Wingtip Dive-Light Pods (x max = ±5.52m)
    for k in range(3):
        b.block(f"Wing_Stripe_{k}", "hazard_gold", (4.42, -4.52 - k * 0.48, -1.55), (0.56, 0.22, 0.07), bevel=0.015, rot=(0, 5, 0), mirror_x=True)
    b.lathe_y("Wingtip_Pod", "hull_liner", [(-6.32, 0.12), (-5.85, 0.26), (-4.82, 0.26), (-4.42, 0.18)], center=(5.28, 0.0, -1.72), segs=28, mirror_x=True)
    b.sphere_sculpt("Wingtip_Amber", "glow_amber", (5.28, -4.38, -1.72), (0.18, 0.34, 0.18), segs=20, rings_v=12, mirror_x=True)
    b.rattle("fin_actuator", "hull_edge", (3.65, -5.05, -1.64), (0.26, 1.15, 0.24), mirror_x=True)

    # Underwing Hardpoints aligned to Hardpoint_1/2 = (±3.10, -3.914, -1.781)
    for idx, hx in enumerate((3.100, -3.100), 1):
        b.block(f"B_Pylon_{idx}", "hull_keel", (hx, -3.914, -1.62), (0.58, 1.62, 0.26), bevel=0.08)
        b.rattle("pylon_shackle", "steel", (hx, -3.914, -1.74), (1.42, 0.54, 0.16), rot=(0, 0, 90))

    # Twin Lower Side Thrusters aligned to Engine_2/3 = (±1.80, -5.62, -0.77) + Glowing Power Vanes
    for idx, ex in enumerate((1.800, -1.800), 2):
        b.rattle("thruster_shroud", "hull_liner", (ex, -5.42, -0.77), (0.76, 0.76, 0.38), rot=(90, 0, 0))
        b.rattle("stator_ring", "steel", (ex, -5.54, -0.77), (0.62, 0.62, 0.18), rot=(90, 0, 0))
        b.lathe_y(f"Side_Jet_Glow_{idx}", "glow_cyan", [(-5.40, 0.22), (-5.58, 0.18), (-5.61, 0.06)], center=(ex, 0.0, -0.77), segs=24)
        for j in range(4):
            vy = -5.18 + 0.72 * j
            b.block(f"Power_Vane_{idx}_{j}", "hull_keel", (ex, vy, -0.73), (0.46, 0.44, 1.12), bevel=0.08, rot=(-14, 0, 0))
            b.block(f"Vane_Glow_{idx}_{j}", "glow_lime", (ex + math.copysign(0.24, ex), vy, -0.73), (0.06, 0.28, 0.84), bevel=0.02, rot=(-14, 0, 0))

    # Forward Canards & Ventral Skegs built directly under the belly (z min >= -2.26m)
    canard_poly = [(1.35, 1.04), (1.35, -1.58), (3.28, -1.66), (3.28, -1.04)]
    b.extrude_poly("Canard", "hull_deck", canard_poly, depth=0.16, bevel=0.05, center=(0.0, 0.0, -0.52), mirror_x=True)
    b.sphere_sculpt("Canard_Light", "glow_amber", (3.29, -1.24, -0.52), (0.10, 0.34, 0.10), segs=18, rings_v=10, mirror_x=True)
    skeg_rings = [
        [(0.84, 2.05, -1.22), (0.84, -0.34, -1.36), (1.02, -0.73, -2.18), (1.02, 0.15, -2.24)],
        [(0.98, 2.05, -1.22), (0.98, -0.34, -1.36), (1.14, -0.73, -2.18), (1.14, 0.15, -2.24)],
    ]
    b.skin("Ventral_Skeg", "hull_keel", skeg_rings, sharp=28.0, mirror_x=True)

    b.export_stage({"category": "xcom_craft"})


def _oct_radius(theta: float, r_flat: float, roundness: float = 0.08) -> float:
    """Smoothly chamfered octagonal radius at angle theta (flat faces at k*pi/4)."""
    # Align flat sides to cardinal/45-deg normals matching original USO_SURVEY_SHIP
    sector = ((theta + math.pi / 8.0) % (math.pi / 4.0)) - math.pi / 8.0
    # Softened cosine to round the 8 corners slightly
    denom = math.cos(sector * (1.0 - roundness))
    return r_flat / max(denom, 0.72)


def build_uso_survey_ship():
    b = AAABench("USO_SURVEY_SHIP", "Alien Survey Ship USO")
    b.set_node("Hull", (0.0, 0.0, 0.0))

    # --- Main Octagonal Biomechanical Pressure Carapace ---
    # Exact bounds target: x,y in [-5.961, 5.961], z in [-1.315, 1.457]
    # Note: corner radius = r_flat / cos(pi/8 * 0.92) -> r_flat = 5.565 gives max extent ~5.955
    N_SEG = 96
    carapace_profile = [
        # (r_flat, z, roundness, flute_amp)
        (2.10, -1.260, 0.35, 0.000),
        (3.45, -1.235, 0.22, 0.008),
        (4.55, -1.110, 0.14, 0.012),
        (5.18, -0.820, 0.10, 0.010),
        (5.52, -0.440, 0.08, 0.006),
        (5.55, -0.140, 0.08, 0.000),
        (5.36, -0.020, 0.09, 0.000),  # recessed equatorial belt trench
        (5.36,  0.160, 0.09, 0.000),
        (5.56,  0.290, 0.08, 0.000),  # upper equatorial chine lip
        (5.50,  0.540, 0.09, 0.006),
        (5.05,  0.840, 0.12, 0.012),
        (4.20,  1.045, 0.16, 0.010),
        (3.15,  1.155, 0.24, 0.005),
        (2.35,  1.185, 0.36, 0.000),
    ]
    rings = []
    for r_flat, z, rnd, famp in carapace_profile:
        ring = []
        for i in range(N_SEG):
            th = math.tau * i / N_SEG
            r = _oct_radius(th, r_flat, rnd) * (1.0 + famp * math.cos(8.0 * th))
            ring.append((r * math.cos(th), r * math.sin(th), z))
        rings.append(ring)
    b.skin("Survey_Carapace", "alien_survey", rings, sharp=34.0)

    # --- 8 Overlapping Layered Dorsal Carapace Armor Petals & Radial Spine Ribs ---
    for k in range(8):
        ang = k * math.pi / 4.0
        deg = math.degrees(ang)
        # Sculpted radial buttress spine running from central collar to outer rim
        spine_pts = [
            (2.45, 0.0, 1.16),
            (3.40, 0.0, 1.07),
            (4.45, 0.0, 0.90),
            (5.28, 0.0, 0.62),
            (5.52, 0.0, 0.36),
        ]
        # Build tapered rib prism along radial axis
        rib_rings = []
        for idx, (rx, _, rz) in enumerate(spine_pts):
            w = 0.24 - 0.025 * idx
            h = 0.14 - 0.015 * idx
            sec = [
                (rx, -w, rz - 0.08),
                (rx, -w * 0.72, rz + h),
                (rx,  w * 0.72, rz + h),
                (rx,  w, rz - 0.08),
            ]
            # Rotate around Z by ang + pi/8 (corner ribs!)
            ca, sa = math.cos(ang + math.pi / 8.0), math.sin(ang + math.pi / 8.0)
            rib_rings.append([(x * ca - y * sa, x * sa + y * ca, z) for x, y, z in sec])
        b.skin(f"Dorsal_Rib_{k}", "alien_survey_light", rib_rings, sharp=28.0)

        # Ventral radial stabilizer skeg on the 8 corners
        vrib_rings = []
        for idx, (rx, _, rz) in enumerate([(2.30, 0, -1.16), (3.55, 0, -1.08), (4.65, 0, -0.84), (5.38, 0, -0.46)]):
            w = 0.20 - 0.02 * idx
            h = 0.12 - 0.01 * idx
            ca, sa = math.cos(ang + math.pi / 8.0), math.sin(ang + math.pi / 8.0)
            sec = [(rx, -w, rz + 0.06), (rx, -w * 0.65, rz - h), (rx, w * 0.65, rz - h), (rx, w, rz + 0.06)]
            vrib_rings.append([(x * ca - y * sa, x * sa + y * ca, z) for x, y, z in sec])
        b.skin(f"Ventral_Rib_{k}", "alien_survey_dark", vrib_rings, sharp=28.0)

        # Raised stepped armor deck plate centered on each of the 8 flat faces
        fa = ang
        fx, fy = math.cos(fa), math.sin(fa)
        b.block(
            f"Deck_Plate_{k}", "alien_survey_top",
            (fx * 3.92, fy * 3.92, 0.995), (1.42, 2.38, 0.18),
            bevel=0.06, rot=(0.0, 14.0, deg),
        )
        # Rattle CSG alien bio-vent gill array recessed along each flat equatorial face
        # Skip forward face k=2 (+Y bow) where Weapon_1 emitter mounts
        if k != 2:
            b.rattle(
                "alien_bio_vent", "alien_survey_dark",
                (fx * 5.42, fy * 5.42, 0.07), (1.72, 0.26, 0.56),
                rot=(90.0, 0.0, deg + 90.0),
            )
            # Subtle recessed cyan energy slit inside equatorial belt trench
            b.block(
                f"Belt_Glow_{k}", "glow_cyan",
                (fx * 5.38, fy * 5.38, 0.07), (0.08, 2.10, 0.09),
                bevel=0.02, rot=(0.0, 0.0, deg),
            )
            # Equatorial recessed sensor viewport lenses flanking each gill vent
            tx, ty = -fy, fx
            for sgn in (-1, 1):
                px = fx * 5.44 + tx * (sgn * 1.48)
                py = fy * 5.44 + ty * (sgn * 1.48)
                b.block(f"Port_Frame_{k}_{sgn}", "alien_survey_dark", (px, py, 0.07), (0.16, 0.42, 0.28), bevel=0.04, rot=(0, 0, deg))
                b.block(f"Port_Glass_{k}_{sgn}", "canopy_glass", (px + fx * 0.06, py + fy * 0.06, 0.07), (0.07, 0.30, 0.16), bevel=0.02, rot=(0, 0, deg))

        # Armored outer corner bumper fin
        ca2, sa2 = math.cos(ang + math.pi / 8.0), math.sin(ang + math.pi / 8.0)
        b.block(
            f"Corner_Fin_{k}", "alien_survey_light",
            (ca2 * 5.76, sa2 * 5.76, 0.06), (0.36, 0.44, 0.58),
            bevel=0.10, rot=(0.0, 0.0, deg + 22.5),
        )

    # --- Forward Bow Survey / Sonic Emitter aligned to Weapon_1 = (0, 5.880, 0.183) ---
    b.block("Bow_Mount_Hood", "alien_survey_dark", (0.0, 5.34, 0.183), (1.68, 0.92, 0.72), bevel=0.14)
    b.rattle("alien_emitter_crown", "alien_survey_light", (0.0, 5.74, 0.183), (0.68, 0.68, 0.46), rot=(90.0, 0.0, 0.0))
    b.lathe_y("Bow_Emitter_Core", "glow_cyan", [(5.68, 0.21), (5.88, 0.18), (5.92, 0.06)], center=(0.0, 0.0, 0.183), segs=32)
    b.lathe_y("Bow_Emitter_Ring", "alien_copper", [(5.56, 0.34), (5.66, 0.36), (5.72, 0.30)], center=(0.0, 0.0, 0.183), segs=32, loop=True)

    # --- Central Dorsal Sensor & Command Dome (z up to 1.455m) ---
    # Heavy Rattle CSG ribbed containment collar
    b.rattle("alien_rib_collar", "alien_survey_dark", (0.0, 0.0, 1.175), (5.45, 5.45, 0.28))
    # Stepped golden-copper alien telemetry crown ring (classic TFTD yellow/amber dorsal disc motif!)
    b.lathe_z(
        "Dorsal_Crown_Ring", "alien_copper",
        [(2.62, 1.14), (2.54, 1.24), (2.15, 1.32), (1.68, 1.35), (1.58, 1.22), (1.72, 1.14)],
        segs=64, loop=True, flutes=16, flute_amp=0.025,
    )
    # 16 glowing survey sensor slits arrayed around the dorsal ring
    for i in range(16):
        ang = i * math.tau / 16.0
        b.block(
            f"Crown_Sensor_{i}", "glow_amber" if i % 2 == 0 else "glow_cyan",
            (2.26 * math.cos(ang), 2.26 * math.sin(ang), 1.315),
            (0.32, 0.10, 0.06), bevel=0.015, rot=(0.0, 8.0, math.degrees(ang)),
        )
    # Inner crystal sensor core inside the dorsal cupola (Rattle crystal cage + glowing core!)
    b.lathe_z("Dorsal_Well", "hull_void", [(1.62, 1.06), (1.62, 1.28), (1.42, 1.28), (1.42, 1.06)], segs=48, loop=True)
    b.rattle("alien_crystal_cage", "alien_survey_light", (0.0, 0.0, 1.235), (1.65, 1.65, 0.30))
    b.lathe_z(
        "Dorsal_Core_Crystal", "glow_cyan",
        [(0.02, 1.12), (0.58, 1.16), (0.64, 1.26), (0.38, 1.38), (0.02, 1.41)],
        segs=12, sharp=22.0,
    )
    # Curved translucent pressure-glass dome capping the sensor well (z max = 1.452m <= 1.457m)
    b.lathe_z(
        "Dorsal_Cupola_Glass", "alien_pod_glass",
        [
            (1.62, 1.270), (1.45, 1.345), (1.12, 1.405), (0.68, 1.440), (0.20, 1.452),
            (0.20, 1.415), (0.68, 1.402), (1.12, 1.368), (1.45, 1.310), (1.56, 1.260),
        ],
        segs=48, loop=True,
    )

    # --- Four Ventral Grav-Drive Pods aligned to Engine_1..4 = (±2.567, ±2.567, -1.057) ---
    for idx, (ex, ey) in enumerate([(2.567, 2.567), (2.567, -2.567), (-2.567, -2.567), (-2.567, 2.567)], 1):
        ez = -1.057
        # Outer armored pod housing recessed into lower carapace
        b.lathe_z(
            f"Drive_Pod_{idx}", "alien_survey_dark",
            [(1.28, ez + 0.28), (1.32, ez + 0.08), (1.18, ez - 0.14), (0.98, ez - 0.16), (0.92, ez + 0.18)],
            center=(ex, ey, 0.0), segs=40, loop=True,
        )
        # Rattle CSG 12-vane alien grav-drive iris
        b.rattle("alien_grav_iris", "alien_survey_light", (ex, ey, ez - 0.08), (2.15, 2.15, 0.24))
        # Rattle CSG slotted magnetic field coil ring
        b.rattle("alien_coil_ring", "alien_copper", (ex, ey, ez - 0.12), (1.58, 1.58, 0.18))
        # Glowing cyan-white grav-drive plasma lens
        b.lathe_z(
            f"Drive_Lens_{idx}", "glow_cyan",
            [(0.02, ez - 0.115), (0.52, ez - 0.110), (0.66, ez - 0.065), (0.66, ez + 0.04), (0.02, ez + 0.04)],
            center=(ex, ey, 0.0), segs=32,
        )
        b.lathe_z(
            f"Drive_Core_{idx}", "glow_white",
            [(0.02, ez - 0.135), (0.28, ez - 0.125), (0.28, ez - 0.07), (0.02, ez - 0.07)],
            center=(ex, ey, 0.0), segs=24,
        )
        # Swept armored bio-conduit linking central reactor hatch to each grav-drive
        ux, uy = ex / math.hypot(ex, ey), ey / math.hypot(ex, ey)
        b.tube(
            f"Drive_Conduit_{idx}", "alien_copper",
            [(ux * 1.15, uy * 1.15, -1.24), (ux * 1.78, uy * 1.78, -1.21), (ex - ux * 0.85, ey - uy * 0.85, -1.14)],
            radius=0.11, segs=14,
        )

    # --- Central Ventral Specimen / Boarding Iris Hatch (z min = -1.310m >= -1.315m) ---
    b.rattle("bolt_ring", "alien_survey_dark", (0.0, 0.0, -1.255), (2.35, 2.35, 0.11), rot=(180.0, 0.0, 0.0))
    b.rattle("alien_grav_iris", "alien_copper", (0.0, 0.0, -1.270), (1.52, 1.52, 0.09), rot=(180.0, 0.0, 0.0))
    b.lathe_z("Ventral_Core_Glow", "glow_ice", [(0.02, -1.305), (0.44, -1.298), (0.44, -1.245), (0.02, -1.245)], segs=28)

    b.export_stage({"category": "alien_uso"})


def _escort_station(y: float):
    """Smooth sleek predator hull cross-section width, top Z, bottom Z along y in [-8.06, 8.26]."""
    # Normalized t in [-1, 1] from stern (-8.06) to bow (+8.26)
    t = (y - 0.10) / 8.16
    t = max(-1.0, min(1.0, t))
    # Broad muscular midship wing-strakes tapering sharply toward bow and twin-stepped stern
    if t >= 0.0:
        # Midships -> twin prow bow
        w = 3.96 * (1.0 - 0.72 * (t ** 1.65)) * math.sqrt(max(0.015, 1.0 - max(0.0, (t - 0.86) / 0.145) ** 2))
        z_top = 1.48 - 0.92 * (t ** 1.45) - 0.24 * max(0.0, (t - 0.72) / 0.28) ** 1.4
        z_bot = -1.34 + 0.76 * (t ** 1.60)
    else:
        u = -t
        w = 3.96 * (1.0 - 0.62 * (u ** 1.55)) * math.sqrt(max(0.04, 1.0 - max(0.0, (u - 0.88) / 0.125) ** 2))
        z_top = 1.48 - 0.88 * (u ** 1.40)
        z_bot = -1.34 + 0.72 * (u ** 1.50)
    return max(0.45, w), z_top, z_bot


def build_uso_escort():
    b = AAABench("USO_ESCORT", "Alien Escort Hunter-Killer USO")
    b.set_node("Hull", (0.0, 0.0, 0.0))

    # --- Sculpted Predator Biomech Main Hull (bow +Y up to +8.26, stern -Y to -8.06) ---
    ys = np.linspace(-8.02, 8.22, 68)
    hull_rings = []
    # Cross-section profile (half-outline mirrored cleanly across X=0): sharp armored wing chines + dorsal ridge
    sec_norm = [
        (0.00, 1.00), (0.20, 0.99), (0.42, 0.93), (0.64, 0.80), (0.84, 0.64),
        (0.97, 0.54), (1.00, 0.48), (0.95, 0.43), (0.94, 0.36), (1.00, 0.31),
        (0.92, 0.21), (0.68, 0.09), (0.38, 0.02), (0.00, 0.00),
    ]
    for y in ys:
        w, zt, zb = _escort_station(float(y))
        ring = []
        # Starboard (+X) top to bottom
        for sx, st in sec_norm:
            ring.append((w * sx, float(y), zb + (zt - zb) * st))
        # Port (-X) bottom to top (skip duplicate centerline points)
        for sx, st in reversed(sec_norm[1:-1]):
            ring.append((-w * sx, float(y), zb + (zt - zb) * st))
        hull_rings.append(ring)
    b.skin("Escort_Carapace", "alien_escort", hull_rings, sharp=36.0)

    # --- Layered Dorsal Armored Spine Plates & Bridge Cupola (z max = 1.648m <= 1.654m) ---
    spine_stations = [
        (-5.8, 0.72, 1.10, 0.55),
        (-3.6, 1.25, 1.46, 0.85),
        (-1.2, 1.52, 1.64, 1.05),
        ( 1.6, 1.45, 1.64, 1.05),
        ( 4.0, 1.08, 1.40, 0.82),
        ( 6.0, 0.66, 0.96, 0.48),
    ]
    dorsal_rings = []
    for y, hw, zt, zb in spine_stations:
        dorsal_rings.append([
            (0.0, y, zt), (hw * 0.55, y, zt - 0.05), (hw, y, zb + 0.14),
            (hw * 0.92, y, zb), (-hw * 0.92, y, zb), (-hw, y, zb + 0.14),
            (-hw * 0.55, y, zt - 0.05),
        ])
    b.skin("Dorsal_Bridge_Spine", "alien_escort_pale", dorsal_rings, sharp=32.0)

    # Faceted dark alien bridge viewport wrap + dorsal rib arches
    b.block("Bridge_Visor_Base", "alien_escort_dark", (0.0, 2.35, 1.44), (2.25, 1.85, 0.34), bevel=0.10, rot=(14, 0, 0))
    b.block("Bridge_Visor_Glass", "canopy_glass", (0.0, 2.65, 1.46), (1.96, 1.32, 0.24), bevel=0.08, rot=(15, 0, 0))
    for i, ry in enumerate([-4.4, -2.6, -0.8, 1.0, 3.8, 5.1]):
        w, zt, _ = _escort_station(ry)
        b.block(f"Dorsal_Arch_{i}", "alien_escort_dark", (0.0, ry, zt + 0.06), (min(2.4, w * 0.9), 0.24, 0.22), bevel=0.06)

    # --- Flank Wing-Strake Armor Ribs, Armored Observation Domes, Gill Vents & Luminous Bio-Channels ---
    for i, (vy, vx, vz) in enumerate([(-2.2, 2.65, 0.55), (0.4, 2.95, 0.62), (2.9, 2.38, 0.46)]):
        b.rattle("alien_bio_vent", "alien_escort_dark", (vx, vy, vz), (1.45, 0.56, 0.24), rot=(18, 22, 82), mirror_x=True)
    # Molded armored side observation hemispheres seated flush along the sloped flanks
    for py_dome, dx_dome in [(-1.35, 3.22), (1.55, 3.12)]:
        b.rattle("sonar_dome_ring", "alien_escort_pale", (dx_dome, py_dome, 0.14), (0.86, 0.86, 0.22), rot=(0, 74, 0), mirror_x=True)
        b.sphere_sculpt(f"Flank_Dome_{py_dome:.1f}", "canopy_glass", (dx_dome + 0.08, py_dome, 0.14), (0.24, 0.34, 0.30), segs=28, rings_v=14, mirror_x=True)
    # Raised pale-alloy dorsal carapace accent armor chevrons for rich material contrast
    for ay, aw, az in [(-4.2, 2.35, 1.08), (-1.4, 3.05, 1.24), (1.6, 2.85, 1.20), (4.4, 1.85, 0.92)]:
        b.block(f"Carapace_Plate_{int(ay*10)}", "alien_escort_pale", (0.0, ay, az), (aw, 1.45, 0.18), bevel=0.06)
    # Recessed glowing turquoise side trench lines running along both flanks
    for s in (-1, 1):
        b.tube(
            f"Flank_Channel_{s}", "glow_cyan",
            [
                (s * 1.45,  6.45, -0.05),
                (s * 2.95,  3.50,  0.02),
                (s * 3.84,  0.40,  0.08),
                (s * 3.45, -2.90,  0.04),
                (s * 2.25, -5.60, -0.02),
            ],
            radius=0.075, segs=12,
        )
        # Swept armored mandible prow guards flanking Weapon_1 & Weapon_2
        b.block(
            f"Prow_Mandible_{s}", "alien_escort_pale",
            (s * 1.02, 7.22, -0.22), (0.44, 2.02, 0.56),
            bevel=0.14, rot=(4.0, 0.0, s * -11.0),
        )
        b.block(
            f"Prow_Sensor_Light_{s}", "glow_cyan",
            (s * 1.24, 7.38, -0.18), (0.08, 0.65, 0.11),
            bevel=0.025, rot=(4.0, 0.0, s * -11.0),
        )
        # Heavy midships wing-tip armor bumper fin (outer edge X = ±4.01m <= 4.02m)
        b.block(
            f"Wing_Bumper_{s}", "alien_escort_pale",
            (s * 3.84, 0.25, -0.04), (0.34, 3.65, 0.46),
            bevel=0.12,
        )
        b.block(
            f"Wing_Nav_Light_{s}", "glow_amber",
            (s * 3.98, 0.85, 0.02), (0.07, 0.48, 0.10),
            bevel=0.025,
        )

    # --- Twin Forward Bow Weapons aligned to Weapon_1/2 = (±0.450, 8.333, -0.418) ---
    b.block("Weapon_Chin_Bay", "alien_escort_dark", (0.0, 7.18, -0.418), (1.58, 1.82, 0.68), bevel=0.14)
    for idx, sx in enumerate((-0.450, 0.450), 1):
        b.lathe_y(
            f"Cannon_Jacket_{idx}", "alien_escort_dark",
            [(6.75, 0.29), (7.65, 0.26), (7.95, 0.22), (7.95, 0.12), (6.75, 0.12)],
            center=(sx, 0.0, -0.418), segs=32, loop=True,
        )
        b.rattle("alien_emitter_crown", "alien_escort_pale", (sx, 8.08, -0.418), (0.44, 0.44, 0.44), rot=(90.0, 0.0, 0.0))
        b.lathe_y(
            f"Cannon_Core_{idx}", "glow_cyan",
            [(7.88, 0.13), (8.28, 0.11), (8.31, 0.04)],
            center=(sx, 0.0, -0.418), segs=24,
        )

    # --- Main Stern Thruster aligned to Engine_1 = (0.0, -8.117, -0.038) ---
    b.rattle("thruster_shroud", "alien_escort_dark", (0.0, -7.72, -0.038), (1.76, 1.18, 0.82), rot=(90.0, 0.0, 0.0))
    b.rattle("alien_grav_iris", "alien_escort_pale", (0.0, -7.96, -0.038), (1.42, 0.96, 0.28), rot=(90.0, 0.0, 0.0))
    b.lathe_y("Main_Drive_Glow", "glow_cyan", [(-7.84, 0.56), (-8.04, 0.46), (-8.08, 0.12)], center=(0.0, 0.0, -0.038), segs=36, scale_xz=(1.2, 0.78))

    # --- Twin Outrigger Thrusters aligned to Engine_2/3 = (±2.040, -5.087, -0.038) ---
    for idx, sx in enumerate((2.040, -2.040), 2):
        # Armored nacelle fairing blended smoothly into stern wing shoulder
        b.lathe_y(
            f"Nacelle_Fairing_{idx}", "alien_escort_dark",
            [(-5.05, 0.72), (-4.75, 0.84), (-3.45, 0.92), (-1.95, 0.78), (-1.10, 0.48)],
            center=(sx, 0.0, -0.038), segs=36, scale_xz=(1.05, 0.84),
        )
        b.rattle("thruster_shroud", "alien_escort_pale", (sx, -4.88, -0.038), (1.28, 1.12, 0.62), rot=(90.0, 0.0, 0.0))
        b.rattle("alien_grav_iris", "alien_copper", (sx, -5.04, -0.038), (1.06, 0.94, 0.24), rot=(90.0, 0.0, 0.0))
        b.lathe_y(
            f"Outrigger_Glow_{idx}", "glow_cyan",
            [(-4.90, 0.42), (-5.06, 0.34), (-5.09, 0.08)],
            center=(sx, 0.0, -0.038), segs=28, scale_xz=(1.0, 0.9),
        )
        # External armored coolant/plasma conduit along upper nacelle spine
        b.tube(
            f"Nacelle_Conduit_{idx}", "alien_copper",
            [(sx * 0.72, -1.65, 0.72), (sx * 0.96, -2.95, 0.68), (sx * 0.98, -4.45, 0.56)],
            radius=0.095, segs=12,
        )

    # --- Central Ventral Hover Grav-Drive aligned to Engine_4 = (0.0, 0.163, -1.358) ---
    b.lathe_z(
        "Ventral_Well_Ring", "alien_escort_dark",
        [(1.52, -1.06), (1.56, -1.24), (1.36, -1.44), (1.12, -1.44), (1.06, -1.16)],
        center=(0.0, 0.163, 0.0), segs=48, loop=True,
    )
    b.rattle("alien_grav_iris", "alien_escort_pale", (0.0, 0.163, -1.38), (2.52, 2.52, 0.26))
    b.rattle("alien_coil_ring", "alien_copper", (0.0, 0.163, -1.42), (1.84, 1.84, 0.20))
    b.lathe_z(
        "Ventral_Grav_Glow", "glow_cyan",
        [(0.02, -1.44), (0.68, -1.42), (0.82, -1.32), (0.82, -1.22), (0.02, -1.22)],
        center=(0.0, 0.163, 0.0), segs=36,
    )
    b.lathe_z(
        "Ventral_Grav_Core", "glow_white",
        [(0.02, -1.47), (0.34, -1.45), (0.34, -1.36), (0.02, -1.36)],
        center=(0.0, 0.163, 0.0), segs=24,
    )
    # Twin ventral armored keel strakes flanking the grav-drive well (z min >= -1.530m)
    b.block("Ventral_Keel_Strake", "alien_escort_dark", (1.68, 0.10, -1.24), (0.34, 6.20, 0.42), bevel=0.11, mirror_x=True)

    b.export_stage({"category": "alien_uso"})


# Model key, builder, surface detail scale and reproducible bake seed.
RECIPES = {
    "Craft_BARRACUDA": (build_barracuda, 0.36, 0xAAA30004),
    "Craft_HAMMERHEAD": (build_hammerhead, 0.22, 0xAAA30003),
    "Craft_LEVIATHAN": (build_leviathan, 0.22, 0xAAA30001),
    "Craft_MANTA": (build_manta, 0.26, 0xAAA30002),
    "USO_ESCORT": (build_uso_escort, 0.28, 0xAAA20002),
    "USO_SURVEY_SHIP": (build_uso_survey_ship, 0.32, 0xAAA20001),
}
