"""Pipeline station decks, pressure hulls and bulkhead walls."""

from __future__ import annotations
import math, random
from aaa_forge import AAABench
from scenery_shared import esu_block, esu_cyl, esu_profile_solid, esu_rattle, esu_tube, stage_geometry


def _deck_tile(i: int):
    """Deck & floor plates: PIPES_00, 21, 22, 23, 24, 50."""
    labels = {
        0: "Pipeline Deck Plate East-West Trench (AAA 4K)",
        21: "Pipeline Bearing Sub-Floor Plate (AAA 4K)",
        22: "Pipeline Deck Plate Cross Trench (AAA 4K)",
        23: "Pipeline Rust-Patina Grating Walkway (AAA 4K)",
        24: "Pipeline Gunmetal Grating Walkway (AAA 4K)",
        50: "Pipeline Deck Plate North-South Trench (AAA 4K)",
    }
    b = AAABench(f"PIPES_{i:02d}", labels[i])
    b.set_node("Hull", (0.0, 0.0, 0.0))

    if i == 21:
        # Flush internal bearing deck slab: yUp=[-0.08..0.01]
        esu_block(b, "SubDeck_Base", "pipe_dark", 1.0, 1.0, -0.08, 2.0, 2.0, 0.065, bevel=0.008)
        for ix in (0.5, 1.5):
            for iy in (0.5, 1.5):
                esu_block(
                    b,
                    f"Plate_{ix:.1f}_{iy:.1f}",
                    "pipe_grate",
                    ix,
                    iy,
                    -0.016,
                    0.96,
                    0.96,
                    0.026,
                    bevel=0.006,
                )
        for bx in (0.14, 1.86):
            for by in (0.14, 1.86):
                esu_cyl(
                    b,
                    f"Bolt_{bx:.1f}_{by:.1f}",
                    "pipe_steel",
                    (bx, by, -0.02),
                    (bx, by, 0.012),
                    0.032,
                    segs=8,
                )
    elif i in (23, 24):
        # Industrial ribbed grating walkway: yUp=[-0.09..0.12]
        base_m = "pipe_rust" if i == 23 else "pipe_dark"
        slat_m = "pipe_body" if i == 23 else "pipe_grate"
        rail_m = "pipe_brass" if i == 23 else "pipe_steel"
        esu_block(b, "Grate_Pan", base_m, 1.0, 1.0, -0.09, 2.0, 2.0, 0.155, bevel=0.012)
        for k in range(9):
            sy = (k + 0.5) * 2.0 / 9.0
            esu_block(b, f"Grate_Slat_{k}", slat_m, 1.0, sy, 0.062, 1.98, 0.176, 0.032, bevel=0.007)
        for sx in (0.11, 1.89):
            esu_block(b, f"Side_Runner_{sx:.2f}", rail_m, sx, 1.0, 0.088, 0.075, 2.0, 0.024, bevel=0.005)
            for sy in (0.18, 1.0, 1.82):
                esu_cyl(
                    b,
                    f"Deck_Bolt_{sx:.2f}_{sy:.2f}",
                    "pipe_steel",
                    (sx, sy, 0.088),
                    (sx, sy, 0.122),
                    0.028,
                    segs=8,
                )
        # Subtle under-grate central hydraulic pipe glimpsed between slats
        esu_cyl(b, "Under_Conduit", "pipe_copper", (1.0, 0.06, 0.045), (1.0, 1.94, 0.045), 0.032, segs=10)
    else:
        # Heavy bolted quad pressure-station deck plate (00, 22, 50): yUp=[-0.09..0.14]
        esu_block(b, "Deck_Subslab", "pipe_yellow", 1.0, 1.0, -0.09, 2.0, 2.0, 0.168, bevel=0.012)
        for ix, px in enumerate((0.44, 1.56)):
            for iy, py in enumerate((0.44, 1.56)):
                esu_block(
                    b, f"Quad_Plate_{ix}_{iy}", "pipe_body", px, py, 0.074, 0.84, 0.84, 0.056, bevel=0.016
                )
                esu_rattle(b, "bolt_ring", "pipe_steel", px, py, 0.128, (0.28, 0.28, 0.026))
                # Corner traction ribs
                for rx in (-0.28, 0.28):
                    esu_block(
                        b,
                        f"Rib_{ix}_{iy}_{rx:+.2f}",
                        "pipe_grate",
                        px + rx,
                        py,
                        0.122,
                        0.06,
                        0.52,
                        0.018,
                        bevel=0.005,
                    )
        if i != 50:
            # East-west hazard conduit trench cover
            esu_block(b, "Trench_EW", "pipe_red", 1.0, 1.0, 0.076, 2.0, 0.28, 0.030, bevel=0.007)
            for tx in (0.25, 0.75, 1.25, 1.75):
                esu_block(
                    b,
                    f"Trench_Clip_EW_{tx:.2f}",
                    "pipe_steel",
                    tx,
                    1.0,
                    0.098,
                    0.08,
                    0.30,
                    0.020,
                    bevel=0.004,
                )
        if i != 0:
            # North-south hazard conduit trench cover
            esu_block(b, "Trench_NS", "pipe_red", 1.0, 1.0, 0.094, 0.28, 2.0, 0.028, bevel=0.007)
            for ty in (0.25, 0.75, 1.25, 1.75):
                esu_block(
                    b,
                    f"Trench_Clip_NS_{ty:.2f}",
                    "pipe_steel",
                    1.0,
                    ty,
                    0.114,
                    0.30,
                    0.08,
                    0.020,
                    bevel=0.004,
                )
        if i == 22:
            esu_rattle(b, "bolt_ring", "pipe_brass", 1.0, 1.0, 0.128, (0.34, 0.34, 0.028))

    stage_geometry(b, "pipes_station")


def _pressure_hull(i: int):
    """Rolled-shoulder pressure hull walls & 90-deg corners:
    Corners: 01, 04, 13, 20.
    Straight walls: 02, 03, 05, 06, 11, 14, 15 (12 already done).
    """
    corner = i in (1, 4, 13, 20)
    is_port = i in (3, 6, 12, 15)
    role = (
        "Corner Pressure Shell"
        if corner
        else ("Viewport Pressure Hull" if is_port else "Locker Pressure Hull")
    )
    b = AAABench(f"PIPES_{i:02d}", f"Pipeline Station {role} (AAA 4K)")
    b.set_node("Hull", (0.0, 0.0, 0.0))

    def hull(u: float, r: float, h: float) -> tuple[float, float, float]:
        if corner:
            ang = math.pi * u / 4.0
            cx, cy = r * math.cos(ang), r * math.sin(ang)
            return (2.0 - cx if i in (1, 13) else cx, 2.0 - cy if i in (1, 4) else cy, h)
        if i in (2, 3):
            return (u, 2.0 - r, h)
        if i in (5, 6):
            return (r, u, h)
        if i in (11, 12):
            return (2.0 - r, u, h)
        return (u, r, h)

    # Smooth rolled-shoulder pressure hull cross-section (convex 15-vertex polygon)
    r_inner = 0.085 if corner else 0.005
    outer_arc = [
        (r_inner, 0.020),
        (1.68, 0.020),
        (1.90, 0.22),
        (1.94, 0.45),
        (1.94, 1.16),
    ]
    outer_arc += [
        (0.70 + 1.24 * math.cos(a * math.pi / 20.0), 1.16 + 1.24 * math.sin(a * math.pi / 20.0))
        for a in range(1, 11)
    ]
    outer_arc += [(r_inner, 2.40)]

    if corner:
        # Swept 90-degree solid curved pressure hull shoulder
        u_steps = [2.0 * j / 12.0 for j in range(13)]
        esu_profile_solid(
            b,
            "Hull_Corner_Shell",
            "pipe_yellow",
            lambda u: [hull(u, r, z) for r, z in outer_arc],
            u_steps,
            sharp=38.0,
        )
        # Inner steel spine column closing the r=0..0.09 corner seam
        px = 2.0 if i in (1, 13) else 0.0
        py = 2.0 if i in (1, 4) else 0.0
        esu_cyl(b, "Corner_Spine", "pipe_rust", (px, py, 0.02), (px, py, 2.40), 0.092, segs=18)
        for rz in (0.14, 1.20, 2.28):
            esu_cyl(
                b,
                f"Spine_Collar_{rz:.1f}",
                "pipe_dark",
                (px, py, rz - 0.05),
                (px, py, rz + 0.05),
                0.115,
                segs=16,
            )
        # 3 sculpted external circumferential weld-ribs hugging the curved shoulder
        for u_rib in (0.16, 1.00, 1.84):
            rib_pts = [hull(u_rib, r + 0.022, z) for r, z in outer_arc[2:-1]]
            esu_tube(b, f"Ext_Rib_{u_rib:.2f}", "pipe_rust", rib_pts, radius=0.044, segs=10)
        # Base armor rub-rail band following the lower skirt arc
        skirt_pts = [hull(2.0 * j / 10.0, 1.93, 0.48) for j in range(11)]
        esu_tube(b, "Base_RubRail", "pipe_dark", skirt_pts, radius=0.052, segs=10)
        stage_geometry(b, "pipes_station")
        return

    # Straight hull section: solid rolled pressure hull shell with recessed flange seams
    u_steps = [0.0, 0.08, 0.15, 1.85, 1.92, 2.0]
    esu_profile_solid(
        b, "Hull_Body", "pipe_yellow", lambda u: [hull(u, r, z) for r, z in outer_arc], u_steps, sharp=36.0
    )

    # Heavy external stiffening arch ribs at ends & mid-band
    for u_rib in (0.14, 1.86):
        rib_pts = [hull(u_rib, r + 0.020, z) for r, z in outer_arc[2:-1]]
        esu_tube(b, f"Arch_Rib_{u_rib:.2f}", "pipe_rust", rib_pts, radius=0.046, segs=10)
    # Horizontal lower armor trim rail + upper shoulder band
    esu_tube(
        b,
        "Lower_Trim_Bar",
        "pipe_dark",
        [hull(0.02, 1.95, 0.42), hull(1.98, 1.95, 0.42)],
        radius=0.044,
        segs=10,
    )
    esu_tube(
        b,
        "Shoulder_Trim_Bar",
        "pipe_red",
        [hull(0.02, 1.92, 1.32), hull(1.98, 1.92, 1.32)],
        radius=0.036,
        segs=10,
    )

    # Orientation helpers for attaching interior/exterior boxes & Rattle parts
    swap_xy = i in (5, 6, 11, 12)
    # Outward normal direction of r=+1 in Blender (X, Y, Z) -> for Rattle rot
    if i in (2, 3):  # r goes -s (+Y in Blender); outer face points +Y (north), inner points -Y (south)
        ext_rot = (-90.0, 0.0, 0.0)
        int_rot = (90.0, 0.0, 0.0)
    elif i in (5, 6):  # r goes +e (+X in Blender); outer points +X, inner points -X
        ext_rot = (0.0, 90.0, 0.0)
        int_rot = (0.0, -90.0, 0.0)
    elif i in (11, 12):  # r goes -e (-X in Blender); outer points -X, inner points +X
        ext_rot = (0.0, -90.0, 0.0)
        int_rot = (0.0, 90.0, 0.0)
    else:  # 14, 15: r goes +s (-Y in Blender); outer points -Y, inner points +Y
        ext_rot = (90.0, 0.0, 0.0)
        int_rot = (-90.0, 0.0, 0.0)

    def shell_box(
        name: str,
        paint: str,
        u: float,
        r: float,
        z_bot: float,
        w_u: float,
        d_r: float,
        h: float,
        bev: float = 0.015,
    ):
        e, s, z = hull(u, r, z_bot)
        we, ds = (d_r, w_u) if swap_xy else (w_u, d_r)
        esu_block(b, name, paint, e, s, z, we, ds, h, bevel=bev)

    # Interior pressure-liner backing + twin end bulkhead ribs + 3 horizontal conduit pipes
    shell_box("Int_Liner", "pipe_steel", 1.0, 0.035, 0.14, 1.96, 0.11, 2.18, bev=0.012)
    for u_rib in (0.11, 1.89):
        shell_box(f"Int_Rib_{u_rib:.2f}", "pipe_dark", u_rib, 0.005, 0.10, 0.10, 0.19, 2.26, bev=0.014)
    for idx_p, (hz, pmat) in enumerate([(0.20, "pipe_dark"), (0.33, "pipe_copper"), (2.16, "pipe_rust")]):
        esu_cyl(
            b, f"Int_Conduit_{idx_p}", pmat, hull(0.02, -0.048, hz), hull(1.98, -0.048, hz), 0.048, segs=12
        )

    if is_port:
        # Interior illuminated pipeline telemetry bay + gauges + valves
        shell_box("Tel_Housing", "pipe_dark", 1.0, -0.035, 1.04, 1.54, 0.14, 0.72, bev=0.02)
        shell_box("Tel_Screen", "glow_cyan", 1.0, -0.115, 1.16, 1.18, 0.04, 0.44, bev=0.008)
        shell_box("Tel_Header", "glow_white", 1.0, -0.125, 1.62, 1.12, 0.035, 0.06, bev=0.006)
        for u_bar in (0.32, 1.68):
            shell_box(
                f"Tel_Guard_{u_bar:.2f}", "pipe_steel", u_bar, -0.135, 1.12, 0.055, 0.06, 0.56, bev=0.008
            )
        # Exterior heavy bolted Rattle ship_porthole + recessed armored glass + valve wheel!
        pe, ps, pz = hull(1.0, 1.94, 0.94)
        esu_rattle(b, "ship_porthole", "pipe_steel", pe, ps, pz, (1.06, 1.06, 0.16), rot=ext_rot)
        ge, gs, gz = hull(1.0, 1.97, 0.94)
        esu_cyl(b, "Port_Glass", "air_glass", hull(1.0, 1.88, 0.94), hull(1.0, 1.99, 0.94), 0.36, segs=24)
        ve, vs, vz = hull(1.56, -0.11, 0.72)
        esu_rattle(b, "pipe_valve_wheel", "pipe_red", ve, vs, vz, (0.28, 0.28, 0.10), rot=int_rot)
    else:
        # Interior dual marine dive/equipment lockers with louvered vents & handles
        for idx_l, u_loc in enumerate((0.55, 1.45)):
            shell_box(f"Locker_{idx_l}", "pipe_body", u_loc, -0.030, 0.46, 0.78, 0.11, 1.44, bev=0.018)
            le, ls, lz = hull(u_loc, -0.095, 1.56)
            esu_rattle(b, "hull_vent_louvre", "pipe_dark", le, ls, lz, (0.52, 0.28, 0.05), rot=int_rot)
            shell_box(
                f"Locker_Handle_{idx_l}",
                "pipe_steel",
                u_loc + (0.24 if idx_l == 0 else -0.24),
                -0.10,
                0.96,
                0.05,
                0.05,
                0.22,
                bev=0.008,
            )
        # Exterior recessed heavy louver intake bay + twin bolt plates
        shell_box("Ext_Vent_Frame", "pipe_rust", 1.0, 1.93, 0.54, 1.48, 0.09, 0.52, bev=0.014)
        ee, es, ez = hull(1.0, 1.98, 0.80)
        esu_rattle(b, "hull_vent_louvre", "pipe_dark", ee, es, ez, (1.32, 0.42, 0.06), rot=ext_rot)

    stage_geometry(b, "pipes_station")


def _bulkhead_wall(i: int):
    """Interior bulkhead walls, pressure doors, observation windows & wall wreck:
    07, 08, 09, 10, 16, 17, 18, 19, 27, 28, 29.
    """
    west = i in (7, 10, 16, 27)
    is_door_closed = i in (7, 18)
    is_door_open = i in (10, 19)
    is_window = i in (27, 28)
    is_wreck = i == 29

    label_map = {
        7: "West Double Pressure Bulkhead Door (AAA 4K)",
        18: "North Double Pressure Bulkhead Door (AAA 4K)",
        10: "West Open Pressure Bulkhead Frame (AAA 4K)",
        19: "North Open Pressure Bulkhead Frame (AAA 4K)",
        27: "West Reinforced Bulkhead Viewport Wall (AAA 4K)",
        28: "North Reinforced Bulkhead Viewport Wall (AAA 4K)",
        29: "North Shattered Bulkhead Wall Ruin (AAA 4K)",
    }
    b = AAABench(f"PIPES_{i:02d}", label_map.get(i, f"Pipeline Interior Bulkhead Wall {i:02d} (AAA 4K)"))
    b.set_node("Hull", (0.0, 0.0, 0.0))

    def wbox(
        name: str,
        paint: str,
        u: float,
        z_bot: float,
        w: float,
        h: float,
        d: float = 0.14,
        v: float = 0.08,
        bev: float = 0.012,
    ):
        if west:
            esu_block(b, name, paint, v, u, z_bot, d, w, h, bevel=bev)
        else:
            esu_block(b, name, paint, u, v, z_bot, w, d, h, bevel=bev)

    def wrat(
        shape: str,
        paint: str,
        u: float,
        z: float,
        v: float,
        size: tuple[float, float, float],
        face_pos: bool = True,
    ):
        if west:
            rot = (0.0, 90.0 if face_pos else -90.0, 0.0)
            esu_rattle(b, shape, paint, v, u, z, size, rot=rot)
        else:
            rot = (90.0 if face_pos else -90.0, 0.0, 0.0)
            esu_rattle(b, shape, paint, u, v, z, size, rot=rot)

    if is_wreck:
        # Shattered north wall stubs: x:[0.04..1.89], yUp:[0.09..0.52], zS:[0.01..0.15]
        rng = random.Random(f"PIPES_WRECK_{i}")
        for idx, (u, w, h) in enumerate(
            [
                (0.20, 0.30, 0.42),
                (0.56, 0.32, 0.24),
                (1.02, 0.22, 0.16),
                (1.42, 0.30, 0.36),
                (1.74, 0.28, 0.28),
            ]
        ):
            wbox(
                f"Stub_{idx}", "pipe_rust" if idx % 2 == 0 else "pipe_dark", u, 0.09, w, h, d=0.13, bev=0.014
            )
        for idx, (u, h) in enumerate([(0.28, 0.48), (0.62, 0.34), (1.46, 0.44), (1.72, 0.38)]):
            p0 = (u, 0.08, 0.12)
            p1 = (u + rng.uniform(-0.04, 0.04), 0.08 + rng.uniform(-0.03, 0.03), h)
            esu_cyl(b, f"Rebar_{idx}", "pipe_steel", p0, p1, 0.016, segs=8)
        stage_geometry(b, "pipes_station")
        return

    if is_door_closed or is_door_open:
        # Heavy armored bulkhead door surround (both open and closed)
        for idx, u_jamb in enumerate((0.095, 1.905)):
            wbox(f"Jamb_{idx}", "pipe_dark", u_jamb, 0.0, 0.19, 2.40, d=0.20, bev=0.018)
        wbox("Lintel", "pipe_rust", 1.0, 2.20, 1.66, 0.20, d=0.21, bev=0.016)
        wbox("Threshold", "pipe_yellow", 1.0, 0.04, 1.66, 0.07, d=0.21, bev=0.012)
        if is_door_closed:
            for idx, u_leaf in enumerate((0.57, 1.43)):
                wbox(f"Leaf_Core_{idx}", "pipe_yellow", u_leaf, 0.11, 0.84, 2.09, d=0.14, bev=0.016)
                wbox(f"Leaf_Frame_{idx}", "pipe_red", u_leaf, 0.34, 0.72, 1.68, d=0.16, bev=0.014)
                wbox(f"Leaf_Inner_{idx}", "pipe_steel", u_leaf, 0.40, 0.60, 1.54, d=0.175, bev=0.012)
                wbox(f"Viewport_{idx}", "air_glass", u_leaf, 1.44, 0.48, 0.38, d=0.19, bev=0.010)
                wbox(f"Push_Bar_{idx}", "pipe_brass", u_leaf, 1.00, 0.54, 0.075, d=0.20, bev=0.010)
            # Central Rattle valve lock wheel on both faces + overhead cyan status beacon!
            for fpos, v_off in ((True, 0.165), (False, -0.005)):
                wrat("pipe_valve_wheel", "pipe_red", 1.0, 1.06, v_off, (0.34, 0.34, 0.06), face_pos=fpos)
            wbox("Status_Beacon", "glow_cyan", 1.0, 2.25, 0.58, 0.08, d=0.22, bev=0.012)
        stage_geometry(b, "pipes_station")
        return

    if is_window:
        # Reinforced bulkhead with open viewport cutout: x/zS=[-0.03..0.18], yUp=[0.03..2.37]
        wbox("Wall_Lower", "pipe_yellow", 1.0, 0.03, 2.0, 0.96, d=0.14, bev=0.014)
        wbox("Wall_Baseboard", "pipe_dark", 1.0, 0.07, 2.0, 0.16, d=0.17, bev=0.012)
        wbox("Wall_Upper", "pipe_yellow", 1.0, 2.04, 2.0, 0.33, d=0.14, bev=0.014)
        wbox("Win_Sill", "pipe_steel", 1.0, 0.94, 2.0, 0.10, d=0.205, bev=0.014)
        wbox("Win_Header", "pipe_steel", 1.0, 2.00, 2.0, 0.085, d=0.195, bev=0.012)
        for idx, u_post in enumerate((0.085, 1.915)):
            wbox(f"Win_Jamb_{idx}", "pipe_yellow", u_post, 1.00, 0.17, 1.06, d=0.15, bev=0.012)
            wbox(
                f"Win_Mullion_{idx}",
                "pipe_dark",
                0.185 if idx == 0 else 1.815,
                1.00,
                0.055,
                1.04,
                d=0.17,
                bev=0.008,
            )
        # Under-sill horizontal steam conduit + valve gauge
        if west:
            esu_cyl(b, "Sill_Pipe", "pipe_copper", (0.165, 0.05, 0.52), (0.165, 1.95, 0.52), 0.028, segs=10)
        else:
            esu_cyl(b, "Sill_Pipe", "pipe_copper", (0.05, 0.165, 0.52), (1.95, 0.165, 0.52), 0.028, segs=10)
        stage_geometry(b, "pipes_station")
        return

    # Solid interior bulkhead wall: 08, 09 (north), 16 (west), 17 (north)
    wbox("Wall_Core", "pipe_body", 1.0, 0.03, 2.0, 2.34, d=0.135, bev=0.012)
    wbox("Baseboard", "pipe_dark", 1.0, 0.07, 2.0, 0.17, d=0.17, bev=0.012)
    wbox("Top_Rail", "pipe_yellow", 1.0, 1.78, 2.0, 0.14, d=0.17, bev=0.012)
    wbox("Crown_Rail", "pipe_dark", 1.0, 2.24, 2.0, 0.13, d=0.17, bev=0.012)
    for idx, u_rib in enumerate((0.10, 0.68, 1.32, 1.90)):
        wbox(f"Stiffener_{idx}", "pipe_grate", u_rib, 0.22, 0.08, 1.58, d=0.165, bev=0.010)
    # Recessed gauge/vent service panel on interior side
    wrat("hull_vent_louvre", "pipe_dark", 1.0, 0.96, 0.155, (0.56, 0.34, 0.04), face_pos=True)
    if i in (8, 9):
        wrat("dive_gauge", "pipe_brass", 0.42, 1.44, 0.155, (0.18, 0.18, 0.04), face_pos=True)
        wrat("pipe_valve_wheel", "pipe_red", 1.58, 1.38, 0.155, (0.28, 0.28, 0.05), face_pos=True)
    else:
        wrat("bolt_ring", "pipe_steel", 1.0, 1.48, 0.155, (0.34, 0.34, 0.04), face_pos=True)

    stage_geometry(b, "pipes_station")


RECIPES = {}
for _i in range(21):
    if _i == 12:
        continue
    if _i == 0:
        _builder = lambda i=_i: _deck_tile(i)
    elif _i in (1, 2, 3, 4, 5, 6, 11, 13, 14, 15, 20):
        _builder = lambda i=_i: _pressure_hull(i)
    else:
        _builder = lambda i=_i: _bulkhead_wall(i)
    RECIPES[f"PIPES_{_i:02d}"] = (_builder, 1.15, 0xAAB10000 + _i)
