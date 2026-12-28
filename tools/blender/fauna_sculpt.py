import numpy as np

def vertex_normals(pos, faces):
    tri = pos[faces]
    face = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    out = np.zeros_like(pos, dtype=float)
    for corner in range(3):
        np.add.at(out, faces[:, corner], face)
    out /= np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9)
    return out

def smooth_sculpt(pos, col, mat, key, lod, faces=None):
    """Add broad, low-relief anatomy directly to the animated source mesh.

    Human-scale details are integrated into the mesh. No tube ribs or applique
    tracks are used across a creature torso. Existing high-density body vertices
    carry the contour, with material masks preserving each painted tissue.
    """
    p = np.asarray(pos, float)
    x, y, z = p.T
    skin = mat[:, 6].astype(float) / 255.0
    wet = mat[:, 7].astype(float) / 255.0
    hard = mat[:, 1].astype(float) / 255.0
    soft_mask = np.clip(skin * 0.78 + wet * 0.25, 0, 1)
    shell_mask = np.clip(hard * 0.92 + mat[:, 2].astype(float) / 255.0 * 0.12, 0, 1)
    phase = 5.2 * x + 4.4 * z + 2.0 * np.sin(3.0 * y + 1.2 * z)
    relief = 0.0015 * np.sin(phase) * soft_mask + 0.0019 * np.sin(phase * 0.47 + 1.1) * shell_mask
    pigment = np.zeros((len(p), 3), float)

    def fair_front(mask, strength=0.42, iterations=10):
        """Fair old rib-band facets into a continuous surface on the source mesh."""
        nonlocal p
        tri = np.asarray(faces, dtype=np.int32)
        neigh_sum = np.zeros_like(p)
        degree = np.zeros(len(p), dtype=float)
        for a, b in ((tri[:, 0], tri[:, 1]), (tri[:, 1], tri[:, 0]), (tri[:, 1], tri[:, 2]), (tri[:, 2], tri[:, 1]), (tri[:, 2], tri[:, 0]), (tri[:, 0], tri[:, 2])):
            np.add.at(neigh_sum, a, p[b])
            np.add.at(degree, a, 1.0)
        degree = np.maximum(degree[:, None], 1.0)
        for _ in range(iterations):
            avg = np.zeros_like(p)
            for a, b in ((tri[:, 0], tri[:, 1]), (tri[:, 1], tri[:, 0]), (tri[:, 1], tri[:, 2]), (tri[:, 2], tri[:, 1]), (tri[:, 2], tri[:, 0]), (tri[:, 0], tri[:, 2])):
                np.add.at(avg, a, p[b])
            lap = avg / degree - p
            p += strength * mask[:, None] * lap
            if _ % 2 == 1:
                avg.fill(0.0)
                for a, b in ((tri[:, 0], tri[:, 1]), (tri[:, 1], tri[:, 0]), (tri[:, 1], tri[:, 2]), (tri[:, 2], tri[:, 1]), (tri[:, 2], tri[:, 0]), (tri[:, 0], tri[:, 2])):
                    np.add.at(avg, a, p[b])
                p -= 0.63 * mask[:, None] * (avg / degree - p)

    def gauss(u, v, width, height):
        return np.exp(-((u / width) ** 2 + (v / height) ** 2) * 1.4)
    if key in ('deepone', 'gillman', 'tasoths') and faces is not None and len(faces):
        lo, hi = (0.64, 1.31) if key == 'tasoths' else (0.7, 1.57)
        u = np.clip((np.abs(x) - 0.4) / 0.07, 0, 1)
        side = 1 - u * u * (3 - 2 * u)
        low = np.clip((y - lo) / 0.14, 0, 1)
        low = low * low * (3 - 2 * low)
        high = np.clip((hi - y) / 0.14, 0, 1)
        high = high * high * (3 - 2 * high)
        front = np.clip((z - 0.035) / 0.17, 0, 1)
        front = front * front * (3 - 2 * front)
        fair_front(soft_mask * side * low * high * front, 0.62, 24)
    if key in ('deepone', 'gillman'):
        front = np.clip((z + 0.01) / 0.2, 0, 1) ** 1.5
        for side in (-1.0, 1.0):
            clavicle = gauss(x - side * 0.2, y - 1.84, 0.18, 0.14)
            pec = gauss(x - side * 0.23, y - 1.63, 0.25, 0.19)
            relief += front * soft_mask * (0.009 * clavicle + 0.007 * pec)
        if key == 'gillman':
            for side in (-1.0, 1.0):
                for j in range(3):
                    yy = 2.245 - j * 0.064
                    xx = side * (0.28 + 0.027 * j)
                    u = x - xx
                    v = y - yy + side * u * 0.52
                    slit = gauss(u, v, 0.105, 0.014)
                    pad = gauss(u, v, 0.12, 0.034)
                    groove = 0.0085 * slit - 0.0035 * pad
                    relief += front * soft_mask * groove
                    # Keep the grooves and raised skin pads legible at tactical
                    # distance while staying inside the existing Gillman palette.
                    pigment -= (slit * 0.38 + pad * 0.10)[:, None] * np.array([0.38, 0.72, 0.76])[None, :]
        else:
            crease = np.zeros(len(p))
            for side in (-1.0, 1.0):
                crease = np.maximum(crease, gauss(x - side * 0.31, y - 1.49, 0.028, 0.17))
            relief += front * soft_mask * (0.0025 * np.sin(22 * y + 3 * z) - 0.003 * crease)
            pigment -= crease[:, None] * np.array([0.12, 0.2, 0.19])[None, :]
    elif key == 'lobster':
        for band, yy in enumerate((2.93, 2.65, 2.34, 2.02, 1.71, 1.41, 1.12)):
            width = 0.4 if band < 3 else 0.31
            longitudinal = gauss(y - yy, np.abs(x) - 0.12, 0.14, width)
            outer = np.clip((np.abs(x) - 0.16) / 0.32, 0, 1)
            relief += shell_mask * (0.01 * longitudinal - 0.0028 * np.exp(-((y - yy) / 0.014) ** 2) * outer)
            pigment += longitudinal[:, None] * np.array([0.078, 0.092, 0.084])[None, :]
            seam = np.exp(-((y - yy) / 0.014) ** 2) * outer
            pigment -= seam[:, None] * np.array([0.075, 0.105, 0.10])[None, :]
        for side in (-1.0, 1.0):
            eye = gauss(x - side * 0.34, y - 2.89, 0.095, 0.115)
            relief -= shell_mask * 0.004 * eye
            pigment -= eye[:, None] * np.array([0.12, 0.17, 0.19])[None, :]
    elif key == 'tasoths':
        tail = np.clip((1.2 - y) / 0.42, 0, 1)
        for j in range(6):
            yy = 0.64 + j * 0.105
            center = 0.21 + 0.025 * j
            arc = np.abs(x) - center - 0.09 * np.sin((y - yy) * 4.0)
            crease = np.exp(-((y - yy) / 0.016) ** 2 - (arc / 0.31) ** 2)
            relief -= soft_mask * tail * 0.0045 * crease
            pigment -= (crease * tail)[:, None] * np.array([0.21, 0.25, 0.28])[None, :]
        keel = np.exp(-(x / 0.085) ** 2) * np.exp(-((y - 1.48) / 0.6) ** 2) * np.clip((-z - 0.1) / 0.25, 0, 1)
        relief += soft_mask * 0.009 * keel
        pigment += keel[:, None] * np.array([0.03, 0.045, 0.045])[None, :]
    elif key in ('biodron', 'calcin', 'tentac', 'triscen', 'xarquid', 'hallucin'):
        if key == 'calcin':
            field = np.sin(8.5 * y + 1.4 * np.sin(3 * z))
            relief += shell_mask * 0.0065 * field
        elif key == 'biodron':
            field = np.sin(5 * x + 7 * z + 1.1 * np.sin(4 * y))
            relief += shell_mask * 0.008 * field
        elif key == 'tentac':
            field = np.sin(6 * x + 4 * y + 2 * np.sin(4 * z))
            relief += soft_mask * 0.003 * field
        elif key == 'triscen':
            field = np.sin(7 * y + 3 * np.sin(2 * x))
            relief += soft_mask * 0.0045 * field
        elif key == 'xarquid':
            field = np.sin(5 * y + 3 * np.cos(3 * z))
            relief += soft_mask * 0.005 * field
        else:
            field = np.sin(5 * y + 5 * z + 1.3 * np.sin(3 * x))
            relief += soft_mask * 0.0035 * field
        angle = np.arctan2(x, z)
        r = np.hypot(x, z)
        metal = mat[:, 3].astype(float) / 255
        textile = mat[:, 0].astype(float) / 255
        if key == 'biodron':
            annulus = np.clip((r - 0.3) * 6, 0, 1) * np.minimum(hard + metal, 1)
            arc = angle * 9 + 0.07 * np.sin(y * 5)
            seam = np.exp(-(np.sin(arc) / 0.085) ** 2) * annulus
            bevel = np.exp(-(np.sin(arc - 0.14) / 0.13) ** 2) * annulus
            relief += 0.002 * bevel - 0.0027 * seam
            pigment += (bevel * 0.08 - seam * 0.23)[:, None]
        elif key == 'calcin':
            folds = np.sin(59 * y + 14 * abs(x) + 5 * np.sin(x * 6 + z * 5))
            mask = np.maximum(textile, mat[:, 2] / 255.0) * gauss(abs(x) - 0.45, y - 1.53, 0.32, 0.39)
            relief += 0.0031 * mask * folds
            pigment += (mask * folds * 0.085)[:, None]
            patina = metal * (1 - np.cos(13 * angle + 4 * np.sin(y * 19))) * 0.5
            pigment += patina[:, None] * np.array([-0.07, 0.01, 0.045])
        elif key == 'hallucin':
            plume = np.cos(11 * angle + 1.4 * np.sin(y * 6)) * soft_mask
            membrane = gauss(y - 1.48, r - 0.54, 0.58, 0.61)
            relief += 0.0042 * plume * membrane
            pigment += (membrane * plume)[:, None] * np.array([0.025, 0.055, 0.072])
        elif key == 'tentac':
            folds = np.sin(27 * x + 8 * np.sin(y * 6 + 1.3 * np.cos(9 * z)))
            ridge = soft_mask * np.clip((y - 1.0) * 1.7, 0, 1)
            relief += 0.0024 * folds * ridge
            pigment += (folds * ridge)[:, None] * np.array([0.042, 0.067, 0.071])
        elif key == 'triscen':
            saddles = (np.sin(32 * x + 5 * np.sin(z * 5)) * np.sin(26 * y + 5 * np.cos(z * 4))) ** 2
            back = soft_mask * np.clip((y - 0.62) * 1.6, 0, 1)
            relief += 0.003 * back * saddles
            pigment -= (back * saddles)[:, None] * np.array([0.065, 0.105, 0.13])
        else:
            mantle = (hard + soft_mask) * np.clip(y - 0.35, 0, 1)
            rings = np.cos(29 * r - 6 * y + 1.6 * np.sin(angle * 5))
            relief += 0.003 * mantle * rings
            pigment += (mantle * rings)[:, None] * np.array([0.056, 0.045, 0.021])
    if faces is not None and len(faces):
        normals = vertex_normals(p, faces)
        out = p + normals * relief[:, None]
        if key in ('biodron', 'calcin', 'tentac', 'hallucin', 'xarquid', 'triscen'):

            def vectors(v):
                a, b, c = v[faces.T]
                return np.cross(b - a, c - a)
            reference = vectors(p)
            for _ in range(16):
                bad = (reference * vectors(out)).sum(1) < 0.2 * (reference * reference).sum(1)
                if not np.any(bad):
                    break
                idx = np.unique(faces[bad])
                out[idx] = p[idx] + (out[idx] - p[idx]) * 0.4
            assert not bad.any(), key + ' inverted face'
    else:
        out = p.copy()
    col[:, :3] = np.clip(np.rint(col[:, :3].astype(float) * (1 + pigment)), 0, 255).astype(np.uint8)
    return out
