"""Editable Blender assemblies for the harbour collection."""

import math

from aaa_forge import AAABench


def build_pipes_12():
    """Replace blocky industrial pipe-station box with AAA underwater high-pressure pump & manifold unit."""
    b = AAABench("PIPES_12", "Underwater High-Pressure Pump & Manifold Station")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    # Bounds: x:[0..2.18], z_up:[0.02..2.44], y_blender:[-2.0..0.0]
    cx, cy = 1.05, -1.00

    # Heavy cast-steel skid base with anchor pads
    b.block("Skid_Base", "gunmetal", (cx, cy, 0.14), (1.96, 1.88, 0.24), bevel=0.05)
    b.block("Hazard_Trim", "hazard_gold", (cx, cy - 0.90, 0.14), (1.84, 0.08, 0.14), bevel=0.02)

    # Heavy curved-top armored turbine-pump housing (classic PIPES_12 silhouette!)
    b.block("Pump_Lower", "hull_plate", (cx, cy, 0.96), (1.76, 1.66, 1.44), bevel=0.10)
    b.lathe_y(
        "Pump_Top_Barrel", "hull_deck",
        [(cy - 0.80, 0.82), (cy - 0.74, 0.86), (cy + 0.74, 0.86), (cy + 0.80, 0.82)],
        center=(cx, 0.0, 1.56), segs=36,
    )
    # Signature industrial brass/ochre armored ribbed cowling bands wrapping the upper barrel
    for by in (-0.54, 0.0, 0.54):
        b.lathe_y(
            f"Cowl_Band_{by:.2f}", "brass",
            [(cy + by - 0.09, 0.89), (cy + by + 0.09, 0.89), (cy + by + 0.09, 0.80), (cy + by - 0.09, 0.80)],
            center=(cx, 0.0, 1.56), segs=36, loop=True,
        )

    # Front recessed control bay with Rattle hex grate, gauges, valve wheels & glowing pressure display!
    b.block("Front_Bay_Frame", "armor_slate", (cx, cy - 0.86, 1.04), (1.38, 0.18, 1.04), bevel=0.05)
    b.rattle("hex_grate", "gunmetal", (cx, cy - 0.93, 0.74), (1.16, 0.44, 0.08), rot=(90, 0, 0))
    b.block("Status_Screen", "glow_cyan", (cx - 0.34, cy - 0.94, 1.24), (0.48, 0.05, 0.32), bevel=0.015)
    b.rattle("dive_gauge", "steel", (cx + 0.24, cy - 0.94, 1.28), (0.24, 0.24, 0.08), rot=(90, 0, 0))
    b.rattle("dive_gauge", "brass", (cx + 0.50, cy - 0.94, 1.28), (0.18, 0.18, 0.07), rot=(90, 0, 0))
    b.rattle("scuba_valve", "hazard_red", (cx + 0.36, cy - 0.96, 1.02), (0.36, 0.22, 0.26), rot=(90, 0, 0))

    # Side heavy twin high-pressure flanged copper & titanium feeder pipes + Rattle vents
    for s in (-1, 1):
        b.rattle("hull_vent_louvre", "gunmetal", (cx + s * 0.91, cy, 0.82), (1.12, 0.56, 0.10), rot=(0, 90, 0))
        b.tube(
            f"Main_Pipe_{s}", "copper",
            [(cx + s * 0.92, cy - 0.65, 0.28), (cx + s * 1.02, cy - 0.65, 1.32), (cx + s * 1.02, cy + 0.55, 1.32), (cx + s * 0.92, cy + 0.55, 0.28)],
            radius=0.092, segs=18,
        )
    # Side flanged manifold port extending to x=2.14m matching original footprint
    b.rattle("bolt_ring", "steel", (2.06, cy, 1.28), (0.58, 0.58, 0.18), rot=(0, 90, 0))
    b.block("Beacon_Top", "glow_amber", (cx, cy - 0.58, 2.38), (0.18, 0.18, 0.10), bevel=0.04)

    b.export_stage({"category": "hero_scenery"})


def build_pipes_33():
    """Replace 760-tri flat industrial stairs with AAA bolted marine grating stairs & double safety rails."""
    b = AAABench("PIPES_33", "Marine Industrial Grating Staircase")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    # Bounds: x:[0.013..1.987], z_up:[1.14..3.198], y_blender:[-2.038..0.038]
    # Stair rises along -Y (glTF +Z) or +X; keep exact footprint [0.02..1.98] x [-2.02..0.02] x [1.14..3.18]
    n_steps = 8
    # Twin heavy bolted steel channel stringers
    for s in (-1, 1):
        sx = 1.00 + s * 0.84
        b.tube(f"Stringer_{s}", "hull_plate", [(sx, -0.06, 1.22), (sx, -1.94, 2.34)], radius=0.075, segs=12)
        # Double tubular safety handrails + 4 vertical stanchion posts
        b.tube(f"Rail_Top_{s}", "steel", [(sx, -0.04, 2.12), (sx, -1.96, 3.14)], radius=0.030, segs=12)
        b.tube(f"Rail_Mid_{s}", "steel", [(sx, -0.04, 1.68), (sx, -1.96, 2.72)], radius=0.022, segs=12)
        for p in range(4):
            u = p / 3.0
            py = -0.08 - 1.84 * u
            pz0 = 1.22 + 1.12 * u
            b.capsule(f"Post_{s}_{p}", "gunmetal", (sx, py, pz0 - 0.04), (sx, py, pz0 + 0.88), 0.028, 0.026, segs=12)
            b.block(f"Post_Foot_{s}_{p}", "steel", (sx, py, pz0), (0.09, 0.09, 0.06), bevel=0.015)

    # 8 heavy non-slip marine steel stair treads with hazard-yellow safety nosing strips & under-risers!
    for i in range(n_steps):
        u = (i + 0.5) / n_steps
        ty = -0.10 - 1.80 * u
        tz = 1.20 + 1.12 * u
        b.block(f"Tread_{i}", "armor_slate", (1.00, ty, tz), (1.64, 0.24, 0.055), bevel=0.012)
        b.block(f"Nosing_{i}", "hazard_gold", (1.00, ty + 0.11, tz + 0.018), (1.60, 0.036, 0.024), bevel=0.006)
        b.block(f"Bracket_L_{i}", "gunmetal", (0.20, ty, tz - 0.04), (0.06, 0.20, 0.07), bevel=0.01)
        b.block(f"Bracket_R_{i}", "gunmetal", (1.80, ty, tz - 0.04), (0.06, 0.20, 0.07), bevel=0.01)

    b.export_stage({"category": "hero_scenery"})


def build_port01_34():
    """Harbour Gantry Crane Operator Cab (replaces 1,216-tri stock cab with detailed AAA glass cab)."""
    b = AAABench("PORT01_34", "Harbour Gantry Crane Operator Cab")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    # Bounds: x:[0.024..1.984], z_up:[0..2.412], y_blender:[-1.984..-0.024]
    cx, cy = 1.00, -1.00

    # Heavy bolted steel floor deck chassis & warning skirt
    b.block("Cab_Base", "gunmetal", (cx, cy, 0.14), (1.92, 1.92, 0.28), bevel=0.05)
    b.block("Cab_Hazard_Front", "hazard_gold", (cx, cy - 0.94, 0.14), (1.84, 0.06, 0.14), bevel=0.015)
    # Lower armored yellow/teal cab waist wall
    b.block("Cab_Waist", "hazard_gold", (cx, cy, 0.68), (1.86, 1.86, 0.84), bevel=0.08)
    b.rattle("hull_vent_louvre", "gunmetal", (cx, cy + 0.94, 0.68), (1.12, 0.48, 0.08), rot=(90, 0, 0))
    b.rattle("hull_vent_louvre", "gunmetal", (cx + 0.94, cy, 0.64), (1.02, 0.44, 0.08), rot=(0, 90, 0))

    # Four armored steel corner window mullions supporting the cantilevered cab roof
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.block(f"Mullion_{sx}_{sy}", "armor_slate", (cx + sx * 0.84, cy + sy * 0.84, 1.62), (0.16, 0.16, 1.12), bevel=0.03)
    # Translucent panoramic tinted crane cab windows on all 4 faces
    b.block("Glass_Front", "visor_aqua", (cx, cy - 0.88, 1.60), (1.52, 0.05, 0.96), bevel=0.01)
    b.block("Glass_Rear", "visor_aqua", (cx, cy + 0.88, 1.60), (1.52, 0.05, 0.96), bevel=0.01)
    b.block("Glass_L", "visor_aqua", (cx - 0.88, cy, 1.60), (0.05, 1.52, 0.96), bevel=0.01)
    b.block("Glass_R", "visor_aqua", (cx + 0.88, cy, 1.60), (0.05, 1.52, 0.96), bevel=0.01)

    # Detailed interior visible through glass: operator seat, twin joysticks & glowing crane telemetry!
    b.block("Seat_Base", "gunmetal", (cx, cy + 0.22, 0.62), (0.56, 0.56, 0.64), bevel=0.06)
    b.block("Seat_Back", "rubber_slate", (cx, cy + 0.44, 1.24), (0.56, 0.14, 0.68), bevel=0.05)
    b.block("Control_Console", "armor_slate", (cx, cy - 0.54, 1.14), (1.28, 0.34, 0.28), bevel=0.05)
    b.block("Crane_Display", "glow_cyan", (cx, cy - 0.52, 1.28), (0.48, 0.18, 0.04), bevel=0.01, rot=(25, 0, 0))
    for s in (-1, 1):
        b.capsule(f"Joystick_{s}", "rubber_black", (cx + s * 0.42, cy - 0.44, 1.24), (cx + s * 0.42, cy - 0.36, 1.46), 0.022, 0.028, segs=12)

    # Heavy overhanging roof canopy with AC unit, Rattle hex grate, floodlights & amber warning strobe!
    b.block("Cab_Roof", "hull_plate", (cx, cy, 2.22), (1.94, 1.94, 0.18), bevel=0.05)
    b.block("Roof_AC", "armor_slate", (cx, cy + 0.28, 2.34), (1.02, 0.78, 0.14), bevel=0.04)
    b.rattle("hex_grate", "gunmetal", (cx, cy + 0.28, 2.40), (0.76, 0.54, 0.04))
    b.sphere_sculpt("Warning_Strobe", "glow_amber", (cx, cy - 0.64, 2.36), (0.11, 0.11, 0.09), segs=20, rings_v=10)
    for s in (-1, 1):
        b.block(f"Work_Light_{s}", "glow_white", (cx + s * 0.64, cy - 0.96, 2.22), (0.24, 0.06, 0.12), bevel=0.02)

    b.export_stage({"category": "harbour_props"})


def build_port02_46():
    """X-COM Pressurized Deep-Sea Freight Container (with ISO corner locks, ribs & Rattle pressure hatch)."""
    b = AAABench("PORT02_46", "X-COM Pressurized Cargo Container")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    # Bounds: x:[0.02..1.984], z_up:[0..1.74], y_blender:[-1.984..-0.02]
    cx, cy = 1.00, -1.00

    # Armored steel exoskeleton frame with 8 ISO corner casting twist-locks
    b.block("Container_Core", "hull_teal", (cx, cy, 0.87), (1.84, 1.84, 1.56), bevel=0.06)
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz, zc in ((0, 0.12), (1, 1.62)):
                b.block(f"ISO_Lock_{sx}_{sy}_{sz}", "steel", (cx + sx * 0.88, cy + sy * 0.88, zc), (0.20, 0.20, 0.22), bevel=0.03)
            b.block(f"Corner_Post_{sx}_{sy}", "hull_liner", (cx + sx * 0.88, cy + sy * 0.88, 0.87), (0.16, 0.16, 1.48), bevel=0.03)
    # Corrugated armored side ribs along left/right/rear walls
    for i in range(6):
        off = -0.62 + i * 0.25
        for s in (-1, 1):
            b.block(f"Side_Rib_{s}_{i}", "hull_deck", (cx + s * 0.93, cy + off, 0.87), (0.08, 0.11, 1.38), bevel=0.02)
        b.block(f"Rear_Rib_{i}", "hull_deck", (cx + off, cy + 0.93, 0.87), (0.11, 0.08, 1.38), bevel=0.02)

    # Front watertight pressure bulkhead hatch (Rattle dock_collar) + hazard bars + telemetry panel
    b.rattle("dock_collar", "steel", (cx, cy - 0.93, 0.88), (1.02, 1.02, 0.14), rot=(90, 0, 0))
    b.block("Hazard_Stripe_Top", "hazard_gold", (cx, cy - 0.93, 1.54), (1.46, 0.06, 0.10), bevel=0.015)
    b.block("Hazard_Stripe_Bot", "hazard_gold", (cx, cy - 0.93, 0.22), (1.46, 0.06, 0.10), bevel=0.015)
    b.block("Status_Panel", "glow_lime", (cx + 0.68, cy - 0.94, 1.24), (0.16, 0.04, 0.10), bevel=0.01)
    # Roof tie-down bars & top inspection grate
    b.rattle("hex_grate", "gunmetal", (cx, cy, 1.68), (1.14, 1.14, 0.10))

    b.export_stage({"category": "harbour_props"})


def build_port02_77():
    """Harbour Industrial Oil & Chemical Drum Pallet (3 ribbed drums + manifold pump + Rattle caps)."""
    b = AAABench("PORT02_77", "Industrial Oil & Chemical Drum Cluster")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    # Bounds: x:[0.03..1.94], z_up:[0..1.46], y_blender:[-1.65..-0.03]
    cx, cy = 0.98, -0.84

    # Heavy bolted steel spill-containment pallet
    b.block("Pallet_Deck", "gunmetal", (cx, cy, 0.08), (1.84, 1.54, 0.16), bevel=0.03)
    b.block("Pallet_Rim", "hazard_gold", (cx, cy - 0.74, 0.10), (1.76, 0.06, 0.10), bevel=0.015)

    # Three high-detail ribbed 200L industrial steel chemical drums (two upright, one taller pressurized canister)
    drums = [
        (cx - 0.44, cy - 0.24, 0.34, 1.18, "hazard_red", "hazard_gold"),
        (cx + 0.44, cy - 0.24, 0.34, 1.18, "hull_teal", "hazard_gold"),
        (cx + 0.00, cy + 0.32, 0.36, 1.32, "armor_slate", "coverall_orange"),
    ]
    for idx, (dx, dy, r, h, body_p, band_p) in enumerate(drums):
        z0 = 0.16
        b.lathe_z(
            f"Drum_{idx}", body_p,
            [
                (r * 0.94, z0), (r, z0 + 0.04), (r, z0 + h * 0.30),
                (r * 1.045, z0 + h * 0.33), (r, z0 + h * 0.36),
                (r, z0 + h * 0.64), (r * 1.045, z0 + h * 0.67), (r, z0 + h * 0.70),
                (r, z0 + h - 0.04), (r * 0.95, z0 + h), (r * 0.86, z0 + h - 0.03), (r * 0.86, z0),
            ],
            center=(dx, dy, 0.0), segs=36,
        )
        # Center painted identification band
        b.lathe_z(
            f"Drum_Band_{idx}", band_p,
            [(r * 1.01, z0 + h * 0.38), (r * 1.02, z0 + h * 0.62), (r * 0.99, z0 + h * 0.62), (r * 0.99, z0 + h * 0.38)],
            center=(dx, dy, 0.0), segs=36, loop=True,
        )
        # Top Rattle bolted bung flange & brass valve cap
        b.rattle("bolt_ring", "steel", (dx, dy, z0 + h + 0.01), (r * 1.28, r * 1.28, 0.05))
        b.rattle("dive_gauge", "brass", (dx + 0.12, dy - 0.08, z0 + h + 0.04), (0.14, 0.14, 0.06))

    # Copper transfer siphon hose & hand valve linking the rear pressurized drum to front drums
    b.rattle("scuba_valve", "brass", (cx, cy + 0.32, 1.48), (0.28, 0.16, 0.20))
    b.tube("Transfer_Hose", "copper", [(cx, cy + 0.32, 1.44), (cx - 0.22, cy + 0.05, 1.46), (cx - 0.44, cy - 0.24, 1.36)], radius=0.028, segs=12)

    b.export_stage({"category": "harbour_props"})


def build_port01_37():
    """Heavy Industrial Gantry Crane Sheave Block & Forged Steel Hook (h=2.88m)."""
    b = AAABench("PORT01_37", "Harbour Gantry Crane Pulley Block & Forged Hook")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    # Bounds: x:[1.283..2.117], z_up:[-0.02..2.886], y_blender:[-2.117..-1.283]
    cx, cy = 1.70, -1.70

    # Twin braided steel hoist cables descending from overhead trolley (z = 1.65..2.86m)
    for s in (-1, 1):
        b.capsule(f"Cable_{s}", "steel", (cx + s * 0.14, cy, 1.56), (cx + s * 0.14, cy, 2.86), 0.036, 0.036, segs=16)

    # Heavy yellow/black hazard cheek-plate pulley sheave block (z = 0.96..1.72m)
    b.block("Sheave_Body", "hazard_gold", (cx, cy, 1.34), (0.64, 0.42, 0.72), bevel=0.09)
    b.block("Sheave_Bumper_L", "gunmetal", (cx - 0.32, cy, 1.34), (0.08, 0.36, 0.54), bevel=0.02)
    b.block("Sheave_Bumper_R", "gunmetal", (cx + 0.32, cy, 1.34), (0.08, 0.36, 0.54), bevel=0.02)
    # Recessed internal steel sheave pulley wheel + Rattle bolted axle hub!
    b.rattle("bolt_ring", "steel", (cx, cy - 0.22, 1.34), (0.38, 0.38, 0.08), rot=(90, 0, 0))
    b.rattle("bolt_ring", "steel", (cx, cy + 0.22, 1.34), (0.38, 0.38, 0.08), rot=(-90, 0, 0))
    b.block("Swivel_Collar", "gunmetal", (cx, cy, 0.88), (0.28, 0.28, 0.22), bevel=0.05)

    # Massive forged steel crane J-hook curving smoothly down to z=0.02m with safety latch!
    hook_pts = [
        (cx, cy, 0.84), (cx, cy, 0.62), (cx - 0.14, cy, 0.44),
        (cx - 0.26, cy, 0.24), (cx - 0.16, cy, 0.08), (cx + 0.06, cy, 0.06),
        (cx + 0.24, cy, 0.18), (cx + 0.28, cy, 0.38), (cx + 0.20, cy, 0.52),
    ]
    hook_rads = [0.095, 0.085, 0.092, 0.102, 0.110, 0.105, 0.088, 0.066, 0.042]
    b.tube("Forged_Hook", "steel", hook_pts, radius=hook_rads, segs=20)
    # Spring-loaded safety keeper latch closing the hook throat
    b.capsule("Safety_Latch", "hazard_red", (cx - 0.14, cy, 0.52), (cx + 0.18, cy, 0.46), 0.022, 0.018, segs=12)

    b.export_stage({"category": "harbour_props"})


def build_port02_64():
    """Harbour Operations Ergonomic Swivel Chair (replaces 3,556-tri stock chair with AAA sculpted chair)."""
    b = AAABench("PORT02_64", "Harbour Operations Ergonomic Swivel Chair")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    # Bounds: x:[0.62..1.74], z_up:[0.02..1.87], y_blender:[-1.76..-0.68]
    cx, cy = 1.18, -1.22

    # 5-star heavy cast-steel rolling base with twin-wheel casters
    b.lathe_z("Gas_Lift", "chrome", [(0.055, 0.14), (0.055, 0.48), (0.042, 0.50), (0.042, 0.66)], center=(cx, cy, 0.0), segs=24)
    for k in range(5):
        ang = k * math.tau / 5.0
        b.capsule(f"Star_Leg_{k}", "gunmetal", (cx, cy, 0.18), (cx + 0.44 * math.cos(ang), cy + 0.44 * math.sin(ang), 0.10), 0.036, 0.026, segs=12)
        b.lathe_y(f"Caster_{k}", "rubber_black", [(-0.032, 0.045), (0.032, 0.045)], center=(cx + 0.44 * math.cos(ang), cy + 0.44 * math.sin(ang), 0.065), segs=16, rot=(0, 0, math.degrees(ang)))

    # Tilt mechanism under-pan + plush contoured upholstered seat cushion & tall bolstered headrest backrest
    b.block("Tilt_Mech", "gunmetal", (cx, cy, 0.66), (0.34, 0.36, 0.12), bevel=0.03)
    b.block("Seat_Cushion", "coverall_blue", (cx, cy - 0.02, 0.78), (0.72, 0.68, 0.14), bevel=0.055)
    b.block("Seat_Bolster_L", "coverall_dark", (cx - 0.34, cy - 0.02, 0.82), (0.12, 0.62, 0.12), bevel=0.045)
    b.block("Seat_Bolster_R", "coverall_dark", (cx + 0.34, cy - 0.02, 0.82), (0.12, 0.62, 0.12), bevel=0.045)

    # Contoured backrest spine + lumbar cushion + bolstered headrest (z up to 1.84m)
    b.tube("Back_Spine", "steel", [(cx, cy + 0.12, 0.66), (cx, cy + 0.38, 0.78), (cx, cy + 0.42, 1.46)], radius=0.042, segs=14)
    b.block("Back_Lower", "coverall_blue", (cx, cy + 0.32, 1.18), (0.68, 0.15, 0.68), bevel=0.06, rot=(-8, 0, 0))
    b.block("Back_Lumbar", "coverall_dark", (cx, cy + 0.26, 1.04), (0.58, 0.10, 0.24), bevel=0.04, rot=(-8, 0, 0))
    b.block("Headrest", "coverall_dark", (cx, cy + 0.36, 1.68), (0.46, 0.14, 0.28), bevel=0.06, rot=(-6, 0, 0))

    # Sculpted curved steel & padded rubber armrests
    for s in (-1, 1):
        b.tube(f"Arm_Post_{s}", "chrome", [(cx + s * 0.28, cy, 0.72), (cx + s * 0.44, cy, 0.78), (cx + s * 0.44, cy, 1.06)], radius=0.024, segs=12)
        b.block(f"Arm_Pad_{s}", "rubber_slate", (cx + s * 0.44, cy - 0.02, 1.08), (0.10, 0.48, 0.055), bevel=0.022)

    b.export_stage({"category": "harbour_props"})


def build_port02_65():
    """Harbour Operations Computer Desk (steel desk + glowing CRT sonar monitor + keyboard + filing drawers)."""
    b = AAABench("PORT02_65", "Harbour Operations Computer Desk")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    # Bounds: x:[0.06..2.02], z_up:[0..1.98], y_blender:[-1.94..-0.06]
    cx, cy = 1.04, -1.00

    # Heavy naval-steel desk pedestals with 3 recessed locking filing drawers + steel handles
    for s in (-1, 1):
        b.block(f"Desk_Ped_{s}", "hull_plate", (cx + s * 0.66, cy, 0.44), (0.52, 1.12, 0.88), bevel=0.04)
        for d in range(3):
            dz = 0.18 + d * 0.25
            b.block(f"Drawer_{s}_{d}", "hull_deck", (cx + s * 0.66, cy - 0.56, dz), (0.44, 0.04, 0.20), bevel=0.01)
            b.block(f"Handle_{s}_{d}", "chrome", (cx + s * 0.66, cy - 0.60, dz + 0.02), (0.18, 0.03, 0.025), bevel=0.006)
    b.block("Modesty_Panel", "hull_liner", (cx, cy + 0.44, 0.48), (1.36, 0.08, 0.72), bevel=0.02)
    b.block("Desktop_Slab", "armor_slate", (cx, cy, 0.92), (1.92, 1.24, 0.08), bevel=0.025)

    # Retro-futuristic TFTD marine CRT Sonar/Ops Terminal + keyboard + desk lamp + binder stack!
    b.block("CRT_Stand", "gunmetal", (cx - 0.18, cy + 0.18, 1.02), (0.46, 0.42, 0.12), bevel=0.03)
    b.block("CRT_Case", "pearl_hull", (cx - 0.18, cy + 0.22, 1.38), (0.68, 0.58, 0.60), bevel=0.06)
    b.block("CRT_Bezel", "armor_slate", (cx - 0.18, cy - 0.06, 1.38), (0.58, 0.08, 0.48), bevel=0.025)
    b.block("CRT_Screen", "glow_cyan", (cx - 0.18, cy - 0.10, 1.38), (0.48, 0.03, 0.38), bevel=0.01)
    b.rattle("hull_vent_louvre", "gunmetal", (cx - 0.18, cy + 0.52, 1.40), (0.44, 0.28, 0.04), rot=(90, 0, 0))

    # Mechanical keyboard + auxiliary status tablet + articulated marine desk lamp (z up to 1.88m)
    b.block("Keyboard", "pearl_hull", (cx - 0.18, cy - 0.32, 0.98), (0.62, 0.24, 0.045), bevel=0.012, rot=(6, 0, 0))
    b.block("Aux_Pad", "armor_slate", (cx + 0.52, cy - 0.18, 0.99), (0.34, 0.28, 0.06), bevel=0.015, rot=(8, 0, -14))
    b.block("Aux_Screen", "glow_amber", (cx + 0.52, cy - 0.18, 1.02), (0.26, 0.20, 0.02), bevel=0.005, rot=(8, 0, -14))
    b.lathe_z("Lamp_Base", "gunmetal", [(0.14, 0.96), (0.12, 1.02), (0.04, 1.04)], center=(cx + 0.68, cy + 0.32, 0.0), segs=24)
    b.tube("Lamp_Arm", "steel", [(cx + 0.68, cy + 0.32, 1.02), (cx + 0.74, cy + 0.42, 1.56), (cx + 0.48, cy + 0.18, 1.84)], radius=0.020, segs=12)
    b.lathe_z("Lamp_Shade", "hull_teal", [(0.05, 1.84), (0.16, 1.72), (0.18, 1.66), (0.14, 1.66), (0.04, 1.80)], center=(cx + 0.44, cy + 0.14, 0.0), segs=24, loop=True)
    b.sphere_sculpt("Lamp_Bulb", "glow_white", (cx + 0.44, cy + 0.14, 1.70), (0.06, 0.06, 0.06), segs=16, rings_v=10)

    b.export_stage({"category": "harbour_props"})


def build_port02_45():
    """Heavy Reinforced Naval Ordnance & Supply Crate (x:[0.12..1.89], z_up:[0..1.14])."""
    b = AAABench("PORT02_45", "Reinforced Naval Supply Crate")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    cx, cy = 1.00, -1.00

    # Pallet skids + heavy ribbed composite/timber crate core + steel exoskeleton corner bumpers
    for s in (-1, 1):
        b.block(f"Skid_{s}", "gunmetal", (cx + s * 0.62, cy, 0.06), (0.22, 1.72, 0.12), bevel=0.025)
    b.block("Crate_Body", "hazard_gold", (cx, cy, 0.58), (1.66, 1.66, 0.96), bevel=0.04)
    b.block("Crate_Lid", "armor_slate", (cx, cy, 1.08), (1.74, 1.74, 0.10), bevel=0.03)
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.block(f"Corner_Guard_{sx}_{sy}", "steel", (cx + sx * 0.82, cy + sy * 0.82, 0.58), (0.14, 0.14, 1.02), bevel=0.025)
    # Recessed horizontal crate ribs + Rattle tactical locking clasps on all 4 sides
    for k in range(4):
        ang = k * math.pi * 0.5
        fx, fy = math.cos(ang), math.sin(ang)
        deg = math.degrees(ang)
        b.block(f"Mid_Brace_{k}", "armor_slate", (cx + fx * 0.84, cy + fy * 0.84, 0.58), (0.06, 1.56, 0.14), bevel=0.02, rot=(0, 0, deg))
        b.rattle("buckle_tact", "brass", (cx + fx * 0.86, cy + fy * 0.86, 0.98), (0.26, 0.18, 0.06), rot=(90, 0, deg + 90))

    b.export_stage({"category": "harbour_props"})


def build_port02_50():
    """Giant Heavy Vulcanized Rubber Dock Fender Tire (replaces 1,792-tri stock tire)."""
    b = AAABench("PORT02_50", "Heavy Marine Rubber Dock Fender Tire")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    # Bounds: x:[-0.12..1.48], z_up:[0..1.58], y_blender:[-1.31..-0.53] -> upright wheel facing -Y!
    cx, cy, cz = 0.68, -0.92, 0.78

    # Sculpted toroidal marine fender tire casing (outer R=0.76, inner R=0.38, width=0.68)
    profile = [
        (-0.34, 0.44), (-0.36, 0.56), (-0.34, 0.68), (-0.26, 0.76),
        ( 0.26, 0.76), ( 0.34, 0.68), ( 0.36, 0.56), ( 0.34, 0.44),
        ( 0.26, 0.38), (-0.26, 0.38),
    ]
    b.lathe_y("Tire_Carcass", "rubber_black", profile, center=(cx, cy, cz), segs=48, loop=True)
    # 20 sculpted aggressive chevron rubber tread lugs encircling the outer tire perimeter!
    for i in range(20):
        ang = i * math.tau / 20.0
        px = cx + 0.76 * math.cos(ang)
        pz = cz + 0.76 * math.sin(ang)
        b.block(f"Tread_L_{i}", "rubber_slate", (px, cy - 0.14, pz), (0.075, 0.24, 0.14), bevel=0.018, rot=(0, -math.degrees(ang), 18))
        b.block(f"Tread_R_{i}", "rubber_slate", (px, cy + 0.14, pz), (0.075, 0.24, 0.14), bevel=0.018, rot=(0, -math.degrees(ang), -18))
    # Heavy bolted steel inner rim hub & galvanized mooring shackle
    b.rattle("bolt_ring", "steel", (cx, cy - 0.24, cz), (0.76, 0.76, 0.12), rot=(90, 0, 0))
    b.rattle("bolt_ring", "steel", (cx, cy + 0.24, cz), (0.76, 0.76, 0.12), rot=(-90, 0, 0))

    b.export_stage({"category": "harbour_props"})


def build_port02_68():
    """Naval Steel 4-Drawer Security Filing Cabinet (x:[0.28..1.82], z_up:[0..2.20])."""
    b = AAABench("PORT02_68", "Naval Steel Security Filing Cabinet")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    cx, cy = 1.05, -1.20

    b.block("Cab_Plinth", "gunmetal", (cx, cy, 0.08), (1.46, 1.24, 0.16), bevel=0.03)
    b.block("Cab_Shell", "hull_plate", (cx, cy, 1.14), (1.44, 1.22, 2.02), bevel=0.05)
    # 4 heavy recessed steel filing drawers with chrome handles, label holders & security lock bar!
    for d in range(4):
        dz = 0.38 + d * 0.46
        b.block(f"Drawer_{d}", "hull_deck", (cx, cy - 0.62, dz), (1.28, 0.06, 0.40), bevel=0.015)
        b.block(f"Handle_{d}", "chrome", (cx, cy - 0.67, dz + 0.02), (0.42, 0.05, 0.045), bevel=0.01)
        b.block(f"Label_{d}", "brass", (cx, cy - 0.66, dz + 0.12), (0.24, 0.025, 0.08), bevel=0.006)
    # Top security master-lock cylinder + side ventilation louvers + top binder dossier
    b.rattle("dive_gauge", "chrome", (cx + 0.56, cy - 0.63, 2.04), (0.10, 0.10, 0.04), rot=(90, 0, 0))
    b.rattle("hull_vent_louvre", "gunmetal", (cx + 0.74, cy, 1.65), (0.72, 0.36, 0.05), rot=(0, 90, 0))
    b.block("Top_Dossier", "hazard_red", (cx - 0.24, cy - 0.10, 2.18), (0.56, 0.42, 0.06), bevel=0.012, rot=(0, 0, 14))

    b.export_stage({"category": "harbour_props"})


# Model key, builder, surface detail scale and reproducible bake seed.
RECIPES = {
    "PIPES_12": (build_pipes_12, 1.15, 0xAAA50003),
    "PIPES_33": (build_pipes_33, 1.25, 0xAAA60008),
    "PORT01_34": (build_port01_34, 1.1, 0xAAA70001),
    "PORT01_37": (build_port01_37, 1.15, 0xAAA80001),
    "PORT02_45": (build_port02_45, 1.25, 0xAAA90003),
    "PORT02_46": (build_port02_46, 1.15, 0xAAA70002),
    "PORT02_50": (build_port02_50, 1.3, 0xAAA90004),
    "PORT02_64": (build_port02_64, 1.45, 0xAAA80002),
    "PORT02_65": (build_port02_65, 1.25, 0xAAA80003),
    "PORT02_68": (build_port02_68, 1.15, 0xAAA90005),
    "PORT02_77": (build_port02_77, 1.35, 0xAAA70003),
}
