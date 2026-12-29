"""Shared AAA 4K geometry helpers, coordinate transforms, and hull profile builders
for the Alien USO Fleet tactical tiles (`UINT1`, `UINT2`, `UINT3`, `UEXT2`, `UEXT3`, `UFOBITS`).

Coordinate convention (exact match to TFTD tactical grid & existing AAA alien tiles):
  Tile normalized coords:
    e in [0..1] east  -> Blender X = 2.0 * e  -> glTF X = 2.0 * e
    s in [0..1] south -> Blender Y = -2.0 * s -> glTF Z = 2.0 * s
    u in [0..1] up    -> Blender Z = 2.4 * u  -> glTF Y = 2.4 * u
"""

from __future__ import annotations

import math
import random
from pathlib import Path

import numpy as np

from aaa_forge import AAABench, CACHE, MACHINED, ROOT

BAKED = CACHE / "fidelity" / "baked"
TX = 2.0
TZ = 2.4
T_HULL = 0.375  # 0.75m outer hull wall thickness in tile fractions
DIAG_SCALE = math.sqrt(0.5)

# Smooth curved TFTD alien USO outer hull cross-section (d_tile, u_level)
HULL_PROFILE = [
    (0.000, 0.000),
    (0.150, 0.058),
    (0.270, 0.110),
    (0.340, 0.162),
    (0.375, 0.240),
    (0.375, 0.800),
    (0.360, 0.850),
    (0.320, 0.895),
    (0.240, 0.930),
    (0.120, 0.955),
    (0.000, 0.960),
]


def has_rattle(name: str) -> bool:
    return (MACHINED / f"{name}.glb").is_file()


def pt(e: float, s: float, u: float = 0.0) -> tuple[float, float, float]:
    """Convert normalized tile (e, s, u) -> Blender (x, y, z) meters."""
    return (e * TX, -s * TX, u * TZ)


def box_esu(
    b: AAABench,
    name: str,
    paint: str,
    e0: float,
    s0: float,
    u0: float,
    e1: float,
    s1: float,
    u1: float,
    bevel: float = 0.014,
    rot: tuple[float, float, float] | None = None,
    sharp: float = 36.0,
):
    """Add a bevelled box specified by normalized tile corner bounds (e0..e1, s0..s1, u0..u1)."""
    lo_e, hi_e = min(e0, e1), max(e0, e1)
    lo_s, hi_s = min(s0, s1), max(s0, s1)
    lo_u, hi_u = min(u0, u1), max(u0, u1)
    cx = (lo_e + hi_e) * 0.5 * TX
    cy = -(lo_s + hi_s) * 0.5 * TX
    cz = (lo_u + hi_u) * 0.5 * TZ
    sx = max((hi_e - lo_e) * TX, 0.012)
    sy = max((hi_s - lo_s) * TX, 0.012)
    sz = max((hi_u - lo_u) * TZ, 0.010)
    bv = min(bevel, sx * 0.34, sy * 0.34, sz * 0.34)
    return b.block(name, paint, (cx, cy, cz), (sx, sy, sz), bevel=bv, rot=rot, segs=2, sharp=sharp)


def prism_esu(
    b: AAABench,
    name: str,
    paint: str,
    pts_es: list[tuple[float, float]],
    u0: float,
    u1: float,
    bevel_xy: float = 0.012,
    bevel_z: float = 0.010,
    sharp: float = 32.0,
    rot: tuple[float, float, float] | None = None,
):
    """Watertight bevelled vertical prism over a convex 2D polygon in (e, s) tile coords.

    Built via `b.skin` with 4 Z-stations so even acute triangular deck/roof plates are
    guaranteed manifold with zero self-intersection and zero flat triangles.
    """
    xy = np.array([(e * TX, -s * TX) for e, s in pts_es], dtype=np.float64)
    # Ensure CCW order in XY so outward normals match positive signed volume
    area2 = 0.0
    for i in range(len(xy)):
        x0, y0 = xy[i]
        x1, y1 = xy[(i + 1) % len(xy)]
        area2 += x0 * y1 - x1 * y0
    if area2 < 0:
        xy = xy[::-1].copy()

    z0, z1 = min(u0, u1) * TZ, max(u0, u1) * TZ
    dz = max(z1 - z0, 0.012)
    ctr = xy.mean(axis=0)
    dists = np.linalg.norm(xy - ctr, axis=1)
    min_r = float(dists.min())
    bxy = min(bevel_xy, min_r * 0.25)
    bz = min(bevel_z, dz * 0.28)

    def _inset(frac: float) -> np.ndarray:
        if frac <= 1e-6:
            return xy
        dirs = ctr - xy
        lens = np.maximum(np.linalg.norm(dirs, axis=1, keepdims=True), 1e-6)
        return xy + (dirs / lens) * frac

    inner = _inset(bxy)
    z_levels = [
        (inner, z0),
        (xy, z0 + bz),
        (xy, z1 - bz),
        (inner, z1),
    ]
    if rot is not None:
        center = (float(ctr[0]), float(ctr[1]), (z0 + z1) * 0.5)
        rings = [
            [(float(p[0] - center[0]), float(p[1] - center[1]), z - center[2]) for p in ring_xy]
            for ring_xy, z in z_levels
        ]
        return b.skin(name, paint, rings, center=center, rot=rot, sharp=sharp)

    rings = [[(float(p[0]), float(p[1]), z) for p in ring_xy] for ring_xy, z in z_levels]
    return b.skin(name, paint, rings, sharp=sharp)


def shard_esu(
    b: AAABench,
    rng: random.Random,
    name: str,
    paint: str,
    e: float,
    s: float,
    u: float,
    size_e: float,
    size_s: float,
    size_u: float,
    tilt_deg: float = 24.0,
    yaw_deg: float | None = None,
):
    """Watertight tilted wreckage shard placed at normalized tile (e, s, u)."""
    cx, cy, cz = pt(e, s, u + size_u * 0.5)
    sx = max(size_e * TX, 0.05)
    sy = max(size_s * TX, 0.05)
    sz = max(size_u * TZ, 0.03)
    rx = rng.uniform(-tilt_deg, tilt_deg)
    ry = rng.uniform(-tilt_deg, tilt_deg)
    rz = rng.uniform(0.0, 360.0) if yaw_deg is None else yaw_deg
    return b.block(name, paint, (cx, cy, cz), (sx, sy, sz), bevel=min(0.014, sx * 0.2, sy * 0.2, sz * 0.25), rot=(rx, ry, rz), segs=2)


def jagged_plate_esu(
    b: AAABench,
    rng: random.Random,
    name: str,
    paint: str,
    e: float,
    s: float,
    u: float,
    radius_tile: float,
    thick_u: float,
    tilt_deg: float = 22.0,
    sides: int = 5,
):
    """Irregular polygonal torn armor plate shard."""
    pts = []
    for i in range(sides):
        ang = math.tau * (i + rng.uniform(-0.22, 0.22)) / sides
        rad = radius_tile * rng.uniform(0.62, 1.0)
        pts.append((e + rad * math.cos(ang), s + rad * math.sin(ang)))
    rx = rng.uniform(-tilt_deg, tilt_deg)
    ry = rng.uniform(-tilt_deg, tilt_deg)
    rz = rng.uniform(0.0, 360.0)
    return prism_esu(b, name, paint, pts, u, u + thick_u, bevel_xy=0.008, bevel_z=0.006, rot=(rx, ry, rz))


def bar_esu(
    b: AAABench,
    name: str,
    paint: str,
    p0_esu: tuple[float, float, float],
    p1_esu: tuple[float, float, float],
    r0_m: float,
    r1_m: float | None = None,
    segs: int = 12,
):
    """Capsule strut / conduit from normalized tile point p0 to p1."""
    return b.capsule(name, paint, pt(*p0_esu), pt(*p1_esu), r0_m, r1_m, segs=segs, rings_cap=3)


def pipe_esu(
    b: AAABench,
    name: str,
    paint: str,
    pts_esu: list[tuple[float, float, float]],
    radius_m: float | list[float],
    segs: int = 12,
):
    """Swept circular pipe/cable through normalized tile points."""
    return b.tube(name, paint, [pt(*p) for p in pts_esu], radius=radius_m, segs=segs)


class HullFace:
    """Parametric curved outer-hull face for UEXT2/UEXT3 tiles matching exact TFTD continuity.

    a, b: plan endpoints in normalized (e, s).
    out: outward normal direction in (e, s).
    sc: cross-section thickness multiplier (1.0 on cardinal edges, sqrt(0.5) on 45-deg diagonals).
    """

    def __init__(self, a: tuple[float, float], b: tuple[float, float], out: tuple[float, float], sc: float = 1.0):
        self.a = a
        self.b = b
        self.sc = sc
        self.length = math.dist(a, b)
        m = math.hypot(*out)
        self.out = (out[0] / m, out[1] / m)
        self.along = ((b[0] - a[0]) / self.length, (b[1] - a[1]) / self.length)
        # Rotation angle around Blender Z so local +X aligns with `along` and local -Y aligns with `out`
        # Blender coords: dx = along[0], dy = -along[1]
        self.yaw_deg = math.degrees(math.atan2(-self.along[1], self.along[0]))
        # Outward normal in Blender XY: (out[0], -out[1])
        self.out_yaw_deg = math.degrees(math.atan2(-self.out[1], self.out[0]))

    def esu(self, f: float, u: float, n: float) -> tuple[float, float, float]:
        """Point at fraction f along [0..1], level u, and signed offset n (tile units) from outer flat face."""
        d = n + T_HULL * self.sc
        return (
            self.a[0] + (self.b[0] - self.a[0]) * f + self.out[0] * d,
            self.a[1] + (self.b[1] - self.a[1]) * f + self.out[1] * d,
            u,
        )

    def pos(self, f: float, u: float, n: float) -> tuple[float, float, float]:
        return pt(*self.esu(f, u, n))

    def n_of(self, d: float) -> float:
        return (d - T_HULL) * self.sc


def north_hull_face() -> HullFace:
    return HullFace((1.0, 0.0), (0.0, 0.0), (0.0, 1.0), 1.0)


def west_hull_face() -> HullFace:
    return HullFace((0.0, 1.0), (0.0, 0.0), (1.0, 0.0), 1.0)


def diag_hull_face() -> HullFace:
    return HullFace((0.0, 1.0), (1.0, 0.0), (1.0, 1.0), DIAG_SCALE)


def shrink_profile(prof: list[tuple[float, float]], dd: float, du: float) -> list[tuple[float, float]]:
    return [(max(0.0, min(d, T_HULL - dd)) if d > 0 else d, min(u, 0.96 - du)) for d, u in prof]


def sweep_hull_section(
    b: AAABench,
    name: str,
    paint: str,
    face: HullFace,
    prof: list[tuple[float, float]],
    f0: float,
    f1: float,
    bevel_f: float = 0.008,
    sharp: float = 36.0,
):
    """Sweep a closed (d, u) hull cross-section along `face` from f0 to f1 with subtle bevelled end rims."""
    span = abs(f1 - f0)
    bf = min(bevel_f / max(face.length, 0.2), span * 0.12)
    # Inset end rings slightly toward centroid of cross-section so end-caps bevel crisply
    pts_du = np.array(prof, dtype=np.float64)
    c_du = pts_du.mean(axis=0)
    inset_prof = [
        (float(d + (c_du[0] - d) * 0.03), float(u + (c_du[1] - u) * 0.015))
        for d, u in prof
    ]
    stations = [
        (f0, inset_prof),
        (f0 + bf, prof),
        (f1 - bf, prof),
        (f1, inset_prof),
    ]
    rings = [
        [face.pos(f, u, face.n_of(d)) for d, u in p]
        for f, p in stations
    ]
    return b.skin(name, paint, rings, sharp=sharp)


def face_box(
    b: AAABench,
    name: str,
    paint: str,
    face: HullFace,
    f0: float,
    f1: float,
    u0: float,
    u1: float,
    n0: float,
    n1: float,
    bevel: float = 0.014,
    sharp: float = 36.0,
):
    """Bevelled rectangular block aligned to a HullFace (f0..f1 along, u0..u1 up, n0..n1 outward)."""
    fc = (f0 + f1) * 0.5
    uc = (u0 + u1) * 0.5
    nc = (n0 + n1) * 0.5
    # Local X along `face.along`, local Y perpendicular (inward = -out or +out)
    sx = max(abs(f1 - f0) * face.length * TX, 0.014)
    sy = max(abs(n1 - n0) * TX, 0.012)
    sz = max(abs(u1 - u0) * TZ, 0.012)
    bv = min(bevel, sx * 0.32, sy * 0.32, sz * 0.32)
    # Note: in Blender, face.yaw_deg rotates local +X to `along` and local +Y to (-out or +out).
    # Since block is symmetric along local Y, rotating around Z by face.yaw_deg aligns X along face and Y along normal!
    return b.block(name, paint, face.pos(fc, uc, nc), (sx, sy, sz), bevel=bv, rot=(0.0, 0.0, face.yaw_deg), segs=2, sharp=sharp)


def face_rattle(
    b: AAABench,
    shape: str,
    paint: str,
    face: HullFace,
    fc: float,
    uc: float,
    nc: float,
    w_along_m: float,
    h_up_m: float,
    depth_n_m: float,
    roll_deg: float = 0.0,
):
    """Mount a Rattle CSG part flush onto a HullFace (Rattle local Z points outward along face normal)."""
    # Rattle parts are authored with their face in local XY and thickness along local Z.
    # Rotating (90, 0, yaw) puts local Z along -Y_local -> aligned with face normal!
    # Check normal sign: local (0, 0, 1) after rot_x(90) -> (0, -1, 0); after rot_z(yaw) -> (sin(yaw), -cos(yaw), 0).
    # We want (0, 0, 1) -> outward normal (out[0], -out[1], 0).
    # sin(ang) = out[0], -cos(ang) = -out[1] => cos(ang) = out[1], sin(ang) = out[0] => ang = atan2(out[0], out[1])!
    z_rot = math.degrees(math.atan2(face.out[0], face.out[1]))
    pos = face.pos(fc, uc, nc)
    return b.rattle(shape, paint, pos, (w_along_m, h_up_m, depth_n_m), rot=(90.0, roll_deg, z_rot))


def face_lathe(
    b: AAABench,
    name: str,
    paint: str,
    face: HullFace,
    fc: float,
    uc: float,
    profile_rn: list[tuple[float, float]],
    segs: int = 36,
    squash_z: float = 1.0,
    loop: bool = False,
    sharp: float = 42.0,
):
    """Revolve a circular/oval collar or dome outward along a HullFace normal.

    profile_rn: list of (radius_meters, n_tile_units) along the outward normal!
    """
    z_rot = math.degrees(math.atan2(face.out[0], face.out[1]))
    # Local lathe_z revolves around local Z -> convert n_tile to meters along local Z
    prof_rz = [(r_m, n_t * TX) for r_m, n_t in profile_rn]
    return b.lathe_z(
        name,
        paint,
        prof_rz,
        center=face.pos(fc, uc, 0.0),
        segs=segs,
        rot=(90.0, 0.0, z_rot),
        scale_xy=(1.0, squash_z),
        loop=loop,
        sharp=sharp,
    )
