"""Sculpt tailored Aquanaut suits and attach fitted hardware to the existing rig.

blender -b --factory-startup --python-exit-code 1 -P tools/blender/aquanaut_detail.py -- tdxcom_0
"""
import argparse
import json
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from aquanaut_kit import VARIANTS, Tooling, library
from tcr_skin import ROOT, SOURCE, pack, unpack

OUT = ROOT / "cache" / "aquanaut"


def saturate(values: np.ndarray) -> np.ndarray:
    return np.clip(values, 0.0, 1.0)


def bell(values: np.ndarray, scale: float) -> np.ndarray:
    return np.exp(-np.square(values / scale))


def object_normals(name: str, pos: np.ndarray, triangles: np.ndarray) -> np.ndarray:
    """Read Blender's area weighted smooth vertex normals in TCR coordinates."""
    mesh = bpy.data.meshes.new(name)
    coords = np.ascontiguousarray(
        pos[:, [0, 2, 1]] * [1.0, -1.0, 1.0], dtype=np.float32
    )
    mesh.vertices.add(len(coords))
    mesh.vertices.foreach_set("co", coords.ravel())
    mesh.loops.add(triangles.size)
    mesh.loops.foreach_set("vertex_index", triangles.astype(np.int32).ravel())
    mesh.polygons.add(len(triangles))
    mesh.polygons.foreach_set(
        "loop_start", np.arange(0, triangles.size, 3, dtype=np.int32)
    )
    mesh.polygons.foreach_set("use_smooth", np.ones(len(triangles), dtype=bool))
    mesh.update(calc_edges=True)
    normals = np.empty((len(coords), 3), dtype=np.float32)
    mesh.vertices.foreach_get("normal", normals.ravel())
    bpy.data.meshes.remove(mesh)
    return normals[:, [0, 2, 1]] * [1.0, 1.0, -1.0]


def tailor(x, y, z, mat):
    ax = np.abs(x)

    def bell(t):
        return np.exp(-np.square(t))

    def sat(t):
        return np.clip(t, 0, 1)

    # Tailored neoprene. Retain the face, gloves, neck, armour, and the soles.
    textile = mat[:, 0].astype(float) / 255
    leg = bell((y - 0.842) / 0.212) * bell((ax - 0.209) / 0.1)
    sleeve = bell((y - 1.62) / 0.16) * bell((ax - 0.44) / 0.11)
    trunk = bell((y - 1.535) / 0.18) * bell(ax / 0.20)
    seam = bell((ax - 0.191) / 0.011) * bell((y - 1.75) / 0.33)
    wrinkle = (
        leg * np.cos(52 * y + 9 * x - 6 * z)
        + sleeve * np.cos(69 * y - 7 * z)
        + trunk * np.cos(43 * y + 3 * np.sin(9 * x))
    )
    displacement = textile * (wrinkle * 0.0015 + 0.0045 * seam)
    # Navy stretch panels along each flank and inner elbow, with a
    # narrow woven edge. Leave the cyan silhouette of the suit intact.
    panel = bell((ax - 0.231) / 0.059) * bell((y - 1.74) / 0.39)
    arm = bell((ax - 0.441) / 0.118) * bell((y - 1.51) / 0.135)
    inside = bell((ax - 0.112) / 0.06) * bell((y - 1.09) / 0.28)
    patches = np.clip(panel + 0.77 * arm + 0.71 * inside, 0, 1)
    piping = bell((patches - 0.39) / 0.056)
    weave = 0.04 * np.cos(445 * y + 18 * np.sin(22 * z)) + 0.033 * np.sin(
        373 * x + 240 * z
    )
    shade = 1 + textile[:, None] * np.array([-0.206, -0.079, -0.013])
    shade *= (
        1 + textile[:, None] * (weave + 0.25 * piping - 0.51 * patches)[:, None]
    )
    shade *= 1 + (0.082 * wrinkle + 0.19 * seam)[:, None] * textile[:, None]

    # An inset, sealed zipper flows from the belt to the diaphragm. The
    # seam and its two stitched welts live in the suit skin and flex with it.
    entry = (
        textile
        * sat((z - 0.04) * 16)
        * sat((y - 1.47) * 30)
        * sat((1.811 - y) * 22)
    )
    seamline = x + 0.057 * sat((1.794 - y) * 4)
    distance = np.abs(seamline)
    flap = bell(distance / 0.025)
    edge = bell((distance - 0.026) / 0.004)
    slit = bell(distance / 0.005)
    stitch = edge * sat(2.4 * np.cos(535 * y) + 0.2)
    shade *= (
        1.0 - entry * (0.54 * flap + 0.26 * edge + 0.29 * slit - 0.20 * stitch)
    )[:, None]
    displacement += entry * (0.0045 * flap - 0.003 * slit + 0.0025 * edge)
    # Curved flatlock panels flank the abdomen. Avoid rigid bands on
    # material that bends as the diver kneels.
    flank = ax - (0.141 + 0.047 * sat((y - 1.57) * 4))
    band = sat((0.041 - abs(flank)) / 0.018)
    dark = entry * band * (0.38 + 0.15 * sat((1.725 - y) * 10))
    shade *= 1.0 - dark[:, None] * np.array([1.0, 0.86, 0.72])
    displacement += entry * (
        0.002 * band - 0.0013 * bell((abs(flank) - 0.037) / 0.007)
    )
    return shade, displacement


def protect_folds(base, proposed, faces):
    """Limit relief near tight bends, including the TCR position rounding step."""
    def areas(v, tri):
        a, b, c = v[tri.T]
        return np.cross(b - a, c - a)

    # Work in integer grid units for the source too. Several stock variants
    # contain collinear faces that have no orientation to preserve.
    source_step = np.ptp(base, axis=0).max() / 65535
    old = areas(np.rint((base - base.min(0)) / source_step), faces)
    threshold = 0.12 * (old * old).sum(1)
    target = proposed[:len(base)]
    # Hardware can move the quantization origin. Re-evaluate it after each
    # pass so a near-degenerate glove facet cannot flip on the final write.
    for attempt in range(24):
        lo = proposed.min(0)
        step = np.ptp(proposed, axis=0).max() / 65535
        packed = np.rint((target - lo) * (1.0 / step))
        area = areas(packed, faces) * (step / source_step)**2
        bad = (old * area).sum(1) < threshold
        if not bad.any():
            return
        changed = np.unique(faces[bad])
        target[changed] += (base[changed] - target[changed]) * (0.60 if attempt < 14 else 1.0)
    raise ValueError(f"Unable to preserve {int(bad.sum())} original face orientations")


def build(model, lod, parts):
    path = OUT / f"{model}_{lod}.bin"
    head, data = unpack(SOURCE / path.name)
    base_pos, _, mat, base_bones, base_weights, base_triangles = data[0]
    n = len(base_pos)
    kit = Tooling(model, data[0], head, lod == "far")
    kit.diver()
    fittings = kit.integrate(parts, data[0])
    pos, color, _, bones, weights, triangles = data[0]
    if not np.array_equal(triangles[:len(base_triangles)], base_triangles):
        raise ValueError("Hardware changed the source triangle order")
    normals = object_normals(path.stem, base_pos, base_triangles)
    # Express the feature masks in the standard suit's proportions.
    x, y, z = (base_pos / kit.scale).T
    ax = np.abs(x)
    shade, folds = tailor(x, y, z, mat)
    color[:n, :3] = np.clip(np.rint(color[:n, :3] * shade), 0, 255)
    near = lod == "near"
    # Face lines are sculpted into the skinned surface. The pressure glass
    # remains large and rounded, while more of the natural cheek and brow
    # anatomy reads through it from the tactical camera.
    face = (
        bell(y - 2.126, 0.092)
        * saturate((z - 0.018) * 12.0)
        * saturate((0.178 - ax) * 18.0)
    )
    skin_side = saturate(normals[:, 2] * 1.25)
    brow = (
        (0.0060 if near else 0.0030) * bell(ax - 0.074, 0.054) * bell(y - 2.188, 0.027)
    )
    bridge = (0.0120 if near else 0.0055) * bell(x, 0.040) * bell(y - 2.125, 0.071)
    tip = (0.0060 if near else 0.0028) * bell(x, 0.034) * bell(y - 2.073, 0.026)
    cheek = (
        (0.0090 if near else 0.0040) * bell(ax - 0.097, 0.039) * bell(y - 2.124, 0.055)
    )
    eye = (
        (0.0032 if near else 0.0012) * bell(ax - 0.073, 0.040) * bell(y - 2.148, 0.018)
    )
    chin = (0.0045 if near else 0.0020) * bell(ax, 0.081) * bell(y - 2.035, 0.026)
    face_relief = face * skin_side * (brow + bridge + tip + cheek + chin - eye)
    displacement = (face_relief + folds) * kit.scale

    # Relaxed glove knuckles and seams are shaped into the existing rigged
    # hand. Each crease is shallow and broad. The finger surface remains part
    # of the original mesh so all four animation weights and grips survive.
    if near:
        for side in (-1.0, 1.0):
            palm = np.asarray(head["palm"], dtype=np.float64) * [side, 1.0, 1.0]
            elbow = np.asarray(head["elbow"], dtype=np.float64) * [side, 1.0, 1.0]
            forearm = palm - elbow
            forearm /= np.linalg.norm(forearm)
            across_axis = np.array([0.0, 0.0, 1.0]) - forearm * forearm[2]
            across_axis /= np.linalg.norm(across_axis)
            local = base_pos - palm
            along = local @ forearm
            across = local @ across_axis
            # Require a real left/right forearm weight. Nearest points on the
            # thigh can lie at the same height in the unpacked rest pose.
            forearm_id = 3 if side < 0 else 4
            glove = ((bones[:n] == forearm_id) & (weights[:n] > 110)).any(axis=1)
            body_side = (
                glove
                * saturate((along + 0.025) / 0.065)
                * saturate((0.18 - along) / 0.05)
            )
            face_side = saturate(normals[:, 2] * 1.5)
            hand_zone = glove & (along > 0.005) & (along < 0.155)
            hand_width = (
                float(np.quantile(np.abs(across[hand_zone]), 0.86))
                if hand_zone.any()
                else 0.083
            )
            hand_width = float(np.clip(hand_width, 0.060, 0.105))
            hand_length = (
                float(np.quantile(along[hand_zone], 0.98)) if hand_zone.any() else 0.145
            )
            digit_scale = float(np.clip(hand_length / 0.145, 0.80, 1.15))
            spread = hand_width * np.array([-0.65, -0.22, 0.22, 0.65])
            finger_radius = hand_width * np.array([0.21, 0.24, 0.24, 0.21])
            pads = np.zeros(n, dtype=np.float64)
            for offset, radius in zip(spread, finger_radius):
                for station in (0.056, 0.090):
                    pads += (
                        radius
                        * 0.32
                        * bell(across - offset, hand_width * 0.25)
                        * bell(along - station * digit_scale, 0.020 * digit_scale)
                    )
            valleys = np.zeros(n, dtype=np.float64)
            for offset in hand_width * np.array([-0.44, 0.0, 0.44]):
                valleys += (
                    0.0018
                    * bell(across - offset, hand_width * 0.11)
                    * bell(along - 0.073 * digit_scale, 0.039 * digit_scale)
                )
            relief = body_side * face_side * (pads - valleys)
            displacement += relief
            # Fade the material response with the sculpt so the creases read
            # softly in the suit rubber and avoid bright repeated striping.
            shade = np.clip(1.0 - body_side * valleys * 14.0, 0.96, 1.0)
            color[:n, :3] = np.clip(
                np.rint(color[:n, :3] * shade[:, None]), 0, 255
            ).astype(np.uint8)

    pos[:n] = base_pos + normals * displacement[:, None]
    # A flatter center keeps the visor clear without changing its seal size.
    pane_delta = 0.0
    if not model.endswith("l") and len(data) > 1:
        pane = data[1][0]
        px, py, pz = (pane / kit.scale).T
        radial = np.square(px / 0.142) + np.square((py - 2.43) / 0.146)
        convex = saturate((pz - 0.075) / 0.045)
        pane_delta = float(np.max(0.012 * np.square(saturate(1.0 - radial)) * convex))
        pane[:, 2] -= 0.012 * np.square(saturate(1.0 - radial)) * convex

    if np.max(np.abs(displacement)) > 0.022 or not np.isfinite(pos).all():
        raise ValueError(f"Sculpt exceeded its safe range: {path.name}")
    if not np.array_equal(data[0][3][:n], base_bones) or not np.array_equal(
        data[0][4][:n], base_weights
    ):
        raise ValueError(f"Sculpt modified skin weights: {path.name}")
    protect_folds(base_pos, pos, base_triangles)
    pack(path, head, data)
    return {"file": path.name, "base_vertices": n, "hardware": fittings,
            "vertices": len(pos), "triangles": len(triangles),
            "max_shift": float(np.max(np.abs(displacement))), "visor_shift": pane_delta}


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("models", nargs="*", help="one or more tdxcom keys, or omit for all")
    selected = parser.parse_args(args).models or VARIANTS
    if not set(selected).issubset(VARIANTS):
        parser.error("Choose from " + ", ".join(VARIANTS))
    parts = library()
    rows = []
    for model in selected:
        for lod in ("near", "far"):
            record = build(model, lod, parts)
            print(record, flush=True)
            rows.append(record)
    (OUT / "manifest.json").write_text(json.dumps(rows, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
