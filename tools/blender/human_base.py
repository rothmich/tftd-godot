# The anatomical body under the people and the human-shaped aliens: Blender Studio's Human Base Meshes (CC0) brought to
# the game's size, with its joints measured, its arms lowered from the A-pose and every point weighted to the game's bones.
# Run with exec() by export_body.py and creature_lib.py. Leaves V, N, PART, I, BONES, WEIGHTS, ARM_T, shoulder, elbow,
# wrist, hip, axis, arm_len, lower() and so on.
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
