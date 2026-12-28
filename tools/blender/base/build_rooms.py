"""Builds the base's rooms modelled in rooms/<Name>.py (see kit_base.py): their models for the game and pictures of
each to look at.

blender -b --factory-startup --python tools/blender/base/build_rooms.py -- [out dir] [Name ...] [norender] [quick] [stamp=TEXT]
    [samples=N] [view=se|close|body|top|nw] [people=0|1] [lab-stock] [lab-close]

out dir defaults to <repo>/cache/base (git-ignored). Writes <out>/models/<Name>.glb and, unless norender,
<out>/renders/<Name>.png (3/4 view from the south-east, the roof off), <Name>_roof.png (the same with the roof) and
<Name>_close.png (about 5 m from the room's focus, the roof off). quick: fewer samples, smaller pictures.
gpu: draw with CUDA (OptiX fails here; the 4 GB card runs out of memory when other builds use it), else the CPU.
Prints each room's triangle count. When all are done, <out>/models/stamp.txt holds TEXT (if given).

A room script that sets KIT = "kit.py" (the Laboratory) is modelled with kit.py instead: its build(k) returns its
staff places, written beside the model as <out>/models/<Name>_spots.json; its pictures are <Name>.png (from the view=
side, se by default, the roof off, stand-in people at the places unless people=0), <Name>_roof.png and <Name>_close.png.
samples=N sets the render samples of any room.
"""
import bpy, importlib.util, json, math, os, sys, time
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("base_kit_base", os.path.join(HERE, "kit_base.py"))
kit = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(kit)
_spec = importlib.util.spec_from_file_location("base_kit", os.path.join(HERE, "kit.py"))
kit2 = importlib.util.module_from_spec(_spec)
sys.modules["base_kit"] = kit2   # the rooms modelled with kit.py find it here
_spec.loader.exec_module(kit2)

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
FLAGS = {a for a in ARGS if a in ("norender", "quick", "gpu", "lab-stock", "lab-close")}
OPTS = dict(a.split("=", 1) for a in ARGS if "=" in a)
STAMP = OPTS.get("stamp", "")
REST = [a for a in ARGS if a not in FLAGS and "=" not in a]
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
    scene.cycles.samples = int(OPTS.get("samples", 24 if quick else 64))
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


# --- rooms modelled with kit.py (KIT = "kit.py") -------------------------------------------------------------------

def to_godot(v):
    """Blender (x east, y north, z up) to Godot as glTF brings it in (x east, y up, z south)."""
    return [round(v[0], 4), round(v[2], 4), round(-v[1], 4)]


def write_spots(path, name, k, info):
    """The staff places (and the free floor's walk points, the other marks) for the base view and the previews."""
    meta = {o.name: i for o, i in k.empties}
    spots = []
    for s in info["spots"]:
        o = bpy.data.objects[s["name"]]
        p = o.matrix_world.translation
        f = meta[o.name]["facing"]
        spots.append({"name": s["name"], "kind": s["kind"], "station": s["station"],
                      "position": to_godot(p), "facing": to_godot((f[0], f[1], 0.0)),
                      "blender_position": [round(p.x, 4), round(p.y, 4), round(p.z, 4)],
                      "blender_facing": [round(f[0], 4), round(f[1], 4), 0.0]})
    for i, (x, y) in enumerate(info.get("walk", [])):
        spots.append({"name": "Walk_%d" % (i + 1), "kind": "walk", "station": "free floor",
                      "position": to_godot((x, y, 0.0)), "blender_position": [x, y, 0.0]})
    marks = {}
    for o, i in k.empties:
        if not o.name.startswith("Spot_"):
            p = o.matrix_world.translation
            marks[o.name] = {"position": to_godot(p), "blender_position": [round(p.x, 4), round(p.y, 4), round(p.z, 4)]}
            if "size" in i:
                marks[o.name]["size"] = list(i["size"])
    data = {
        "room": name,
        "units": "metres; position/facing in Godot axes as the glTF imports (x east, y up, z south = Blender -y); "
                 "blender_* in Blender axes (x east, y north, z up)",
        "spot_axes": "each Spot_n node's -Y in Blender faces the work, which in Godot is the node's local +Z",
        "staff": info.get("staff", 0),
        "groups": sorted(k.groups.keys()),
        "triangles": k.triangles(),
        "spots": spots,
        "marks": marks,
    }
    with open(path, "w") as f:
        json.dump(data, f, indent=1)


def export_kit(k, path):
    """As kit.Kit.export, with the empties' custom properties as glTF extras (the Light_n colour, energy, range)."""
    bpy.ops.object.select_all(action="DESELECT")
    for o in list(k.parts) + list(k.groups.values()) + [o for o, _ in k.empties]:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_apply=True, export_format="GLB",
                              export_yup=True, export_extras=True)


def preview_kit(k, info, renders, name):
    """The room's pictures: stand-in people at the places, its light panels lit as area lights, the roof on and off."""
    scene = bpy.context.scene
    scene.cycles.samples = int(OPTS.get("samples", 24 if "quick" in FLAGS else 64))
    for nm, c in (("coat", (222, 228, 230)), ("scrubs", (70, 130, 126)), ("trousers", (40, 50, 62)),
                  ("skin", (214, 170, 140)), ("skin2", (150, 105, 80)), ("hair0", (40, 30, 24)),
                  ("hair1", (120, 84, 50)), ("hair2", (30, 30, 34))):
        k.material(nm, c, 0.0, 0.6)
    marks = k.empties_by_name()
    for i, s in enumerate(info["spots"] if OPTS.get("people", "1") == "1" else []):
        o = bpy.data.objects[s["name"]]
        p = o.matrix_world.translation
        kit2.mannequin(k, p.x, p.y, p.z, marks[o.name]["facing"], "scrubs" if s["kind"] == "autopsy" else "coat", i)
    for o, i in k.empties:
        if o.name.startswith("Light_"):
            w, d = i["size"]
            kit2.area_light(scene, o.name + "_l", o.matrix_world.translation, w, 190.0, (0.8, 0.93, 1.0), d)
        elif o.name == "Autopsy_Table":
            t = o.matrix_world.translation
            spot = bpy.data.objects.new("lamp_spot", bpy.data.lights.new("lamp_spot", "SPOT"))
            spot.data.energy = 450.0
            spot.data.spot_size = math.radians(45)
            spot.data.shadow_soft_size = 0.35
            spot.data.color = (1.0, 0.97, 0.9)
            spot.location = (t.x - 0.25, t.y + 0.92, 2.25)
            spot.rotation_euler = (t - spot.location).to_track_quat("-Z", "Y").to_euler()
            scene.collection.objects.link(spot)
    info.get("preview_lights", lambda s: None)(scene)
    views = {"se": ((7.6, -9.0, 11.5), (0.0, -0.2, 0.3), 30.0), "close": ((2.4, -2.9, 2.9), (-0.3, 0.0, 1.0), 30.0),
             "body": ((0.1, -0.95, 1.95), (-0.45, 0.0, 1.1), 40.0), "top": ((0.0, -0.01, 16.0), (0.0, 0.0, 0.0), 35.0),
             "nw": ((-7.6, 9.0, 11.5), (0.0, 0.2, 0.3), 30.0)}
    w, h = (640, 440) if "quick" in FLAGS else (1600, 1100)
    roof = k.groups.get("Shell_Roof")
    roof_parts = [roof] + list(roof.children) if roof else []
    for suffix, view, roofed in (("_roof", OPTS.get("view", "se"), True), ("", OPTS.get("view", "se"), False),
                                 ("_close", "close", False)):
        if roofed and not roof:
            continue
        for o in roof_parts:
            o.hide_render = not roofed
        eye, target, lens = views[view]
        if name == "Laboratory" and "lab-close" in FLAGS and suffix == "_close":
            kit2.camera(scene, (0.35, -1.05, 0.85), (0.35, 0.10, 1.60), 65.0, w, h)
        else:
            kit2.camera(scene, eye, target, lens, w, h)
        render(os.path.join(renders, name + suffix + ".png"))


def build_kit_room(name, mod):
    kit2.new_scene()
    k = kit2.Kit()
    info = mod.build(k)
    if name == "Laboratory" and "lab-stock" not in FLAGS:
        detail_path = os.path.join(HERE, "laboratory_detail.py")
        detail_spec = importlib.util.spec_from_file_location("laboratory_detail", detail_path)
        detail = importlib.util.module_from_spec(detail_spec)
        detail_spec.loader.exec_module(detail)
        detail.add_scanner_detail(k)
    k.finish()
    export_kit(k, os.path.join(OUT, "models", name + ".glb"))
    write_spots(os.path.join(OUT, "models", name + "_spots.json"), name, k, info)
    print("built %s: %d triangles, groups %s, spots %d (kit.py)" % (name, k.triangles(), sorted(k.groups), len(info["spots"])))
    if "norender" not in FLAGS:
        preview_kit(k, info, os.path.join(OUT, "renders"), name)


def main():
    os.makedirs(os.path.join(OUT, "models"), exist_ok=True)
    os.makedirs(os.path.join(OUT, "renders"), exist_ok=True)
    for name, path in rooms():
        t0 = time.time()
        spec = importlib.util.spec_from_file_location("base_room_" + name, path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        if getattr(mod, "KIT", "kit_base.py") == "kit.py":
            build_kit_room(name, mod)
            if "norender" not in FLAGS:
                print("rendered %s in %.0f s" % (name, time.time() - t0))
            continue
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
