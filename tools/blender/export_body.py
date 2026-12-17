# blender -b human_base_meshes_bundle.blend --factory-startup --python export_body.py -- <out.bin> <multires level>
#
# Writes "GEO-body_male_realistic" from Blender Studio's Human Base Meshes (CC0) with its eyes, for the game's
# civilian and sailor: scaled to a crown at y 2.60, in the same place as tools/blender/export_head.py puts the head,
# with the arms lowered from the A-pose, joint weights for the game's seven body parts, and which garment covers
# each point for each of the two men.
#
# File 'THB1': u32 vertex count, u32 triangle count, then per vertex:
#   3 f32 position, 3 f32 normal of the bare body (game axes: x right, y up, z forward, the face toward +z),
#   then position and normal dressed as the civilian, then as the sailor (garments puffed out and smoothed),
#   u8 part (0 skin, 1 eye), 4 u8 bones, 4 u8 weights (sum 255),
#   8 u8 material shares for the civilian, then 8 for the sailor (slots of unit_sculpt.gdshader: cloth, hard,
#   rubber, metal, glass, lamp, skin, darkskin; claw is what is left to 255). Edges of painted details are blended
#   over about one vertex spacing, so that the shader can draw them as straight lines.
# then u32 indices. Bones: 0 torso, 1 left arm, 2 right arm, 3 left forearm, 4 right forearm, 5 left leg, 6 right leg.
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

BONES, WEIGHTS, CIV, SAIL = [], [], [], []
for i, (p, part) in enumerate(zip(V, PART)):
    side = 1 if p.x >= 0 else -1
    if part == 1:
        a = f = 0.0
    else:
        a, f = arm_weights(i, p)
    legw = 0.0 if part == 1 else leg_weight(p, a + f)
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
    ankle = 0.13
    if part == 1 or p.y > 2.20:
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

def dress(codes, flare):
    P = [V[i] + N[i] * (PUFF.get(c, 0.0) + (flare(V[i]) if c == 2 else 0.0)) for i, c in enumerate(codes)]
    arm = lambda i: WEIGHTS[i][1] + WEIGHTS[i][2] > 128
    side = lambda i: 1 if P[i].x >= 0 else -1
    legs = [i for i, c in enumerate(codes) if c == 2 and not arm(i)]
    hull_push(P, [i for i in legs if P[i].y < 1.20], side, 0.85)       # trouser legs hang as tubes
    hull_push(P, [i for i in legs if P[i].y >= 1.20], lambda i: 0, 0.6)  # over the hips
    hull_push(P, [i for i, c in enumerate(codes) if c == 1 and not arm(i)], lambda i: 0, 0.7)  # the top over the trunk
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
    NN = [Vector() for _ in P]
    for k in range(0, len(I), 3):
        a_, b_, c_ = I[k], I[k + 1], I[k + 2]
        fn = (P[b_] - P[a_]).cross(P[c_] - P[a_])
        NN[a_] += fn; NN[b_] += fn; NN[c_] += fn
    return P, [n.normalized() if n.length > 1e-12 else N[i] for i, n in enumerate(NN)]
CIV_P, CIV_N = dress(CIV, lambda p: 0.0)
SAIL_P, SAIL_N = dress(SAIL, lambda p: 0.022 * smooth(0.60, 0.15, p.y))  # bell bottoms

# ---- painted details: the civilian's belt and buckle, the sailor's navy collar with a white stripe and his knot ----
def seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - ax - dx * t, py - ay - dy * t)

def lin(e0, e1, x):
    return min(1.0, max(0.0, (x - e0) / (e1 - e0)))

SLOT = {"cloth": 0, "hard": 1, "rubber": 2, "metal": 3, "skin": 6, "darkskin": 7}

def shares(i, p, code, sailor):
    """Material shares of a point for one of the two men; the claw slot (white) is the remainder."""
    w = [0.0] * 8
    if PART[i] == 1:
        return w  # eyes: the game gives them their iris
    base = {0: "skin", 1: "cloth", 2: "cloth" if sailor else "hard", 3: "rubber"}[code]
    w[SLOT[base]] = 1.0
    ax = abs(p.x)
    if not sailor and code in (1, 2):
        belt = lin(1.366, 1.378, p.y) * lin(1.424, 1.412, p.y)
        buckle = lin(0.038, 0.026, ax) * lin(0.030, 0.045, p.z)
        w = [x * (1 - belt) for x in w]
        w[SLOT["darkskin"]] += belt * (1 - buckle)
        w[SLOT["metal"]] += belt * buckle
    if sailor and code == 1 and not (WEIGHTS[i][1] + WEIGHTS[i][2] > 128):  # not on the sleeves
        d = seg_dist(ax, p.y, 0.13, 2.08, 0.0, 1.85)
        line_x = 0.13 * (p.y - 1.85) / 0.23                             # the V's edge at this height
        front = min(0.050 - d, ax - line_x + 0.004, p.z, p.y - 1.84)   # a band outside the V; white shows inside it
        edge = min(0.245 - ax, p.y - 1.79)
        back = min(edge, max(-0.05 - p.z, p.y - 1.98))                # the flap on the back and over the shoulders
        collar = lin(-0.006, 0.006, max(front, back))
        if front >= back:
            stripe = lin(0.022, 0.030, d) * lin(0.042, 0.034, d)
        else:
            stripe = lin(0.010, 0.018, edge) * lin(0.035, 0.027, edge)
        knot = lin(0.040, 0.026, math.hypot(p.x, p.y - 1.845)) * lin(0.0, 0.03, p.z)
        w = [x * (1 - collar) for x in w]
        w[SLOT["hard"]] += collar * (1 - stripe)  # navy; the white stripe is the remainder
        w[SLOT["hard"]] = max(w[SLOT["hard"]], knot)
        w[SLOT["cloth"]] *= 1 - knot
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

with open(out, "wb") as fo:
    fo.write(b"THB1"); fo.write(struct.pack("<II", len(V), len(I) // 3))
    for i, (p, n, part, b, w, c, s) in enumerate(zip(V, N, PART, BONES, WEIGHTS, CIV, SAIL)):
        for q, m in ((p, n), (CIV_P[i], CIV_N[i]), (SAIL_P[i], SAIL_N[i])):
            fo.write(struct.pack("<6f", q.x, q.y, q.z, m.x, m.y, m.z))
        fo.write(struct.pack("<B4B4B", part, *b, *w))
        fo.write(struct.pack("<8B8B", *bytes8(shares(i, p, c, False)), *bytes8(shares(i, p, s, True))))
    fo.write(struct.pack("<%dI" % len(I), *I))
print("WROTE %s: %d vertices, %d triangles" % (out, len(V), len(I) // 3))
