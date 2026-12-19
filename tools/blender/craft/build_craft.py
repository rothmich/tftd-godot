"""Builds X-COM's craft modelled in craft/<Name>.py (see craft_kit.py): their models for the base's sub pens and
pictures of each to compare with the UFOpaedia paintings.

blender -b --factory-startup --python tools/blender/craft/build_craft.py -- <out dir> [NAME ...] [render=DIR]
    [samples=N] [quick]

Writes <out dir>/Craft_<NAME>.glb for each craft (all of them when no NAME is given; NAME as the game's rules have it,
BARRACUDA, MANTA, or the script's file name). With render=DIR also writes DIR/<NAME>_side.png (from port, the bow to
the left as the paintings show it), <NAME>_top.png (from above, the bow to the right), <NAME>_three_quarter.png (from
ahead, port and above, like the paintings) and <NAME>_under.png (from below). Prints each craft's triangle count and
size. The usual out dir is <repo>/cache/base/models (git-ignored).
"""
import bpy, importlib.util, math, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("craft_kit", os.path.join(HERE, "craft_kit.py"))
kit = importlib.util.module_from_spec(_spec)
sys.modules["craft_kit"] = kit   # the craft scripts import it by name
_spec.loader.exec_module(kit)

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
FLAGS = {a for a in ARGS if a in ("quick",)}
OPTS = dict(a.split("=", 1) for a in ARGS if "=" in a)
REST = [a for a in ARGS if a not in FLAGS and "=" not in a]
OUT = REST[0] if REST else os.path.normpath(os.path.join(HERE, "..", "..", "..", "cache", "base", "models"))
ONLY = {n.upper() for n in REST[1:]}
RENDER = OPTS.get("render")


def scripts():
    out = []
    for f in sorted(os.listdir(HERE)):
        if not f.endswith(".py") or f.startswith("_") or f in ("craft_kit.py", "build_craft.py"):
            continue
        spec = importlib.util.spec_from_file_location("craft_" + f[:-3], os.path.join(HERE, f))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        name = getattr(mod, "NAME", f[:-3].upper())
        if not ONLY or name in ONLY or f[:-3].upper() in ONLY:
            out.append((name, mod))
    return out


def previews(k, name):
    scene = bpy.context.scene
    quick = "quick" in FLAGS
    kit.stage(scene, k.bounds, samples=int(OPTS.get("samples", 16 if quick else 48)),
              size=(640, 400) if quick else (960, 600))
    (x0, y0, z0), (x1, y1, z1) = k.bounds
    c = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    L = max(y1 - y0, x1 - x0)
    side_w = max(y1 - y0, (z1 - z0) * 1.6) * 1.12            # the pictures are 1.6 times as wide as high
    top_w = max(y1 - y0, (x1 - x0) * 1.6) * 1.12
    views = {
        "side": dict(dist=60, azimuth=-90, elevation=0, ortho=side_w),
        "top": dict(dist=60, azimuth=0, elevation=90, ortho=top_w),
        "three_quarter": dict(dist=L * 1.75, azimuth=-55, elevation=28, lens=50),
        "under": dict(dist=L * 1.75, azimuth=-140, elevation=-30, lens=50),
    }
    os.makedirs(RENDER, exist_ok=True)
    for view, v in views.items():
        kit.camera(scene, c, **v)
        kit.render(scene, os.path.join(RENDER, "%s_%s.png" % (name, view)))


def main():
    found = scripts()
    if not found:
        print("build_craft: no craft scripts match", sorted(ONLY))
        return
    for name, mod in found:
        t = time.time()
        kit.new_scene()
        k = kit.Kit(name)
        mod.build(k)
        dims = k.finish()
        path = os.path.join(OUT, "Craft_%s.glb" % name)
        k.export(path)
        print("build_craft: %s -> %s  %d triangles  length %.2f m, width %.2f m, height %.2f m, dock_scale %.4f"
              "  (%.1f s)" % (name, path, k.triangles(), dims[0], dims[1], dims[2], k.top["dock_scale"],
                              time.time() - t))
        if RENDER:
            previews(k, name)


main()
