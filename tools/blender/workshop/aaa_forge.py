"""Portable Blender workbench and 4K PBR GLB baker for TFTD model sources.

Run geometry authoring in Blender's Python with NumPy available. The exported
stage is packed from standard Python with NumPy, SciPy, Pillow and embreex. A
small C++ raster helper is compiled on first use with an available compiler.
"""

from __future__ import annotations

import ctypes as ct
import hashlib
import io
import os
import json
import struct
import time
from functools import lru_cache
from math import cos, pi, radians, sin, tau
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CACHE = ROOT / "cache"
AAA_ROOT = CACHE / "fidelity" / "aaa"
MACHINED = HERE / "machined"
STAGE_DIR = AAA_ROOT / "stage"
BLEND_DIR = AAA_ROOT / "blend"
MODELS_DIR = AAA_ROOT / "models"
TEX_DIR = AAA_ROOT / "textures"

N_TEX = 4096
UV_PAD = 6

# Material theme IDs matching aaa_pbr_raster.cpp
THEMES = {
    "marine_titanium": 0,
    "alien_bioalloy": 1,
    "dive_fabric": 2,
    "tactical_polymer": 3,
    "organic_skin": 4,
    "machined_brass": 5,
    "glass_visor": 6,
    "emissive_core": 7,
    "rubber_tread": 8,
}

# Rich AAA material palette: (hex_srgb, metallic, roughness, emissive_strength, theme_name, alpha)
PALETTE: dict[str, tuple[str, float, float, float, str, float]] = {
    # Dive crew & X-COM uniforms
    "coverall_blue": ("234a78", 0.04, 0.74, 0.0, "dive_fabric", 1.0),
    "coverall_dark": ("162e4d", 0.05, 0.78, 0.0, "dive_fabric", 1.0),
    "coverall_orange": ("e86e18", 0.08, 0.56, 0.0, "dive_fabric", 1.0),
    "harness_web": ("202a36", 0.06, 0.80, 0.0, "dive_fabric", 1.0),
    "rubber_black": ("1a2028", 0.04, 0.72, 0.0, "rubber_tread", 1.0),
    "rubber_slate": ("2d3844", 0.06, 0.68, 0.0, "rubber_tread", 1.0),
    "tank_yellow": ("f0ad1c", 0.34, 0.36, 0.0, "tactical_polymer", 1.0),
    "helmet_orange": ("eb7a20", 0.22, 0.34, 0.0, "tactical_polymer", 1.0),
    "helmet_white": ("dce4e8", 0.20, 0.32, 0.0, "tactical_polymer", 1.0),
    "armor_slate": ("3b4b5c", 0.52, 0.42, 0.0, "tactical_polymer", 1.0),
    "gunmetal": ("2c343f", 0.78, 0.38, 0.0, "machined_brass", 1.0),
    "steel": ("8da0b0", 0.86, 0.28, 0.0, "machined_brass", 1.0),
    "chrome": ("cddbe2", 0.92, 0.18, 0.0, "machined_brass", 1.0),
    "brass": ("cc9448", 0.86, 0.28, 0.0, "machined_brass", 1.0),
    "copper": ("b86238", 0.84, 0.30, 0.0, "machined_brass", 1.0),
    "skin_warm": ("d49b76", 0.00, 0.54, 0.0, "organic_skin", 1.0),
    "skin_lip": ("b8745e", 0.00, 0.48, 0.0, "organic_skin", 1.0),
    "hair_brown": ("34261e", 0.02, 0.76, 0.0, "dive_fabric", 1.0),
    "eye_white": ("e8ecf0", 0.02, 0.16, 0.0, "glass_visor", 1.0),
    "eye_iris": ("2a546e", 0.05, 0.12, 0.0, "glass_visor", 1.0),
    "visor_aqua": ("38b8dc", 0.35, 0.10, 0.25, "glass_visor", 0.58),
    # Marine aerospace / X-COM craft titanium & alloys
    "hull_teal": ("215c66", 0.64, 0.33, 0.0, "marine_titanium", 1.0),
    "hull_deck": ("32727c", 0.62, 0.32, 0.0, "marine_titanium", 1.0),
    "hull_plate": ("2a646e", 0.58, 0.36, 0.0, "marine_titanium", 1.0),
    "hull_edge": ("5b9aa0", 0.72, 0.27, 0.0, "marine_titanium", 1.0),
    "hull_keel": ("163b45", 0.54, 0.40, 0.0, "marine_titanium", 1.0),
    "hull_liner": ("10242c", 0.58, 0.38, 0.0, "marine_titanium", 1.0),
    "hull_void": ("09141a", 0.30, 0.54, 0.0, "tactical_polymer", 1.0),
    "pearl_hull": ("a4c9c6", 0.56, 0.33, 0.0, "marine_titanium", 1.0),
    "pearl_bright": ("bdd8d4", 0.58, 0.30, 0.0, "marine_titanium", 1.0),
    "pearl_belly": ("41767c", 0.52, 0.35, 0.0, "marine_titanium", 1.0),
    "hazard_gold": ("e2a42e", 0.36, 0.38, 0.0, "tactical_polymer", 1.0),
    "hazard_red": ("be3228", 0.32, 0.40, 0.0, "tactical_polymer", 1.0),
    "canopy_glass": ("103848", 0.48, 0.09, 0.0, "glass_visor", 1.0),
    # Alien / Leviathan biomech deep-sea alloys
    "alien_hull": ("467b7e", 0.66, 0.28, 0.0, "alien_bioalloy", 1.0),
    "alien_light": ("73a8aa", 0.74, 0.23, 0.0, "alien_bioalloy", 1.0),
    "alien_deep": ("214d55", 0.68, 0.30, 0.0, "alien_bioalloy", 1.0),
    "alien_belly": ("102b32", 0.64, 0.34, 0.0, "alien_bioalloy", 1.0),
    "alien_escort": ("225d70", 0.66, 0.29, 0.0, "alien_bioalloy", 1.0),
    "alien_escort_dark": ("123946", 0.62, 0.34, 0.0, "alien_bioalloy", 1.0),
    "alien_escort_pale": ("5c95a6", 0.72, 0.25, 0.0, "alien_bioalloy", 1.0),
    "alien_survey": ("567b8e", 0.64, 0.29, 0.0, "alien_bioalloy", 1.0),
    "alien_survey_top": ("608698", 0.66, 0.27, 0.0, "alien_bioalloy", 1.0),
    "alien_survey_dark": ("263c48", 0.62, 0.34, 0.0, "alien_bioalloy", 1.0),
    "alien_survey_light": ("7aa3b4", 0.72, 0.24, 0.0, "alien_bioalloy", 1.0),
    "alien_seam": ("3c82b4", 0.45, 0.34, 0.15, "alien_bioalloy", 1.0),
    "alien_copper": ("9a6a44", 0.78, 0.30, 0.0, "alien_bioalloy", 1.0),
    "alien_flesh": ("7a4d6e", 0.12, 0.44, 0.0, "organic_skin", 1.0),
    "alien_pod_glass": ("42c2d4", 0.22, 0.10, 0.28, "glass_visor", 0.46),
    # Lush botanical organic foliage
    "palm_leaf": ("2b6e32", 0.02, 0.62, 0.0, "dive_fabric", 1.0),
    "palm_leaf_bright": ("458a3c", 0.02, 0.56, 0.0, "dive_fabric", 1.0),
    # Emissive cores, lamps, sensors & thrusters
    "glow_cyan": ("78f4ff", 0.06, 0.18, 2.6, "emissive_core", 1.0),
    "glow_ice": ("56d8f8", 0.08, 0.20, 2.2, "emissive_core", 1.0),
    "glow_amber": ("ff9828", 0.06, 0.22, 2.4, "emissive_core", 1.0),
    "glow_lime": ("6cf654", 0.06, 0.22, 2.3, "emissive_core", 1.0),
    "glow_red": ("ff422e", 0.06, 0.24, 2.2, "emissive_core", 1.0),
    "glow_violet": ("b67cff", 0.08, 0.20, 2.5, "emissive_core", 1.0),
    "glow_white": ("d8f8ff", 0.04, 0.16, 2.8, "emissive_core", 1.0),
}


def srgb_hex_to_lin(hexcode: str) -> tuple[float, float, float]:
    vals = [v / 255.0 for v in bytes.fromhex(hexcode)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in vals)


def read_glb_raw(path: Path) -> tuple[dict, bytes]:
    raw = path.read_bytes()
    magic, version, size, length, kind = struct.unpack_from("<4sIII4s", raw)
    assert (magic, version, size, kind) == (b"glTF", 2, len(raw), b"JSON")
    doc = json.loads(raw[20 : 20 + length])
    n, tag = struct.unpack_from("<I4s", raw, 20 + length)
    assert tag == b"BIN\0" and n + 28 + length == len(raw)
    return doc, raw[28 + length :]


def read_glb_bounds(path: Path) -> tuple[np.ndarray, np.ndarray]:
    """Compute world-space min/max bounding box of a GLB in glTF coordinates."""
    from scipy.spatial.transform import Rotation

    doc, data = read_glb_raw(path)
    lo = np.array([1e9, 1e9, 1e9], dtype=np.float64)
    hi = np.array([-1e9, -1e9, -1e9], dtype=np.float64)

    def get_pos(idx):
        acc = doc["accessors"][idx]
        bv = doc["bufferViews"][acc["bufferView"]]
        stride = bv.get("byteStride", 12)
        return np.ndarray(
            (acc["count"], 3), "<f4", data, bv.get("byteOffset", 0) + acc.get("byteOffset", 0), (stride, 4)
        )

    def visit(ni, parent):
        node = doc["nodes"][ni]
        xf = np.eye(4)
        if "matrix" in node:
            xf = np.array(node["matrix"], dtype=np.float64).reshape(4, 4).T
        else:
            if "rotation" in node:
                xf[:3, :3] = Rotation.from_quat(node["rotation"]).as_matrix()
            xf[:3, :3] *= np.array(node.get("scale", [1, 1, 1]), dtype=np.float64)
            xf[:3, 3] = np.array(node.get("translation", [0, 0, 0]), dtype=np.float64)
        xf = parent @ xf
        if "mesh" in node:
            for prim in doc["meshes"][node["mesh"]]["primitives"]:
                p = get_pos(prim["attributes"]["POSITION"]).astype(np.float64)
                w = p @ xf[:3, :3].T + xf[:3, 3]
                lo[:] = np.minimum(lo, w.min(axis=0))
                hi[:] = np.maximum(hi, w.max(axis=0))
        for ch in node.get("children", []):
            visit(ch, xf)

    for root_i in doc["scenes"][doc.get("scene", 0)]["nodes"]:
        visit(root_i, np.eye(4))
    return lo, hi


def blender_to_gltf_vec(v: np.ndarray) -> np.ndarray:
    """Convert Blender (X right, Y forward, Z up) to glTF (X right, Y up, -Z forward)."""
    out = np.empty_like(v)
    out[..., 0] = v[..., 0]
    out[..., 1] = v[..., 2]
    out[..., 2] = -v[..., 1]
    return out


# ==============================================================================
# PART 1: BLENDER-SIDE HIGH-FIDELITY ASSEMBLY BENCH (runs inside Blender 5.3)
# ==============================================================================

@lru_cache(None)
def _load_rattle_mesh(shape: str) -> tuple[np.ndarray, np.ndarray]:
    """Read a verified watertight Rattle GLB and normalize it to [-0.5, 0.5]^3 in Blender coords."""
    path = MACHINED / f"{shape}.glb"
    if not path.is_file():
        raise FileNotFoundError(f"Missing machined part: {path}")
    doc, data = read_glb_raw(path)
    p = doc["meshes"][0]["primitives"][0]

    def read_acc(i, dtype, width):
        a = doc["accessors"][i]
        v = doc["bufferViews"][a["bufferView"]]
        return np.frombuffer(data, dtype, a["count"] * width, v.get("byteOffset", 0) + a.get("byteOffset", 0))

    verts_gltf = read_acc(p["attributes"]["POSITION"], "<f4", 3).reshape(-1, 3)
    # glTF (x, y_up, z_back) -> Blender (x, -z_back, y_up)
    pts = np.column_stack([verts_gltf[:, 0], -verts_gltf[:, 2], verts_gltf[:, 1]]).astype(np.float64)
    idx_acc = doc["accessors"][p["indices"]]
    idx_dt = "<u2" if idx_acc["componentType"] == 5123 else "<u4"
    faces = read_acc(p["indices"], idx_dt, 1).reshape(-1, 3).astype(np.int32)
    span = np.maximum(np.ptp(pts, axis=0), 1e-8)
    pts = (pts - (pts.min(0) + pts.max(0)) * 0.5) / span
    return pts, faces


def _rot_matrix_deg(angles: tuple[float, float, float]) -> np.ndarray:
    from mathutils import Euler
    return np.array(Euler(tuple(radians(a) for a in angles), "XYZ").to_matrix(), dtype=np.float64)


def _rounded_rect_ring(w: float, h: float, bevel: float, segs: int = 4) -> list[tuple[float, float]]:
    r = min(w * 0.495, h * 0.495, max(bevel, 1e-5))
    pts = []
    for i, (sy, sz) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for j in range(segs + 1):
            t = pi * 0.5 * (i + j / segs)
            pts.append((sy * (w * 0.5 - r) + r * cos(t), sz * (h * 0.5 - r) + r * sin(t)))
    return pts


class AAABench:
    """High-fidelity Blender 5.3 + Rattle CSG multi-node modeling workbench."""

    def __init__(self, key: str, label: str | None = None):
        import bpy

        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.context.preferences.filepaths.save_version = 0
        bpy.context.scene.unit_settings.system = "METRIC"
        self.key = key
        self.label = label or key
        self.mats: dict[str, object] = {}
        self.parts: list[dict] = []  # {obj, paint, node_name, pivot_blender}
        self.rattle_used: set[str] = set()
        self.collection = bpy.data.collections.new(self.label)
        bpy.context.scene.collection.children.link(self.collection)
        self._current_node = "Hull"
        self._current_pivot = np.zeros(3, dtype=np.float64)

    def set_node(self, node_name: str, pivot_blender: tuple[float, float, float] = (0.0, 0.0, 0.0)):
        self._current_node = node_name
        self._current_pivot = np.asarray(pivot_blender, dtype=np.float64)

    def _get_mat(self, name: str):
        import bpy

        if name not in self.mats:
            hexcode, metal, rough, glow, _theme, alpha = PALETTE[name]
            rgb = srgb_hex_to_lin(hexcode)
            mat = bpy.data.materials.new("AAA_" + name)
            mat.diffuse_color = (*rgb, alpha)
            mat.use_nodes = True
            bs = mat.node_tree.nodes.get("Principled BSDF")
            bs.inputs["Base Color"].default_value = (*rgb, 1.0)
            bs.inputs["Metallic"].default_value = metal
            bs.inputs["Roughness"].default_value = rough
            if alpha < 0.99:
                bs.inputs["Alpha"].default_value = alpha
            if glow > 0:
                bs.inputs["Emission Color"].default_value = (*rgb, 1.0)
                bs.inputs["Emission Strength"].default_value = glow
            self.mats[name] = mat
        return self.mats[name]

    def add_mesh(
        self,
        name: str,
        paint: str,
        verts: np.ndarray | list,
        faces: list,
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rot: tuple[float, float, float] | None = None,
        weld: bool = False,
        sharp: float = 38.0,
        mirror_x: bool = False,
        subsurf: int = 0,
    ):
        import bpy
        import bmesh

        v = np.asarray(verts, dtype=np.float64)
        if rot is not None:
            v = v @ _rot_matrix_deg(rot).T
        v = v + np.asarray(center, dtype=np.float64)

        def _commit(pts, fcs, suffix=""):
            mesh = bpy.data.meshes.new(name + suffix)
            mesh.from_pydata(pts.tolist(), [], list(fcs))
            mesh.update()
            bm = bmesh.new()
            bm.from_mesh(mesh)
            if weld:
                bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=2e-5)
                bmesh.ops.dissolve_limit(bm, angle_limit=2e-4, verts=bm.verts[:], edges=bm.edges[:])
                bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method="BEAUTY", ngon_method="BEAUTY")
                bm.normal_update()
            if subsurf > 0:
                bmesh.ops.subdivide_edges(
                    bm, edges=bm.edges[:], cuts=subsurf, use_grid_fill=True, smooth=1.0
                )
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
            if not all(e.is_manifold and e.is_contiguous for e in bm.edges):
                bad = sum(1 for e in bm.edges if not (e.is_manifold and e.is_contiguous))
                raise ValueError(f"{self.key}/{name}{suffix}: {bad} non-manifold edges")
            if bm.calc_volume(signed=True) < 0:
                bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
            for f in bm.faces:
                f.smooth = True
            for e in bm.edges:
                e.smooth = e.calc_face_angle(0) < radians(sharp)
            bm.to_mesh(mesh)
            bm.free()
            mesh.update()
            ob = bpy.data.objects.new(name + suffix, mesh)
            self.collection.objects.link(ob)
            mesh.materials.append(self._get_mat(paint))
            self.parts.append(
                {
                    "obj": ob,
                    "name": name + suffix,
                    "paint": paint,
                    "node": self._current_node,
                    "pivot": self._current_pivot.copy(),
                }
            )
            return ob

        ob = _commit(v, faces)
        if mirror_x:
            mv = v.copy()
            mv[:, 0] = -mv[:, 0]
            mf = [tuple(reversed(f)) for f in faces]
            _commit(mv, mf, "_M")
        return ob

    def rattle(
        self,
        shape: str,
        paint: str,
        pos: tuple[float, float, float],
        size: tuple[float, float, float],
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        mirror_x: bool = False,
        sharp: float = 28.0,
    ):
        pts, faces = _load_rattle_mesh(shape)
        self.rattle_used.add(shape)
        return self.add_mesh(
            "Rattle_" + shape,
            paint,
            pts * np.asarray(size, dtype=np.float64),
            faces.tolist(),
            center=pos,
            rot=rot,
            weld=True,
            sharp=sharp,
            mirror_x=mirror_x,
        )

    def skin(
        self,
        name: str,
        paint: str,
        rings: list,
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rot: tuple[float, float, float] | None = None,
        loop: bool = False,
        sharp: float = 42.0,
        mirror_x: bool = False,
    ):
        n = len(rings[0])
        m = len(rings)
        faces = []
        if not loop:
            faces.append(tuple(reversed(range(n))))
            faces.append(tuple(range((m - 1) * n, m * n)))
        for i in range(m if loop else m - 1):
            a = n * i
            b = n * ((i + 1) % m)
            for j in range(n):
                jn = (j + 1) % n
                faces.append((a + j, a + jn, b + jn, b + j))
        pts = np.vstack([np.asarray(r, dtype=np.float64) for r in rings])
        return self.add_mesh(name, paint, pts, faces, center=center, rot=rot, sharp=sharp, mirror_x=mirror_x)

    def lathe_z(
        self,
        name: str,
        paint: str,
        profile_rz: list[tuple[float, float]],
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        segs: int = 40,
        rot: tuple[float, float, float] | None = None,
        scale_xy: tuple[float, float] = (1.0, 1.0),
        loop: bool = False,
        flutes: int = 0,
        flute_amp: float = 0.04,
        sharp: float = 44.0,
        mirror_x: bool = False,
    ):
        """Revolve (radius, z) profile around local Z axis."""
        rings = []
        sx, sy = scale_xy
        for r, z in profile_rz:
            ring = []
            for i in range(segs):
                t = tau * i / segs
                rr = r * (1.0 + flute_amp * cos(t * flutes)) if flutes else r
                ring.append((cos(t) * rr * sx, sin(t) * rr * sy, z))
            rings.append(ring)
        return self.skin(name, paint, rings, center=center, rot=rot, loop=loop, sharp=sharp, mirror_x=mirror_x)

    def lathe_y(
        self,
        name: str,
        paint: str,
        profile_yr: list[tuple[float, float]],
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        segs: int = 40,
        rot: tuple[float, float, float] | None = None,
        scale_xz: tuple[float, float] = (1.0, 1.0),
        loop: bool = False,
        sharp: float = 44.0,
        mirror_x: bool = False,
    ):
        """Revolve (y, radius) profile around local Y (bow-stern) axis."""
        rings = []
        sx, sz = scale_xz
        for y, r in profile_yr:
            ring = []
            for i in range(segs):
                t = tau * i / segs
                ring.append((cos(t) * r * sx, y, sin(t) * r * sz))
            rings.append(ring)
        return self.skin(name, paint, rings, center=center, rot=rot, loop=loop, sharp=sharp, mirror_x=mirror_x)

    def block(
        self,
        name: str,
        paint: str,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        bevel: float = 0.02,
        rot: tuple[float, float, float] | None = None,
        segs: int = 3,
        mirror_x: bool = False,
        sharp: float = 36.0,
    ):
        """Bevelled rounded-corner box along (sx, sy, sz)."""
        sx, sy, sz = size
        r = min(bevel, sx * 0.44, sy * 0.44, sz * 0.44)
        e = r * 0.22
        rings = []
        for s, angles in ((-1, (90, 45, 0)), (1, (0, 45, 90))):
            for ang in angles:
                t = radians(ang)
                d = (r - e) * (1.0 - cos(t))
                x = s * (sx * 0.5 - r + e + (r - e) * sin(t))
                ring = [(x, py, pz) for py, pz in _rounded_rect_ring(sy - 2 * d, sz - 2 * d, r - d, segs)]
                rings.append(ring)
        return self.skin(name, paint, rings, center=center, rot=rot, sharp=sharp, mirror_x=mirror_x)

    def capsule(
        self,
        name: str,
        paint: str,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        r0: float,
        r1: float | None = None,
        segs: int = 24,
        rings_cap: int = 5,
        oval: tuple[float, float] = (1.0, 1.0),
        mirror_x: bool = False,
    ):
        """Smooth tapered capsule / limb segment from p0 to p1."""
        r1 = r0 if r1 is None else r1
        a = np.asarray(p0, dtype=np.float64)
        b = np.asarray(p1, dtype=np.float64)
        axis = b - a
        length = float(np.linalg.norm(axis))
        if length < 1e-6:
            raise ValueError(f"Zero-length capsule {name}")
        t_hat = axis / length
        ref = np.array([1.0, 0.0, 0.0]) if abs(t_hat[0]) < 0.8 else np.array([0.0, 1.0, 0.0])
        u_hat = np.cross(t_hat, ref)
        u_hat /= np.linalg.norm(u_hat)
        v_hat = np.cross(t_hat, u_hat)
        ox, oy = oval

        stations = []
        # Bottom hemisphere cap
        for i in range(1, rings_cap + 1):
            ang = -pi * 0.5 + (pi * 0.5) * (i / rings_cap)
            stations.append((a + t_hat * (r0 * sin(ang)), max(r0 * cos(ang), 1e-4)))
        # Intermediate body stations for smooth shading
        for frac in (0.25, 0.5, 0.75):
            stations.append((a + axis * frac, r0 * (1.0 - frac) + r1 * frac))
        # Top hemisphere cap
        for i in range(rings_cap):
            ang = (pi * 0.5) * (i / rings_cap)
            stations.append((b + t_hat * (r1 * sin(ang)), max(r1 * cos(ang), 1e-4)))
        stations.append((b + t_hat * (r1 * 0.992), max(r1 * 0.12, 1e-4)))

        rings = []
        for ctr, rad in stations:
            ring = [
                ctr + (u_hat * (cos(tau * j / segs) * rad * ox) + v_hat * (sin(tau * j / segs) * rad * oy))
                for j in range(segs)
            ]
            rings.append(ring)
        return self.skin(name, paint, rings, sharp=55.0, mirror_x=mirror_x)

    def tube(
        self,
        name: str,
        paint: str,
        points: list[tuple[float, float, float]],
        radius: float | list[float],
        segs: int = 16,
        mirror_x: bool = False,
    ):
        """Swept circular hose / conduit / rib along 3D polyline."""
        path = np.asarray(points, dtype=np.float64)
        tan = np.gradient(path, axis=0)
        tan /= np.maximum(np.linalg.norm(tan, axis=1, keepdims=True), 1e-8)
        side = np.eye(3)[int(np.argmin(np.abs(tan[0])))]
        rings = []
        for i, (pt, tv) in enumerate(zip(path, tan)):
            side = side - np.dot(side, tv) * tv
            side /= max(float(np.linalg.norm(side)), 1e-8)
            up = np.cross(tv, side)
            rad = radius[i] if isinstance(radius, (list, tuple, np.ndarray)) else radius
            rings.append([pt + rad * (side * cos(tau * j / segs) + up * sin(tau * j / segs)) for j in range(segs)])
        return self.skin(name, paint, rings, sharp=52.0, mirror_x=mirror_x)

    def sphere_sculpt(
        self,
        name: str,
        paint: str,
        center: tuple[float, float, float],
        radii: tuple[float, float, float],
        deform_fn=None,
        segs: int = 44,
        rings_v: int = 28,
        rot: tuple[float, float, float] | None = None,
        mirror_x: bool = False,
        sharp: float = 60.0,
    ):
        """High-resolution sculpted ellipsoid with optional analytical organic deformation fn(x,y,z)->(x,y,z)."""
        rx, ry, rz = radii
        rings = []
        for iv in range(1, rings_v):
            phi = -pi * 0.5 + pi * (iv / rings_v)
            cp, sp = cos(phi), sin(phi)
            ring = []
            for iu in range(segs):
                th = tau * iu / segs
                ux, uy, uz = cp * cos(th), cp * sin(th), sp
                px, py, pz = ux * rx, uy * ry, uz * rz
                if deform_fn is not None:
                    px, py, pz = deform_fn(px, py, pz, ux, uy, uz)
                ring.append((px, py, pz))
            rings.append(ring)
        return self.skin(name, paint, rings, center=center, rot=rot, sharp=sharp, mirror_x=mirror_x)

    def extrude_poly(
        self,
        name: str,
        paint: str,
        outline_2d: list[tuple[float, float]],
        depth: float,
        bevel: float = 0.015,
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rot: tuple[float, float, float] | None = None,
        segs: int = 3,
        mirror_x: bool = False,
        sharp: float = 30.0,
    ):
        """Extrude a 2D polygon in XY along Z with clean bevelled rims."""
        import bmesh

        n = len(outline_2d)
        verts = [(x, y, -depth * 0.5) for x, y in outline_2d] + [(x, y, depth * 0.5) for x, y in outline_2d]
        faces = [list(reversed(range(n))), list(range(n, 2 * n))]
        faces.extend([(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)])
        ob = self.add_mesh(name, paint, verts, faces, center=center, rot=rot, sharp=sharp, mirror_x=False)
        if bevel > 0:
            bm = bmesh.new()
            bm.from_mesh(ob.data)
            bmesh.ops.bevel(
                bm,
                geom=bm.edges[:],
                offset=min(bevel, depth * 0.36),
                segments=segs,
                affect="EDGES",
                clamp_overlap=True,
            )
            bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method="BEAUTY", ngon_method="BEAUTY")
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
            for f in bm.faces:
                f.smooth = True
            for e in bm.edges:
                e.smooth = e.calc_face_angle(0) < radians(sharp)
            bm.to_mesh(ob.data)
            bm.free()
            ob.data.update()
        if mirror_x:
            # Re-read final bevelled vertices and commit mirrored copy
            mverts = np.array([v.co[:] for v in ob.data.vertices], dtype=np.float64)
            mverts[:, 0] = -mverts[:, 0]
            mfaces = [tuple(reversed(p.vertices[:])) for p in ob.data.polygons]
            self.add_mesh(name + "_M", paint, mverts, mfaces, sharp=sharp)
        return ob

    def export_stage(self, extra_meta: dict | None = None) -> Path:
        """Save editable .blend and raw triangulated .npz stage file (in glTF coordinates)."""
        import bpy
        import bmesh

        STAGE_DIR.mkdir(parents=True, exist_ok=True)
        BLEND_DIR.mkdir(parents=True, exist_ok=True)
        blend_path = BLEND_DIR / f"{self.key}.blend"
        bpy.ops.wm.save_as_mainfile(filepath=str(blend_path), compress=True)

        arrays: dict[str, np.ndarray] = {}
        part_meta = []
        total_tris = 0

        for idx, item in enumerate(self.parts):
            ob = item["obj"]
            mesh = ob.data
            bm = bmesh.new()
            bm.from_mesh(mesh)
            bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method="BEAUTY", ngon_method="BEAUTY")
            bm.normal_update()
            if not all(e.is_manifold and e.is_contiguous for e in bm.edges):
                raise ValueError(f"{self.key}/{item['name']}: non-manifold after triangulation")
            if bm.calc_volume(signed=True) < 0:
                bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
            tmp_mesh = bpy.data.meshes.new("_tri_tmp")
            bm.to_mesh(tmp_mesh)
            bm.free()
            tmp_mesh.update()

            # Read local positions (offset from node pivot) and convert Blender -> glTF
            raw_v = np.empty(len(tmp_mesh.vertices) * 3, dtype=np.float64)
            tmp_mesh.vertices.foreach_get("co", raw_v)
            pts_b = raw_v.reshape(-1, 3)
            # World position (for seamless 3D procedural PBR texturing across nodes)
            world_g = blender_to_gltf_vec(pts_b).astype(np.float32)
            # Node-local position (for glTF vertex buffer under node translation)
            local_g = blender_to_gltf_vec(pts_b - item["pivot"]).astype(np.float32)

            tris = np.empty(len(tmp_mesh.polygons) * 3, dtype=np.uint32)
            tmp_mesh.polygons.foreach_get("vertices", tris)
            tris = tris.reshape(-1, 3)

            # Loop normals (respecting smooth shading + sharp edges!)
            loop_n = np.empty(len(tmp_mesh.loops) * 3, dtype=np.float64)
            tmp_mesh.corner_normals.foreach_get("vector", loop_n)
            loop_n = blender_to_gltf_vec(loop_n.reshape(-1, 3)).astype(np.float32)
            lens = np.linalg.norm(loop_n, axis=1, keepdims=True)
            loop_n = np.where(lens > 1e-6, loop_n / np.maximum(lens, 1e-6), np.array([0.0, 1.0, 0.0], np.float32))
            loop_n = loop_n.reshape(-1, 3, 3)

            bpy.data.meshes.remove(tmp_mesh)

            arrays[f"p{idx}"] = local_g
            arrays[f"w{idx}"] = world_g
            arrays[f"f{idx}"] = tris
            arrays[f"n{idx}"] = loop_n
            part_meta.append(
                {
                    "name": item["name"],
                    "paint": item["paint"],
                    "node": item["node"],
                    "pivot_gltf": blender_to_gltf_vec(item["pivot"]).tolist(),
                }
            )
            total_tris += len(tris)

        meta = {
            "key": self.key,
            "label": self.label,
            "rattle_used": sorted(self.rattle_used),
            "parts": part_meta,
            "triangles": total_tris,
        }
        if extra_meta:
            meta.update(extra_meta)
        arrays["meta"] = np.array(json.dumps(meta))
        npz_path = STAGE_DIR / f"{self.key}.npz"
        np.savez_compressed(npz_path, **arrays)
        print(
            f"STAGED {self.key}: {len(part_meta)} parts, {total_tris:,} tris, "
            f"rattle={sorted(self.rattle_used)} -> {npz_path.name}",
            flush=True,
        )
        return npz_path


# ==============================================================================
# PART 2: 4K PBR TEXTURE BAKER & GLTF 2.0 PACKER (runs in Python 3.12)
# ==============================================================================

def _load_pbr_dll():
    """Build the small raster helper on first use, then load it from the local cache."""
    import platform
    import shutil
    import subprocess

    AAA_ROOT.mkdir(parents=True, exist_ok=True)
    source = HERE / "aaa_pbr_raster.cpp"
    suffix = ".dll" if platform.system() == "Windows" else ".so"
    dll_path = AAA_ROOT / ("aaa_pbr_raster" + suffix)
    if not dll_path.is_file() or source.stat().st_mtime_ns > dll_path.stat().st_mtime_ns:
        msvc = shutil.which("cl.exe")
        compiler = msvc or shutil.which("g++") or shutil.which("clang++")
        if compiler and Path(compiler).name.lower() in {"cl.exe", "cl"}:
            command = [compiler, "/nologo", "/EHsc", "/LD", "/O2", "/fp:fast", "/std:c++17", str(source), f"/Fe:{dll_path}"]
            subprocess.run(command, check=True, cwd=str(AAA_ROOT))
        elif compiler:
            command = [compiler, "-std=c++17", "-O3", "-shared", "-pthread", "-fPIC", str(source), "-o", str(dll_path)]
            subprocess.run(command, check=True, cwd=str(AAA_ROOT))
        elif platform.system() == "Windows":
            # Find the installed VS toolchain without requiring a Developer shell.
            vswhere = Path(os.environ["ProgramFiles(x86)"]) / "Microsoft Visual Studio/Installer/vswhere.exe"
            if not vswhere.is_file():
                raise RuntimeError("The 4K baker needs MSVC cl.exe or a Visual Studio 2022 C++ workload")
            install = subprocess.check_output([str(vswhere), "-latest", "-property", "installationPath"], text=True).strip()
            dev_shell = Path(install) / "Common7/Tools/VsDevCmd.bat"
            if not dev_shell.is_file():
                raise RuntimeError("Visual Studio is installed without VsDevCmd.bat")
            command = (
                f'call "{dev_shell}" -arch=x64 -host_arch=x64 >nul && '
                f'cl /nologo /EHsc /LD /O2 /fp:fast /std:c++17 "{source}" /Fe:"{dll_path}"'
            )
            subprocess.run(command, check=True, cwd=str(AAA_ROOT), shell=True)
        else:
            raise RuntimeError("The 4K texture baker requires g++ or clang++ on PATH")
    lib = ct.CDLL(str(dll_path))
    P = ct.c_void_p
    lib.raster_pbr.argtypes = [
        P, P, P, ct.c_int, ct.c_uint, ct.c_float,
        P, P, P, P, P,
    ]
    lib.raster_pbr.restype = ct.c_int
    lib.dilate_pbr.argtypes = [P, P, P, P, P, ct.c_int]
    lib.dilate_pbr.restype = None
    return lib


def _trace_embree_ao(all_pos: np.ndarray, all_norm: np.ndarray, all_tris: np.ndarray, rays: int = 32) -> np.ndarray:
    from embreex.mesh_construction import TriangleMesh
    from embreex.rtcore_scene import EmbreeScene

    F = np.float32
    extent = float(np.ptp(all_pos, axis=0).max())
    if extent < 1e-6:
        return np.zeros(len(all_pos), dtype=F)
    pos = np.ascontiguousarray((all_pos - all_pos.min(axis=0)) / extent, dtype=F)
    scene = EmbreeScene()
    _mesh = TriangleMesh(scene, pos, np.ascontiguousarray(all_tris, dtype=np.int32))
    out = np.zeros(len(pos), dtype=F)
    z = (np.arange(rays, dtype=F) + 0.5) / rays
    theta = np.arange(rays, dtype=F) * 2.39996323
    a, b, c = np.sqrt(z) * np.cos(theta), np.sqrt(z) * np.sin(theta), np.sqrt(1.0 - z)
    for start in range(0, len(pos), 16384):
        sel = slice(start, start + 16384)
        n = all_norm[sel]
        side = np.zeros_like(n)
        side[:, 0] = 1.0
        side[np.abs(n[:, 0]) > 0.8] = [0.0, 0.0, 1.0]
        u = np.cross(side, n)
        u /= np.maximum(np.linalg.norm(u, axis=1, keepdims=True), 1e-8)
        v = np.cross(n, u)
        dirs = u[:, None] * a[:, None] + v[:, None] * b[:, None] + n[:, None] * c[:, None]
        origin = pos[sel] + n * 0.0004
        d = scene.run(np.repeat(origin, rays, axis=0), dirs.reshape(-1, 3), query="DISTANCE")
        out[sel] = (1.0 - np.clip(d.reshape(-1, rays) / 0.14, 0.0, 1.0)).mean(axis=1)
    return np.clip(out, 0.0, 1.0)


def _encode_png_bytes(arr: np.ndarray) -> bytes:
    from PIL import Image

    buf = io.BytesIO()
    Image.fromarray(arr).save(buf, format="PNG", compress_level=4)
    return buf.getvalue()


def _pack_charts_auto(groups_raw: list[dict], depth_init: float, split: set[int]):
    """Segment parts into planar charts and pack onto 4096x4096 with padded islands."""
    from actor_maps import charts, layout

    depth = depth_init
    for _attempt in range(7):
        groups = []
        sizes = []
        offset = 0
        for item in groups_raw:
            w = item["w"]
            f = item["f"]
            span = max(float(np.ptp(w, axis=0).max()), 1e-4)
            uv, g, sz = charts(w, f, max(span * depth, 1e-4), item["idx"] in split)
            groups.append((item, uv, g + offset))
            offset += len(sz)
            sizes.append(sz)
        try:
            origins, density = layout(np.concatenate(sizes))
            return groups, origins, density, offset
        except ValueError:
            depth *= 1.6
    raise RuntimeError("Failed to pack UV charts onto 4096x4096")


def pack_aaa_glb(
    key: str,
    *,
    original_glb: Path | None = None,
    world_scale: float = 1.0,
    seed: int = 0xAAA50001,
    preserve_graph: str = "single_hull",  # "single_hull" | "multi_node" | "replace_hull_in_original"
    hull_mesh_name: str | None = None,
) -> dict:
    """Bake 4K PBR textures (BaseColor, Normal, ORM, Emissive) and write final glTF 2.0 GLB."""
    t0 = time.monotonic()
    from actor_maps import curvature

    STAGE_DIR.mkdir(parents=True, exist_ok=True)
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    TEX_DIR.mkdir(parents=True, exist_ok=True)

    npz_path = STAGE_DIR / f"{key}.npz"
    with np.load(npz_path) as data:
        meta = json.loads(str(data["meta"]))
        if meta["key"] != key:
            raise ValueError(f"Stage does not belong to {key}")
        raw_parts = []
        for idx, pm in enumerate(meta["parts"]):
            raw_parts.append(
                {
                    "idx": idx,
                    "name": pm["name"],
                    "paint": pm["paint"],
                    "node": pm["node"],
                    "pivot": np.array(pm["pivot_gltf"], dtype=np.float32),
                    "p": data[f"p{idx}"].astype(np.float32),
                    "w": data[f"w{idx}"].astype(np.float32),
                    "f": data[f"f{idx}"].astype(np.uint32),
                    "n": data[f"n{idx}"].astype(np.float32),
                }
            )

    # 1. Compute smooth per-vertex normals and Embree 32-ray AO across the entire assembled model
    all_w, all_vn, all_t = [], [], []
    v_off = 0
    for rp in raw_parts:
        p = rp["w"]
        f = rp["f"]
        if (f.ndim != 2 or f.shape[1] != 3 or not f.size or f.max() >= len(p)
                or p.ndim != 2 or p.shape[1] != 3 or not np.isfinite(p).all()):
            raise ValueError(f"Invalid stage geometry for {key}")
        vn = np.zeros_like(p, dtype=np.float32)
        c = p[f]
        fn = np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0])
        np.add.at(vn, f.ravel(), np.repeat(fn, 3, axis=0))
        vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-8)
        rp["vn"] = vn
        all_w.append(p)
        all_vn.append(vn)
        all_t.append(f.astype(np.int32) + v_off)
        rp["v_slice"] = slice(v_off, v_off + len(p))
        v_off += len(p)

    full_ao = _trace_embree_ao(np.vstack(all_w), np.vstack(all_vn), np.vstack(all_t), rays=32)

    # 2. Separate opaque (4K PBR atlas) vs translucent glass (dedicated physical glass material)
    opaque_parts = [rp for rp in raw_parts if PALETTE[rp["paint"]][5] >= 0.99]
    glass_parts = [rp for rp in raw_parts if PALETTE[rp["paint"]][5] < 0.99]

    # 3. Pack UV charts for opaque parts (retry with tighter depth slice if any overlap occurs)
    lib = _load_pbr_dll()
    albedo = np.full((N_TEX, N_TEX, 3), 24, dtype=np.uint8)
    normal = np.empty((N_TEX, N_TEX, 3), dtype=np.uint8)
    normal[:, :, 0] = 128
    normal[:, :, 1] = 128
    normal[:, :, 2] = 255
    orm = np.empty((N_TEX, N_TEX, 3), dtype=np.uint8)
    orm[:, :, 0] = 255
    orm[:, :, 1] = 128
    orm[:, :, 2] = 64
    emissive = np.zeros((N_TEX, N_TEX, 3), dtype=np.uint8)
    used = np.zeros((N_TEX, N_TEX), dtype=np.uint8)

    depth_slice = 0.35
    packed_groups = None
    overlaps = 0
    total_charts = 0
    # If a folded surface still hits a texel twice after subdivision, unwrap
    # only that component face by face. Avoid fragmenting unrelated panels.
    split = set()
    for attempt in range(6):
        albedo.fill(24)
        normal[:, :, 0] = 128; normal[:, :, 1] = 128; normal[:, :, 2] = 255
        orm[:, :, 0] = 255; orm[:, :, 1] = 128; orm[:, :, 2] = 64
        emissive.fill(0)
        used.fill(0)
        groups, origins, density, total_charts = _pack_charts_auto(opaque_parts, depth_init=depth_slice, split=split)
        overlaps = 0
        has_emissive = False
        packed_groups = []

        for rp, uv_raw, g in groups:
            uv_px = np.ascontiguousarray(uv_raw * density + origins[g, None], dtype=np.float32)
            if not (uv_px.min() > 0 and uv_px.max() < N_TEX):
                raise ValueError(f"UV chart outside texture for {key}")
            hexcode, metal, rough, glow, theme_name, _alpha = PALETTE[rp["paint"]]
            if glow > 0.001:
                has_emissive = True
            lin_rgb = srgb_hex_to_lin(hexcode)
            edge_v, crease_v = curvature(rp["w"], rp["f"])
            ao_v = full_ao[rp["v_slice"]]

            vbuf = np.zeros((len(rp["w"]), 16), dtype=np.float32)
            vbuf[:, 0:3] = rp["w"]
            vbuf[:, 3:6] = lin_rgb
            vbuf[:, 6] = metal
            vbuf[:, 7] = rough
            vbuf[:, 8:11] = lin_rgb if glow > 0.001 else (0.0, 0.0, 0.0)
            vbuf[:, 11] = glow
            vbuf[:, 12] = ao_v
            vbuf[:, 13] = edge_v
            vbuf[:, 14] = crease_v
            vbuf[:, 15] = float(THEMES[theme_name])
            vbuf = np.ascontiguousarray(vbuf, dtype=np.float32)
            tri = np.ascontiguousarray(rp["f"], dtype=np.uint32)

            ov = lib.raster_pbr(
                vbuf.ctypes.data, tri.ctypes.data, uv_px.ctypes.data, len(tri),
                ct.c_uint(seed), ct.c_float(world_scale),
                albedo.ctypes.data, normal.ctypes.data, orm.ctypes.data,
                emissive.ctypes.data, used.ctypes.data,
            )
            if ov and attempt >= 3:
                split.add(rp["idx"])
            overlaps += ov
            packed_groups.append((rp, uv_px / float(N_TEX), g))

        if overlaps == 0:
            break
        depth_slice *= 0.45

    if overlaps:
        raise ValueError(f"{key} has {overlaps} repeated texture samples")
    filled = int(np.count_nonzero(used))
    coverage = 100.0 * filled / (N_TEX * N_TEX)
    lib.dilate_pbr(
        albedo.ctypes.data, normal.ctypes.data, orm.ctypes.data,
        emissive.ctypes.data, used.ctypes.data, UV_PAD + 3,
    )

    # 4. Encode 4K PNG buffers & save inspection textures
    albedo_png = _encode_png_bytes(albedo)
    normal_png = _encode_png_bytes(normal)
    orm_png = _encode_png_bytes(orm)
    emissive_png = _encode_png_bytes(emissive) if has_emissive else None

    (TEX_DIR / f"{key}_albedo_4k.png").write_bytes(albedo_png)
    (TEX_DIR / f"{key}_normal_4k.png").write_bytes(normal_png)
    (TEX_DIR / f"{key}_orm_4k.png").write_bytes(orm_png)
    if emissive_png is not None:
        (TEX_DIR / f"{key}_emissive_4k.png").write_bytes(emissive_png)

    # 5. Build glTF 2.0 mesh primitives per node (split vertices cleanly at UV/hard-normal seams)
    def build_node_primitives(node_name: str):
        # Opaque parts for this node -> merged into ONE single 4K PBR primitive per node!
        op_pos, op_nrm, op_uv, op_idx = [], [], [], []
        base_v = 0
        for rp, uv_norm, g in packed_groups:
            if rp["node"] != node_name:
                continue
            p = rp["p"]
            f = rp["f"]
            n_loop = np.ascontiguousarray(rp["n"].reshape(-1, 3), dtype="<f4")
            uv_loop = np.ascontiguousarray(uv_norm.reshape(-1, 2), dtype="<f4")
            # Unique vertex key: (vert_idx, chart_id, quantized normal)
            keys = np.column_stack([f.ravel(), np.repeat(g, 3), n_loop.view("u4")]).astype("<u4")
            _, first, inv = np.unique(
                np.ascontiguousarray(keys).view("V20").ravel(), return_index=True, return_inverse=True
            )
            src = f.ravel()[first]
            op_pos.append(p[src])
            op_nrm.append(n_loop[first])
            op_uv.append(uv_loop[first])
            op_idx.append(inv.astype(np.uint32) + base_v)
            base_v += len(first)

        prims_out = []
        if op_pos:
            prims_out.append(
                (
                    "opaque",
                    np.vstack(op_pos),
                    np.vstack(op_nrm),
                    np.vstack(op_uv),
                    np.concatenate(op_idx),
                    None,
                )
            )
        # Translucent glass parts for this node
        for rp in glass_parts:
            if rp["node"] != node_name:
                continue
            p = rp["p"]
            f = rp["f"]
            n_loop = np.ascontiguousarray(rp["n"].reshape(-1, 3), dtype="<f4")
            keys = np.column_stack([f.ravel(), n_loop.view("u4")]).astype("<u4")
            _, first, inv = np.unique(
                np.ascontiguousarray(keys).view("V16").ravel(), return_index=True, return_inverse=True
            )
            src = f.ravel()[first]
            uv_dummy = np.zeros((len(first), 2), dtype=np.float32)
            prims_out.append(("glass", p[src], n_loop[first], uv_dummy, inv.astype(np.uint32), rp["paint"]))
        return prims_out

    # 6. Assemble glTF 2.0 JSON + BIN buffer
    if preserve_graph == "replace_hull_in_original":
        if original_glb is not None:
            orig_doc, _orig_bin = read_glb_raw(original_glb)
        else:
            orig_doc = json.loads((HERE / "anchors.json").read_text(encoding="utf-8"))[key]
        # Re-build clean buffer with exact original node graph & markers, replacing hull mesh
        doc = {
            "asset": {"version": "2.0", "generator": "TFTD 4K Blender workshop"},
            "scene": orig_doc.get("scene", 0),
            "scenes": orig_doc["scenes"],
            "nodes": [dict(n) for n in orig_doc["nodes"]],
            "meshes": [],
            "materials": [],
            "textures": [],
            "images": [],
            "samplers": [{"magFilter": 9729, "minFilter": 9987, "wrapS": 33071, "wrapT": 33071}],
            "accessors": [],
            "bufferViews": [],
            "buffers": [{}],
        }
    else:
        doc = {
            "asset": {"version": "2.0", "generator": "TFTD 4K Blender workshop"},
            "scene": 0,
            "scenes": [{"name": "Scene", "nodes": []}],
            "nodes": [],
            "meshes": [],
            "materials": [],
            "textures": [],
            "images": [],
            "samplers": [{"magFilter": 9729, "minFilter": 9987, "wrapS": 33071, "wrapT": 33071}],
            "accessors": [],
            "bufferViews": [],
            "buffers": [{}],
        }

    blob = bytearray()

    def add_image_tex(png_bytes: bytes, label: str) -> int:
        bv_idx = len(doc["bufferViews"])
        doc["bufferViews"].append(
            {"buffer": 0, "byteOffset": len(blob), "byteLength": len(png_bytes)}
        )
        blob.extend(png_bytes)
        blob.extend(b"\0" * (-len(blob) % 4))
        img_idx = len(doc["images"])
        doc["images"].append({"bufferView": bv_idx, "mimeType": "image/png", "name": label})
        tex_idx = len(doc["textures"])
        doc["textures"].append({"sampler": 0, "source": img_idx, "name": label})
        return tex_idx

    def add_accessor(values: np.ndarray, kind: str) -> int:
        if kind == "SCALAR":
            short = int(values.max()) < 65535
            arr = np.ascontiguousarray(values, dtype="<u2" if short else "<u4")
            ctype = 5123 if short else 5125
            target = 34963
        else:
            arr = np.ascontiguousarray(values, dtype="<f4")
            ctype = 5126
            target = 34962
        assert np.isfinite(arr).all()
        bv_idx = len(doc["bufferViews"])
        doc["bufferViews"].append(
            {"buffer": 0, "byteOffset": len(blob), "byteLength": arr.nbytes, "target": target}
        )
        blob.extend(arr.tobytes())
        blob.extend(b"\0" * (-len(blob) % 4))
        acc = {"bufferView": bv_idx, "componentType": ctype, "count": len(arr), "type": kind}
        if kind == "VEC3":
            acc["min"] = arr.min(axis=0).tolist()
            acc["max"] = arr.max(axis=0).tolist()
        acc_idx = len(doc["accessors"])
        doc["accessors"].append(acc)
        return acc_idx

    # Add the 4K PBR textures & master PBR material
    tex_albedo = add_image_tex(albedo_png, f"{key}_albedo_4k")
    tex_normal = add_image_tex(normal_png, f"{key}_normal_4k")
    tex_orm = add_image_tex(orm_png, f"{key}_orm_4k")
    master_mat = {
        "name": f"AAA_{key}_PBR4K",
        "pbrMetallicRoughness": {
            "baseColorFactor": [1.0, 1.0, 1.0, 1.0],
            "baseColorTexture": {"index": tex_albedo},
            "metallicFactor": 1.0,
            "roughnessFactor": 1.0,
            "metallicRoughnessTexture": {"index": tex_orm},
        },
        "normalTexture": {"index": tex_normal, "scale": 1.0},
        "occlusionTexture": {"index": tex_orm, "strength": 0.72},
    }
    if emissive_png is not None:
        tex_emissive = add_image_tex(emissive_png, f"{key}_emissive_4k")
        master_mat["emissiveTexture"] = {"index": tex_emissive}
        master_mat["emissiveFactor"] = [1.0, 1.0, 1.0]
        master_mat["extensions"] = {"KHR_materials_emissive_strength": {"emissiveStrength": 3.0}}
        doc["extensionsUsed"] = ["KHR_materials_emissive_strength"]
    doc["materials"].append(master_mat)

    glass_mat_cache: dict[str, int] = {}

    def get_glass_mat(paint: str) -> int:
        if paint not in glass_mat_cache:
            hexcode, metal, rough, glow, _th, alpha = PALETTE[paint]
            rgb = srgb_hex_to_lin(hexcode)
            m = {
                "name": f"AAA_{key}_{paint}",
                "alphaMode": "BLEND",
                "doubleSided": True,
                "pbrMetallicRoughness": {
                    "baseColorFactor": [rgb[0], rgb[1], rgb[2], alpha],
                    "metallicFactor": metal,
                    "roughnessFactor": rough,
                },
            }
            if glow > 0.001:
                m["emissiveFactor"] = [rgb[0] * glow, rgb[1] * glow, rgb[2] * glow]
            glass_mat_cache[paint] = len(doc["materials"])
            doc["materials"].append(m)
        return glass_mat_cache[paint]

    def make_mesh_json(mesh_name: str, node_name: str) -> dict:
        prims = []
        for kind, pos, nrm, uv, idx, paint in build_node_primitives(node_name):
            attrs = {
                "POSITION": add_accessor(pos, "VEC3"),
                "NORMAL": add_accessor(nrm, "VEC3"),
                "TEXCOORD_0": add_accessor(uv, "VEC2"),
            }
            prims.append(
                {
                    "attributes": attrs,
                    "indices": add_accessor(idx, "SCALAR"),
                    "material": 0 if kind == "opaque" else get_glass_mat(paint),
                }
            )
        return {"name": mesh_name, "primitives": prims}

    if preserve_graph == "replace_hull_in_original":
        # Replace every mesh node in original with our new AAA hull mesh
        mesh_nodes = [n for n in doc["nodes"] if "mesh" in n]
        assert len(mesh_nodes) == 1, f"Expected 1 hull mesh node, found {[n.get('name') for n in mesh_nodes]}"
        target_node = mesh_nodes[0]
        mname = hull_mesh_name or target_node.get("name", key + "_hull")
        doc["meshes"].append(make_mesh_json(mname, "Hull"))
        target_node["mesh"] = 0
    elif preserve_graph == "multi_node":
        # Preserve exact multi-node order & translations from original_glb (e.g., Worker: Arm_L, Arm_R, Body, Head)
        if original_glb is not None:
            orig_doc, _ = read_glb_raw(original_glb)
        else:
            orig_doc = json.loads((HERE / "anchors.json").read_text(encoding="utf-8"))[key]
        for ni, onode in enumerate(orig_doc["nodes"]):
            nname = onode["name"]
            new_node = {"name": nname}
            if "translation" in onode:
                new_node["translation"] = onode["translation"]
            if "rotation" in onode:
                new_node["rotation"] = onode["rotation"]
            if "scale" in onode:
                new_node["scale"] = onode["scale"]
            if "extras" in onode:
                new_node["extras"] = onode["extras"]
            if "mesh" in onode:
                new_node["mesh"] = len(doc["meshes"])
                doc["meshes"].append(make_mesh_json(nname, nname))
            doc["nodes"].append(new_node)
            doc["scenes"][0]["nodes"].append(ni)
    else:
        doc["meshes"].append(make_mesh_json(hull_mesh_name or key, "Hull"))
        doc["nodes"].append({"name": hull_mesh_name or key, "mesh": 0})
        doc["scenes"][0]["nodes"].append(0)

    # 7. Write GLB atomically
    doc["buffers"][0]["byteLength"] = len(blob)
    raw_json = json.dumps(doc, separators=(",", ":")).encode("utf8")
    raw_json += b" " * (-len(raw_json) % 4)
    total_len = 28 + len(raw_json) + len(blob)
    header = struct.pack("<4sIII4s", b"glTF", 2, total_len, len(raw_json), b"JSON")
    bin_hdr = struct.pack("<I4s", len(blob), b"BIN\0")
    out_glb = MODELS_DIR / f"{key}.glb"
    tmp = out_glb.with_suffix(".tmp")
    tmp.write_bytes(header + raw_json + bin_hdr + bytes(blob))
    tmp.replace(out_glb)

    # 8. Measure generated bounds and source triangle count.
    topo = {"triangles": int(sum(len(rp["f"]) for rp in raw_parts))}

    new_lo, new_hi = read_glb_bounds(out_glb)
    bounds_delta = None
    if original_glb is not None and original_glb.is_file():
        orig_lo, orig_hi = read_glb_bounds(original_glb)
        bounds_delta = {
            "lo_diff": np.round(new_lo - orig_lo, 4).tolist(),
            "hi_diff": np.round(new_hi - orig_hi, 4).tolist(),
            "max_abs_diff": float(max(np.abs(new_lo - orig_lo).max(), np.abs(new_hi - orig_hi).max())),
        }

    report = {
        "key": key,
        "label": meta["label"],
        "glb": str(out_glb.relative_to(ROOT)).replace("\\", "/"),
        "blend": f"cache/fidelity/aaa/blend/{key}.blend",
        "sha256": hashlib.sha256(out_glb.read_bytes()).hexdigest(),
        "size_mb": round(out_glb.stat().st_size / (1024 * 1024), 2),
        "triangles": int(topo["triangles"]),
        "rattle_parts": meta["rattle_used"],
        "texture_resolution": "4096x4096",
        "texture_maps": ["baseColor", "normal", "orm"] + (["emissive"] if emissive_png else []),
        "uv_charts": int(total_charts),
        "uv_coverage_pct": round(coverage, 1),
        "uv_overlaps": int(overlaps),
        "bounds_lo": np.round(new_lo, 4).tolist(),
        "bounds_hi": np.round(new_hi, 4).tolist(),
        "bounds_delta": bounds_delta,
        "elapsed_s": round(time.monotonic() - t0, 2),
    }

    manifest_path = AAA_ROOT / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf8")) if manifest_path.is_file() else {}
    manifest[key] = report
    manifest_tmp = manifest_path.with_suffix(".tmp")
    manifest_tmp.write_text(json.dumps(manifest, indent=2), encoding="utf8")
    manifest_tmp.replace(manifest_path)

    print(
        f"PACKED AAA 4K {key}: {report['triangles']:,} tris | {report['size_mb']} MB | "
        f"4096px {len(report['texture_maps'])} maps ({report['uv_coverage_pct']}% UV, {overlaps} overlaps) | "
        f"{report['elapsed_s']}s",
        flush=True,
    )
    return report
