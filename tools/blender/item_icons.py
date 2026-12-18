"""Inventory pictures of the items, rendered from their 3D models.

The game exports one model for each picture of UNITS/BIGOBS.PCK (TftdMapNode.export_item_meshes: item_NN.ply, and
frames.txt with where each picture is painted in its 32 x 48 frame). This renders every model from the side the
picture shows, fitted onto the painted part of the frame, so a render lies where the original picture lies and the
inventory can place it as the game places its pictures. They are made from the player's own game files, so they go to
a cache, never into the project.

blender -b --factory-startup --python tools/blender/item_icons.py -- <meshes dir> <out dir> [pixels per picture pixel]

Model frame (as the item is held): muzzle toward -Z, top up (+Y), thickness along X. The pictures show items standing,
muzzle up, top of the item to the left: seen from +X with -Z up.
"""
import bpy, math, os, struct, sys
from mathutils import Matrix, Vector

ARGS = sys.argv[sys.argv.index("--") + 1:]
SRC, OUT = ARGS[0], ARGS[1]
SCALE = int(ARGS[2]) if len(ARGS) > 2 else 8
W, H = 32, 48

# cloth, hard, rubber, metal, glass, lamp, skin, dark skin: (roughness, metallic, emission)
LOOK = [(0.75, 0.0, 0.0), (0.38, 0.0, 0.0), (0.8, 0.0, 0.0), (0.32, 0.55, 0.0),
        (0.08, 0.0, 0.0), (0.4, 0.0, 1.6), (0.55, 0.0, 0.0), (0.6, 0.0, 0.0)]


def read_ply(path):
    with open(path, "rb") as f:
        data = f.read()
    end = data.index(b"end_header\n") + len(b"end_header\n")
    head = data[:end].decode("ascii").split("\n")
    nv = int(next(l for l in head if l.startswith("element vertex")).split()[-1])
    nf = int(next(l for l in head if l.startswith("element face")).split()[-1])
    verts, cols, mats, faces = [], [], [], []
    p = end
    for _ in range(nv):
        x, y, z, r, g, b, m = struct.unpack_from("<fffBBBB", data, p)
        p += 16
        verts.append((x, y, z))
        cols.append((r / 255.0, g / 255.0, b / 255.0, 1.0))
        mats.append(m)
    for _ in range(nf):
        a, b, c = struct.unpack_from("<iii", data, p + 1)
        p += 13
        faces.append((a, b, c))
    return verts, cols, mats, faces


def materials():
    out = []
    for i, (rough, metal, glow) in enumerate(LOOK):
        mat = bpy.data.materials.new(f"m{i}")
        mat.use_nodes = True
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        bsdf = nodes["Principled BSDF"]
        paint = nodes.new("ShaderNodeVertexColor")
        paint.layer_name = "paint"
        links.new(paint.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metal
        if glow > 0.0:
            links.new(paint.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = glow
        out.append(mat)
    return out


def scene_setup():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE" if "BLENDER_EEVEE" in {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items} else "BLENDER_EEVEE_NEXT"
    scene.render.resolution_x, scene.render.resolution_y = W * SCALE, H * SCALE
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "Standard" # the palette's colours as they are
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    # The pictures carry their own painted light and shade: an even light shows that paint as it is, and a little
    # key and rim light give the model its depth and shine.
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.8
    scene.world = world
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.type = "ORTHO"
    scene.collection.objects.link(cam)
    scene.camera = cam
    # Looking along -X; screen up is -Z, screen right is -Y.
    rot = Matrix(((0, 0, 1), (-1, 0, 0), (0, -1, 0)))
    for name, energy, direction in (("key", 1.1, (1.0, 0.6, -0.9)), ("rim", 0.9, (-1.0, 0.2, -0.4))):
        light = bpy.data.objects.new(name, bpy.data.lights.new(name, "SUN"))
        light.data.energy = energy
        light.rotation_euler = Vector(direction).to_track_quat("Z", "Y").to_euler() # its -Z points away from `direction`
        scene.collection.objects.link(light)
    return scene, cam, rot


def frames():
    boxes = {}
    with open(os.path.join(SRC, "frames.txt")) as f:
        for line in f:
            i, x0, y0, x1, y1 = map(int, line.split())
            boxes[i] = (x0, y0, x1 + 1, y1 + 1)
    return boxes


def main():
    os.makedirs(OUT, exist_ok=True)
    scene, cam, rot = scene_setup()
    mats = materials()
    for i, (x0, y0, x1, y1) in sorted(frames().items()):
        path = os.path.join(SRC, f"item_{i:02d}.ply")
        if not os.path.exists(path):
            continue
        verts, cols, mat_of, faces = read_ply(path)
        mesh = bpy.data.meshes.new(f"item{i}")
        mesh.from_pydata(verts, [], faces)
        paint = mesh.color_attributes.new("paint", "BYTE_COLOR", "POINT")
        for k, c in enumerate(cols):
            paint.data[k].color_srgb = c
        for m in mats:
            mesh.materials.append(m)
        for poly in mesh.polygons:
            poly.material_index = mat_of[poly.vertices[0]]
            poly.use_smooth = True
        obj = bpy.data.objects.new(f"item{i}", mesh)
        scene.collection.objects.link(obj)
        # Fit the model's side view onto the painted box of its picture (screen x = -y, screen up = -z).
        sx = [-v[1] for v in verts]
        up = [-v[2] for v in verts]
        mw, mh = max(sx) - min(sx), max(up) - min(up)
        s = min((x1 - x0) / max(mw, 1e-6), (y1 - y0) / max(mh, 1e-6)) # picture pixels per unit
        mcx, mcy = (max(sx) + min(sx)) / 2, (max(up) + min(up)) / 2
        pcx, pcy = (x0 + x1) / 2, (y0 + y1) / 2
        # The middle of the 32 x 48 frame, in model units.
        cx = mcx + (W / 2 - pcx) / s
        cy = mcy - (H / 2 - pcy) / s
        cam.data.ortho_scale = H / s
        cam.matrix_world = Matrix.Translation((max(v[0] for v in verts) + 10.0, -cx, -cy)) @ rot.to_4x4()
        cam.data.clip_end = 100.0
        scene.render.filepath = os.path.join(OUT, f"item_{i:02d}.png")
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(obj)
        bpy.data.meshes.remove(mesh)
        print("rendered", i)


main()
