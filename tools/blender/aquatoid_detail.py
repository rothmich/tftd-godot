"""Continuous Aquatoid sculpt. Work on the installed TCR skin in bind space.

Each split is shared by both incident faces. New weights are the interpolated
bone distribution, never a rigid parent chosen by proximity. No decorative
tubes, edge shells or detached chest pieces are used.
"""

import json

import numpy as np
from tcr_skin import ROOT, SOURCE, pack, unpack


def anatomy_topology(v, f, far):
    # More samples for the eyes, throat, pectoral transition and oblique
    # muscles. Use the original mesh elsewhere, including the teeth.
    x, y, z = v.T
    # Add support edges over the entire brow, temple, crown and frontal
    # sagittal ridge. A low continuous neural crest needs uniform samples.
    head = (y > 1.545) & (y < 2.18) & (z > 0.145) & (abs(x) < 0.24)
    chosen = ((y > 0.96) & (y < 1.446) & (abs(x) < 0.25)) | head
    if far:
        chosen &= (y > 1.06) & (y < 1.394)
    # Canonical edge IDs make non-uniform subdivision conforming. Each
    # original face has zero, one, two or three bisected edges.
    i, j = f, np.roll(f, -1, axis=1)
    keys = np.minimum(i, j).astype(np.int64) * len(v) + np.maximum(i, j)
    candidates = chosen[i] & chosen[j]
    edge_ids = np.unique(keys[candidates])
    a, b = np.divmod(edge_ids, len(v))
    long = np.linalg.norm(v[a] - v[b], axis=1) > (0.019 if far else 0.0041)
    candidates[candidates] = long[np.searchsorted(edge_ids, keys[candidates])]
    edge_ids = edge_ids[long]
    a, b = np.divmod(edge_ids, len(v))
    ids = np.zeros_like(f)
    ids[candidates] = np.searchsorted(edge_ids, keys[candidates]) + len(v)
    parts = [f[~candidates.any(axis=1)]]

    def tri(x, y, z):
        parts.append(np.stack((x, y, z), axis=1))

    for angle in range(3):
        p, q, r = np.roll(f, -angle, axis=1).T
        ab, bc, ca = np.roll(ids, -angle, axis=1).T
        m = (ab != 0) & (bc == 0) & (ca == 0)
        tri(p[m], ab[m], r[m])
        tri(ab[m], q[m], r[m])
        m = (ab != 0) & (bc != 0) & (ca == 0)
        tri(ab[m], q[m], bc[m])
        tri(p[m], ab[m], bc[m])
        tri(p[m], bc[m], r[m])
    all3 = candidates.all(axis=1)
    p, q, r = f[all3].T
    ab, bc, ca = ids[all3].T
    tri(p, ab, ca)
    tri(ab, q, bc)
    tri(bc, r, ca)
    tri(ab, bc, ca)
    result = np.concatenate(parts)
    if len(result) != len(f) + len(a) * 2:
        raise ValueError("Open edge in resculpt zone")
    return a, b, result


def interp_bones(bones, weights, a, b):
    hist = np.zeros((len(a), 10), np.float64)
    for src in (a, b):
        for slot in range(4):
            hist[np.arange(len(a)), bones[src, slot]] += weights[src, slot]
    order = np.argsort(-hist, axis=1, kind="stable")[:, :4]
    raw = np.take_along_axis(hist, order, axis=1)
    final = np.rint(raw * 255 / raw.sum(1, keepdims=True))
    final[:, 0] += 255 - final.sum(1)
    if final.min() < 0 or final.max() > 255:
        raise ValueError("Invalid interpolated skin weights")
    return order.astype("u1"), final.astype("u1")


def normals(v, f):
    p, q, r = v[f.T]
    face = np.cross(q - p, r - p)
    n = np.zeros_like(v)
    for corner in f.T:
        for i in range(3):
            n[:, i] += np.bincount(corner, weights=face[:, i], minlength=len(v))
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def relax(v, f):
    i, j = f.ravel(), np.roll(f, 1, axis=1).ravel()
    degree = np.maximum(1, np.bincount(i, minlength=len(v)))
    return np.stack(
        [np.bincount(i, weights=col[j], minlength=len(v)) / degree for col in v.T],
        axis=1,
    )


def bell(x, center, width):
    return np.exp(-np.square((x - center) / width))


def smooth(x, lo, hi):
    q = np.clip((x - lo) / (hi - lo), 0.0, 1.0)
    return q * q * (3.0 - 2.0 * q)


def refine(body, far):
    pos, color, mat, bones, weights, faces = body
    a, b, tri = anatomy_topology(pos, faces, far)
    joints, skin = interp_bones(bones, weights, a, b)
    v = np.vstack((pos, (pos[a] + pos[b]) * 0.5))
    c, m = [
        np.vstack((t, np.rint((t[a].astype(float) + t[b]) * 0.5).astype("u1")))
        for t in (color, mat)
    ]
    # Surface relaxation stays along the local normal to prevent the
    # triangulation drifting or collapsing at the high density transitions.
    n = normals(v, tri)
    x, y, z = v.T
    ax = abs(x)
    dermis = smooth(m[:, 6].astype(float) + m[:, 7], 70.0, 240.0)
    bodymask = (
        dermis * smooth(y, 0.83, 1.03) * smooth(y, 1.47, 1.35) * smooth(ax, 0.29, 0.175)
    )
    for _ in range(2 if far else 6):
        delta = relax(v, tri) - v
        v += (0.47 * bodymask * np.sum(delta * n, axis=1))[:, None] * n
    n = normals(v, tri)
    for _ in range(2):
        n = 0.55 * n + 0.45 * relax(n, tri)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    front = smooth(z, -0.012, 0.106) * smooth(n[:, 2], -0.05, 0.45)
    chest = front * bodymask
    side = np.sign(x)
    # Paired clavicles blend into the shoulder. The cartilage is widest
    # near the sternum and dissolves into the side of the rib cage.
    span = ax / 0.224
    clav_line = 1.335 + 0.081 * span - 0.043 * span**2 + 0.002 * side
    collar = (
        bell(y, clav_line, 0.016 + 0.006 * span)
        * smooth(ax, 0.006, 0.068)
        * smooth(ax, 0.233, 0.182)
    )
    hollow = bell(y, clav_line + 0.024, 0.021) * bell(ax, 0.099, 0.079)
    sternum = bell(x, 0, 0.021) * bell(y, 1.241, 0.091)
    pec = bell(ax, 0.096, 0.080) * bell(y, 1.278 + 0.015 * span, 0.056)
    upper = 0.009 * collar - 0.005 * hollow - 0.0045 * sternum + 0.011 * pec
    # Arcs have different spans and insertion points. The narrow edge of
    # each groove sits under a broad roll of tissue and tapers to zero.
    fold = np.zeros(len(v))
    shadow = np.zeros(len(v))
    for level, height, reach, roll in [
        (1.217, 0.0078, 0.211, 0.036),
        (1.168, 0.0068, 0.192, 0.043),
        (1.121, 0.0058, 0.170, 0.049),
        (1.079, 0.0045, 0.150, 0.05),
    ]:
        t = np.clip((ax - 0.022) / reach, 0.0, 1.0)
        arc = (
            level
            + roll * (1.0 - (1.0 - t) ** 2)
            - 0.021 * t**3
            + 0.002 * side * np.cos(6 * t + 37 * level)
        )
        taper = smooth(t, 0.00, 0.24) * smooth(t, 1.0, 0.63)
        crease = bell(y, arc - 0.014, 0.007 + 0.004 * t) * taper
        fold += height * (0.91 * bell(y, arc, 0.017) * taper - 0.59 * crease)
        shadow += crease
    flank = (
        bell(ax, 0.129 - 0.16 * (1.083 - y), 0.022)
        * bell(y, 1.053, 0.094)
        * smooth(z, 0.005, 0.092)
    )
    # Behind the orbit the gill slits are cut INTO the cheek. Paired
    # supraorbital lobes and a narrow temporal furrow replace forehead wires.
    temple = bell(y, 1.885, 0.182) * smooth(ax, 0.056, 0.23)
    sideface = smooth(ax, 0.128, 0.204) * bell(z, 0.096, 0.108)
    operculum = np.zeros(len(v))
    slits = np.zeros(len(v))
    for j in range(3):
        path = 0.115 - j * 0.042 + 0.47 * (y - 1.68) + 0.46 * (y - 1.68) ** 2
        length = bell(y, 1.70 + j * 0.014, 0.073 - j * 0.006)
        slits += length * bell(z, path, 0.009)
        operculum += length * (
            0.006 * bell(z, path + 0.013, 0.015) - 0.008 * bell(z, path, 0.010)
        )
    dome = 0.012 * temple - 0.005 * bell(ax, 0.093, 0.022) * bell(
        y, 1.934, 0.135
    ) * smooth(z, 0.13, 0.23)
    orbit = (
        bell(y, 1.687 + 0.37 * ax, 0.021)
        * bell(ax, 0.109, 0.076)
        * smooth(z, 0.176, 0.278)
    )
    tendon = (
        bell(ax, 0.304, 0.071)
        * bell(y, 0.851, 0.164)
        * bell(z, 0.111 + 0.30 * (0.86 - y), 0.024)
    )
    back = bell(z, -0.12, 0.09) * bell(y, 1.254, 0.155) * bell(ax, 0.111, 0.072)
    displacement = chest * (upper + fold) + dermis * (
        0.004 * flank
        + 0.0065 * orbit
        + sideface * operculum
        + dome
        + 0.005 * tendon
        + 0.006 * back
    )
    # Keep near and far silhouettes consistent and stop small triangles
    # around eyelids or medical hardware from inverting on inward folds.
    candidate = v + n * displacement[:, None]
    orig = np.concatenate((pos, (pos[a] + pos[b]) * 0.5))

    def area(coords):
        p, q, r = coords[tri.T]
        return np.cross(q - p, r - p)

    old = area(orig)
    for iteration in range(12):
        bad = np.sum(old * area(candidate), axis=1) < 0.18 * np.sum(old * old, axis=1)
        if not bad.any():
            break
        idx = np.unique(tri[bad])
        candidate[idx] = 0.55 * orig[idx] + 0.45 * candidate[idx]
    if bad.any():
        raise ValueError("Face inversion")
    # Countershading follows the anatomy. Warm ventral pigmentation,
    # cooler dorsal surfaces and scattered chromatophores cross UV seams.
    warm = chest * (0.52 + 0.41 * bell(ax, 0.081, 0.087)) + 0.19 * front * bell(
        y, 1.0, 0.18
    )
    cold = smooth(z, 0.15, -0.09) * 0.60 + 0.36 * bell(y, 1.88, 0.24) * smooth(
        ax, 0.06, 0.2
    )
    pattern = (
        np.sin(21 * x + 11 * z + 1.4 * np.cos(y * 21))
        + np.sin(25 * z + 14 * y + np.sin(52 * x))
        + 0.42 * np.cos(47 * y + 39 * z)
    )
    dark = smooth(pattern, 0.49, 2.23)
    fleck = smooth(
        np.sin(114 * x + np.sin(58 * z) * 3)
        + np.cos(142 * y + 3 * np.sin(88 * x) + 62 * z),
        1.58,
        1.94,
    )
    edge = sideface * slits
    shade = (
        1.0
        - 0.16 * chest * shadow
        - 0.16 * hollow * chest
        - 0.08 * sternum * chest
        - 0.39 * edge
        - 0.135 * dark
        - 0.21 * fleck * (0.2 + dark)
        + 0.08 * collar * chest
        + 0.048 * pattern
    )
    palette = c[:, :3].astype(float)
    tissue = (
        palette * [0.89, 1.0, 1.045]
        + warm[:, None] * [30.0, 18.0, 11.0]
        + cold[:, None] * [-6.0, -8.0, 9.0]
    )
    tissue += ((1.0 - dark) * fleck)[:, None] * [23.0, 20.0, 4.0]
    palette += dermis[:, None] * (tissue * shade[:, None] - palette)
    # The original cranial ridge had seven rounded, pale nodules mounted on
    # the outside of a narrow wire. They read as beads. Recontour them as a
    # single low crest that broadens into the brow and tapers at the crown.
    # Slight lobe variation keeps the silhouette biological without isolated
    # ornaments. Wider shallow troughs integrate the old nodule volumes.
    neural_axis = 0.008 * np.sin((y - 1.78) * 10.0) + 0.004 * np.sin((y - 1.80) * 21.0)
    crown_envelope = smooth(y, 1.78, 1.91) * smooth(y, 2.17, 2.04)
    taper = np.clip(crown_envelope, 0.0, 1.0)
    lateral = x - neural_axis
    crest_width = 0.042 + 0.011 * smooth(y, 1.79, 1.98)
    crest = np.exp(-np.square(lateral / crest_width)) * taper
    # The raised nodules share the main scalp mesh. The original ivory vertex
    # colors identify them. Gently draw the central cap surfaces toward the
    # rounded skull shell while retaining the central ridge and cheek relief.
    shell_x = x / 0.300
    shell_y = (y - 1.875) / 0.262
    shell_q = np.clip(1.0 - shell_x * shell_x - shell_y * shell_y, 0.008, 1.0)
    skull_z = 0.055 + 0.312 * np.sqrt(shell_q) + 0.004 * crest
    ivory = (
        (y > 1.82)
        & (y < 2.19)
        & (ax < 0.055)
        & (c[:, 0] > 145)
        & (c[:, 1] > 135)
        & (c[:, 2] < 190)
    )
    head_blend = (
        np.exp(-np.power(ax / 0.115, 4.0))
        * smooth(y, 1.70, 1.86)
        * smooth(y, 2.26, 2.20)
        * smooth(z, 0.09, 0.18)
    )
    cap_excess = np.maximum(candidate[:, 2] - skull_z - 0.003, 0.0) * head_blend
    before_flatten = candidate.copy()

    strength = 1.0
    for _ in range(12):
        candidate[:] = before_flatten
        candidate[:, 2] -= strength * cap_excess
        new_normals = area(candidate)
        inverted = np.sum(old * new_normals, axis=1) < 0.08 * np.sum(old * old, axis=1)
        if not inverted.any():
            break
        strength *= 0.72
    if inverted.any():
        raise ValueError("Cranial crest flattening inverted a face")
    # Validate the final surface in the same 16-bit coordinate grid used
    # by the native reader. A sliver can collapse when rounded for storage.
    grid = np.rint((candidate - candidate.min(0)) * (65535 / np.ptp(candidate, axis=0).max()))
    if (np.sum(old * area(grid), axis=1) <= 0).any():
        raise ValueError("Quantization collapsed or reversed a face")
    edges = np.sort(np.stack((tri, np.roll(tri, -1, axis=1)), axis=-1), axis=-1)
    edge_ids = edges[:, :, 0].astype(np.int64) * len(candidate) + edges[:, :, 1]
    if not (np.unique(edge_ids, return_counts=True)[1] == 2).all():
        raise ValueError("Subdivision left an open or non-manifold edge")

    # Warm pigment and a recessed soft shadow make this a cartilage seam
    # inside the dermis, rather than exposed pale beads or hard piping.
    neural = np.exp(-np.square(lateral / (crest_width * 0.55))) * taper
    side_ridges = (
        np.exp(-np.square((np.abs(lateral) - crest_width * 1.22) / 0.011)) * taper
    )
    skull = dermis * smooth(y, 1.78, 1.93) * smooth(y, 2.17, 2.02)
    palette += skull[:, None] * crest[:, None] * np.array([8.0, 12.0, 4.0])
    palette -= skull[:, None] * neural[:, None] * np.array([9.0, 10.0, 6.0])
    palette += skull[:, None] * side_ridges[:, None] * np.array([3.0, 5.0, 2.0])
    # Blend the ivory pigment of the seven nodules into the surrounding scalp.
    skin_reference = (
        (y > 1.78) & (y < 2.20) & (ax < 0.15) & (c[:, 0] < 140) & (m[:, 6] > 200)
    )
    if ivory.any() and skin_reference.any():
        from scipy.spatial import cKDTree

        nearby = np.flatnonzero(skin_reference)
        tree = cKDTree(v[nearby])
        distance, index = tree.query(candidate[ivory], k=8, workers=2)
        reference = c[nearby[index], :3].astype(float)
        closeness = 1.0 / np.maximum(distance, 0.001)
        local = np.sum(reference * closeness[:, :, None], axis=1) / closeness.sum(
            axis=1, keepdims=True
        )
        palette[ivory] = local * 0.78 + np.array([70.0, 125.0, 72.0]) * 0.22

    c[:, :3] = np.clip(np.rint(palette), 0, 255).astype("u1")
    body[:] = [
        candidate,
        c,
        m,
        np.vstack((bones, joints)),
        np.vstack((weights, skin)),
        tri,
    ]
    return {
        "before": len(faces),
        "after": len(tri),
        "new_vertices": len(a),
        "max_shift": float(np.linalg.norm(candidate - orig, axis=1).max()),
        "inversions": int(bad.sum()),
    }


def generate():
    out = ROOT / "cache" / "aquatoid"
    report = {}
    for lod in ("near", "far"):
        src = SOURCE / f"aqua_{lod}.bin"
        head, data = unpack(src)
        report[lod] = refine(data[0], lod == "far")
        pack(out / src.name, head, data)
        print(src.stem, report[lod], flush=True)
    (out / "manifest.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    generate()
