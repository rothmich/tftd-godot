"""Editable Blender assemblies for the worker collection."""

import math

from aaa_forge import AAABench


def build_worker():
    b = AAABench("Worker", "Base Crew Diver-Technician")

    # =========================================================================
    # BODY NODE (pivot at origin: feet z=0, facing -Y in Blender / +Z in Godot)
    # =========================================================================
    b.set_node("Body", (0.0, 0.0, 0.0))

    # --- Heavy Magnetic Dive Boots & Legs (bilateral across X=0) ---
    for s in (-1, 1):
        cx = s * 0.102

        # Rattle CSG cleated heavy magnetic boot sole
        b.rattle("boot_cleat", "rubber_black", (cx, -0.025, 0.018), (0.118, 0.228, 0.036))

        # Sculpted reinforced boot upper, toe cap, instep & ankle cuff
        boot_rings = []
        for z, rx, ry, yc in [
            (0.022, 0.056, 0.110, -0.024),
            (0.052, 0.058, 0.114, -0.028),
            (0.088, 0.056, 0.095, -0.015),
            (0.125, 0.058, 0.068, -0.002),
            (0.175, 0.062, 0.068, 0.000),
            (0.205, 0.064, 0.070, 0.000),
        ]:
            ring = []
            for j in range(28):
                t = math.tau * j / 28
                # Flatten sole heel slightly, round toe forward (-Y)
                px = cx + rx * math.cos(t)
                py = yc + ry * math.sin(t)
                ring.append((px, py, z))
            boot_rings.append(ring)
        b.skin(f"Boot_Upper_{s}", "rubber_slate", boot_rings, sharp=48.0)

        # Armored toe bumper & heel stabilizer
        b.block(f"Boot_ToeCap_{s}", "armor_slate", (cx, -0.106, 0.058), (0.092, 0.064, 0.056), bevel=0.022)
        b.block(f"Boot_Heel_{s}", "armor_slate", (cx, 0.068, 0.068), (0.086, 0.044, 0.076), bevel=0.016)
        # Ankle lock strap + buckle
        b.lathe_z(
            f"Boot_Strap_{s}", "armor_slate",
            [(0.064, 0.168), (0.069, 0.174), (0.069, 0.194), (0.064, 0.200)],
            center=(cx, 0.0, 0.0), segs=28, scale_xy=(0.98, 1.08),
        )
        b.block(f"Boot_Clasp_{s}", "steel", (cx + s * 0.060, -0.015, 0.184), (0.022, 0.038, 0.028), bevel=0.006)

        # Anatomically shaped lower leg & thigh in tailored dive coverall
        leg_profile = [
            (0.060, 0.190, 1.00, 1.04, 0.000),
            (0.066, 0.270, 1.00, 1.08, 0.005),  # calf fullness toward +Y (back)
            (0.074, 0.365, 1.00, 1.12, 0.008),  # upper calf
            (0.072, 0.445, 0.98, 1.04, -0.002), # knee
            (0.077, 0.520, 1.00, 1.08, -0.004), # lower thigh
            (0.087, 0.650, 1.00, 1.10, -0.002), # mid thigh
            (0.095, 0.780, 1.02, 1.08, 0.000),  # upper thigh
            (0.098, 0.875, 1.02, 1.02, 0.000),  # hip join
        ]
        leg_rings = []
        for rad, z, sx, sy, yoff in leg_profile:
            ring = []
            for j in range(32):
                t = math.tau * j / 32
                # Subtle organic cloth crease ripple
                cre = 1.0 + 0.018 * math.sin(z * 32.0 + math.cos(t) * 2.0)
                ring.append((cx + rad * sx * cre * math.cos(t), yoff + rad * sy * cre * math.sin(t), z))
            leg_rings.append(ring)
        b.skin(f"Leg_{s}", "coverall_blue", leg_rings, sharp=58.0)

        # Articulated multi-piece knee armor & orange hi-vis band
        b.lathe_z(
            f"Knee_Band_{s}", "coverall_orange",
            [(0.074, 0.405), (0.080, 0.415), (0.080, 0.488), (0.074, 0.498)],
            center=(cx, -0.002, 0.0), segs=32, scale_xy=(1.02, 1.08),
        )
        b.block(f"Knee_Pad_{s}", "armor_slate", (cx, -0.078, 0.452), (0.096, 0.044, 0.114), bevel=0.018)
        b.block(f"Knee_Plate_{s}", "gunmetal", (cx, -0.098, 0.452), (0.068, 0.018, 0.074), bevel=0.007)
        b.lathe_y(
            f"Knee_Rivet_{s}", "steel",
            [(-0.106, 0.009), (-0.110, 0.007), (-0.106, 0.001)],
            center=(cx, 0.0, 0.452), segs=12,
        )

        # Thigh tactical cargo pocket & harness strap
        b.block(f"Thigh_Strap_{s}", "harness_web", (cx, 0.0, 0.675), (0.188, 0.204, 0.036), bevel=0.012)
        b.rattle("pouch_case", "armor_slate", (cx + s * 0.096, -0.008, 0.665), (0.046, 0.092, 0.135), rot=(0, 0, s * 90))

    # --- Sculpted Pelvis & Athletic Torso in Heavy Dive Coverall ---
    torso_stations = [
        # (z, rx, ry, y_center, chest_bulge)
        (0.755, 0.085, 0.072, 0.002, 0.000),  # rounded pelvis crotch base (blends seamlessly between thighs!)
        (0.815, 0.162, 0.112, 0.002, 0.000),  # lower hip transition
        (0.875, 0.184, 0.124, 0.000, 0.000),  # hips
        (0.955, 0.168, 0.116, -0.002, 0.000), # waist
        (1.060, 0.178, 0.122, -0.004, 0.004), # lower ribs
        (1.185, 0.198, 0.134, -0.006, 0.014), # chest/pecs
        (1.305, 0.214, 0.136, -0.004, 0.016), # upper chest / broad delts
        (1.395, 0.208, 0.122, 0.000, 0.006),  # clavicle / shoulder line
        (1.448, 0.138, 0.104, 0.004, 0.000),  # trapezius / collar base
        (1.475, 0.088, 0.084, 0.004, 0.000),  # neck seal seat
    ]
    torso_rings = []
    for z, rx, ry, yc, bulge in torso_stations:
        ring = []
        for j in range(44):
            t = math.tau * j / 44
            ct, st = math.cos(t), math.sin(t)
            # Squared-off athletic chest & back, slight sternum & spine contour
            sq = 1.0 + 0.04 * math.cos(4.0 * t)
            x = rx * sq * ct
            y = yc + ry * sq * st
            if st < 0:
                # Chest pectoral fullness (-Y is front)
                pec = bulge * math.exp(-((abs(ct) - 0.45) / 0.38) ** 2) * (-st)
                y -= pec
            else:
                # Subtle dorsal spine valley (+Y is back)
                y -= 0.008 * math.exp(-(ct / 0.18) ** 2) * st
            ring.append((x, y, z))
        torso_rings.append(ring)
    b.skin("Torso", "coverall_blue", torso_rings, sharp=58.0)

    # Dark reinforced upper yoke & front storm-flap zipper strip
    b.block("Zipper_Placket", "coverall_dark", (0.0, -0.130, 1.165), (0.046, 0.022, 0.430), bevel=0.008)
    b.block("Shoulder_Yoke", "coverall_dark", (0.0, 0.002, 1.402), (0.380, 0.210, 0.095), bevel=0.040)

    # High-visibility tactical chest band + sculpted orange armor plates (replaces old floating bar!)
    for s in (-1, 1):
        b.block(
            f"Chest_Plate_{s}", "coverall_orange",
            (s * 0.096, -0.132, 1.265), (0.118, 0.036, 0.118),
            bevel=0.012, rot=(6, s * -6, s * 10),
        )
        # Flat bevelled tactical BCD harness webbing straps hugging the chest & shoulders
        b.block(f"Harness_Front_{s}", "harness_web", (s * 0.095, -0.136, 1.155), (0.044, 0.016, 0.440), bevel=0.005, rot=(-2, s * -4, s * 6))
        b.block(f"Harness_Top_{s}", "harness_web", (s * 0.108, -0.010, 1.426), (0.046, 0.235, 0.018), bevel=0.005)
        b.block(f"Harness_Back_{s}", "harness_web", (s * 0.092, 0.132, 1.165), (0.044, 0.016, 0.420), bevel=0.005)
        # Brass harness D-ring on chest strap
        b.lathe_y(
            f"Chest_Ring_{s}", "brass",
            [(-0.146, 0.018), (-0.152, 0.018), (-0.152, 0.011), (-0.146, 0.011)],
            center=(s * 0.098, 0.0, 1.125), segs=16, loop=True,
        )

    # Central Chest Telemetry & Regulator Console (Rattle CSG dive_gauge + glowing display!)
    b.block("Chest_Rig_Base", "armor_slate", (0.0, -0.142, 1.230), (0.132, 0.044, 0.126), bevel=0.014)
    b.rattle("dive_gauge", "steel", (0.0, -0.165, 1.235), (0.096, 0.096, 0.036), rot=(90, 0, 0))
    b.lathe_y("Chest_Dial_Glow", "glow_cyan", [(-0.172, 0.030), (-0.176, 0.028), (-0.176, 0.002)], center=(0.0, 0.0, 1.235), segs=24)
    b.block("Chest_LED_L", "glow_lime", (-0.046, -0.163, 1.280), (0.016, 0.010, 0.008), bevel=0.003)
    b.block("Chest_LED_R", "glow_amber", (0.046, -0.163, 1.280), (0.016, 0.010, 0.008), bevel=0.003)

    # Heavy Utility Dive Belt + Rattle Tactical Buckle + Side Cases
    b.lathe_z(
        "Utility_Belt", "rubber_black",
        [(0.178, 0.895), (0.188, 0.903), (0.188, 0.968), (0.178, 0.976)],
        center=(0.0, -0.002, 0.0), segs=40, scale_xy=(1.02, 0.72),
    )
    b.rattle("buckle_tact", "steel", (0.0, -0.142, 0.935), (0.108, 0.068, 0.028), rot=(90, 0, 0))
    for s in (-1, 1):
        b.rattle("pouch_case", "armor_slate", (s * 0.168, -0.055, 0.925), (0.052, 0.088, 0.108), rot=(0, 0, s * 65))
        b.block(f"Belt_Weight_{s}", "gunmetal", (s * 0.125, 0.105, 0.935), (0.064, 0.038, 0.072), bevel=0.010)

    # Heavy Pressure Neck Collar Seal Ring
    b.lathe_z(
        "Collar_Seal", "steel",
        [(0.084, 1.448), (0.108, 1.454), (0.112, 1.472), (0.105, 1.490), (0.082, 1.494)],
        center=(0.0, 0.004, 0.0), segs=36, scale_xy=(1.04, 1.02),
    )
    for i in range(8):
        ang = i * math.tau / 8.0
        b.block(
            f"Collar_Lug_{i}", "brass",
            (0.108 * math.cos(ang), 0.004 + 0.104 * math.sin(ang), 1.474),
            (0.016, 0.016, 0.018), bevel=0.004,
        )

    # --- Twin Deep-Sea Rebreather / Scuba Life-Support Pack (+Y is back, keep <= +0.238) ---
    b.block("Pack_Frame", "armor_slate", (0.0, 0.148, 1.180), (0.242, 0.068, 0.340), bevel=0.020)
    b.rattle("hull_vent_louvre", "gunmetal", (0.0, 0.190, 1.075), (0.135, 0.065, 0.022), rot=(90, 0, 0))
    b.block("Pack_Status_Bar", "glow_lime", (0.0, 0.194, 1.165), (0.068, 0.012, 0.014), bevel=0.004)
    for s in (-1, 1):
        tx = s * 0.072
        ty = 0.184
        # High-pressure yellow dive cylinder
        b.lathe_z(
            f"Scuba_Tank_{s}", "tank_yellow",
            [
                (0.010, 0.995), (0.044, 1.005), (0.052, 1.028),
                (0.052, 1.295), (0.046, 1.330), (0.028, 1.352), (0.018, 1.365),
            ],
            center=(tx, ty, 0.0), segs=32,
        )
        # Black protective tank boot & stainless retention bands
        b.lathe_z(
            f"Tank_Boot_{s}", "rubber_black",
            [(0.046, 0.990), (0.056, 1.002), (0.056, 1.062), (0.051, 1.066)],
            center=(tx, ty, 0.0), segs=28,
        )
        for bz in (1.105, 1.255):
            b.lathe_z(
                f"Tank_Band_{s}_{int(bz*100)}", "steel",
                [(0.051, bz - 0.012), (0.056, bz - 0.010), (0.056, bz + 0.010), (0.051, bz + 0.012)],
                center=(tx, ty, 0.0), segs=28,
            )
        # Rattle CSG twin-wheel scuba valve atop each cylinder
        b.rattle("scuba_valve", "chrome", (tx, ty, 1.388), (0.068, 0.042, 0.052))
        # Corrugated breathing hose sweeping over shoulder to chest regulator
        b.tube(
            f"Air_Hose_{s}", "rubber_black",
            [
                (tx, ty - 0.010, 1.392),
                (s * 0.095, 0.145, 1.442),
                (s * 0.122, 0.050, 1.456),
                (s * 0.124, -0.065, 1.432),
                (s * 0.105, -0.142, 1.345),
                (s * 0.058, -0.156, 1.255),
            ],
            radius=0.0145, segs=14,
        )
    # Cross manifold bar connecting the two tank valves
    b.capsule("Valve_Crossbar", "brass", (-0.072, 0.184, 1.390), (0.072, 0.184, 1.390), 0.012, 0.012, segs=16)

    # =========================================================================
    # HEAD NODE (pivot at (0, 0, 1.50) in Blender -> [0, 1.50, 0] in glTF)
    # =========================================================================
    b.set_node("Head", (0.0, 0.0, 1.50))

    # Sculpted human neck
    b.lathe_z(
        "Neck", "skin_warm",
        [(0.062, 1.472), (0.056, 1.515), (0.054, 1.555), (0.058, 1.580)],
        center=(0.0, 0.005, 0.0), segs=28, scale_xy=(0.96, 1.04),
    )

    # Anatomically sculpted human head (chin, jaw, cheeks, brow ridge, eye sockets, nose, lips!)
    def head_deform(px, py, pz, ux, uy, uz):
        # Facing -Y (uy < 0 is front of face)
        front = max(0.0, -uy)
        # Taper lower jaw & chin cleanly
        if uz < -0.15:
            taper = 1.0 - 0.24 * ((-uz - 0.15) / 0.85) ** 1.3
            px *= taper
            # Subtle chin prominence
            if front > 0.5 and uz < -0.45:
                py -= 0.012 * ((front - 0.5) * 2.0) * math.exp(-((uz + 0.72) / 0.22) ** 2) * math.exp(-(ux / 0.35) ** 2)
        # Cheekbone fullness
        if front > 0.3:
            cheek = math.exp(-((abs(ux) - 0.48) / 0.26) ** 2) * math.exp(-((uz + 0.08) / 0.24) ** 2)
            py -= 0.008 * cheek * front
            px += math.copysign(0.005 * cheek, ux)
        # Brow ridge
        brow = math.exp(-((uz - 0.24) / 0.12) ** 2) * math.exp(-(ux / 0.55) ** 2) * front
        py -= 0.010 * brow
        # Recessed eye sockets
        eye_l = math.exp(-((abs(ux) - 0.29) / 0.14) ** 2) * math.exp(-((uz - 0.08) / 0.12) ** 2) * front
        py += 0.011 * eye_l
        # Sculpted nose bridge & tip
        nose_ridge = math.exp(-(ux / 0.11) ** 2) * math.exp(-((uz + 0.06) / 0.20) ** 2) * front
        nose_tip = math.exp(-(ux / 0.12) ** 2) * math.exp(-((uz + 0.20) / 0.10) ** 2) * front
        py -= 0.015 * nose_ridge + 0.011 * nose_tip
        # Lips contour
        mouth = math.exp(-(ux / 0.23) ** 2) * math.exp(-((uz + 0.42) / 0.075) ** 2) * front
        py -= 0.007 * mouth
        return px, py, pz

    b.sphere_sculpt(
        "Head_Sculpt", "skin_warm",
        center=(0.0, -0.002, 1.622), radii=(0.086, 0.102, 0.114),
        deform_fn=head_deform, segs=48, rings_v=32,
    )

    # Sculpted eyes, eyebrows, lips & side hair tuft
    for s in (-1, 1):
        b.sphere_sculpt(f"Eye_Sclera_{s}", "eye_white", (s * 0.030, -0.089, 1.630), (0.014, 0.011, 0.011), segs=20, rings_v=12)
        b.sphere_sculpt(f"Eye_Iris_{s}", "eye_iris", (s * 0.030, -0.097, 1.630), (0.0075, 0.006, 0.0075), segs=16, rings_v=10)
        b.block(f"Eyebrow_{s}", "hair_brown", (s * 0.031, -0.096, 1.648), (0.032, 0.012, 0.008), bevel=0.003, rot=(0, s * -6, s * -10))
    b.sphere_sculpt("Lips", "skin_lip", (0.0, -0.095, 1.576), (0.024, 0.011, 0.008), segs=20, rings_v=10)
    b.sphere_sculpt("Hair_Back", "hair_brown", (0.0, 0.018, 1.638), (0.088, 0.094, 0.096), segs=28, rings_v=18)

    # Sleek Deep-Sea Technician Hard-Hat / Comms Helmet (real double-walled watertight open-face shell!)
    n_seg = 48
    helmet_rings = []
    # Trace outer dome down to sculpted rim (high over forehead, sweeping down over ears/nape), then inner wall back up
    def _rim_z(th: float) -> float:
        # th = -pi/2 is front (-Y face opening), th = +pi/2 is back (+Y nape)
        frontness = max(0.0, -math.sin(th))
        return 1.568 + 0.098 * (frontness ** 1.45)

    # Outer shell stations (phi from crown to rim)
    outer_phis = [0.06, 0.22, 0.42, 0.65, 0.88, 1.00]
    inner_phis = [1.00, 0.85, 0.58, 0.30, 0.08]
    for frac in outer_phis:
        ring = []
        for j in range(n_seg):
            th = math.tau * j / n_seg
            rz_rim = _rim_z(th)
            z = 1.758 * (1.0 - frac) + rz_rim * frac
            # Smooth elliptical dome cross-section
            h_norm = max(0.0, min(1.0, (1.758 - z) / 0.195))
            r_dome = math.sqrt(max(0.008, 1.0 - (1.0 - h_norm) ** 2.1))
            spine = 0.012 * math.exp(-(math.cos(th) / 0.24) ** 2) * (1.0 - frac * 0.6)
            rx = 0.108 * r_dome
            ry = 0.120 * r_dome
            ring.append((rx * math.cos(th), 0.008 + ry * math.sin(th), z + spine))
        helmet_rings.append(ring)
    for frac in inner_phis:
        ring = []
        for j in range(n_seg):
            th = math.tau * j / n_seg
            rz_rim = _rim_z(th) + 0.004
            z = 1.744 * (1.0 - frac) + rz_rim * frac
            h_norm = max(0.0, min(1.0, (1.744 - z) / 0.190))
            r_dome = math.sqrt(max(0.008, 1.0 - (1.0 - h_norm) ** 2.1))
            rx = 0.095 * r_dome
            ry = 0.107 * r_dome
            ring.append((rx * math.cos(th), 0.008 + ry * math.sin(th), z))
        helmet_rings.append(ring)
    b.skin("Helmet_Shell", "helmet_orange", helmet_rings, sharp=42.0)
    # Armored dark brow visor mount & dorsal crest rail
    b.block("Helmet_Crest", "armor_slate", (0.0, 0.012, 1.756), (0.044, 0.165, 0.024), bevel=0.008)
    b.block("Helmet_Brow", "armor_slate", (0.0, -0.102, 1.674), (0.145, 0.048, 0.026), bevel=0.009)
    # Forehead LED work-lamp housing + glowing lens
    b.block("Headlamp_Body", "gunmetal", (0.0, -0.122, 1.702), (0.056, 0.036, 0.030), bevel=0.008)
    b.lathe_y("Headlamp_Lens", "glow_white", [(-0.136, 0.012), (-0.142, 0.011), (-0.142, 0.001)], center=(0.0, 0.0, 1.702), segs=20)
    b.block("Helmet_Rear_Beacon", "glow_amber", (0.0, 0.124, 1.685), (0.042, 0.018, 0.014), bevel=0.004)

    # Twin Rattle CSG Comms Headset Earcups + Articulated Boom Mic + Comms Antenna
    for s in (-1, 1):
        b.rattle("headset_earcup", "armor_slate", (s * 0.106, 0.002, 1.618), (0.072, 0.072, 0.034), rot=(0, s * 90, 0))
        b.lathe_z(
            f"Visor_Pivot_{s}", "steel",
            [(0.016, -0.008), (0.018, 0.0), (0.016, 0.008)],
            center=(s * 0.112, -0.024, 1.648), segs=16, rot=(0, 90, 0),
        )
    # Boom microphone curving from left earcup to cheek
    b.tube(
        "Boom_Mic", "gunmetal",
        [(-0.106, -0.012, 1.602), (-0.102, -0.068, 1.584), (-0.074, -0.106, 1.578), (-0.042, -0.114, 1.577)],
        radius=0.0048, segs=10,
    )
    b.sphere_sculpt("Mic_Tip", "rubber_black", (-0.038, -0.114, 1.577), (0.010, 0.008, 0.008), segs=14, rings_v=10)
    # Short tactical comms whip antenna on right helmet side
    b.capsule("Helmet_Antenna", "steel", (0.104, 0.022, 1.650), (0.118, 0.032, 1.768), 0.005, 0.0025, segs=12)

    # Curved Wraparound Translucent Tactical HUD Visor (replaces old flat cyan box!)
    visor_rings = []
    for zv, rv in [(1.604, 0.117), (1.622, 0.121), (1.642, 0.122), (1.662, 0.118), (1.672, 0.112)]:
        ring = []
        # Outer arc + inner thickness return to form a clean watertight curved glass shield
        n_arc = 22
        angles = [math.radians(-165 + 150 * j / (n_arc - 1)) for j in range(n_arc)]
        for ang in angles:
            ring.append((rv * math.cos(ang), rv * math.sin(ang) - 0.004, zv))
        for ang in reversed(angles):
            ri = rv - 0.006
            ring.append((ri * math.cos(ang), ri * math.sin(ang) - 0.004, zv))
        visor_rings.append(ring)
    b.skin("HUD_Visor", "visor_aqua", visor_rings, sharp=26.0)

    # =========================================================================
    # ARM_L & ARM_R NODES (pivots at (+0.26, 0, 1.38) and (-0.26, 0, 1.38))
    # =========================================================================
    for s, node_name in ((1, "Arm_L"), (-1, "Arm_R")):
        sx = s * 0.255
        b.set_node(node_name, (s * 0.26, 0.0, 1.38))

        # Sculpted layered shoulder pauldron cap centered on the shoulder pivot
        b.sphere_sculpt(
            f"Shoulder_Cap_{node_name}", "coverall_blue",
            center=(sx - s * 0.012, 0.0, 1.372), radii=(0.074, 0.072, 0.072), segs=32, rings_v=20,
        )
        b.block(
            f"Shoulder_Pad_{node_name}", "armor_slate",
            (sx + s * 0.022, 0.0, 1.385), (0.044, 0.116, 0.104),
            bevel=0.018, rot=(0, s * -16, 0),
        )
        b.block(
            f"Shoulder_Stripe_{node_name}", "coverall_orange",
            (sx + s * 0.042, 0.0, 1.388), (0.012, 0.074, 0.026),
            bevel=0.004, rot=(0, s * -16, 0),
        )

        # Anatomically tapered upper arm & elbow
        b.capsule(
            f"Upper_Arm_{node_name}", "coverall_blue",
            (sx, 0.0, 1.360), (sx + s * 0.018, 0.004, 1.095),
            r0=0.062, r1=0.054, segs=28, oval=(1.0, 1.06),
        )
        # Sculpted armored elbow guard
        b.sphere_sculpt(
            f"Elbow_Guard_{node_name}", "armor_slate",
            (sx + s * 0.020, 0.020, 1.090), (0.048, 0.046, 0.056), segs=24, rings_v=14,
        )

        # High-visibility orange forearm gauntlet with protective dark wrist collar
        b.capsule(
            f"Forearm_{node_name}", "coverall_orange",
            (sx + s * 0.018, 0.002, 1.090), (sx + s * 0.028, -0.036, 0.850),
            r0=0.053, r1=0.044, segs=28, oval=(1.02, 1.0),
        )
        b.lathe_z(
            f"Wrist_Seal_{node_name}", "rubber_black",
            [(0.042, 0.822), (0.049, 0.828), (0.049, 0.858), (0.043, 0.864)],
            center=(sx + s * 0.028, -0.038, 0.0), segs=24,
        )

        # Left arm tactical dive-computer / sonar wrist display!
        if node_name == "Arm_L":
            b.block("Wrist_Comp_Case", "armor_slate", (sx + 0.058, -0.032, 0.905), (0.028, 0.056, 0.088), bevel=0.008, rot=(8, 0, -10))
            b.block("Wrist_Comp_Screen", "glow_cyan", (sx + 0.071, -0.034, 0.905), (0.008, 0.040, 0.064), bevel=0.002, rot=(8, 0, -10))
        else:
            # Right forearm pressure-cut tool sheath
            b.block("Forearm_Sensor", "gunmetal", (sx - 0.052, -0.026, 0.925), (0.022, 0.044, 0.072), bevel=0.007, rot=(8, 0, 10))

        # Sculpted Articulated Dive Glove (palm + knuckle armor + thumb + 4 curved fingers!)
        hx = sx + s * 0.030
        hy = -0.042
        hz = 0.790
        b.block(f"Palm_{node_name}", "rubber_black", (hx, hy, hz), (0.034, 0.072, 0.076), bevel=0.013)
        b.block(f"Knuckle_Armor_{node_name}", "armor_slate", (hx + s * 0.015, hy - 0.004, hz - 0.012), (0.014, 0.062, 0.028), bevel=0.005)
        # Opposable thumb (forward -Y and slightly inward)
        b.capsule(
            f"Thumb_{node_name}", "rubber_slate",
            (hx - s * 0.006, hy - 0.032, hz + 0.008),
            (hx - s * 0.024, hy - 0.048, hz - 0.038),
            r0=0.012, r1=0.0095, segs=14,
        )
        # Four individually articulated gently curled fingers!
        for fi, (fy_off, flen) in enumerate([(-0.024, 0.066), (-0.008, 0.072), (0.008, 0.068), (0.023, 0.056)]):
            b.capsule(
                f"Finger_{fi}_{node_name}", "rubber_slate",
                (hx + s * 0.004, hy + fy_off, hz - 0.030),
                (hx - s * 0.012, hy + fy_off - 0.004, hz - 0.030 - flen),
                r0=0.0092, r1=0.0072, segs=12,
            )

    b.export_stage({"category": "base_crew"})


# Model key, builder, surface detail scale and reproducible bake seed.
RECIPES = {
    "Worker": (build_worker, 2.2, 0xAAA10001),
}
