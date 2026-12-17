# blender -b human_base_meshes_bundle.blend --factory-startup --python export_body.py -- <out.bin> <multires level> [woman|tourist]
#
# Writes "GEO-body_male_realistic" from Blender Studio's Human Base Meshes (CC0) with its eyes, for the game's
# civilian, sailor and zombie: scaled to a crown at y 2.60, arms lowered from the A-pose, weighted to the game's seven
# body parts and dressed. The zombie is also starved, his jaw drops and his back is bent; his teeth are added here.
#
# With 'woman' it writes the female body instead, as a passenger in a swimsuit with long hair (one style in the file);
# with 'tourist' the male body fattened, in shorts, with a sun cap and sunglasses (also one style).
#
# File 'THB3': u32 vertex count, u32 triangle count, u32 number of styles, then per vertex:
#   for each style: 3 f32 position, 3 f32 normal, 3 f32 rest position (standing straight; the shader draws cloth
#   patterns, tears and the face there), 8 u8 material shares (slots of unit_sculpt.gdshader: cloth, hard, rubber,
#   metal, glass, lamp, skin, darkskin; claw is what is left to 255),
#   then u8 part (0 skin, 1 eye, 2 tooth, 3 hair, 4 cap or glasses), 4 u8 bones, 4 u8 weights (sum 255);
# then u32 indices. Game axes: x right, y up, z forward, the face toward +z.
# Bones: 0 torso, 1 left arm, 2 right arm, 3 left forearm, 4 right forearm, 5 left leg, 6 right leg.
import bpy, bmesh, struct, sys, math
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index("--") + 1:]
out, level = argv[0], int(argv[1])
WOMAN = len(argv) > 2 and argv[2] == "woman"
TOURIST = len(argv) > 2 and argv[2] == "tourist"
TALL = 0.965 if WOMAN else 0.94 if TOURIST else 1.0  # everything is measured on a 2.60 m body; these two are shorter
DZ = 0.071  # as for the head, so that both sit in the same place

_name = "GEO-body_female_realistic" if WOMAN else "GEO-body_male_realistic"
body = bpy.data.objects[_name]
eyes = [bpy.data.objects[_name + ".eye.L"], bpy.data.objects[_name + ".eye.R"]]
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
for lower_row in (() if WOMAN or TOURIST else (False, True)):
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

SHOULDER_X = 0.285 if WOMAN else 0.335
ARM_X = 0.235 if WOMAN else 0.30  # no point of the arm below the armpit is nearer the middle
wrist_c = slice_centre(1.37, 0.45, 0.75)
elbow_c = slice_centre(1.65, 0.31 if WOMAN else 0.36, 0.60)
upper_c = slice_centre(1.78, 0.26 if WOMAN else 0.30, 0.55)
shoulder = Vector((SHOULDER_X, 2.00, upper_c.z + 0.012))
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
            if not on_arm[j] and PART[j] == 0 and V[j].x * side > ARM_X:
                on_arm[j] = True; todo.append(j)

def arm_weights(i, p):
    """(arm, forearm) shares of a point, from the flood fill and its place over the shoulder."""
    q = Vector((abs(p.x), p.y, p.z))
    # What the arm's own mesh holds keeps its full share; only the trunk beside it fades in from the armpit up.
    over_shoulder = smooth(SHOULDER_X - 0.065, SHOULDER_X + 0.035, q.x) * (1.0 if on_arm[i] else smooth(1.86, 1.94, q.y))
    blend = smooth(1.80, 1.95, q.y)
    member = (1.0 if on_arm[i] else 0.0) * (1 - blend) + over_shoulder * blend
    t = (q - shoulder).dot(axis)
    fore = smooth(t_elbow - 0.035, t_elbow + 0.035, t)
    return member * (1 - fore), member * fore

def leg_weight(p, a):
    return (1.0 - a) * smooth(1.42, 1.22, p.y) * (1.0 if p.y < 1.30 else smooth(0.0, 0.05, abs(p.x)))

# ---- lower the arms: about the shoulder, in the x-y plane, so that they hang 7 degrees out ----
now = math.atan2(axis.x, -axis.y)
turn = math.radians(14.0 if TOURIST else 7.0) - now  # his belly keeps his arms out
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
    if man != "tour":  # his shorts end above the knee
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
    if man == "tour":
        h += 0.007 * math.sin(5 * th + 1.9) * smooth(1.12, 0.86, p.y)  # wide legs fall in flutes
    h += 0.002 * math.sin(3 * th + 11 * p.y) * math.sin(2 * th - 7 * p.y)  # a little rumple
    return h * FOLD

def dress(codes, flare, man):
    global LEG_C
    codes = [1 if man != "tour" and c == 0 and PART[i] == 0 and V[i].y > 1.95 and WEIGHTS[i][1] + WEIGHTS[i][2] <= 128 and neck_g(V[i]) < 1.5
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
        for k in range(passes if level >= 1 else passes // 4):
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
if not WOMAN and not TOURIST:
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
SLOT = {"cloth": 0, "hard": 1, "rubber": 2, "metal": 3, "glass": 4, "skin": 6, "darkskin": 7}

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

# ---- the woman: swimsuit and hair ----
def swimsuit(p):
    """Metres inside the swimsuit (below 0: bare skin). The same shape as swimsuit() in people_detail.gdshaderinc, which
    paints it; here the cloth only lifts off the skin and spans the hollows."""
    ax_ = abs(p.x)
    front = smooth(-0.06, 0.04, p.z)
    up = 1.865 + (1.975 - 3.0 * (ax_ - 0.095) ** 2 - 1.865) * front
    top = min(p.y - 1.790, up - p.y)
    strap = min(0.013 - abs(ax_ - 0.110), p.y - 1.83, 2.245 - p.y)
    leg = (1.195 + 0.30 * max(0.0, ax_ - 0.04)) * (1 - front) + (1.215 + 0.55 * max(0.0, ax_ - 0.045)) * front
    return max(top, strap, min(1.405 - p.y, p.y - leg))

def dress_woman():
    P = [v.copy() for v in V]
    on = [0.0 if PART[i] != 0 or WEIGHTS[i][1] + WEIGHTS[i][2] > 128 else lin(-0.004, 0.010, swimsuit(p)) for i, p in enumerate(V)]
    for _ in range(16):
        new = {}
        for i, m in enumerate(on):
            if m > 0.3:
                d = sum((P[j] for j in NB[i]), Vector()) / len(NB[i]) - P[i]
                new[i] = P[i] + d * ((0.5 if d.dot(N[i]) > 0 else 0.2) * m)
        for i, p in new.items():
            P[i] = p
    return [p + N[i] * (0.0045 * on[i]) for i, p in enumerate(P)]

def add_hair(P):
    """Long hair with a middle parting, as a closed shell: each side sweeps off the face, over the ear and down."""
    from mathutils.bvhtree import BVHTree
    nb = len(P)
    tris = [tuple(I[k:k + 3]) for k in range(0, len(I), 3) if PART[I[k]] == 0]
    tree = BVHTree.FromPolygons(P, tris)
    C = Vector((0, 2.43, -0.02))
    cols, rows, scalp = (44, 46, 20) if level >= 1 else (20, 24, 11)
    PHI = 1.80
    for side in (1, -1):
        grid = []
        for c in range(cols + 1):
            a0 = math.pi * c / cols
            line = []
            for r in range(scalp + 1):
                ph = 0.04 + (PHI - 0.04) * r / scalp
                g = 1.12 * smooth(0.72, 1.40, ph)
                a = g + a0 * (math.pi - g) / math.pi
                d = Vector((side * math.sin(ph) * math.sin(a), math.cos(ph), math.sin(ph) * math.cos(a)))
                hit = None
                o = C + d * 0.30  # from outside, so that the ray does not stop in the eye or the mouth
                hit = tree.ray_cast(o, -d, 0.30)[0]
                line.append([d, (hit - C).length if hit else 0.15, a])
            grid.append(line)
        for _ in range(3):  # hair bridges the ears
            for c in range(1, cols):
                for r in range(1, scalp):
                    q = (grid[c - 1][r][1] + grid[c + 1][r][1] + grid[c][r - 1][1] + grid[c][r + 1][1]) / 4
                    grid[c][r][1] = max(grid[c][r][1], q) if grid[c][r][1] < 0.17 else q
        outer, inner = [], []
        for c in range(cols + 1):
            a0 = math.pi * c / cols
            edge = smooth(0.0, 0.40, a0)
            lo, li = [], []
            for r in range(scalp + 1):
                d, rad, a = grid[c][r]
                t_ = (0.004 + 0.022 * edge) * smooth(-0.1, 0.5, r / scalp) + 0.003 * math.sin(23 * a0 + 1.5 * math.sin(5 * a0)) * edge
                lo.append(C + d * (rad + t_)); li.append(C + d * (rad - 0.003))
            tip = 2.185 + (1.96 - 2.185) * smooth(1.95, 2.6, a) + 0.010 * math.sin(9 * a0)  # at the sides just clear of the shoulders
            p0, q0 = lo[-1], li[-1]
            for r in range(1, rows - scalp + 1):
                u = r / (rows - scalp)
                y = p0.y + (tip - p0.y) * u
                def drop(s0, off):
                    k = 1.0 + 0.10 * u + off
                    wave = 0.006 * math.sin(11 * u + 3 * a0) * u
                    x, z = s0.x * k, (s0.z + 0.03) * k - 0.03
                    h = math.hypot(x, z + 0.03)
                    return Vector((x * (1 + wave / h), y, (z + 0.03) * (1 + wave / h) - 0.03))
                po = drop(p0, 0.0); pi_ = drop(q0, 0.04 * u)
                pi_ = pi_.lerp(po, smooth(0.7, 1.0, u))  # the ends taper
                for which, pt, gap in ((lo, po, 0.016), (li, pi_, 0.004)):
                    near, nn, _, _ = tree.find_nearest(pt)
                    if near is not None and (pt - near).dot(nn) < gap and (pt - near).length < 0.12:
                        pt = near + nn * gap
                    which.append(pt)
            outer.append(lo); inner.append(li)
        def put(pts):
            base = len(P)
            for line in pts:
                for q in line:
                    P.append(q); V.append(q.copy()); N.append(Vector((0, 1, 0))); PART.append(3)
                    BONES.append([0, 1, 5, 6]); WEIGHTS.append([255, 0, 0, 0])
            return base
        bo, bi = put(outer), put(inner)
        w = rows + 1
        def quad(a_, b_, c_, d_, flip):
            q = (a_, b_, c_, d_) if not flip else (d_, c_, b_, a_)
            I.extend((q[0], q[1], q[2], q[0], q[2], q[3]))
        j = bo + w * (cols // 2) + 5
        fn = (P[j + w] - P[j]).cross(P[j + w + 1] - P[j])
        out_ok = fn.dot(P[j] - C) > 0
        for c in range(cols):
            for r in range(rows):
                a_, b_, c_, d_ = c * w + r, (c + 1) * w + r, (c + 1) * w + r + 1, c * w + r + 1
                quad(bo + a_, bo + b_, bo + c_, bo + d_, not out_ok)
                quad(bi + a_, bi + b_, bi + c_, bi + d_, out_ok)
        for r in range(rows):  # close the edge beside the face
            quad(bi + r, bo + r, bo + r + 1, bi + r + 1, not out_ok)
        for c in range(cols):  # and the ends
            quad(bo + c * w + rows, bo + (c + 1) * w + rows, bi + (c + 1) * w + rows, bi + c * w + rows, not out_ok)
    return nb

# ---- the tourist: fat, shorts, sun cap with a neck flap, sunglasses ----
def fatten():
    """Muscles off, a big belly and soft chest on, heavier limbs, neck and cheeks."""
    P = [v.copy() for v in V]
    free = [i for i in range(len(V)) if PART[i] == 0 and 0.20 < V[i].y < 2.20 and not (ARM_T[i] > arm_len - 0.06 and WEIGHTS[i][1] + WEIGHTS[i][2] > 128)]
    def relax(idx, passes):
        for _ in range(passes):
            new = {i: P[i].lerp(sum((P[j] for j in NB[i]), Vector()) / len(NB[i]), 0.5 * smooth(2.20, 2.06, V[i].y)) for i in idx}
            for i, p in new.items():
                P[i] = p
    relax(free, 14 if level >= 1 else 4)  # the coarse mesh has edges twice as long
    ax2 = (lowered(wrist) - shoulder).normalized()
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
            k = 1.0 + 0.10 * smooth(arm_len - 0.02, arm_len - 0.25, t_)
            on_ = Vector((shoulder.x * s, shoulder.y, shoulder.z)) + Vector((ax2.x * s, ax2.y, ax2.z)) * t_
            p = p.lerp(on_ + (p - on_) * k, arm)
        c_ = cen.get((P[i].x > 0, int(P[i].y / 0.02)))
        if leg > 0 and p.y < 1.20 and c_:
            k = 1.0 + 0.08 * smooth(0.20, 0.60, p.y)
            p = p.lerp(Vector((c_.x + (p.x - c_.x) * k, p.y, c_.z + (p.z - c_.z) * k)), leg)
        trunk = max(0.0, 1 - arm)
        if trunk > 0 and 1.30 < p.y < 1.90:
            # a ball of a belly, hanging a little: each level moves out to its outline
            rel = (p.y - 1.54) / (0.265 if p.y > 1.54 else 0.215)
            if abs(rel) < 1:
                w_ = math.sqrt(1 - rel * rel)
                a_, b_, cz = 0.318 * w_, 0.285 * w_, 0.030
                dx, dz = p.x, p.z + 0.03
                r = math.hypot(dx, dz)
                if r > 1e-5 and b_ > 0.07:
                    ux, uz = dx / r, dz / r
                    A = (ux / a_) ** 2 + (uz / b_) ** 2
                    B = 2 * uz * (-0.03 - cz) / (b_ * b_)
                    C_ = ((-0.03 - cz) / b_) ** 2 - 1
                    disc = B * B - 4 * A * C_
                    if disc > 0:
                        e = (-B + math.sqrt(disc)) / (2 * A)
                        k_ = 0.030
                        h_ = min(1.0, max(0.0, 0.5 + 0.5 * (e - r) / k_))
                        rr = r + (e - r) * h_ + k_ * h_ * (1 - h_)
                        p = p.lerp(Vector((ux * rr, p.y, uz * rr - 0.03)), trunk)
        if trunk > 0 and p.z > 0:
            # soft and broad: a flat-topped swelling with a round lower edge, not a cone
            r2 = ((abs(p.x) - 0.112) / 0.092) ** 2 + ((p.y - 1.872) / (0.110 if p.y > 1.872 else 0.056)) ** 2
            p = p + Vector((0, -0.010, 0.040)) * (math.exp(-r2 ** 1.5) * trunk)
        if p.y > 2.04:
            ax_ = abs(p.x)
            neck = window(p.y, 2.10, 2.24, 0.03) * trunk
            p = p + Vector((N[i].x, 0, N[i].z)) * (0.020 * neck)
            def swell(x, y, z, r):
                return math.exp(-((ax_ - x) ** 2 + (p.y - y) ** 2 + (p.z - z) ** 2) / (r * r))
            p = p + N[i] * (0.024 * swell(0.088, 2.320, 0.075, 0.050) + 0.010 * swell(0.105, 2.270, 0.020, 0.045) + 0.024 * swell(0.0, 2.232, 0.065, 0.055) + 0.006 * swell(0.0, 2.376, 0.172, 0.018))
        P[i] = p
    relax([i for i in free if 1.74 < V[i].y < 1.98 and V[i].z > 0 and WEIGHTS[i][1] + WEIGHTS[i][2] < 60], 12 if level >= 1 else 3)
    relax([i for i in free if 1.30 < V[i].y < 2.0 and WEIGHTS[i][1] + WEIGHTS[i][2] < 60], 2 if level >= 1 else 1)
    return P

def shorts(p):
    """Metres inside the shorts (below 0: bare skin): hems above the knees, the waistband under the belly. The same
    shape as shorts_area() in people_detail.gdshaderinc."""
    front = smooth(-0.10, 0.10, p.z)
    return min(p.y - 0.80, 1.425 - 0.085 * front - p.y)

EXTRA = {}
def add_point(P, p, slot, part):
    P.append(p); V.append(p.copy()); N.append(Vector((0, 1, 0))); PART.append(part)
    BONES.append([0, 1, 5, 6]); WEIGHTS.append([255, 0, 0, 0]); EXTRA[len(P) - 1] = slot
    return len(P) - 1

def add_face(P, idx, away):
    """Two triangles (or one), turned so that they face along away(centre)."""
    c = sum((P[i] for i in idx), Vector()) / len(idx)
    n_ = (P[idx[1]] - P[idx[0]]).cross(P[idx[2]] - P[idx[0]])
    if len(idx) == 4:
        n_ = n_ + (P[idx[2]] - P[idx[0]]).cross(P[idx[3]] - P[idx[0]])
    if n_.dot(away(c)) < 0:
        idx = idx[::-1]
    I.extend((idx[0], idx[1], idx[2]))
    if len(idx) == 4:
        I.extend((idx[0], idx[2], idx[3]))

def add_sheet(P, outer, inner, slot, away, crown=False):
    """A closed shell from two grids of points of the same size; away(c) points outward from the outer one. crown: the
    first row is a ring round a pole, closed with a fan instead of a rim."""
    nc, nr = len(outer), len(outer[0])
    closed = 1 if crown else 0  # a ring all round: its last column is its first
    o = [[add_point(P, q, slot, 4) for q in line] for line in outer[:nc - closed]]
    j = [[add_point(P, q, slot, 4) for q in line] for line in inner[:nc - closed]]
    if crown:
        o.append(o[0]); j.append(j[0])
    for c in range(nc - 1):
        for r in range(nr - 1):
            add_face(P, [o[c][r], o[c + 1][r], o[c + 1][r + 1], o[c][r + 1]], away)
            add_face(P, [j[c][r], j[c + 1][r], j[c + 1][r + 1], j[c][r + 1]], lambda c_: -away(c_))
    mid = sum((q for line in outer for q in line), Vector()) / (nc * nr)
    if crown:
        for ids, pts, sign in ((o, outer, 1), (j, inner, -1)):
            pole = add_point(P, sum((line[0] for line in pts), Vector()) / nc, slot, 4)
            for c in range(nc - 1):
                add_face(P, [pole, ids[c][0], ids[c + 1][0]], lambda c_: Vector((0, sign, 0)))
    for c in range(nc - 1):
        for r in ((nr - 1,) if crown else (0, nr - 1)):
            add_face(P, [o[c][r], o[c + 1][r], j[c + 1][r], j[c][r]], lambda c_: c_ - mid)
    for r in range(nr - 1):
        for c in (() if crown else (0, nc - 1)):
            add_face(P, [o[c][r], o[c][r + 1], j[c][r + 1], j[c][r]], lambda c_: c_ - mid)

def add_cap(P):
    """A sun cap: a dome over the skull, a peak in front and a flap over ears and nape."""
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromPolygons(P, [tuple(I[k:k + 3]) for k in range(0, len(I), 3)])
    C = Vector((0, 2.47, -0.02))
    cols, rows, dome = (64, 26, 14) if level >= 1 else (28, 13, 7)
    grid = []
    for c in range(cols + 1):
        a = 2 * math.pi * c / cols - math.pi  # 0 at the face
        line = []
        for r in range(dome + 1):
            ph = 0.02 + (1.40 - 0.02) * r / dome
            d = Vector((math.sin(ph) * math.sin(a), math.cos(ph), math.sin(ph) * math.cos(a)))
            hit = tree.ray_cast(C + d * 0.30, -d, 0.30)[0]
            line.append([d, (hit - C).length if hit else 0.14])
        grid.append(line)
    for _ in range(4):  # taut cloth, no ears in it
        for c in range(cols + 1):
            for r in range(1, dome):
                m, n_ = grid[(c - 1) % cols][r][1], grid[(c + 1) % cols][r][1]
                grid[c][r][1] = max(grid[c][r][1] if grid[c][r][1] < 0.16 else 0.0, (m + n_ + grid[c][r - 1][1] + grid[c][r + 1][1]) / 4)
    outer, inner = [], []
    for c in range(cols + 1):
        a = 2 * math.pi * c / cols - math.pi
        seam = 0.0015 * abs(math.cos(3 * a)) ** 12  # six panels
        lo = [C + d * (rad + 0.016 + 0.004 * smooth(1.0, 0.3, r / dome) - seam) for r, (d, rad) in enumerate(grid[c])]
        li = [C + d * (rad + 0.006) for d, rad in grid[c]]
        hang = smooth(1.75, 1.98, abs(a))  # the flap, from behind the ears round the back
        p0, q0 = lo[-1], li[-1]
        low = p0.y + (2.235 - p0.y) * hang - 0.012 * (1 - hang)
        for r in range(1, rows - dome + 1):
            u = r / (rows - dome)
            for which, s0, gap, off in ((lo, p0, 0.016, 0.0), (li, q0, 0.005, 0.003)):
                h = math.hypot(s0.x, s0.z + 0.02)
                k = 1 + (0.004 * math.sin(7 * a) * u * hang) / h
                pt = Vector((s0.x * k, s0.y + (low - s0.y) * u, (s0.z + 0.02) * k - 0.02))
                near, nn, _, _ = tree.find_nearest(pt)
                if near is not None and (pt - near).dot(nn) < gap and (pt - near).length < 0.10:
                    pt = near + nn * gap
                which.append(pt)
        outer.append(lo); inner.append(li)
    for grid_ in (outer, inner):  # no dents where the flap was pushed off the skin: only ever outward
        for _ in range(4):
            for r in range(dome + 1, rows):
                reach = [math.hypot(line[r].x, line[r].z + 0.02) for line in grid_]
                for c in range(cols + 1):
                    m = (reach[(c - 1) % cols] + reach[(c + 1) % cols]) / 2
                    if m > reach[c]:
                        q = grid_[c][r]
                        grid_[c][r] = Vector((q.x * m / reach[c], q.y, (q.z + 0.02) * m / reach[c] - 0.02))
    add_sheet(P, outer, inner, "cloth", lambda c_: c_ - Vector((0, min(c_.y, 2.47), -0.02)), crown=True)
    # The peak: from the front edge of the dome outward, curved down at the sides.
    n = 18 if level >= 1 else 8
    top, under = [], []
    for c in range(n + 1):
        a = 1.02 * (2 * c / n - 1)
        edge = outer[min(range(cols + 1), key=lambda k_: abs(2 * math.pi * k_ / cols - math.pi - a))][rows]
        root = Vector((math.sin(a) * math.hypot(edge.x, edge.z + 0.02) * 0.985, edge.y + 0.008, math.cos(a) * math.hypot(edge.x, edge.z + 0.02) * 0.985 - 0.02))
        reach = 0.100 * math.sqrt(max(0.0, 1 - (a / 1.02) ** 2)) + 0.0005
        tl, ul = [], []
        for r in range(7):
            u = r / 6
            q = root + Vector((math.sin(a) * 0.35, 0, 1.0)).normalized() * (reach * u)
            q.y -= 0.018 * u * u + 0.50 * root.x * root.x * u
            tl.append(q + Vector((0, 0.005, 0))); ul.append(q - Vector((0, 0.005, 0)))
        top.append(tl); under.append(ul)
    add_sheet(P, top, under, "cloth", lambda c_: Vector((0, 1, 0)))

def add_glasses(P):
    """Sunglasses: two dark-rimmed cyan lenses on a curve in front of the eyes, a bridge and two arms."""
    def bow(x):
        return 0.170 - 4.0 * x * x
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromPolygons(P, [tuple(I[k:k + 3]) for k in range(0, len(I), 3) if PART[I[k]] == 0])
    def clear(q):  # just off the skin
        near, nn, _, _ = tree.find_nearest(q)
        return near + nn * 0.006 if near is not None and (q - near).dot(nn) < 0.006 else q
    m, n = (20, 5) if level >= 1 else (10, 3)
    for s in (1, -1):
        def ring(scale, dz):
            out_ = []
            for c in range(m + 1):
                a = 2 * math.pi * c / m
                ca, sa = math.cos(a), math.sin(a)
                x = 0.0535 + 0.0425 * scale * math.copysign(abs(ca) ** 0.65, ca)
                y = 2.428 + 0.0265 * scale * math.copysign(abs(sa) ** 0.65, sa) - 0.004 * ca
                out_.append(Vector((x * s, y, bow(x) + dz)))
            return out_
        fr = [ring(0.84, 0.002), ring(0.86, 0.007), ring(1.02, 0.007), ring(1.08, 0.0), ring(1.02, -0.007), ring(0.86, -0.006), ring(0.84, 0.002)]
        centre = Vector((0.0535 * s, 2.428, bow(0.0535)))
        ids = [[add_point(P, q, "rubber", 4) for q in line] for line in fr[:-1]]
        ids.append(ids[0])
        core = ring(0.95, 0.0)
        for k in range(len(ids) - 1):
            for c in range(m):
                add_face(P, [ids[k][c], ids[k][c + 1], ids[k + 1][c + 1], ids[k + 1][c]], lambda c_: c_ - min(core, key=lambda q: (q - c_).length))
        for dz, sign in ((0.003, 1), (-0.003, -1)):  # the lens, front and back
            mid = add_point(P, centre + Vector((0, 0, dz + 0.003)), "glass", 4)
            prev = None
            for k in range(1, n + 1):
                line = [add_point(P, Vector((centre.x + (q.x - centre.x), q.y, bow(abs(q.x)) + dz + 0.003 * (1 - (k / n) ** 2))), "glass", 4) for q in ring(0.87 * k / n, 0.0)]
                for c in range(m):
                    if prev is None:
                        add_face(P, [mid, line[c], line[c + 1]], lambda c_: Vector((0, 0, sign)))
                    else:
                        add_face(P, [prev[c], line[c], line[c + 1], prev[c + 1]], lambda c_: Vector((0, 0, sign)))
                prev = line
        # the arm, back to the ear
        pts = [Vector((0.094 * s, 2.440, bow(0.094) + 0.001)), Vector((0.117 * s, 2.440, 0.100)), clear(Vector((0.126 * s, 2.446, 0.045))), clear(Vector((0.130 * s, 2.456, 0.000))), clear(Vector((0.137 * s, 2.440, -0.030)))]  # hooked over the ear
        bar(P, pts, 0.0035, 0.0065)
    bar(P, [Vector((-0.014, 2.438, bow(0.014) + 0.001)), Vector((0, 2.441, bow(0) + 0.002)), Vector((0.014, 2.438, bow(0.014) + 0.001))], 0.0045, 0.0045)

def bar(P, pts, half_w, half_h):
    """A square bar along a few points, closed at both ends."""
    rings = []
    for k, p in enumerate(pts):
        d = (pts[min(k + 1, len(pts) - 1)] - pts[max(k - 1, 0)]).normalized()
        w_ = d.cross(Vector((0, 1, 0))).normalized()
        rings.append([add_point(P, p + w_ * (half_w * a) + Vector((0, half_h * b, 0)), "rubber", 4) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    for k in range(len(pts) - 1):
        c0 = (pts[k] + pts[k + 1]) / 2
        for e in range(4):
            add_face(P, [rings[k][e], rings[k][(e + 1) % 4], rings[k + 1][(e + 1) % 4], rings[k + 1][e]], lambda c_: c_ - c0)
    add_face(P, rings[0], lambda c_: pts[0] - pts[1])
    add_face(P, rings[-1], lambda c_: pts[-1] - pts[-2])

styles = []
if TOURIST:
    STAND, STAND_N = V, N
    V = fatten()
    N = mesh_normals(V)
    # What hangs over the waistband belongs to the trunk, not to the legs.
    for i, p in enumerate(V):
        if PART[i] == 0 and WEIGHTS[i][3] and p.y > 1.15:
            keep = smooth(0.10, 0.17, p.z) * smooth(1.18, 1.30, p.y)
            give = int(WEIGHTS[i][3] * keep)
            WEIGHTS[i][3] -= give; WEIGHTS[i][0] += give
    code = [2 if PART[i] == 0 and WEIGHTS[i][1] + WEIGHTS[i][2] <= 128 and shorts(p) > -0.035 else 0 for i, p in enumerate(V)]
    Q, _ = dress(code, lambda p: 0.006 * smooth(1.15, 0.82, p.y), "tour")
    for i, c in enumerate(code):
        if c == 2:
            Q[i] = V[i].lerp(Q[i], lin(-0.005, 0.005, shorts(Q[i])))
    REST = [p.copy() for p in Q]
    for i, c in enumerate(code):
        inside = shorts(REST[i])
        if c == 2 and REST[i].y < 0.80 and inside < 0:
            Q[i] = Vector((Q[i].x, 0.80 + 0.020 * smooth(-0.034, -0.012, inside) + (REST[i].y - 0.80) * smooth(-0.012, -0.034, inside), Q[i].z))
    first = len(Q)
    add_cap(Q)
    add_glasses(Q)
    def tourist_shares(i):
        w = [0.0] * 8
        if PART[i] != 1:
            w[SLOT[EXTRA.get(i, "skin")]] = 1.0  # the shorts are painted by the shader
        return w
    styles = [(Q, mesh_normals(Q), REST + Q[first:], tourist_shares)]
    print("TOURIST crown %.3f" % (max(p.y for p in Q) * TALL), "belly z %.3f" % (max(p.z for p, w in zip(Q, WEIGHTS) if 1.35 < p.y < 1.75 and w[1] + w[2] < 100) * TALL),
          "palm", tuple(round(c * TALL, 3) for c in lowered(shoulder + axis * (arm_len + 0.09))),
          "shoulder", tuple(round(c * TALL, 3) for c in shoulder), "elbow", tuple(round(c * TALL, 3) for c in lowered(elbow)), "hip", tuple(round(c * TALL, 3) for c in hip))
elif WOMAN:
    ZOM_REST = dress_woman()
    first = add_hair(ZOM_REST)
    nn_ = mesh_normals(ZOM_REST)
    rest_ = [p if i < first else Vector((p.x, 2.17 + (p.y - 1.9) * 0.70, p.z)) for i, p in enumerate(ZOM_REST)]  # hair: y above 2.15 for the shader
    def woman_shares(i):
        w = [0.0] * 8
        if PART[i] in (0, 3):
            w[SLOT["skin" if PART[i] == 0 else "darkskin"]] = 1.0
        return w
    styles = [(ZOM_REST, nn_, rest_, woman_shares)]
    print("WOMAN crown %.3f" % (max(p.y for p in ZOM_REST) * TALL), "palm", tuple(round(c * TALL, 3) for c in lowered(shoulder + axis * (arm_len + 0.09))),
          "shoulder", tuple(round(c * TALL, 3) for c in shoulder), "elbow", tuple(round(c * TALL, 3) for c in lowered(elbow)), "hip", tuple(round(c * TALL, 3) for c in hip))
else:
    styles = [(CIV_P, CIV_N, CIV_P, lambda i: shares(i, V[i], CIV[i], "civ")), (SAIL_P, SAIL_N, SAIL_P, lambda i: shares(i, V[i], SAIL[i], "sail")),
              (ZOM_P, ZOM_N, ZOM_REST, lambda i: shares(i, V[i], ZOM[i], "zom"))]
    print("ZOMBIE JOINTS shoulder", zj(shoulder, False), "elbow", zj(elbow, True), "palm", zj(shoulder + axis * (arm_len + 0.09), True),
          "crown %.3f" % max(p.y for p in ZOM_P), "lowest %.3f" % min(p.y for p in ZOM_P))

with open(out, "wb") as fo:
    fo.write(b"THB3"); fo.write(struct.pack("<III", len(V), len(I) // 3, len(styles)))
    for i in range(len(V)):
        for pos, nrm, rest, sh in styles:
            q, m, r = pos[i] * TALL, nrm[i], rest[i]
            fo.write(struct.pack("<9f", q.x, q.y, q.z, m.x, m.y, m.z, r.x, r.y, r.z))
            fo.write(struct.pack("<8B", *bytes8(sh(i))))
        fo.write(struct.pack("<B4B4B", PART[i], *BONES[i], *WEIGHTS[i]))
    fo.write(struct.pack("<%dI" % len(I), *I))
print("WROTE %s: %d vertices, %d triangles" % (out, len(V), len(I) // 3))
