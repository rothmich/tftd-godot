"""Builds the base's rooms modelled in rooms/<Name>.py (see kit_base.py): their models for the game and pictures of
each to look at.

blender -b --factory-startup --python tools/blender/base/build_rooms.py -- [out dir] [Name ...] [norender] [quick] [stamp=TEXT]

out dir defaults to <repo>/cache/base (git-ignored). Writes <out>/models/<Name>.glb and, unless norender,
<out>/renders/<Name>.png (3/4 view from the south-east, the roof off), <Name>_roof.png (the same with the roof) and
<Name>_close.png (about 5 m from the room's focus, the roof off). quick: fewer samples, smaller pictures.
gpu: draw with CUDA (OptiX fails here; the 4 GB card runs out of memory when other builds use it), else the CPU.
Prints each room's triangle count. When all are done, <out>/models/stamp.txt holds TEXT (if given).
"""
import bpy, importlib.util, math, os, sys, time
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("base_kit_base", os.path.join(HERE, "kit_base.py"))
kit = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(kit)

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
FLAGS = {a for a in ARGS if a in ("norender", "quick", "gpu")}
STAMP = next((a[6:] for a in ARGS if a.startswith("stamp=")), "")
REST = [a for a in ARGS if a not in FLAGS and not a.startswith("stamp=")]
OUT = REST[0] if REST and ("/" in REST[0] or "\\" in REST[0]) else os.path.normpath(os.path.join(HERE, "..", "..", "..", "cache", "base"))
ONLY = REST[1:] if REST and ("/" in REST[0] or "\\" in REST[0]) else REST


def rooms():
    d = os.path.join(HERE, "rooms")
    out = []
    for f in sorted(os.listdir(d)):
        if f.endswith(".py") and not f.startswith("_"):
            name = f[:-3]
            if not ONLY or name in ONLY:
                out.append((name, os.path.join(d, f)))
    return out


def new_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    try:
        if "gpu" not in FLAGS:
            raise RuntimeError("the processor draws it")   # the 4 GB GPU is often busy with other builds: opt in
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for kind in ("CUDA",):     # OptiX fails to compile its kernel on this machine (Blender 5.2.6)
            try:
                prefs.compute_device_type = kind
                prefs.get_devices()
                if any(dv.type == kind for dv in prefs.devices):
                    for dv in prefs.devices:
                        dv.use = dv.type == kind
                    scene.cycles.device = "GPU"
                    break
            except Exception:
                continue
    except Exception:
        pass
    quick = "quick" in FLAGS
    scene.cycles.samples = 24 if quick else 64
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    scene.render.resolution_x, scene.render.resolution_y = (640, 480) if quick else (1000, 750)
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = 0.3
    world = bpy.data.worlds.new("sea")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.012, 0.06, 0.08, 1.0)   # deep sea water
    bg.inputs["Strength"].default_value = 1.0
    scene.world = world
    return scene


def stage(k):
    """The preview's surroundings (not exported): sand round the room, the sea's light from above, the room's lamps."""
    size = kit.CELL * max(1, k.cells) * 3
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, -0.35 if k.cells else 0.0))   # the sea bed
    sand = bpy.context.object
    m = bpy.data.materials.new("sand")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.6
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = kit.srgb((70, 80, 66))
    ramp.color_ramp.elements[1].color = kit.srgb((130, 132, 104))
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.95
    sand.data.materials.append(m)
    sun = bpy.data.objects.new("sea_light", bpy.data.lights.new("sea_light", "SUN"))
    sun.data.energy = 2.2
    sun.data.color = (0.55, 0.85, 1.0)
    sun.data.angle = math.radians(25)
    sun.rotation_euler = (math.radians(25), math.radians(-15), math.radians(30))
    bpy.context.scene.collection.objects.link(sun)
    for e in k.markers:
        if e.name.startswith("Light_"):
            L = bpy.data.objects.new("L" + e.name, bpy.data.lights.new("L" + e.name, "POINT"))
            L.data.energy = float(e.get("energy", 60.0))
            L.data.color = tuple(e.get("colour", (1, 0.85, 0.65)))
            L.data.shadow_soft_size = 0.25
            L.location = e.matrix_world.translation
            bpy.context.scene.collection.objects.link(L)
    return sand


def camera(target, dist, azimuth, elevation, lens=35.0):
    """A camera looking at target from dist metres, azimuth degrees from south toward east, elevation degrees up."""
    scene = bpy.context.scene
    cam = scene.camera
    if cam is None:
        cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        scene.collection.objects.link(cam)
        scene.camera = cam
    cam.data.lens = lens
    cam.data.clip_start, cam.data.clip_end = 0.05, 500.0
    az, el = math.radians(azimuth), math.radians(elevation)
    d = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
    cam.location = Vector(target) + d * dist
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()


def render(path):
    scene = bpy.context.scene
    scene.render.filepath = path
    try:
        bpy.ops.render.render(write_still=True)
    except RuntimeError:
        scene.cycles.device = "CPU"    # the GPU failed: draw it on the processor
        bpy.ops.render.render(write_still=True)


def export(k, path):
    bpy.ops.object.select_all(action="DESELECT")
    for o in list(k.groups.values()) + k.markers:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_apply=True, export_format="GLB",
                              export_extras=True, export_yup=True, export_lights=False, export_cameras=False)


def main():
    os.makedirs(os.path.join(OUT, "models"), exist_ok=True)
    os.makedirs(os.path.join(OUT, "renders"), exist_ok=True)
    for name, path in rooms():
        t0 = time.time()
        spec = importlib.util.spec_from_file_location("base_room_" + name, path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        new_scene()
        k = kit.Kit()
        mod.build(k)
        k.finish()
        tris = k.triangles()
        export(k, os.path.join(OUT, "models", name + ".glb"))
        print("built %s: %d triangles, groups %s, markers %d" % (name, tris, sorted(k.groups), len(k.markers)))
        if "norender" in FLAGS:
            continue
        stage(k)
        view = getattr(k, "view", None) or {}
        cells = max(1, k.cells)
        target = view.get("target", (0.0, 0.0, 0.6))
        dist = view.get("dist", 21.0 * cells)
        camera(target, dist, view.get("azimuth", 35.0), view.get("elevation", 50.0))
        roof = k.groups.get("Shell_Roof")
        if roof:
            render(os.path.join(OUT, "renders", name + "_roof.png"))
            roof.hide_render = True
        render(os.path.join(OUT, "renders", name + ".png"))
        f = k.focus
        camera(f, view.get("close", 5.0), view.get("close_azimuth", 20.0), view.get("close_elevation", 38.0), 30.0)
        render(os.path.join(OUT, "renders", name + "_close.png"))
        print("rendered %s in %.0f s" % (name, time.time() - t0))
    if STAMP:
        with open(os.path.join(OUT, "models", "stamp.txt"), "w") as fh:
            fh.write(STAMP)


main()
