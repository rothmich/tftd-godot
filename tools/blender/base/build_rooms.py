"""Builds the 3D base's rooms modelled in rooms/Name.py (see kit.py): each room's model for the game, the places of
its staff, and if asked a picture of it from the south-east above, the roof off, stand-in people at their places.

blender -b --factory-startup --python tools/blender/base/build_rooms.py -- [out dir] [Name ...] [render=DIR] [samples=N]

Writes <out>/models/Name.glb and <out>/models/Name_spots.json (out defaults to the checkout's cache/base); with
render=DIR also DIR/room.png (one room) or DIR/Name.png. Without names it builds every room.
"""
import bpy, importlib.util, json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("base_kit", os.path.join(HERE, "kit.py"))
kit = importlib.util.module_from_spec(_spec)
sys.modules["base_kit"] = kit
_spec.loader.exec_module(kit)

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OPTS = dict(a.split("=", 1) for a in ARGS if "=" in a)
PLAIN = [a for a in ARGS if "=" not in a]
OUT = PLAIN[0] if PLAIN else os.path.join(HERE, "..", "..", "..", "cache", "base")
ONLY = PLAIN[1:]


def rooms():
    root = os.path.join(HERE, "rooms")
    names = sorted(f[:-3] for f in os.listdir(root) if f.endswith(".py") and not f.startswith("_"))
    return [n for n in names if not ONLY or n in ONLY]


def to_godot(v):
    """Blender (x east, y north, z up) to Godot as glTF brings it in (x east, y up, z south)."""
    return [round(v[0], 4), round(v[2], 4), round(-v[1], 4)]


def write_spots(path, name, k, info):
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


def preview(path, k, info, samples):
    """Hides the roof, puts stand-in people at the places, lights the room as its light panels would, renders."""
    scene = bpy.context.scene
    scene.cycles.samples = samples
    for name, c in (("coat", (222, 228, 230)), ("scrubs", (70, 130, 126)), ("trousers", (40, 50, 62)),
                    ("skin", (214, 170, 140)), ("skin2", (150, 105, 80)), ("hair0", (40, 30, 24)),
                    ("hair1", (120, 84, 50)), ("hair2", (30, 30, 34))):
        k.material(name, c, 0.0, 0.6)
    g = k.groups.get("Shell_Roof")
    if g:
        for o in [g] + list(g.children):
            o.hide_render = True
    for i, s in enumerate(info["spots"] if OPTS.get("people", "1") == "1" else []):
        o = bpy.data.objects[s["name"]]
        f = dict(k.empties_by_name())[o.name]["facing"]
        p = o.matrix_world.translation
        kit.mannequin(k, p.x, p.y, p.z, f, "scrubs" if s["kind"] == "autopsy" else "coat", i)
    for o, i in k.empties:
        if o.name.startswith("Light_"):
            w, d = i["size"]
            kit.area_light(scene, o.name + "_l", o.matrix_world.translation, w, 190.0, (0.8, 0.93, 1.0), d)
    for o, i in k.empties:
        if o.name == "Autopsy_Table":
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
             "body": ((0.1, -0.95, 1.95), (-0.45, 0.0, 1.1), 40.0), "top": ((0.0, -0.01, 16.0), (0.0, 0.0, 0.0), 35.0), "nw": ((-7.6, 9.0, 11.5), (0.0, 0.2, 0.3), 30.0)}
    eye, target, lens = views[OPTS.get("view", "se")]
    kit.camera(scene, eye, target, lens)
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def main():
    os.makedirs(os.path.join(OUT, "models"), exist_ok=True)
    names = rooms()
    for name in names:
        spec = importlib.util.spec_from_file_location("room_" + name, os.path.join(HERE, "rooms", name + ".py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        kit.new_scene()
        k = kit.Kit()
        info = mod.build(k)
        k.finish()
        glb = os.path.join(OUT, "models", name + ".glb")
        k.export(glb)
        write_spots(os.path.join(OUT, "models", name + "_spots.json"), name, k, info)
        print("built", name, "triangles", k.triangles(), "->", glb)
        if "render" in OPTS:
            os.makedirs(OPTS["render"], exist_ok=True)
            png = os.path.join(OPTS["render"], ("room" if len(names) == 1 else name) + OPTS.get("suffix", "") + ".png")
            preview(png, k, info, int(OPTS.get("samples", "64")))
            print("rendered", png)


main()
