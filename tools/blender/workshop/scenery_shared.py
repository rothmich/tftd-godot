"""Small workshop-local helpers for pipeline and temple recipes."""

from __future__ import annotations
import math
import numpy as np
from aaa_forge import AAABench, MACHINED, PALETTE

_MAT_PREFS = {
    "pipe_body": ("paint_olive", "hull_plate", "armor_slate"),
    "pipe_rust": ("paint_rust", "copper", "hazard_red"),
    "pipe_yellow": ("paint_yellow", "hazard_gold", "tank_yellow"),
    "pipe_red": ("paint_red", "hazard_red", "coverall_orange"),
    "pipe_dark": ("gunmetal", "hull_liner", "armor_slate"),
    "pipe_steel": ("steel", "chrome"),
    "pipe_brass": ("brass", "copper"),
    "pipe_copper": ("copper", "brass"),
    "pipe_grate": ("armor_slate", "gunmetal"),
    "pipe_white": ("pearl_bright", "helmet_white"),
    "air_glass": ("canopy_glass", "visor_aqua"),
}


def mat(alias: str) -> str:
    if alias in PALETTE:
        return alias
    for candidate in _MAT_PREFS.get(alias, ()):
        if candidate in PALETTE:
            return candidate
    raise KeyError(f"Unsupported workshop paint alias: {alias}")


_RATTLE_PREFS = {
    "pipe_valve_wheel": ("pipe_valve_wheel", "scuba_valve", "dock_collar"),
    "ship_porthole": ("ship_porthole", "dock_collar", "bolt_ring"),
    "bolt_ring": ("bolt_ring",),
}


def rattle_name(preferred: str) -> str:
    candidates = _RATTLE_PREFS.get(preferred, (preferred,))
    for candidate in candidates:
        if (MACHINED / f"{candidate}.glb").is_file():
            return candidate
    raise FileNotFoundError(f"No local workshop mesh for {preferred}")


def stage_geometry(b: AAABench, category: str):
    # Export procedural geometry without relying on a stock asset cache.
    return b.export_stage({"category": category})


def esu(e: float, s: float, u: float) -> tuple[float, float, float]:
    """Convert tactical East/South/Up (x, y_south, z_up) to Blender (x, -y, z)."""
    return (float(e), -float(s), float(u))


def esu_block(
    b: AAABench,
    name: str,
    paint: str,
    e: float,
    s: float,
    u_bot: float,
    we: float,
    ds: float,
    hu: float,
    bevel: float = 0.018,
    yaw_deg: float = 0.0,
    rot_esu: tuple[float, float, float] | None = None,
    segs: int = 2,
    sharp: float = 36.0,
):
    """Add a bevelled box anchored at center (e, s) and bottom elevation u_bot."""
    we = max(float(we), 0.022)
    ds = max(float(ds), 0.022)
    hu = max(float(hu), 0.022)
    bv = min(float(bevel), we * 0.28, ds * 0.28, hu * 0.28)
    if rot_esu is not None:
        rx, ry, rz = rot_esu
        rot = (rx, -ry, -rz)
    elif abs(yaw_deg) > 1e-4:
        rot = (0.0, 0.0, -float(yaw_deg))
    else:
        rot = None
    return b.block(
        name,
        mat(paint),
        (float(e), -float(s), float(u_bot) + hu * 0.5),
        (we, ds, hu),
        bevel=bv,
        rot=rot,
        segs=segs,
        sharp=sharp,
    )


def esu_cyl(
    b: AAABench,
    name: str,
    paint: str,
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    r0: float,
    r1: float | None = None,
    segs: int = 16,
    sharp: float = 42.0,
):
    """Watertight flat-capped tapered cylinder between two ESU points."""
    a = np.array(esu(*p0), dtype=np.float64)
    c = np.array(esu(*p1), dtype=np.float64)
    axis = c - a
    length = float(np.linalg.norm(axis))
    if length < 1e-4:
        return None
    r0 = max(float(r0), 0.008)
    r1 = max(float(r0 if r1 is None else r1), 0.008)
    t_hat = axis / length
    ref = np.array([1.0, 0.0, 0.0]) if abs(t_hat[0]) < 0.8 else np.array([0.0, 1.0, 0.0])
    u_hat = np.cross(t_hat, ref)
    u_hat /= np.linalg.norm(u_hat)
    v_hat = np.cross(t_hat, u_hat)

    # Slight end bevel rings for crisp specular highlights & manifold caps
    bevel_frac = min(0.06, 0.015 / length)
    stations = [
        (a, r0 * 0.92),
        (a + axis * bevel_frac, r0),
        (c - axis * bevel_frac, r1),
        (c, r1 * 0.92),
    ]
    rings = []
    for ctr, rad in stations:
        rings.append(
            [
                ctr + (u_hat * math.cos(math.tau * j / segs) + v_hat * math.sin(math.tau * j / segs)) * rad
                for j in range(segs)
            ]
        )
    return b.skin(name, mat(paint), rings, sharp=sharp)


def esu_tube(
    b: AAABench,
    name: str,
    paint: str,
    pts_esu: list[tuple[float, float, float]],
    radius: float | list[float],
    segs: int = 14,
):
    """Swept circular pipe/hose along ESU 3D polyline."""
    pts_b = [esu(*p) for p in pts_esu]
    return b.tube(name, mat(paint), pts_b, radius=radius, segs=segs)


def esu_rattle(
    b: AAABench,
    shape: str,
    paint: str,
    e: float,
    s: float,
    u: float,
    size: tuple[float, float, float],
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    sharp: float = 28.0,
):
    """Place a verified watertight Rattle CSG part at ESU center (e, s, u)."""
    return b.rattle(
        rattle_name(shape),
        mat(paint),
        esu(e, s, u),
        size,
        rot=rot,
        sharp=sharp,
    )


def esu_profile_solid(
    b: AAABench,
    name: str,
    paint: str,
    cross_section_esu_fn,
    u_stations: list[float],
    sharp: float = 36.0,
):
    """Sweep a closed non-self-intersecting ESU polygon ring along u_stations."""
    rings = [[esu(*p) for p in cross_section_esu_fn(u)] for u in u_stations]
    return b.skin(name, mat(paint), rings, sharp=sharp)


def temple_paints() -> dict[str, str]:
    return {
        "pyr_stone": "hull_teal",
        "pyr_dark": "alien_deep",
        "pyr_light": "pearl_hull",
        "pyr_sand": "pearl_belly",
        "pyr_moss": "palm_leaf",
        "gold": "brass",
        "bronze": "alien_copper",
        "copper": "copper",
        "steel": "steel",
        "gunmetal": "gunmetal",
        "coral": "palm_leaf_bright",
        "glow_cyan": "glow_cyan",
        "glow_ice": "glow_ice",
        "glow_amber": "glow_amber",
        "glow_lime": "glow_lime",
        "glow_red": "glow_red",
        "glow_violet": "glow_violet",
        "glow_white": "glow_white",
    }


def has_rattle(name: str) -> bool:
    return (MACHINED / f"{name}.glb").is_file()


def rattle_glyph(b: AAABench, paint: str, pos, size, rot=(0.0, 0.0, 0.0)):
    part = "carved_glyph_medallion" if has_rattle("carved_glyph_medallion") else "alien_grav_iris"
    if not has_rattle(part):
        raise FileNotFoundError("Workshop is missing the shared glyph mesh")
    return b.rattle(part, paint, pos, size, rot=rot)


def add_barnacle_cluster(
    b: AAABench,
    prefix: str,
    x: float,
    y: float,
    z: float,
    stone_paint: str,
    coral_paint: str,
    seed: int = 0,
    scale: float = 1.0,
):
    """Add a small grounded underwater encrustation cluster (sea-barnacles / coral polyps)."""
    for i in range(3):
        ang = seed * 1.7 + i * 2.15
        r = (0.04 + 0.025 * (i % 2)) * scale
        dx = math.cos(ang) * 0.055 * scale
        dy = math.sin(ang) * 0.055 * scale
        h = (0.045 + 0.02 * (i == 0)) * scale
        b.lathe_z(
            f"{prefix}_Barn_{i}",
            coral_paint if i == 0 else stone_paint,
            [(r, z - 0.01), (r * 0.92, z + h * 0.55), (r * 0.55, z + h)],
            center=(x + dx, y + dy, 0.0),
            segs=10,
            sharp=34.0,
        )


def build_flagstone_floor(
    b: AAABench,
    z_lo: float,
    z_hi: float,
    main_paint: str,
    dark_paint: str,
    light_paint: str,
    trim_paint: str,
    *,
    variant: int = 0,
    glow_paint: str | None = None,
    medallion: bool = False,
    grid_n: int = 2,
    border_inlay: bool = True,
    x0: float = 0.0,
    x1: float = 2.0,
    y0: float = -2.0,
    y1: float = 0.0,
):
    """Watertight carved stone temple floor slab with beveled flagstones, mortar reveals & inlays."""
    cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
    sx, sy = x1 - x0, y1 - y0
    thk = max(z_hi - z_lo, 0.06)
    slab_top = z_hi - min(0.032, thk * 0.28)
    # Continuous dark mortar sub-slab spanning exact tile edges (zero gaps between tiles!)
    b.block(
        "Floor_SubSlab",
        dark_paint,
        (cx, cy, 0.5 * (z_lo + slab_top)),
        (sx, sy, max(slab_top - z_lo, 0.03)),
        bevel=min(0.008, (slab_top - z_lo) * 0.22),
    )

    # Top beveled stone flagstones with crisp mortar shadow lines
    flag_h = max(z_hi - slab_top + 0.008, 0.028)
    flag_zc = z_hi - flag_h * 0.5
    gap = 0.022
    cell_x = (sx - gap * (grid_n + 1)) / grid_n
    cell_y = (sy - gap * (grid_n + 1)) / grid_n
    for ix in range(grid_n):
        for iy in range(grid_n):
            fx = x0 + gap + (ix + 0.5) * cell_x + ix * gap
            fy = y0 + gap + (iy + 0.5) * cell_y + iy * gap
            p = light_paint if (ix + iy + variant) % 3 == 0 else main_paint
            b.block(
                f"Flag_{ix}_{iy}",
                p,
                (fx, fy, flag_zc),
                (cell_x, cell_y, flag_h),
                bevel=min(0.012, flag_h * 0.34),
            )

    # Optional perimeter inlaid bronze reglet border & corner anchor pins
    if border_inlay and sx >= 1.8 and sy >= 1.8:
        inlay_z = z_hi - 0.006
        for s in (-1, 1):
            b.block(
                f"Reglet_X_{s}", trim_paint, (cx, cy + s * 0.86, inlay_z), (1.76, 0.036, 0.014), bevel=0.004
            )
            b.block(
                f"Reglet_Y_{s}", trim_paint, (cx + s * 0.86, cy, inlay_z), (0.036, 1.76, 0.014), bevel=0.004
            )
        for sx_i in (-1, 1):
            for sy_i in (-1, 1):
                b.block(
                    f"Pin_{sx_i}_{sy_i}",
                    trim_paint,
                    (cx + sx_i * 0.86, cy + sy_i * 0.86, z_hi - 0.004),
                    (0.085, 0.085, 0.018),
                    bevel=0.005,
                    rot=(0, 0, 45),
                )

    if medallion:
        rattle_glyph(b, trim_paint, (cx, cy, z_hi - 0.010), (0.88, 0.88, 0.026))
        if glow_paint:
            b.lathe_z(
                "Center_Rune",
                glow_paint,
                [(0.02, z_hi - 0.012), (0.16, z_hi - 0.012), (0.16, z_hi - 0.001), (0.02, z_hi - 0.001)],
                center=(cx, cy, 0.0),
                segs=16,
            )
    elif glow_paint and variant % 2 == 1:
        b.block(
            "Center_Diamond",
            trim_paint,
            (cx, cy, z_hi - 0.006),
            (0.46, 0.46, 0.016),
            bevel=0.005,
            rot=(0, 0, 45),
        )
        b.block(
            "Center_Glyph",
            glow_paint,
            (cx, cy, z_hi - 0.003),
            (0.22, 0.22, 0.014),
            bevel=0.004,
            rot=(0, 0, 45),
        )


def build_relief_wall(
    b: AAABench,
    axis: str,  # 'N' (y near 0), 'S' (y near -2), 'W' (x near 0), 'E' (x near 2)
    center_offset: float,  # y center for N/S, x center for W/E
    thickness: float,
    z_lo: float,
    z_hi: float,
    stone_paint: str,
    dark_paint: str,
    light_paint: str,
    trim_paint: str,
    *,
    glow_paint: str | None = None,
    medallion: bool = True,
    motif: str = "relief",  # "relief" | "alcove" | "frieze"
    variant: int = 0,
):
    """Double-sided carved ancient temple relief wall with pilasters, recessed frieze & Rattle medallion."""
    along_x = axis in ("N", "S")
    rot_z = 0.0 if along_x else 90.0
    h = z_hi - z_lo

    def p_pos(u: float, v: float, z: float):
        # u in [-1, 1] along wall span [0..2], v normal to wall from center_offset
        if along_x:
            return (1.0 + u, center_offset + v, z)
        return (center_offset + v, -1.0 + u, z)

    def add_b(
        name: str,
        paint: str,
        u: float,
        v: float,
        z: float,
        su: float,
        sv: float,
        sz: float,
        bevel: float = 0.016,
    ):
        b.block(
            name,
            paint,
            p_pos(u, v, z),
            (su, sv, sz),
            bevel=min(bevel, su * 0.34, sv * 0.34, sz * 0.34),
            rot=(0, 0, rot_z),
        )

    core_t = max(thickness * 0.62, 0.11)
    # Full-span wall backing & heavy base dado + cornice entablature
    add_b("Wall_Core", dark_paint, 0.0, 0.0, z_lo + h * 0.5, 2.00, core_t, h, bevel=0.012)
    add_b("Wall_Dado", stone_paint, 0.0, 0.0, z_lo + 0.22, 2.00, thickness * 0.88, 0.44, bevel=0.018)
    add_b("Wall_Dado_Trim", trim_paint, 0.0, 0.0, z_lo + 0.46, 1.98, thickness * 0.94, 0.06, bevel=0.012)
    add_b("Wall_Cornice", light_paint, 0.0, 0.0, z_hi - 0.13, 2.00, thickness * 0.96, 0.26, bevel=0.020)
    add_b("Wall_Crown_Band", trim_paint, 0.0, 0.0, z_hi - 0.29, 1.98, thickness * 0.88, 0.07, bevel=0.012)

    # Twin flanking fluted corner pilasters (full height)
    for su_s in (-1, 1):
        add_b(
            f"Pilaster_{su_s}",
            light_paint,
            su_s * 0.88,
            0.0,
            z_lo + h * 0.5,
            0.22,
            thickness * 0.96,
            h - 0.04,
            bevel=0.022,
        )
        for zb in (z_lo + 0.36, z_hi - 0.36):
            add_b(
                f"Pil_Ring_{su_s}_{zb:.1f}",
                trim_paint,
                su_s * 0.88,
                0.0,
                zb,
                0.25,
                thickness * 1.00,
                0.08,
                bevel=0.014,
            )

    # Sculpted double-sided central relief panels (both faces!)
    face_off = core_t * 0.5 + 0.024
    for side in (-1, 1):
        v_face = side * face_off
        if motif == "alcove":
            # 4 deeply carved vertical temple flute bays with glowing rune strips
            for j in range(4):
                uj = -0.54 + j * 0.36
                add_b(
                    f"Alcove_Frame_{side}_{j}",
                    stone_paint,
                    uj,
                    v_face,
                    z_lo + h * 0.52,
                    0.26,
                    0.055,
                    1.32,
                    bevel=0.014,
                )
                add_b(
                    f"Alcove_Rib_{side}_{j}",
                    trim_paint if j % 2 else light_paint,
                    uj,
                    v_face + side * 0.022,
                    z_lo + h * 0.52,
                    0.09,
                    0.036,
                    1.16,
                    bevel=0.008,
                )
                if glow_paint and j in (1, 2):
                    add_b(
                        f"Alcove_Glow_{side}_{j}",
                        glow_paint,
                        uj,
                        v_face + side * 0.032,
                        z_lo + h * 0.52,
                        0.032,
                        0.022,
                        0.96,
                        bevel=0.006,
                    )
        elif motif == "frieze":
            # Classical Mu hieroglyphic/figure temple bas-relief: 5 vertical sculpted stelae + horizontal frieze lintel
            add_b(
                f"Frieze_Panel_{side}", stone_paint, 0.0, v_face, z_lo + 1.24, 1.56, 0.042, 1.42, bevel=0.014
            )
            for j in range(5):
                uj = -0.60 + j * 0.30
                fh = 0.86 + 0.16 * math.sin((j + variant) * 1.3)
                add_b(
                    f"Relief_Fig_{side}_{j}",
                    light_paint if j % 2 == 0 else trim_paint,
                    uj,
                    v_face + side * 0.024,
                    z_lo + 1.16,
                    0.16,
                    0.040,
                    fh,
                    bevel=0.012,
                )
                # Sculpted crown/head crest on each relief pillar
                add_b(
                    f"Relief_Cap_{side}_{j}",
                    trim_paint,
                    uj,
                    v_face + side * 0.028,
                    z_lo + 1.16 + fh * 0.5 + 0.06,
                    0.19,
                    0.044,
                    0.10,
                    bevel=0.010,
                )
            if glow_paint:
                add_b(
                    f"Frieze_Rune_{side}",
                    glow_paint,
                    0.0,
                    v_face + side * 0.022,
                    z_hi - 0.42,
                    1.42,
                    0.024,
                    0.045,
                    bevel=0.008,
                )
        else:
            # Horizontal ashlar courses + central recessed temple seal & Rattle glyph medallion
            for ci in range(3):
                cz = z_lo + 0.78 + ci * 0.48
                add_b(
                    f"Wall_Course_{side}_{ci}",
                    stone_paint if ci % 2 == 0 else light_paint,
                    0.0,
                    v_face,
                    cz,
                    1.54,
                    0.045,
                    0.42,
                    bevel=0.014,
                )
            if medallion:
                mz = z_lo + h * 0.56
                add_b(
                    f"Med_Frame_{side}",
                    dark_paint,
                    0.0,
                    v_face + side * 0.016,
                    mz,
                    0.72,
                    0.048,
                    0.72,
                    bevel=0.016,
                )
                rattle_glyph(
                    b,
                    trim_paint,
                    p_pos(0.0, v_face + side * 0.036, mz),
                    (0.58, 0.58, 0.042),
                    rot=(90, 0, rot_z),
                )
                if glow_paint:
                    add_b(
                        f"Med_Core_{side}",
                        glow_paint,
                        0.0,
                        v_face + side * 0.052,
                        mz,
                        0.16,
                        0.026,
                        0.16,
                        bevel=0.008,
                    )
