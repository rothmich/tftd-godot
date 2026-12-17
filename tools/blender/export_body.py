# blender -b human_base_meshes_bundle.blend --factory-startup --python export_body.py -- <out.bin> <multires level>
#
# Writes "GEO-body_male_realistic" from Blender Studio's Human Base Meshes (CC0) with its eyes, for the game's
# civilian, sailor and zombie: scaled to a crown at y 2.60, arms lowered from the A-pose, weighted to the game's seven
# body parts and dressed. The zombie is also starved, his jaw drops and his back is bent; his teeth are added here.
#
# File 'THB2': u32 vertex count, u32 triangle count, then per vertex:
#   for each of the three: 3 f32 position, 3 f32 normal, 3 f32 rest position (standing straight; the shader draws cloth
#   patterns, tears and the face there), 8 u8 material shares (slots of unit_sculpt.gdshader: cloth, hard, rubber,
#   metal, glass, lamp, skin, darkskin; claw is what is left to 255),
#   then u8 part (0 skin, 1 eye, 2 tooth), 4 u8 bones, 4 u8 weights (sum 255);
# then u32 indices. Game axes: x right, y up, z forward, the face toward +z.
# Bones: 0 torso, 1 left arm, 2 right arm, 3 left forearm, 4 right forearm, 5 left leg, 6 right leg.
import bpy, bmesh, struct, sys, math
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index("--") + 1:]
out, level = argv[0], int(argv[1])
DZ = 0.071  # as for the head, so that both sit in the same place

body = bpy.data.objects["GEO-body_male_realistic"]
eyes = [bpy.data.objects["GEO-body_male_realistic.eye.L"], bpy.data.objects["GEO-body_male_realistic.eye.R"]]
for m in body.modifiers:
    if m.type == 'MULTIRES':
        m.levels = level
dg = bpy.context.evaluated_depsgraph_get()
crown = max((body.matrix_world @ v.co).z for v in body.data.vertices)
S = 2.60 / crown

meshes = []
for obj, part in [(body, 0)] + [(e, 1) for e in eyes]:
    me = obj.evaluated_get(dg).to_mesh()
    bm = bmesh.new(); bm.from_mesh(me); bm.transform(obj.matrix_world)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.normal_update()
    meshes.append((bm, part))

# The head's frame (export_head.py): centred on the head's own points.
head = [v.co for v in meshes[0][0].verts if v.co.z * S > 2.30]
cx = sum(c.x for c in head) / len(head)
cy = sum(c.y for c in head) / len(head)

def game(c):
    return Vector(((c.x - cx) * S, c.z * S, -(c.y - cy) * S + DZ))

def game_n(n):
    return Vector((n.x, n.z, -n.y)).normalized()

V, N, PART, I = [], [], [], []
for bm, part in meshes:
    base = len(V)
    for v in bm.verts:
        V.append(game(v.co)); N.append(game_n(v.normal)); PART.append(part)
    for f in bm.faces:
        I.extend(base + v.index for v in f.verts)

# ---- the zombie's teeth: small tapered pegs behind the lips; the two men keep their mouths shut over them ----
TOOTH_LOWER = {}
for lower_row in (False, True):
    for k in range(-5, 6):
        if (k in (-3, 2)) if lower_row else (k in (-1, 4)):
            continue  # some are gone
        x = k * 0.0085
        z = 0.133 - 7.0 * x * x
        y0, y1 = (2.296, 2.315) if lower_row else (2.332, 2.307)
        base = len(V)
        for y, r in ((y0, 0.0040), (y1, 0.0016 if k % 2 else 0.0028)):
            for dx, dz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                V.append(Vector((x + dx * r, y, z + dz * r * 0.8))); N.append(Vector((dx, 0, dz)).normalized())
                PART.append(2); TOOTH_LOWER[len(V) - 1] = lower_row
        quads = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)]
        for q in quads:
            q = q if not lower_row else q[::-1]
            I.extend(base + j for j in (q[0], q[1], q[2], q[0], q[2], q[3]))

def smooth(e0, e1, x):
    t = min(1.0, max(0.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)

# ---- joints, measured on the mesh (right side; the left mirrors it) ----
def slice_centre(y, xmin, xmax, band=0.012):
    pts = [p for p, part in zip(V, PART) if part == 0 and abs(p.y - y) < band and xmin < p.x < xmax]
    return sum(pts, Vector()) / len(pts) if pts else None

wrist_c = slice_centre(1.37, 0.45, 0.75)
elbow_c = slice_centre(1.65, 0.36, 0.60)
upper_c = slice_centre(1.78, 0.30, 0.55)
shoulder = Vector((0.335, 2.00, upper_c.z + 0.012))
wrist = Vector((wrist_c.x, 1.37, wrist_c.z))
elbow = Vector((elbow_c.x, 1.65, elbow_c.z))
hip = Vector((0.125, 1.33, slice_centre(1.30, 0.02, 0.30).z))
print("MEASURED shoulder", tuple(round(c, 3) for c in shoulder), "elbow", tuple(round(c, 3) for c in elbow),
      "wrist", tuple(round(c, 3) for c in wrist), "hip", tuple(round(c, 3) for c in hip))

axis = (wrist - shoulder).normalized()
arm_len = (wrist - shoulder).length
t_elbow = (elbow - shoulder).dot(axis)

# Arm or torso: below the armpit the A-pose arm does not touch the body, so the arm is everything the mesh connects
# to the hand without coming nearer the middle than x 0.30. Over the shoulder the share fades from torso to arm.
NB = [[] for _ in V]
for k in range(0, len(I), 3):
    a_, b_, c_ = I[k], I[k + 1], I[k + 2]
    NB[a_] += [b_, c_]; NB[b_] += [a_, c_]; NB[c_] += [a_, b_]
NB = [sorted(set(n)) for n in NB]
on_arm = [False] * len(V)
for side in (1, -1):
    seed = min((i for i, (p, part) in enumerate(zip(V, PART)) if part == 0 and p.x * side > 0.5), key=lambda i: V[i].y)
    todo = [seed]; on_arm[seed] = True
    while todo:
        i = todo.pop()
        for j in NB[i]:
            if not on_arm[j] and PART[j] == 0 and V[j].x * side > 0.30:
                on_arm[j] = True; todo.append(j)

def arm_weights(i, p):
    """(arm, forearm) shares of a point, from the flood fill and its place over the shoulder."""
    q = Vector((abs(p.x), p.y, p.z))
    over_shoulder = smooth(0.27, 0.37, q.x) * smooth(1.86, 1.94, q.y)
    blend = smooth(1.80, 1.95, q.y)
    member = (1.0 if on_arm[i] else 0.0) * (1 - blend) + over_shoulder * blend
    t = (q - shoulder).dot(axis)
    fore = smooth(t_elbow - 0.035, t_elbow + 0.035, t)
    return member * (1 - fore), member * fore

def leg_weight(p, a):
    return (1.0 - a) * smooth(1.42, 1.22, p.y) * (1.0 if p.y < 1.30 else smooth(0.0, 0.05, abs(p.x)))

# ---- lower the arms: about the shoulder, in the x-y plane, so that they hang 7 degrees out ----
now = math.atan2(axis.x, -axis.y)
turn = math.radians(7.0) - now
def lower(p, n, share, side):
    if share <= 0.0:
        return p, n
    r = Matrix.Rotation(turn * share * side, 3, 'Z')
    pivot = Vector((shoulder.x * side, shoulder.y, shoulder.z))
    return pivot + r @ (p - pivot), r @ n

BONES, WEIGHTS, CIV, SAIL, ZOM = [], [], [], [], []
ARM_T, ARM_ANG = [], []  # place along the arm from the shoulder, and angle round it (0 at the front, the inner elbow)
_fwd = (Vector((0, 0, 1)) - axis * axis.z).normalized()
_sid = axis.cross(_fwd)
for i, (p, part) in enumerate(zip(V, PART)):
    side = 1 if p.x >= 0 else -1
    if part != 0:
        a = f = 0.0
    else:
        a, f = arm_weights(i, p)
    legw = 0.0 if part != 0 else leg_weight(p, a + f)
    torso = max(0.0, 1.0 - a - f - legw)
    arm_b, fore_b, leg_b = (2, 4, 6) if side > 0 else (1, 3, 5)
    w = [(0, torso), (arm_b, a), (fore_b, f), (leg_b, legw)]
    tot = sum(x for _, x in w) or 1.0
    q = [int(round(255 * x / tot)) for _, x in w]
    q[0] += 255 - sum(q)
    BONES.append([b for b, _ in w]); WEIGHTS.append(q)

    # Garments, from where the point is on the body before the arms are lowered.
    t = (Vector((abs(p.x), p.y, p.z)) - shoulder).dot(axis)
    arm_point = a + f > 0.5
    rad = Vector((abs(p.x), p.y, p.z)) - (shoulder + axis * t)
    ARM_T.append(t); ARM_ANG.append(math.atan2(rad.dot(_sid), rad.dot(_fwd)))
    ankle = 0.13
    if part != 0 or p.y > 2.20:
        civ = sail = 0
    elif arm_point:
        civ = 1 if t < 0.20 else 0            # rolled short sleeves
        sail = 1 if t < arm_len - 0.01 else 0  # long sleeves to the wrist
    elif p.y < ankle:
        civ = sail = 3
    elif p.y < 1.40:
        civ = 2
        sail = 2 if p.y < 1.20 else 1          # the jumper hangs over the hips
    else:
        # top up to an even oval round the neck
        ex, ez = p.x / 0.140, (p.z + 0.040) / 0.115
        civ = sail = 0 if (p.y > 2.05 and ex * ex + ez * ez < 1.0) or p.y > 2.17 else 1
    CIV.append(civ); SAIL.append(sail)
    # The zombie's rags reach further than they show; tears() cuts them back to a ragged edge. Bare feet.
    zom = civ
    if part == 0 and p.y <= 2.20:
        if arm_point:
            zom = 1 if t < 0.36 else 0
        elif p.y < 1.40:
            zom = 1 if p.y > 1.28 else (2 if p.y > (0.16 if p.x > 0 else 0.55) else 0)
    ZOM.append(zom)

    V[i], N[i] = lower(p, N[i], a + f, side)

# ---- dress: puff each garment out and smooth it, so that cloth hangs over the muscles instead of showing them ----
PUFF = {1: 0.010, 2: 0.009, 3: 0.012}
PASSES = {1: 40, 2: 40, 3: 80}
FILL = {1: 1.0, 2: 0.8, 3: 1.0}   # how readily a garment bridges a hollow
SHRINK = {1: 0.10, 2: 0.25, 3: 0.35}  # and how readily it gives on a bulge
def hull2(pts):
    """Convex hull of 2D points, counter-clockwise (monotone chain)."""
    pts = sorted(set(pts))
    if len(pts) < 3:
        return pts
    def half(seq):
        h = []
        for q in seq:
            while len(h) >= 2 and (h[-1][0] - h[-2][0]) * (q[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (q[0] - h[-2][0]) <= 0:
                h.pop()
            h.append(q)
        return h
    lo, hi = half(pts), half(reversed(pts))
    return lo[:-1] + hi[:-1]

def ray_to_hull(c, d, hull):
    """Distance from c along unit direction d to the hull's edge (2D)."""
    best = None
    for k in range(len(hull)):
        a, b = hull[k], hull[(k + 1) % len(hull)]
        ex, ez = b[0] - a[0], b[1] - a[1]
        den = d[0] * ez - d[1] * ex
        if abs(den) < 1e-12:
            continue
        s = ((a[0] - c[0]) * ez - (a[1] - c[1]) * ex) / den
        u = ((a[0] - c[0]) * d[1] - (a[1] - c[1]) * d[0]) / den
        if s > 0 and -1e-6 <= u <= 1 + 1e-6 and (best is None or s < best):
            best = s
    return best

def hull_push(P, members, key, amount, band=0.012):
    """Pulls cloth taut: each point moves out toward the convex outline of its horizontal slice, as cloth stretched
    over the body would. key(i) puts points in groups (a leg, a foot, the trunk); amount 0..1."""
    groups = {}
    for i in members:
        groups.setdefault((key(i), int(math.floor(P[i].y / band))), []).append(i)
    out = {}
    for g, idx in groups.items():
        if len(idx) < 6:
            continue
        pts = [(P[i].x, P[i].z) for i in idx]
        cx_ = sum(p[0] for p in pts) / len(pts); cz_ = sum(p[1] for p in pts) / len(pts)
        h = hull2(pts)
        if len(h) < 3:
            continue
        for i in idx:
            dx, dz = P[i].x - cx_, P[i].z - cz_
            r = math.hypot(dx, dz)
            if r < 1e-6:
                continue
            s = ray_to_hull((cx_, cz_), (dx / r, dz / r), h)
            if s and s > r:
                k = amount * (s - r) / r
                out[i] = Vector((P[i].x + dx * k, P[i].y, P[i].z + dz * k))
    for i, p in out.items():
        P[i] = p

def lin(e0, e1, x):
    return min(1.0, max(0.0, (x - e0) / (e1 - e0)))

def tube_push(P, members, key, amount, ease, taper, band=0.012):
    """Hangs a sleeve or trouser leg: cloth falls straight from the widest point above instead of following the limb
    back in. taper is how much the tube may narrow per metre; ease is added all round."""
    groups = {}
    for i in members:
        groups.setdefault(key(i), {}).setdefault(int(math.floor(P[i].y / band)), []).append(i)
    for rows in groups.values():
        ks = sorted(rows, reverse=True)  # from the top down
        cen, rad = {}, {}
        for k in ks:
            idx = rows[k]
            cen[k] = (sum(P[i].x for i in idx) / len(idx), sum(P[i].z for i in idx) / len(idx))
            rr = sorted(math.hypot(P[i].x - cen[k][0], P[i].z - cen[k][1]) for i in idx)
            rad[k] = rr[int(0.9 * (len(rr) - 1))]
        def blur(d, n):
            for _ in range(n):
                d = {k: d[k] if k - 1 not in d or k + 1 not in d else
                     (tuple((d[k - 1][c] + 2 * d[k][c] + d[k + 1][c]) / 4 for c in range(2)) if isinstance(d[k], tuple)
                      else (d[k - 1] + 2 * d[k] + d[k + 1]) / 4) for k in d}
            return d
        cen, rad = blur(cen, 12), blur(rad, 6)
        run = None
        for k in ks:
            run = rad[k] if run is None else max(rad[k], run - taper * band)
            rad[k] = run
        rad = blur(rad, 4)
        for k in ks:
            cx_, cz_ = cen[k]
            for i in rows[k]:
                r = math.hypot(P[i].x - cx_, P[i].z - cz_)
                if r < 1e-6:
                    continue
                e = ease(P[i]) if callable(ease) else ease
                s = (r + amount * max(0.0, rad[k] - r) + e) / r
                P[i] = Vector((cx_ + (P[i].x - cx_) * s, P[i].y, cz_ + (P[i].z - cz_) * s))

def bump(x, c, w):
    return math.exp(-((x - c) / w) ** 2)

def window(x, a, b, soft):
    return smooth(a - soft, a + soft, x) * smooth(b + soft, b - soft, x)

def seg_d(px, py, ax_, ay, bx, by):
    dx, dy = bx - ax_, by - ay
    t_ = max(0.0, min(1.0, ((px - ax_) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - ax_ - dx * t_, py - ay - dy * t_), t_

def neck_g(p):
    """Above 0 on the bare neck, below 0 on the top; a smooth line, so that the neckline is not jagged."""
    ex, ez = p.x / 0.140, (p.z + 0.040) / 0.115
    R_ = math.sqrt(ex * ex + ez * ez)
    return max(min((p.y - 2.05) / 0.02, (1.0 - R_) / 0.06), (p.y - 2.17) / 0.02)

def neck_mask(p):
    return lin(1.6, -1.6, neck_g(p))

FOLD = 1.0 if level >= 1 else 0.5  # the coarse mesh is too sparse for full folds

def folds(i, c, p, man):
    """Height of folds, hems and cuffs over the cloth at point i, along its normal (metres)."""
    if c not in (1, 2):
        return 0.0
    ax_ = abs(p.x)
    on_arm = WEIGHTS[i][1] + WEIGHTS[i][2] > 128
    h = 0.0
    if on_arm:
        t_, ang = ARM_T[i], ARM_ANG[i]
        front = smooth(-0.2, 0.7, math.cos(ang))
        if man == "civ":  # rolled short sleeve, widening to its opening
            h += 0.006 * bump(t_, 0.183, 0.012)
            h += 0.004 * math.sin(3 * ang + 1.3) * window(t_, 0.02, 0.17, 0.02)
        elif man == "sail":
            h += 0.007 * math.sin(2 * math.pi * (t_ - t_elbow) / 0.042) * front * window(t_, t_elbow - 0.07, t_elbow + 0.06, 0.02)
            h += 0.004 * math.sin(2 * math.pi * t_ / 0.036 + ang) * window(t_, arm_len - 0.13, arm_len - 0.05, 0.02)
            h += 0.004 * window(t_, arm_len - 0.045, arm_len - 0.012, 0.004)  # the cuff
            h += 0.003 * math.sin(2 * ang + 4 * t_) * window(t_, 0.05, t_elbow - 0.08, 0.03)
        return h * FOLD
    if c == 1:
        side_z = 1.0 if p.z > -0.04 else -1.0
        # drape from the armpits toward the middle, in front and behind
        for (x0, y0, x1, y1, amp) in ((0.235, 1.83, 0.10, 1.56, 0.006), (0.24, 1.77, 0.15, 1.47, 0.005), (0.22, 1.70, 0.19, 1.50, 0.004)):
            d, s = seg_d(ax_, p.y, x0, y0, x1, y1)
            h += amp * bump(d, 0.0, 0.014) * math.sin(math.pi * min(1.0, s * 1.15 + 0.08))
        ang = math.atan2(p.x, p.z + 0.04)
        if man == "civ":
            # bunched over the belt
            h += 0.009 * window(p.y, 1.425, 1.47, 0.012)
            h += 0.005 * math.sin(14 * ang + 2.0 * math.sin(5 * ang)) * window(p.y, 1.43, 1.56, 0.03)
            h += 0.003 * bump(neck_g(p), -1.3, 0.6)  # ribbed collar
        elif man == "zom":
            h += 0.006 + 0.005 * math.sin(9 * ang + 2.0 * math.sin(4 * ang) + 6 * p.y) * window(p.y, 1.34, 1.70, 0.06)
        else:
            # the jumper hangs over the waistband of the trousers
            h += 0.011 * window(p.y, 1.20, 1.255, 0.012)
            h += 0.005 * math.sin(12 * ang + 1.7 * math.sin(4 * ang)) * window(p.y, 1.21, 1.40, 0.04)
        h += 0.003 * math.sin(7 * ang + 9 * p.y) * window(p.y, 1.50, 1.75, 0.08) * (1 if side_z < 0 else 0.5)
        if man == "civ" and 1.366 < p.y < 1.424:  # the belt, on the cloth
            h += 0.006 * lin(1.366, 1.374, p.y) * lin(1.424, 1.416, p.y) + 0.004 * lin(0.038, 0.028, ax_) * lin(0.03, 0.045, p.z)
        return h * FOLD
    # trousers
    cen = LEG_C.get((1 if p.x >= 0 else -1, int(math.floor(p.y / 0.012))))
    th = math.atan2(p.x - cen[0], p.z - cen[1]) if cen else 0.0
    back = smooth(0.2, -0.6, math.cos(th))
    h += 0.007 * math.sin(2 * math.pi * (p.y - 0.74 - 0.03 * abs(math.sin(th))) / 0.046) * back * window(p.y, 0.64, 0.86, 0.03)
    h += 0.004 * smooth(0.3, 0.9, math.cos(th)) * bump(p.y, 0.76, 0.05)  # bagged knees
    if man == "civ":
        h += 0.004 * math.sin(2 * math.pi * (p.y + 0.014 * math.sin(2 * th + 1) + 0.006 * math.sin(5 * th)) / 0.042) * window(p.y, 0.17, 0.30, 0.03)
        h += 0.004 * window(p.y, 0.135, 0.165, 0.006)  # hem
        if p.z > 0.0 and 1.02 < p.y < 1.32 and ax_ < 0.22:  # creases fanning out from the crotch
            r = math.hypot(ax_ - 0.02, p.y - 1.17)
            a_ = math.atan2(p.y - 1.17, ax_ - 0.02)
            h += 0.004 * math.sin(7 * a_) * window(r, 0.04, 0.17, 0.03) * smooth(-0.3, 0.3, math.cos(th) + 0.3)
        if 1.366 < p.y < 1.424:
            h += 0.006 * lin(1.366, 1.374, p.y) * lin(1.424, 1.416, p.y) + 0.004 * lin(0.038, 0.028, ax_) * lin(0.03, 0.045, p.z)
    elif man == "sail":
        h += 0.007 * math.sin(5 * th + 0.8) * smooth(0.62, 0.18, p.y)  # flutes in the bell bottoms
        h += 0.005 * window(p.y, 0.135, 0.17, 0.006)  # hem
    h += 0.002 * math.sin(3 * th + 11 * p.y) * math.sin(2 * th - 7 * p.y)  # a little rumple
    return h * FOLD

def dress(codes, flare, man):
    global LEG_C
    codes = [1 if c == 0 and PART[i] == 0 and V[i].y > 1.95 and WEIGHTS[i][1] + WEIGHTS[i][2] <= 128 and neck_g(V[i]) < 1.5
             else c for i, c in enumerate(codes)]
    P = [V[i] + N[i] * (PUFF.get(c, 0.0) + (flare(V[i]) if c == 2 else 0.0)) for i, c in enumerate(codes)]
    arm = lambda i: WEIGHTS[i][1] + WEIGHTS[i][2] > 128
    side = lambda i: 1 if P[i].x >= 0 else -1
    legs = [i for i, c in enumerate(codes) if c == 2 and not arm(i)]
    hull_push(P, [i for i in legs if P[i].y < 1.20], side, 0.6)       # trouser legs hang as tubes
    tube_push(P, [i for i in legs if P[i].y < 1.15], side, 0.85, 0.002 if man == "sail" else 0.0, 0.02 if man == "sail" else 0.05)
    hull_push(P, [i for i in legs if P[i].y >= 1.20], lambda i: 0, 0.6)  # over the hips
    hull_push(P, [i for i, c in enumerate(codes) if c == 1 and not arm(i)], lambda i: 0, 0.8)  # the top over the trunk
    for i, c in enumerate(codes):  # the top a little looser below the chest
        if c == 1 and not arm(i) and P[i].y < 1.72:
            P[i] = P[i] + N[i] * (0.007 * smooth(1.72, 1.55, P[i].y))
    sleeves = [i for i, c in enumerate(codes) if c == 1 and arm(i) and ARM_T[i] > 0.04]
    if man != "sail":
        tube_push(P, sleeves, side, 0.5, 0.0, 0.10)
        for i in sleeves:  # the short sleeve stands off the arm toward its opening
            P[i] = P[i] + N[i] * (0.004 * smooth(0.06, 0.19, ARM_T[i]))
    else:
        tube_push(P, sleeves, side, 0.6, 0.0, 0.10)
    hull_push(P, [i for i, c in enumerate(codes) if c == 3], side, 1.0)  # shoes: no toes
    # The front of the crotch: no bulge under the cloth.
    for i in legs:
        p = P[i]
        if abs(p.x) < 0.10 and 1.10 < p.y < 1.34 and p.z > 0.0:
            cap = 0.085 - 0.25 * max(0.0, 1.30 - p.y) * smooth(0.10, 0.0, abs(p.x))
            P[i] = Vector((p.x, p.y, min(p.z, cap)))
    for c, passes in PASSES.items():
        idx = [i for i, cc in enumerate(codes) if cc == c and all(codes[j] == c for j in NB[i])]
        # Cloth bridges hollows (between the chest muscles, the grooves of the belly, between the toes) instead of
        # following them: a point moves fully toward its neighbours when that is outward, only a little when inward.
        for k in range(passes):
            new = {}
            for i in idx:
                d = sum((P[j] for j in NB[i]), Vector()) / len(NB[i]) - P[i]
                out = d.dot(N[i])
                new[i] = P[i] + d * (0.5 * (FILL[c] if out > 0 else SHRINK[c]))
            for i, p in new.items():
                P[i] = p
    for i, c in enumerate(codes):
        if c == 3 and P[i].y < 0.012:
            P[i] = Vector((P[i].x, 0.0, P[i].z))  # flat soles

    def normals(P):
        NN = [Vector() for _ in P]
        for k in range(0, len(I), 3):
            a_, b_, c_ = I[k], I[k + 1], I[k + 2]
            fn = (P[b_] - P[a_]).cross(P[c_] - P[a_])
            NN[a_] += fn; NN[b_] += fn; NN[c_] += fn
        return [n.normalized() if n.length > 1e-12 else N[i] for i, n in enumerate(NN)]

    # Folds, hems and cuffs on the finished cloth.
    LEG_C = {}
    acc = {}
    for i in legs:
        acc.setdefault((side(i), int(math.floor(P[i].y / 0.012))), []).append(P[i])
    for k, pts in acc.items():
        LEG_C[k] = (sum(q.x for q in pts) / len(pts), sum(q.z for q in pts) / len(pts))
    NN = normals(P)
    P = [P[i] + NN[i] * folds(i, c, P[i], man) for i, c in enumerate(codes)]
    # A clean, smooth neckline: the edge row of the top eases down onto the neck.
    for i, c in enumerate(codes):
        if c == 1 and not arm(i) and V[i].y > 1.95:
            P[i] = V[i] + (P[i] - V[i]) * lin(0.9, -0.5, neck_g(V[i]))
    if man == "zom":  # where the rags are torn away the surface drops back to the skin
        for i, c in enumerate(codes):
            if c in (1, 2):
                P[i] = P[i].lerp(V[i], lin(-0.008, 0.008, tears(P[i], c)[0]))
    return P, normals(P)

# ---- the zombie ----
def rag(x):
    return 0.5 * math.sin(37 * x + 1.3) + 0.3 * math.sin(83 * x + 0.7) + 0.2 * math.sin(151 * x)

# Holes: segment in the front or back view, radius. Keep in step with people_detail.gdshaderinc (rag_tears).
SHIRT_HOLES = ((1, 0.10, 1.74, 0.16, 1.56, 0.034), (1, -0.16, 1.90, -0.07, 1.80, 0.020), (1, -0.11, 1.62, -0.05, 1.52, 0.030),
               (-1, -0.13, 1.93, -0.03, 1.68, 0.030), (-1, 0.12, 1.62, 0.17, 1.52, 0.028))
TROUSER_HOLES = ((1, 0.20, 0.79, 0.27, 0.72, 0.042), (1, -0.13, 1.08, -0.20, 0.98, 0.026), (-1, 0.12, 1.16, 0.18, 1.10, 0.022))

def tears(p, c):
    """How far inside a tear a point of the shirt (1) or trousers (2) is, in metres (above 0: cloth gone): to the skin,
    and, for the shirt's hem, to the trousers."""
    front = 1 if p.z > -0.04 else -1
    gone, under = -1.0, -1.0
    if c == 1 and abs(p.x) > 0.272 and p.y < 1.80:
        gone = (1.70 if p.x > 0 else 1.74) + 0.030 * rag(p.x + p.z) - p.y
        return gone, under
    if c == 1:
        ang = math.atan2(p.x, p.z + 0.04)
        under = 1.425 + 0.045 * math.sin(3 * ang + 1.0) + 0.045 * rag(0.25 * ang) - p.y
    else:
        gone = (0.30 if p.x > 0 else 0.72) + 0.045 * rag(p.x + p.z) - p.y
    for s, x0, y0, x1, y1, r in (SHIRT_HOLES if c == 1 else TROUSER_HOLES):
        if s == front:
            d, _ = seg_d(p.x, p.y, x0, y0, x1, y1)
            gone = max(gone, r + 0.010 * rag(0.7 * p.x + p.y) - d)
    return gone, under

def starve():
    """The body wasted away: thin limbs, sunken belly and cheeks, ribs; the hands, feet and skull keep their size."""
    P = [v.copy() for v in V]
    free = [i for i in range(len(V)) if PART[i] == 0 and 0.20 < V[i].y < 2.10 and not (ARM_T[i] > arm_len - 0.06 and WEIGHTS[i][1] + WEIGHTS[i][2] > 128)]
    for _ in range(10):  # take the muscles off
        new = {i: P[i].lerp(sum((P[j] for j in NB[i]), Vector()) / len(NB[i]), 0.5) for i in free}
        for i, p in new.items():
            P[i] = p
    ax2 = (lower(wrist, Vector((0, 1, 0)), 1.0, 1)[0] - shoulder).normalized()
    cen = {}
    for i in free:
        if WEIGHTS[i][3] > 128:
            cen.setdefault((P[i].x > 0, int(P[i].y / 0.02)), []).append(P[i])
    cen = {k: sum(v, Vector()) / len(v) for k, v in cen.items()}
    for i, p in enumerate(P):
        if PART[i] != 0:
            continue
        arm = (WEIGHTS[i][1] + WEIGHTS[i][2]) / 255.0
        leg = WEIGHTS[i][3] / 255.0
        s = 1 if p.x >= 0 else -1
        if arm > 0:
            t_ = ARM_T[i]
            k = 0.70 + 0.16 * bump(t_, t_elbow, 0.05)
            k += (1.0 - k) * smooth(arm_len - 0.10, arm_len + 0.02, t_)
            on = Vector((shoulder.x * s, shoulder.y, shoulder.z)) + Vector((ax2.x * s, ax2.y, ax2.z)) * t_
            p = p.lerp(on + (p - on) * k, arm)
        if leg > 0 and p.y < 1.25:
            c_ = cen.get((P[i].x > 0, int(P[i].y / 0.02)))
            if c_:
                k = 0.76 + 0.14 * bump(p.y, 0.74, 0.07)
                k += (1.0 - k) * max(smooth(0.26, 0.12, p.y), smooth(1.05, 1.25, p.y))
                p = p.lerp(Vector((c_.x + (p.x - c_.x) * k, p.y, c_.z + (p.z - c_.z) * k)), leg)
        trunk = max(0.0, 1 - arm) * smooth(1.10, 1.35, p.y) * smooth(2.32, 2.24, p.y)
        if trunk > 0:
            belly = bump(p.y, 1.52, 0.12)
            p = p.lerp(Vector((p.x * (0.92 - 0.06 * belly), p.y, -0.055 + (p.z + 0.055) * (0.88 - 0.20 * belly * (p.z > -0.055)))), trunk)
            ax_ = abs(p.x)
            rib = math.cos(2 * math.pi * (p.y + 0.35 * ax_ * (1 if p.z > -0.055 else -0.6)) / 0.060)
            mid = smooth(0.025, 0.06, ax_)
            p = p + N[i] * (0.0065 * rib * mid * window(p.y, 1.60, 1.94, 0.03) * trunk)
        if p.y > 2.25:  # hollow cheeks and temples, deep sockets, a wasted nose
            ax_ = abs(p.x)
            def dent(x, y, z, r):
                return math.exp(-((ax_ - x) ** 2 + (p.y - y) ** 2 + (p.z - z) ** 2) / (r * r))
            p = p - N[i] * (0.017 * dent(0.088, 2.345, 0.095, 0.032) + 0.008 * dent(0.105, 2.465, 0.085, 0.035)
                            + 0.007 * dent(0.052, 2.405, 0.140, 0.020) + 0.007 * dent(0.0, 2.375, 0.175, 0.022))
        P[i] = p
    return P

def jaw_share(i, p):
    """How much a point of the head moves with the jaw. The lips meet at y 2.318; behind them is a real mouth."""
    if PART[i] == 2:
        return 1.0 if TOOTH_LOWER[i] else 0.0
    if PART[i] == 1 or p.y < 2.14 or p.y > 2.40 or p.z < -0.03:
        return 0.0
    ax_ = abs(p.x)
    if in_mouth(i, p) or (abs(p.y - 2.318) < 0.006 and ax_ < 0.047 and p.z > 0.10):
        # Where the lips overlap, height does not tell them apart, but the lower one faces up and the upper one down.
        s = STAND_N[i].y + (2.318 - p.y) * 40
        return smooth(-0.05, 0.05, s) * smooth(0.0, 0.05, p.z)
    half = 0.0006 + 0.040 * smooth(0.044, 0.085, ax_)  # a sharp line between the lips, the cheeks stretch
    return smooth(2.318 + half, 2.318 - half, p.y) * smooth(-0.01, 0.07, p.z) * smooth(2.14, 2.24, p.y)

# The mouth behind the lips: everything the mesh connects to its deepest point without crossing the line of the lips.
INSIDE = [False] * len(V)
_seed = min((i for i, p in enumerate(V) if PART[i] == 0), key=lambda i: (V[i] - Vector((0, 2.283, 0.060))).length)
_todo = [_seed]; INSIDE[_seed] = True
_half = 0.0035 if level >= 1 else 0.006
while _todo:
    for j in NB[_todo.pop()]:
        p = V[j]
        if INSIDE[j] or (abs(p.y - 2.318) < _half and p.z > 0.118):
            continue
        INSIDE[j] = True; _todo.append(j)
print("MOUTH %d points, front z %.3f, widest %.3f" % (sum(INSIDE), max(p.z for p, m in zip(V, INSIDE) if m), max(abs(p.x) for p, m in zip(V, INSIDE) if m)))

def in_mouth(i, p):
    return INSIDE[i]

JAW = math.radians(17)
def open_jaw(i, p, q):
    """q: the standing body's point (for the shares), p: the point to move."""
    s = jaw_share(i, q)
    if s <= 0:
        return p
    o = Vector((0, 2.385, 0.005))
    return o + Matrix.Rotation(JAW * s, 3, 'X') @ (p - o)

def spine(y):
    """Bend at height y in radians, forward: a hunched back, the neck craning up again."""
    return math.radians(30) * smooth(1.36, 2.02, y) - math.radians(20) * smooth(2.06, 2.30, y)

CURVE = {}
def curve(y):
    """The bent spine's point at height y."""
    k = int(round(y * 200))
    if k not in CURVE:
        c = Vector((0, 1.30, -0.06)); u = 1.30
        while u < k / 200 - 1e-6:
            c = c + Vector((0, math.cos(spine(u)), math.sin(spine(u)))) * 0.005; u += 0.005
        CURVE[k] = c
    return CURVE[k]

def hunch(p):
    if p.y <= 1.30:
        return p.copy()
    tilt = math.radians(9) * smooth(2.12, 2.32, p.y)  # the head lolls to one side
    o = Vector((0, 2.16, -0.06))
    p = o + Matrix.Rotation(tilt, 3, 'Z') @ (p - o)
    c = curve(p.y)
    frac = p.y - round(p.y * 200) / 200
    a_ = spine(p.y)
    return c + Vector((p.x, frac * math.cos(a_) - (p.z + 0.06) * math.sin(a_), frac * math.sin(a_) + (p.z + 0.06) * math.cos(a_)))

UP_ARM, FORE_ARM = math.radians(-14), math.radians(-44)  # arms hanging forward, bent at the elbow
def z_arm(p, s, fore):
    sh = Vector((shoulder.x * s * 0.95, shoulder.y, shoulder.z))
    el = lower(elbow, Vector((0, 1, 0)), 1.0, 1)[0]; el = Vector((el.x * s, el.y, el.z))
    sh0 = Vector((shoulder.x * s, shoulder.y, shoulder.z))
    root = hunch(sh)
    up = Matrix.Rotation(UP_ARM, 3, 'X')
    if not fore:
        return root + up @ (p - sh0)
    return root + up @ (el - sh0) + Matrix.Rotation(FORE_ARM, 3, 'X') @ (p - el)

def zombie_pose(P, Q):
    out = []
    for i, p in enumerate(P):
        w = WEIGHTS[i]; s = 1 if Q[i].x >= 0 else -1
        p = open_jaw(i, p, Q[i])
        r = hunch(p) * ((w[0] + w[3]) / 255.0)
        if w[1]:
            r = r + z_arm(p, s, False) * (w[1] / 255.0)
        if w[2]:
            r = r + z_arm(p, s, True) * (w[2] / 255.0)
        out.append(r)
    return out

def mesh_normals(P):
    NN = [Vector() for _ in P]
    for k in range(0, len(I), 3):
        a_, b_, c_ = I[k], I[k + 1], I[k + 2]
        fn = (P[b_] - P[a_]).cross(P[c_] - P[a_])
        NN[a_] += fn; NN[b_] += fn; NN[c_] += fn
    return [n.normalized() if n.length > 1e-12 else Vector((0, 0, 1)) for n in NN]

LEG_C = {}
CIV_P, CIV_N = dress(CIV, lambda p: 0.0, "civ")
SAIL_P, SAIL_N = dress(SAIL, lambda p: 0.022 * smooth(0.60, 0.15, p.y), "sail")  # bell bottoms

MOUTH = [in_mouth(i, p) for i, p in enumerate(V)]
STAND, STAND_N = V, N
V = starve()
N = mesh_normals(V)
ZOM_REST, _ = dress(ZOM, lambda p: 0.0, "zom")
V, N = STAND, STAND_N
ZOM_P = zombie_pose(ZOM_REST, V)
ZOM_N = mesh_normals(ZOM_P)
for i, part in enumerate(PART):  # no teeth in the men's closed mouths
    if part == 2:
        CIV_P[i] = SAIL_P[i] = Vector((0, 2.30, 0.09))
        CIV_N[i] = SAIL_N[i] = Vector((0, 0, 1))

# ---- painted details: the civilian's belt and buckle ----
SLOT = {"cloth": 0, "hard": 1, "rubber": 2, "metal": 3, "skin": 6, "darkskin": 7}

def shares(i, p, code, man):
    """Material shares of a point for one of the two men; the claw slot (white) is the remainder."""
    w = [0.0] * 8
    if PART[i] != 0:
        return w  # eyes: the game gives them their iris; teeth: claw
    base = {0: "skin", 1: "cloth", 2: "cloth" if man == "sail" else "hard", 3: "rubber"}[code]
    w[SLOT[base]] = 1.0
    ax = abs(p.x)
    if code in (0, 1) and p.y > 1.95 and not (WEIGHTS[i][1] + WEIGHTS[i][2] > 128):
        m = neck_mask(p)  # the neckline as a smooth line, not along the mesh's edges
        w = [0.0] * 8
        w[SLOT["cloth"]] = m
        w[SLOT["skin"]] = 1 - m
    if man == "zom" and MOUTH[i]:
        w = [0.0] * 8
        w[SLOT["darkskin"]] = 1.0
    if man == "civ" and code in (1, 2):
        belt = lin(1.366, 1.378, p.y) * lin(1.424, 1.412, p.y)
        buckle = lin(0.038, 0.026, ax) * lin(0.030, 0.045, p.z)
        w = [x * (1 - belt) for x in w]
        w[SLOT["darkskin"]] += belt * (1 - buckle)
        w[SLOT["metal"]] += belt * buckle
    # The sailor's collar is drawn by the shader (sailor_collar): its thin stripes are finer than this mesh.
    return w

def bytes8(w):
    q = [int(round(255 * min(1.0, max(0.0, x)))) for x in w]
    over = sum(q) - 255
    k = 0
    while over > 0:  # never more than 255 in all
        take = min(over, q[k]); q[k] -= take; over -= take; k += 1
    return q

def lowered(pt):
    p, _ = lower(pt, Vector((0, 1, 0)), 1.0, 1)
    return p
print("JOINTS shoulder", tuple(round(c, 3) for c in shoulder), "elbow", tuple(round(c, 3) for c in lowered(elbow)),
      "wrist", tuple(round(c, 3) for c in lowered(wrist)), "hip", tuple(round(c, 3) for c in hip),
      "arm turned by %.1f degrees" % math.degrees(turn))

def zj(pt, fore):
    q = z_arm(lower(pt, Vector((0, 1, 0)), 1.0, 1)[0], 1, fore)
    return tuple(round(c, 3) for c in q)
print("ZOMBIE JOINTS shoulder", zj(shoulder, False), "elbow", zj(elbow, True), "palm", zj(shoulder + axis * (arm_len + 0.09), True),
      "crown %.3f" % max(p.y for p in ZOM_P), "lowest %.3f" % min(p.y for p in ZOM_P))

with open(out, "wb") as fo:
    fo.write(b"THB2"); fo.write(struct.pack("<II", len(V), len(I) // 3))
    for i, p in enumerate(V):
        for man, q, m, r, c in (("civ", CIV_P[i], CIV_N[i], CIV_P[i], CIV[i]), ("sail", SAIL_P[i], SAIL_N[i], SAIL_P[i], SAIL[i]),
                                ("zom", ZOM_P[i], ZOM_N[i], ZOM_REST[i], ZOM[i])):
            fo.write(struct.pack("<9f", q.x, q.y, q.z, m.x, m.y, m.z, r.x, r.y, r.z))
            fo.write(struct.pack("<8B", *bytes8(shares(i, p, c, man))))
        fo.write(struct.pack("<B4B4B", PART[i], *BONES[i], *WEIGHTS[i]))
    fo.write(struct.pack("<%dI" % len(I), *I))
print("WROTE %s: %d vertices, %d triangles" % (out, len(V), len(I) // 3))
