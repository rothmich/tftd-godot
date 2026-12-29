"""Editable Blender assemblies for the ruins collection."""

import math

from aaa_forge import AAABench


def build_atlantis_31():
    """Replace 212-tri blue box + 5 flat triangles with AAA Atlantean temple basin & bioluminescent flora."""
    b = AAABench("ATLANTIS_31", "Atlantean Temple Planter & Bioluminescent Flora")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    # Bounds: x:[0.205..1.821], z_up:[0.06..1.293], y_blender:[-1.795..-0.205]
    cx, cy = 1.01, -1.00

    # Ornate tiered carved Atlantean temple basin pedestal
    b.block("Basin_Base", "alien_survey_dark", (cx, cy, 0.16), (1.58, 1.56, 0.20), bevel=0.06)
    b.block("Basin_Body", "alien_survey", (cx, cy, 0.36), (1.46, 1.44, 0.24), bevel=0.07)
    b.block("Basin_Rim", "alien_survey_light", (cx, cy, 0.50), (1.56, 1.54, 0.10), bevel=0.04)
    # Four corner Atlantean bronze anchor bosses + glowing glyph inlays
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.block(f"Basin_Corner_{sx}_{sy}", "alien_copper", (cx + sx * 0.72, cy + sy * 0.71, 0.36), (0.18, 0.18, 0.42), bevel=0.04)
    for k in range(4):
        ang = k * math.pi * 0.5
        b.block(f"Glyph_Bar_{k}", "glow_cyan", (cx + 0.75 * math.cos(ang), cy + 0.74 * math.sin(ang), 0.36), (0.04, 0.78, 0.06), bevel=0.015, rot=(0, 0, math.degrees(ang)))

    # Rattle CSG ornate circular bronze collar & volcanic mineral soil mound inside basin
    b.rattle("alien_rib_collar", "alien_copper", (cx, cy, 0.55), (1.16, 1.16, 0.12))
    b.sphere_sculpt("Soil_Bed", "alien_belly", (cx, cy, 0.54), (0.50, 0.50, 0.12), segs=28, rings_v=14)

    # Lush sculptural multi-tiered bioluminescent deep-sea Atlantean frond & blossom cluster!
    for tier, (n_fronds, tilt, length, width, z0, paint) in enumerate([
        (7, 46.0, 0.62, 0.14, 0.58, "hull_teal"),
        (6, 28.0, 0.68, 0.12, 0.62, "alien_light"),
        (5, 16.0, 0.56, 0.09, 0.66, "alien_flesh"),
    ]):
        for i in range(n_fronds):
            ang = i * math.tau / n_fronds + tier * 0.42
            ca, sa = math.cos(ang), math.sin(ang)
            rings = []
            for j in range(11):
                u = j / 10.0
                # Graceful arching botanical leaf profile (start at radial offset so fronds never share coincident verts!)
                dist = 0.08 + tier * 0.03 + length * u * math.sin(math.radians(tilt + 24.0 * u))
                zh = z0 + length * u * math.cos(math.radians(tilt * 0.65 + 32.0 * u * u))
                w = width * math.sin(math.pi * (0.06 + 0.88 * u) ** 0.72) * (1.0 - 0.18 * u) + 0.008
                thk = 0.016 * (1.0 - 0.65 * u) + 0.005
                # Folded V-rib leaf cross-section
                local = [(-w, 0.0), (0.0, thk * 1.4), (w, 0.0), (0.0, -thk)]
                ring = []
                for lx, lz in local:
                    rx = cx + dist * ca - lx * sa
                    ry = cy + dist * sa + lx * ca
                    ring.append((rx, ry, zh + lz))
                rings.append(ring)
            b.skin(f"Frond_{tier}_{i}", paint, rings, sharp=42.0)

    # Glowing bioluminescent deep-sea stamen pods crowning the center of the plant!
    for i in range(5):
        ang = i * math.tau / 5.0
        b.tube(
            f"Stalk_{i}", "alien_copper",
            [(cx + 0.05 * math.cos(ang), cy + 0.05 * math.sin(ang), 0.58), (cx + 0.12 * math.cos(ang), cy + 0.12 * math.sin(ang), 0.92), (cx + 0.18 * math.cos(ang), cy + 0.18 * math.sin(ang), 1.18)],
            radius=[0.022, 0.016, 0.012], segs=10,
        )
        b.sphere_sculpt(
            f"Blossom_Glow_{i}", "glow_cyan" if i % 2 == 0 else "glow_amber",
            (cx + 0.18 * math.cos(ang), cy + 0.18 * math.sin(ang), 1.22),
            (0.058, 0.058, 0.072), segs=18, rings_v=12,
        )

    b.export_stage({"category": "hero_scenery"})


def build_plane_48():
    """Replace 780-tri blocky airplane cockpit console with AAA flight-deck avionics console."""
    b = AAABench("PLANE_48", "Downed Airliner Flight-Deck Avionics Console")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    # Bounds: x:[0.04..1.96], z_up:[0.13..1.78], y_blender:[-1.41..-0.18]
    cx, cy = 1.00, -0.80

    # Armored flight-deck pedestal & recessed knee footwell
    b.block("Deck_Base", "armor_slate", (cx, cy, 0.24), (1.88, 1.18, 0.22), bevel=0.05)
    b.block("Console_Body", "hull_plate", (cx, cy + 0.12, 0.68), (1.84, 0.88, 0.72), bevel=0.08)
    for s in (-1, 1):
        b.block(f"Side_Cheek_{s}", "hull_deck", (cx + s * 0.86, cy - 0.06, 0.98), (0.16, 1.14, 1.24), bevel=0.05)
        b.rattle("hull_vent_louvre", "gunmetal", (cx + s * 0.95, cy + 0.12, 0.64), (0.64, 0.34, 0.06), rot=(0, 90, 0))

    # Sloped avionics main instrument panel & glare-shield visor hood
    b.block("Main_Panel", "armor_slate", (cx, cy - 0.16, 1.24), (1.76, 0.42, 0.56), bevel=0.06, rot=(-22, 0, 0))
    b.block("Glare_Shield", "rubber_slate", (cx, cy - 0.18, 1.66), (1.88, 0.86, 0.18), bevel=0.06)

    # Three glowing glass-cockpit MFD displays (radar, artificial horizon, engine status)
    for idx, (dx, col) in enumerate([(-0.52, "glow_cyan"), (0.0, "glow_lime"), (0.52, "glow_amber")]):
        b.block(f"MFD_Frame_{idx}", "gunmetal", (cx + dx, cy - 0.34, 1.26), (0.42, 0.08, 0.34), bevel=0.02, rot=(-22, 0, 0))
        b.block(f"MFD_Screen_{idx}", col, (cx + dx, cy - 0.38, 1.26), (0.34, 0.03, 0.26), bevel=0.008, rot=(-22, 0, 0))

    # Row of 5 Rattle CSG mechanical altimeter/airspeed dial gauges across upper instrument strip
    for i in range(5):
        gx = cx - 0.62 + i * 0.31
        b.rattle("dive_gauge", "steel", (gx, cy - 0.24, 1.50), (0.14, 0.14, 0.04), rot=(68, 0, 0))
        b.lathe_y(f"Dial_Face_{i}", "glow_white", [(cy - 0.27, 0.045), (cy - 0.29, 0.042), (cy - 0.29, 0.004)], center=(gx, 0.0, 1.50), segs=18)

    # Center pedestal throttle quadrant with 4 sculpted jet-thrust levers + switch bank!
    b.block("Throttle_Box", "gunmetal", (cx, cy - 0.34, 0.86), (0.48, 0.46, 0.24), bevel=0.04, rot=(18, 0, 0))
    for i in range(4):
        lx = cx - 0.13 + i * 0.086
        b.capsule(f"Lever_Stem_{i}", "steel", (lx, cy - 0.34, 0.94), (lx, cy - 0.44, 1.10), 0.011, 0.010, segs=12)
        b.block(f"Lever_Grip_{i}", "rubber_black", (lx, cy - 0.45, 1.11), (0.056, 0.042, 0.036), bevel=0.010)
    # Flanking keyboard / autopilot tactile switch pads
    for s in (-1, 1):
        b.block(f"Switch_Deck_{s}", "armor_slate", (cx + s * 0.56, cy - 0.32, 0.88), (0.52, 0.42, 0.12), bevel=0.03, rot=(18, 0, 0))
        for j in range(4):
            b.block(f"Key_{s}_{j}", "glow_amber" if j == 0 else "glow_cyan", (cx + s * (0.40 + j * 0.10), cy - 0.36, 0.94), (0.05, 0.08, 0.03), bevel=0.008, rot=(18, 0, 0))

    b.export_stage({"category": "hero_scenery"})


def build_island2_47():
    """Replace 380-tri flat tropical palm crown with lush AAA sculpted multi-frond palm canopy & coconuts."""
    b = AAABench("ISLAND2_47", "Tropical Island Palm Canopy & Coconuts")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    # Bounds: x:[-0.55..2.55], z_up:[-0.13..0.754], y_blender:[-2.79..0.79]
    cx, cy = 1.00, -1.00

    # Fibrous carved palm crown heart + cluster of 6 sculpted tropical coconuts underneath
    b.lathe_z("Crown_Heart", "hair_brown", [(0.16, -0.10), (0.24, 0.04), (0.26, 0.22), (0.18, 0.34), (0.06, 0.38)], center=(cx, cy, 0.0), segs=20)
    for i in range(6):
        ang = i * math.tau / 6.0
        b.sphere_sculpt(f"Coconut_{i}", "hair_brown", (cx + 0.22 * math.cos(ang), cy + 0.22 * math.sin(ang), 0.04 + (i % 2) * 0.05), (0.105, 0.095, 0.125), segs=18, rings_v=12)

    # 14 gracefully arching sculptural palm fronds in two lush tiers with folded midribs & leaflets!
    tiers = [
        (8, 1.52, 0.28, 0.18, 0.24, "palm_leaf"),        # lower sweeping outer fronds
        (6, 1.24, 0.24, 0.26, 0.44, "palm_leaf_bright"), # upper lively sun-lit inner fronds
    ]
    for ti, (n_fronds, reach, max_w, z0, arch_h, paint) in enumerate(tiers):
        for i in range(n_fronds):
            ang = i * math.tau / n_fronds + ti * 0.38 + 0.12 * math.sin(i * 2.1)
            ca, sa = math.cos(ang), math.sin(ang)
            # Central arched rachis stem
            stem_pts = []
            rings = []
            for j in range(13):
                u = j / 12.0
                r_dist = 0.14 + reach * u
                # Parabolic tropical palm arch rising then drooping cleanly at tip
                zh = z0 + arch_h * math.sin(math.pi * (u ** 0.78)) - 0.34 * (u ** 2.3)
                stem_pts.append((cx + r_dist * ca, cy + r_dist * sa, zh))
                w = max_w * math.sin(math.pi * (u ** 0.65)) * (1.0 - 0.22 * u) + 0.012
                # Subtle serrated palm leaflet scalloping along frond margin
                scallop = 1.0 + 0.14 * math.sin(u * math.tau * 7.0)
                w *= scallop
                # Drooping V-profile palm blade cross section
                sec = [(-w, -0.045 * u), (-w * 0.45, 0.022), (0.0, 0.040), (w * 0.45, 0.022), (w, -0.045 * u), (0.0, -0.018)]
                ring = [(cx + r_dist * ca - lx * sa, cy + r_dist * sa + lx * ca, zh + lz) for lx, lz in sec]
                rings.append(ring)
            b.skin(f"Palm_Frond_{ti}_{i}", paint, rings, sharp=40.0)
            b.tube(f"Palm_Stem_{ti}_{i}", "alien_copper", stem_pts[:10], radius=[0.036 * (1.0 - 0.65 * j / 9.0) for j in range(10)], segs=8)

    b.export_stage({"category": "hero_scenery"})


def build_atlantis_30():
    """Replace 212-tri Atlantean urn/planter with AAA carved bronze ceremonial brazier & crystal lotus."""
    b = AAABench("ATLANTIS_30", "Atlantean Ceremonial Crystal Brazier")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    # Bounds: x:[0.205..1.795], z_up:[0.06..1.33], y_blender:[-1.795..-0.205]
    cx, cy = 1.00, -1.00

    b.lathe_z("Brazier_Foot", "alien_survey_dark", [(0.74, 0.06), (0.74, 0.20), (0.58, 0.34), (0.44, 0.56), (0.52, 0.72), (0.76, 0.88), (0.78, 0.96), (0.64, 0.96), (0.44, 0.74), (0.44, 0.06)], center=(cx, cy, 0.0), segs=8, sharp=26.0)
    b.rattle("alien_rib_collar", "alien_copper", (cx, cy, 0.96), (1.46, 1.46, 0.16))
    b.rattle("alien_grav_iris", "alien_survey_light", (cx, cy, 0.98), (1.08, 1.08, 0.12))
    # Glowing crystal lotus flame suspended above the Atlantean brazier!
    b.lathe_z("Lotus_Core", "glow_cyan", [(0.02, 0.94), (0.28, 1.08), (0.22, 1.24), (0.02, 1.32)], center=(cx, cy, 0.0), segs=8, sharp=20.0)
    for k in range(8):
        ang = k * math.tau / 8.0
        b.block(f"Lotus_Petal_{k}", "alien_copper" if k % 2 else "glow_amber", (cx + 0.36 * math.cos(ang), cy + 0.36 * math.sin(ang), 1.08), (0.14, 0.24, 0.22), bevel=0.04, rot=(28 * math.sin(ang), -28 * math.cos(ang), math.degrees(ang)))

    b.export_stage({"category": "hero_scenery"})


def build_mu_37():
    """Sunken Mu Temple Carved Monolith Block (replaces 660-tri plain cube with ornate carved monument)."""
    b = AAABench("MU_37", "Sunken Mu Temple Carved Monolith")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    cx, cy = 1.0, -1.0

    # Tiered ancient carved limestone/pearl monolith block with recessed frieze & corner pilasters
    b.block("Mu_Plinth", "pearl_belly", (cx, cy, 0.14), (1.96, 1.96, 0.28), bevel=0.05)
    b.block("Mu_Core", "pearl_hull", (cx, cy, 1.20), (1.76, 1.76, 1.94), bevel=0.06)
    b.block("Mu_Cornice", "pearl_bright", (cx, cy, 2.26), (1.96, 1.96, 0.24), bevel=0.05)
    # Four deeply fluted corner temple pilasters
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.block(f"Pilaster_{sx}_{sy}", "pearl_bright", (cx + sx * 0.84, cy + sy * 0.84, 1.20), (0.28, 0.28, 1.98), bevel=0.04)
    # Recessed carved stone medallions & glowing turquoise Atlantean/Mu energy glyph bands on all 4 faces
    for k in range(4):
        ang = k * math.pi * 0.5
        fx, fy = math.cos(ang), math.sin(ang)
        deg = math.degrees(ang)
        b.rattle("alien_rib_collar", "alien_copper", (cx + fx * 0.88, cy + fy * 0.88, 1.20), (0.94, 0.94, 0.12), rot=(90, 0, deg + 90))
        b.block(f"Rune_Bar_Top_{k}", "glow_cyan", (cx + fx * 0.90, cy + fy * 0.90, 1.88), (0.06, 1.18, 0.07), bevel=0.015, rot=(0, 0, deg))
        b.block(f"Rune_Bar_Bot_{k}", "glow_cyan", (cx + fx * 0.90, cy + fy * 0.90, 0.52), (0.06, 1.18, 0.07), bevel=0.015, rot=(0, 0, deg))

    b.export_stage({"category": "hero_scenery"})


def build_pyramid_00():
    """Sunken Sea-Pyramid Carved Cyclopean Monument Block (replaces 396-tri stock block)."""
    b = AAABench("PYRAMID_00", "Sunken Pyramid Cyclopean Wall Monument")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    cx, cy = 1.0, -1.0

    # Stepped tapering Mayan/Atlantean ocean-pyramid masonry courses with carved bronze trim
    courses = [
        (0.18, 1.98, 0.36, "alien_survey_dark"),
        (0.62, 1.90, 0.54, "alien_survey"),
        (1.18, 1.82, 0.58, "alien_survey_top"),
        (1.74, 1.74, 0.54, "alien_survey"),
        (2.20, 1.86, 0.36, "alien_survey_light"),
    ]
    for i, (zc, w, h, p) in enumerate(courses):
        b.block(f"Course_{i}", p, (cx, cy, zc), (w, w, h), bevel=0.05)
    # Vertical stepped temple buttresses & carved ancient sun-disc bronze reliefs on all 4 sides
    for k in range(4):
        ang = k * math.pi * 0.5
        fx, fy = math.cos(ang), math.sin(ang)
        deg = math.degrees(ang)
        b.block(f"Buttress_{k}", "alien_survey_dark", (cx + fx * 0.90, cy + fy * 0.90, 1.18), (0.18, 0.62, 1.78), bevel=0.04, rot=(0, 0, deg))
        b.rattle("alien_grav_iris", "alien_copper", (cx + fx * 0.97, cy + fy * 0.97, 1.24), (0.68, 0.68, 0.08), rot=(90, 0, deg + 90))
        b.block(f"Glyph_Eye_{k}", "glow_amber", (cx + fx * 0.99, cy + fy * 0.99, 1.24), (0.04, 0.16, 0.16), bevel=0.015, rot=(0, 0, deg))

    b.export_stage({"category": "hero_scenery"})


def build_atlantis_00():
    """Carved Atlantean Temple Floor Pedestal / Altar Step (replaces 436-tri stock block)."""
    b = AAABench("ATLANTIS_00", "Atlantean Carved Temple Pedestal Altar")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    # Bounds: x:[0..2.0], z_up:[0..0.80], y_blender:[-2.03..0.0]
    cx, cy = 1.00, -1.00

    b.block("Altar_Tier1", "alien_survey_dark", (cx, cy, 0.12), (1.98, 1.98, 0.24), bevel=0.05)
    b.block("Altar_Tier2", "alien_survey", (cx, cy, 0.38), (1.82, 1.82, 0.32), bevel=0.06)
    b.block("Altar_Slab", "alien_survey_light", (cx, cy, 0.64), (1.92, 1.92, 0.24), bevel=0.05)
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.block(f"Altar_Boss_{sx}_{sy}", "alien_copper", (cx + sx * 0.86, cy + sy * 0.86, 0.42), (0.24, 0.24, 0.68), bevel=0.04)
    # Recessed ceremonial circular bronze seal & glowing Atlantean inlay on top deck (z=0.77m)
    b.rattle("alien_grav_iris", "alien_copper", (cx, cy, 0.76), (1.24, 1.24, 0.06))
    b.lathe_z("Altar_Inlay", "glow_cyan", [(0.02, 0.78), (0.36, 0.78), (0.36, 0.73), (0.02, 0.73)], center=(cx, cy, 0.0), segs=32)

    b.export_stage({"category": "hero_scenery"})


def build_pyramid_12():
    """Sunken Pyramid Sacred Carved Wall Block (replaces 32-tri plain box with sculpted temple relief!)."""
    b = AAABench("PYRAMID_12", "Sunken Pyramid Carved Sacred Wall")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    cx, cy = 1.01, -1.00

    b.block("Pyr_Base", "alien_survey_dark", (cx, cy, 0.16), (1.98, 1.96, 0.32), bevel=0.05)
    b.block("Pyr_Shaft", "alien_survey", (cx, cy, 1.22), (1.84, 1.84, 1.86), bevel=0.06)
    b.block("Pyr_Cap", "alien_survey_light", (cx, cy, 2.26), (1.98, 1.96, 0.30), bevel=0.05)
    for k in range(4):
        ang = k * math.pi * 0.5
        fx, fy = math.cos(ang), math.sin(ang)
        deg = math.degrees(ang)
        b.block(f"Frieze_Top_{k}", "alien_copper", (cx + fx * 0.93, cy + fy * 0.93, 1.92), (0.08, 1.56, 0.16), bevel=0.02, rot=(0, 0, deg))
        b.block(f"Frieze_Bot_{k}", "alien_copper", (cx + fx * 0.93, cy + fy * 0.93, 0.52), (0.08, 1.56, 0.16), bevel=0.02, rot=(0, 0, deg))
        b.rattle("alien_rib_collar", "alien_survey_light", (cx + fx * 0.93, cy + fy * 0.93, 1.22), (1.06, 1.06, 0.10), rot=(90, 0, deg + 90))
        b.block(f"Core_Glyph_{k}", "glow_cyan", (cx + fx * 0.96, cy + fy * 0.96, 1.22), (0.05, 0.24, 0.24), bevel=0.015, rot=(0, 0, deg))

    b.export_stage({"category": "hero_scenery"})


# Model key, builder, surface detail scale and reproducible bake seed.
RECIPES = {
    "ATLANTIS_00": (build_atlantis_00, 1.25, 0xAAA80004),
    "ATLANTIS_30": (build_atlantis_30, 1.45, 0xAAA60007),
    "ATLANTIS_31": (build_atlantis_31, 1.5, 0xAAA50001),
    "ISLAND2_47": (build_island2_47, 1.35, 0xAAA60006),
    "MU_37": (build_mu_37, 1.1, 0xAAA70005),
    "PLANE_48": (build_plane_48, 1.4, 0xAAA50002),
    "PYRAMID_00": (build_pyramid_00, 1.05, 0xAAA70006),
    "PYRAMID_12": (build_pyramid_12, 1.05, 0xAAA90006),
}
