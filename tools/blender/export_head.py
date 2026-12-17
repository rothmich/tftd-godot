# blender -b human_base_meshes_bundle.blend --python export_head.py -- <out.bin> <multires level> <cut height above which to keep, in game metres>
# Cuts the head and neck out of "GEO-body_male_realistic" (Blender Studio Human Base Meshes, CC0), with its eyes,
# scales it to the game's people (crown at y 2.60) and writes a small binary file:
#   'THD1', u32 vertex count, u32 triangle count, then per vertex 3 f32 position, 3 f32 normal, u8 part (0 skin, 1 eye),
#   then u32 indices. Game axes: x right, y up, z forward (the face looks toward +z).
import bpy, bmesh, struct, sys, math
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]
out, level, cut = argv[0], int(argv[1]), float(argv[2])
DZ = float(argv[3]) if len(argv) > 3 else 0.0  # forward shift, so that the neck meets the body
body = bpy.data.objects["GEO-body_male_realistic"]
eyes = [bpy.data.objects["GEO-body_male_realistic.eye.L"], bpy.data.objects["GEO-body_male_realistic.eye.R"]]
dg = bpy.context.evaluated_depsgraph_get()
for m in body.modifiers:
    if m.type == 'MULTIRES':
        m.levels = level
dg.update()
crown = max((body.matrix_world @ v.co).z for v in body.data.vertices)
S = 2.60 / crown  # the whole man scaled to the game's height

def game(co_world):
    # Blender: z up, the model looks toward -y.
    return Vector((co_world.x * S, co_world.z * S, -co_world.y * S + DZ))

parts = []
for obj, part in [(body, 0)] + [(e, 1) for e in eyes]:
    ev = obj.evaluated_get(dg)
    me = ev.to_mesh()
    bm = bmesh.new(); bm.from_mesh(me); bm.transform(obj.matrix_world)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.normal_update()
    parts.append((bm, part))

# Centre: the body sits off the origin in the bundle.
bm0 = parts[0][0]
head_verts = [v.co for v in bm0.verts if v.co.z * S > 2.30]
cx = sum(c.x for c in head_verts) / len(head_verts)
cy = sum(c.y for c in head_verts) / len(head_verts)

V, N, P, I = [], [], [], []
for bm, part in parts:
    remap = {}
    for f in bm.faces:
        g = [game(Vector((v.co.x - cx, v.co.y - cy, v.co.z))) for v in f.verts]
        if part == 0 and min(p.y for p in g) < cut:
            continue
        idx = []
        for v, p in zip(f.verts, g):
            if v.index not in remap:
                remap[v.index] = len(V)
                n = v.normal
                V.append(p); N.append(Vector((n.x, n.z, -n.y)).normalized()); P.append(part)
            idx.append(remap[v.index])
        I.extend(idx)

# Neck at the cut, so that the sculpted neck can be made to meet it.
ring = [p for p, part in zip(V, P) if part == 0 and abs(p.y - (cut + 0.01)) < 0.01]
if ring:
    rx = (max(p.x for p in ring) - min(p.x for p in ring)) / 2
    rz = (max(p.z for p in ring) - min(p.z for p in ring)) / 2
    zc = (max(p.z for p in ring) + min(p.z for p in ring)) / 2
    print("NECK at y %.3f: half width %.4f, half depth %.4f, centre z %.4f" % (cut + 0.01, rx, rz, zc))
front = max(V[i] for i in range(len(V)) if P[i] == 0 and abs(V[i].x) < 0.01 and V[i].y > 2.30 and V[i].y < 2.45)
print("SCALE %.4f, crown y %.3f, nose tip %s" % (S, max(p.y for p in V), tuple(round(c, 3) for c in max((p for p in V), key=lambda p: p.z))))
chin = [p for p in V if abs(p.x) < 0.01 and p.z > 0.0]
print("FACE: lowest front point y %.3f; width at ears %.3f" % (min(p.y for p in chin if p.y > 2.15), max(abs(p.x) for p in V if abs(p.y - 2.38) < 0.01) * 2))
with open(out, "wb") as f:
    f.write(b"THD1"); f.write(struct.pack("<II", len(V), len(I) // 3))
    for p, n, part in zip(V, N, P):
        f.write(struct.pack("<6fB", p.x, p.y, p.z, n.x, n.y, n.z, part))
    f.write(struct.pack("<%dI" % len(I), *I))
print("WROTE %s: %d vertices, %d triangles (%d eye vertices)" % (out, len(V), len(I) // 3, sum(P)))
