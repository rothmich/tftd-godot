"""Temple slopes, flagstone floors and carved wall sections."""

from __future__ import annotations
import math
from aaa_forge import AAABench
from scenery_shared import (
    add_barnacle_cluster,
    build_flagstone_floor,
    build_relief_wall,
    rattle_glyph,
    temple_paints,
)

SLOPE_DIRS: dict[int, tuple[int, int, float, bool]] = {
    # idx: (dx, dy, apex_z, gold_variant)
    1: (1, 1, 2.40, True),  # NE high corner (amber/gold trim)
    2: (0, 1, 2.40, True),  # N high edge
    3: (-1, 1, 2.40, True),  # NW high corner
    4: (-1, 0, 2.40, True),  # W high edge
    5: (-1, -1, 2.40, True),  # SW high corner
    6: (0, 0, 1.20, False),  # 4-sided pyramid capstone apex!
    7: (1, 1, 2.40, False),  # NE high corner (jade/cyan trim)
    8: (0, 1, 2.40, False),  # N high edge
    9: (-1, 1, 2.40, False),  # NW high corner
    10: (-1, 0, 2.40, False),  # W high edge
    11: (-1, -1, 2.40, False),  # SW high corner
    # 12 already done in cache/fidelity/aaa/models/PYRAMID_12.glb
    13: (1, -1, 2.40, False),  # SE high corner
    14: (0, -1, 2.40, False),  # S high edge
}


def _slope_rect(dx: int, dy: int, t: float) -> tuple[float, float, float, float]:
    """Return (x0, x1, y0, y1) in Blender coords [0,2]x[-2,0] at height fraction t in [0, 0.96]."""
    t = max(0.0, min(0.95, t))
    if dx == 0 and dy == 0:
        return (t, 2.0 - t, -2.0 + t, -t)
    if dx > 0:
        x0, x1 = 2.0 * t, 2.0
    elif dx < 0:
        x0, x1 = 0.0, 2.0 - 2.0 * t
    else:
        x0, x1 = 0.0, 2.0
    if dy > 0:
        y0, y1 = -2.0 + 2.0 * t, 0.0
    elif dy < 0:
        y0, y1 = -2.0, -2.0 * t
    else:
        y0, y1 = -2.0, 0.0
    return (x0, x1, y0, y1)


def build_pyramid_slope(idx: int):
    """Sculpted stepped ziggurat sunken pyramid course with beveled ashlar tiers, bronze ribs & glowing runes."""
    key = f"PYRAMID_{idx:02d}"
    dx, dy, apex, gold_var = SLOPE_DIRS[idx]
    P = temple_paints()
    b = AAABench(key, f"Sunken Pyramid Stepped Ziggurat Course {idx:02d} (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))

    stone = P["pyr_stone"]
    dark = P["pyr_dark"]
    light = P["pyr_light"]
    sand = P["pyr_sand"]
    trim = P["gold"] if gold_var else P["bronze"]
    glow = P["glow_amber"] if gold_var else P["glow_cyan"]

    # 1. Heavy cyclopean sandstone/bronze foundation plinth (z = -0.01..0.28)
    b.block("Pyr_Plinth_Base", dark, (1.0, -1.0, 0.075), (2.00, 2.00, 0.17), bevel=0.020)
    b.block("Pyr_Plinth_Band", sand, (1.0, -1.0, 0.215), (1.98, 1.98, 0.13), bevel=0.022)
    b.block("Pyr_Plinth_Trim", trim, (1.0, -1.0, 0.285), (1.96, 1.96, 0.045), bevel=0.012)

    # 2. Inner sloped core prism (guarantees zero light leaks through step reveals & exact outer silhouette)
    z_base = 0.26
    n_tiers = 5 if idx == 6 else 7
    rings = []
    for k in range(n_tiers + 1):
        u = k / n_tiers
        zk = z_base + (apex - z_base) * u
        x0, x1, y0, y1 = _slope_rect(dx, dy, u * (0.86 if idx == 6 else 0.91))
        # Ensure min span >= 0.14 so top cap is crisp & non-degenerate
        if x1 - x0 < 0.14:
            xm = 0.5 * (x0 + x1)
            x0, x1 = max(0.0, xm - 0.07), min(2.0, xm + 0.07)
        if y1 - y0 < 0.14:
            ym = 0.5 * (y0 + y1)
            y0, y1 = max(-2.0, ym - 0.07), min(0.0, ym + 0.07)
        rings.append([(x0, y0, zk), (x1, y0, zk), (x1, y1, zk), (x0, y1, zk)])
    b.skin("Pyr_Core_Prism", dark, rings, sharp=32.0)

    # 3. Bold stepped ziggurat carved ashlar masonry tiers with overhanging stone copings & recessed rune seams!
    tier_h = (apex - z_base) / n_tiers
    for ti in range(n_tiers):
        u0 = ti / n_tiers
        u1 = (ti + 1) / n_tiers
        t_mid = u0 * (0.84 if idx == 6 else 0.89)
        x0, x1, y0, y1 = _slope_rect(dx, dy, t_mid)
        sx, sy = x1 - x0, y1 - y0
        if sx < 0.16 or sy < 0.16:
            continue
        za = z_base + ti * tier_h
        zb = z_base + (ti + 1) * tier_h
        cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
        p_tier = stone if ti % 2 == 0 else light
        # Main carved ziggurat tier block
        b.block(
            f"Tier_Stone_{ti}",
            p_tier,
            (cx, cy, za + tier_h * 0.46),
            (sx, sy, max(tier_h * 0.82, 0.06)),
            bevel=min(0.024, tier_h * 0.22, sx * 0.18, sy * 0.18),
        )
        # Sculpted overhanging cornice lip / bronze accent course on alternating tiers
        if ti % 2 == 1 and sx > 0.24 and sy > 0.24:
            b.block(
                f"Tier_Trim_{ti}",
                trim,
                (cx, cy, zb - 0.04),
                (min(2.0, sx + 0.012), min(2.0, sy + 0.012), 0.055),
                bevel=0.012,
            )
        # Subtle recessed glowing Precursor rune seam on mid-height step ledge
        if ti in (1, 3) and sx > 0.36 and sy > 0.36:
            b.block(
                f"Tier_Rune_{ti}",
                glow,
                (cx, cy, za + 0.025),
                (sx - 0.03, sy - 0.03, 0.028),
                bevel=0.008,
            )

    # 4. Sculpted sloped diagonal bronze/stone buttress ribs climbing the pyramid face!
    if idx == 6:
        # Four-sided apex crown: Rattle carved glyph capstone & glowing pyramidion finial!
        b.block("Apex_Pedestal", trim, (1.0, -1.0, apex - 0.12), (0.48, 0.48, 0.14), bevel=0.025)
        rattle_glyph(b, trim, (1.0, -1.0, apex - 0.04), (0.42, 0.42, 0.06))
        b.lathe_z(
            "Apex_Crystal",
            glow,
            [(0.12, apex - 0.05), (0.08, apex - 0.01), (0.015, apex)],
            center=(1.0, -1.0, 0.0),
            segs=4,
            sharp=18.0,
        )
        for k in range(4):
            ang = k * math.pi * 0.5 + math.pi * 0.25
            b.capsule(
                f"Apex_Rib_{k}",
                trim,
                (1.0 + 0.92 * math.cos(ang), -1.0 + 0.92 * math.sin(ang), z_base + 0.06),
                (1.0 + 0.18 * math.cos(ang), -1.0 + 0.18 * math.sin(ang), apex - 0.08),
                0.036,
                0.028,
                segs=10,
            )
    else:
        # Sloping rib(s) climbing from low side to high side/corner
        def slope_pt(u: float, side_offset: float) -> tuple[float, float, float]:
            zk = z_base + 0.04 + (apex - z_base - 0.10) * u
            t = u * 0.88
            px = 2.0 * t if dx > 0 else 2.0 - 2.0 * t if dx < 0 else 1.0 + side_offset * 0.68
            py = -2.0 + 2.0 * t if dy > 0 else -2.0 * t if dy < 0 else -1.0 + side_offset * 0.68
            return (max(0.06, min(1.94, px)), max(-1.94, min(-0.06, py)), zk)

        if dx != 0 and dy != 0:
            # Corner slope block: single heroic diagonal corner spine rib + side carved glyph boss
            p0 = slope_pt(0.0, 0.0)
            p1 = slope_pt(1.0, 0.0)
            b.capsule("Corner_Spine_Rib", trim, p0, p1, 0.046, 0.034, segs=12)
            # Carved stepped bronze anchor finial at low corner
            b.block(
                "Corner_Foot_Boss",
                trim,
                (p0[0], p0[1], z_base + 0.08),
                (0.24, 0.24, 0.16),
                bevel=0.03,
                rot=(0, 0, 45),
            )
        else:
            # Side slope wall block: twin parallel buttress ribs + central carved glyph medallion on terrace!
            for s in (-1, 1):
                b.capsule(f"Face_Rib_{s}", trim, slope_pt(0.0, s), slope_pt(1.0, s), 0.040, 0.032, segs=12)
            pm = slope_pt(0.32, 0.0)
            # Tilt medallion cleanly to face the sloped side
            rot_m = (
                42.0 if dy > 0 else -42.0 if dy < 0 else 0.0,
                -42.0 if dx > 0 else 42.0 if dx < 0 else 0.0,
                0.0,
            )
            rattle_glyph(b, trim, (pm[0], pm[1], pm[2] + 0.04), (0.56, 0.56, 0.06), rot=rot_m)

    add_barnacle_cluster(
        b,
        "Pyr_Coral",
        0.22 if dx >= 0 else 1.78,
        -1.78 if dy >= 0 else -0.22,
        0.28,
        dark,
        P["coral"],
        seed=idx,
        scale=1.1,
    )
    b.export_stage({"category": "pyramid_temple"})


def build_pyramid_floor(idx: int):
    """Sunken pyramid carved stone temple floor (`PYRAMID_15`, `PYRAMID_16`) & grav-lift pad (`PYRAMID_17`)."""
    key = f"PYRAMID_{idx:02d}"
    P = temple_paints()
    b = AAABench(key, f"Sunken Pyramid Temple Floor {idx:02d} (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))

    if idx == 17:
        # Grav-lift floor pad (z: -0.08..0.15)
        build_flagstone_floor(
            b,
            -0.08,
            0.11,
            P["pyr_dark"],
            P["pyr_dark"],
            P["pyr_stone"],
            P["gold"],
            variant=idx,
            grid_n=2,
            border_inlay=True,
        )
        # Raised ceremonial bronze & crystal grav-lift emitter ring
        b.lathe_z(
            "Lift_Rim",
            P["bronze"],
            [(0.78, 0.08), (0.78, 0.13), (0.68, 0.145), (0.62, 0.11)],
            center=(1.0, -1.0, 0.0),
            segs=36,
        )
        b.rattle("alien_grav_iris", P["gold"], (1.0, -1.0, 0.125), (1.36, 1.36, 0.042))
        b.lathe_z(
            "Lift_Core",
            P["glow_cyan"],
            [(0.02, 0.148), (0.38, 0.144), (0.40, 0.105), (0.02, 0.105)],
            center=(1.0, -1.0, 0.0),
            segs=32,
        )
        b.lathe_z(
            "Lift_Inner",
            P["glow_white"],
            [(0.02, 0.152), (0.18, 0.150), (0.18, 0.120), (0.02, 0.120)],
            center=(1.0, -1.0, 0.0),
            segs=24,
        )
        for k in range(4):
            ang = k * math.pi * 0.5 + math.pi * 0.25
            b.block(
                f"Lift_Anchor_{k}",
                P["gold"],
                (1.0 + 0.78 * math.cos(ang), -1.0 + 0.78 * math.sin(ang), 0.115),
                (0.20, 0.20, 0.065),
                bevel=0.015,
                rot=(0, 0, math.degrees(ang)),
            )
    else:
        build_flagstone_floor(
            b,
            -0.08,
            0.11,
            P["pyr_stone"] if idx == 15 else P["pyr_dark"],
            P["pyr_dark"],
            P["pyr_light"],
            P["bronze"] if idx == 15 else P["gold"],
            variant=idx,
            glow_paint=P["glow_cyan"] if idx == 15 else None,
            medallion=(idx == 16),
            grid_n=2,
            border_inlay=True,
        )
    b.export_stage({"category": "pyramid_temple"})


def build_pyramid_18():
    """Sunken Pyramid Grav-Lift Helical Plasma Arc Field (`PYRAMID_18`, z: 0.33..1.91, hollow diver passage!)."""
    key = "PYRAMID_18"
    P = temple_paints()
    b = AAABench(key, "Sunken Pyramid Grav-Lift Helical Energy Field (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    cx, cy = 0.98, -1.00

    # Lower floating emitter ring & 3 sculpted helical Precursor plasma conduits spiraling upward (clear r > 0.58m!)
    b.lathe_z(
        "Arc_Base_Ring",
        P["glow_ice"],
        [(0.74, 0.34), (0.79, 0.365), (0.74, 0.39), (0.69, 0.365)],
        center=(cx, cy, 0.0),
        segs=40,
        loop=True,
    )
    for k in range(3):
        a0 = k * math.tau / 3.0
        pts = []
        rads = []
        for j in range(21):
            u = j / 20.0
            phi = a0 + u * 2.25
            rad = 0.74 + 0.06 * math.sin(math.pi * u) - 0.10 * (u**2)
            zh = 0.36 + 1.52 * u
            pts.append((cx + rad * math.cos(phi), cy + rad * math.sin(phi), zh))
            rads.append(0.026 * (1.0 - 0.45 * u) + 0.009)
        b.tube(f"Helix_Arc_{k}", P["glow_cyan"] if k % 2 == 0 else P["glow_ice"], pts, radius=rads, segs=10)
        # Orbiting crystalline Precursor energy nodes & bronze focus rings along each strand
        for m in range(4):
            u = 0.14 + m * 0.24
            phi = a0 + u * 2.25
            rad = 0.72 + 0.05 * math.sin(math.pi * u) - 0.08 * (u**2)
            zh = 0.36 + 1.52 * u
            b.sphere_sculpt(
                f"Arc_Orb_{k}_{m}",
                P["glow_white"] if m % 2 == 0 else P["glow_cyan"],
                (cx + rad * math.cos(phi), cy + rad * math.sin(phi), zh),
                (0.036, 0.036, 0.055),
                segs=14,
                rings_v=8,
            )
    # Upper crown focusing energy halo
    b.lathe_z(
        "Arc_Crown_Ring",
        P["glow_cyan"],
        [(0.64, 1.84), (0.68, 1.87), (0.64, 1.90), (0.60, 1.87)],
        center=(cx, cy, 0.0),
        segs=36,
        loop=True,
    )
    b.export_stage({"category": "pyramid_temple"})


def build_pyramid_19():
    """Sunken Pyramid Golden Solar Portal Floor Disc (`PYRAMID_19`, z: -0.02..0.35)."""
    key = "PYRAMID_19"
    P = temple_paints()
    b = AAABench(key, "Sunken Pyramid Golden Solar Portal Pad (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    cx, cy = 1.0, -1.0

    # Solid carved basalt base dais + gilded border frame
    b.block("Portal_Base", P["pyr_dark"], (cx, cy, 0.11), (2.00, 2.00, 0.26), bevel=0.025)
    b.block("Portal_Deck", P["pyr_stone"], (cx, cy, 0.255), (1.94, 1.94, 0.06), bevel=0.018)
    b.block("Portal_Rim_Sq", P["bronze"], (cx, cy, 0.282), (1.84, 1.84, 0.04), bevel=0.014)

    # Ornate tiered golden sun-disc iris & Rattle carved glyph medallion centerpiece
    b.lathe_z(
        "Solar_Ring_Out",
        P["gold"],
        [(0.92, 0.27), (0.94, 0.31), (0.86, 0.325), (0.82, 0.29)],
        center=(cx, cy, 0.0),
        segs=48,
    )
    b.rattle("alien_grav_iris", P["gold"], (cx, cy, 0.315), (1.72, 1.72, 0.045))
    rattle_glyph(b, P["bronze"], (cx, cy, 0.322), (1.16, 1.16, 0.036))

    # 12 radiating solar rays & glowing golden-amber portal core!
    for k in range(12):
        ang = k * math.tau / 12.0
        b.block(
            f"Solar_Ray_{k}",
            P["glow_amber"] if k % 3 == 0 else P["gold"],
            (cx + 0.68 * math.cos(ang), cy + 0.68 * math.sin(ang), 0.328),
            (0.28, 0.058, 0.026),
            bevel=0.006,
            rot=(0, 0, math.degrees(ang)),
        )
    b.lathe_z(
        "Solar_Core",
        P["glow_amber"],
        [(0.02, 0.348), (0.28, 0.342), (0.30, 0.305), (0.02, 0.305)],
        center=(cx, cy, 0.0),
        segs=32,
    )
    b.lathe_z(
        "Solar_Inner",
        P["glow_white"],
        [(0.02, 0.352), (0.12, 0.348), (0.12, 0.320), (0.02, 0.320)],
        center=(cx, cy, 0.0),
        segs=20,
    )

    # Four corner sun-anchor pedestals with glowing beacons
    for k in range(4):
        ang = k * math.pi * 0.5 + math.pi * 0.25
        px, py = cx + 1.12 * math.cos(ang), cy + 1.12 * math.sin(ang)
        px = max(0.16, min(1.84, px))
        py = max(-1.84, min(-0.16, py))
        b.lathe_z(
            f"Corner_Ped_{k}",
            P["gold"],
            [(0.13, 0.27), (0.12, 0.32), (0.07, 0.34)],
            center=(px, py, 0.0),
            segs=12,
        )
        b.sphere_sculpt(
            f"Corner_Gem_{k}", P["glow_amber"], (px, py, 0.338), (0.048, 0.048, 0.028), segs=12, rings_v=8
        )

    b.export_stage({"category": "pyramid_temple"})


def build_pyramid_wall(idx: int):
    """Sunken Pyramid Sacred Carved Walls (`PYRAMID_20` W, `21` N, `22` S, `23` E)."""
    key = f"PYRAMID_{idx:02d}"
    P = temple_paints()
    b = AAABench(key, f"Sunken Pyramid Carved Relief Wall {idx:02d} (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))

    # Exact baked bounds:
    # 20: x=[-0.11..0.27] (ctr=0.08, thk=0.34) y=[-2..0]
    # 21: x=[0..2] y=[-0.27..0.11] (ctr=-0.08, thk=0.34)
    # 22: x=[0..2] y=[-2.11..-1.65] (ctr=-1.88, thk=0.42)
    # 23: x=[1.65..2.11] (ctr=1.88, thk=0.42) y=[-2..0]
    cfg = {
        20: (
            "W",
            0.08,
            0.34,
            "relief",
            P["pyr_sand"],
            P["pyr_dark"],
            P["pyr_light"],
            P["gold"],
            P["glow_amber"],
        ),
        21: (
            "N",
            -0.08,
            0.34,
            "relief",
            P["pyr_sand"],
            P["pyr_dark"],
            P["pyr_light"],
            P["gold"],
            P["glow_amber"],
        ),
        22: (
            "S",
            -1.88,
            0.40,
            "alcove",
            P["pyr_stone"],
            P["pyr_dark"],
            P["pyr_light"],
            P["bronze"],
            P["glow_cyan"],
        ),
        23: (
            "E",
            1.88,
            0.40,
            "alcove",
            P["pyr_stone"],
            P["pyr_dark"],
            P["pyr_light"],
            P["bronze"],
            P["glow_cyan"],
        ),
    }
    axis, ctr, thk, motif, stone, dark, light, trim, glow = cfg[idx]
    build_relief_wall(
        b,
        axis,
        ctr,
        thk,
        0.0,
        2.40,
        stone,
        dark,
        light,
        trim,
        glow_paint=glow,
        medallion=(idx in (20, 21)),
        motif=motif,
        variant=idx,
    )
    b.export_stage({"category": "pyramid_temple"})


ALL_ITEMS: dict[str, tuple] = {}
for _i in sorted(SLOPE_DIRS):
    ALL_ITEMS[f"PYRAMID_{_i:02d}"] = (lambda idx=_i: build_pyramid_slope(idx), 1.10, 0xAAA10000 + _i)
for _i in (15, 16, 17):
    ALL_ITEMS[f"PYRAMID_{_i:02d}"] = (lambda idx=_i: build_pyramid_floor(idx), 1.20, 0xAAA10000 + _i)
ALL_ITEMS["PYRAMID_18"] = (build_pyramid_18, 1.35, 0xAAA10018)
ALL_ITEMS["PYRAMID_19"] = (build_pyramid_19, 1.25, 0xAAA10019)
for _i in (20, 21, 22, 23):
    ALL_ITEMS[f"PYRAMID_{_i:02d}"] = (lambda idx=_i: build_pyramid_wall(idx), 1.15, 0xAAA10000 + _i)


RECIPES = ALL_ITEMS
