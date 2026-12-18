"""Renders the items' inventory pictures from the models in models/ (see kit.py), and their battlescape models.

blender -b --factory-startup --python tools/blender/items/render_items.py -- <out dir> [pixels per picture pixel] [picture numbers...] [stamp=TEXT]

Writes <out>/icons/item_NN.png (the whole 32 x 48 frame, scaled) and <out>/models/item_NN.glb; when all are done,
<out>/icons/stamp.txt holds TEXT (the game renders again when its stamp differs).
"""
import bpy, importlib.util, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kit

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = ARGS[0] if ARGS else os.path.join(HERE, "out")
SCALE = int(ARGS[1]) if len(ARGS) > 1 else 8
STAMP = next((a[6:] for a in ARGS if a.startswith("stamp=")), "")
ONLY = {int(a) for a in ARGS[2:] if a.isdigit()} or ({-1} if "extras" in ARGS else set()) # "extras": only those


def models():
    found = []
    for f in sorted(os.listdir(os.path.join(HERE, "models"))):
        if f.endswith(".py") and f[:2].isdigit():
            n = int(f[:2])
            if not ONLY or n in ONLY:
                found.append((n, os.path.join(HERE, "models", f)))
    return found


def main():
    os.makedirs(os.path.join(OUT, "icons"), exist_ok=True)
    os.makedirs(os.path.join(OUT, "models"), exist_ok=True)
    have = models()
    if not ONLY: # a full run: no picture is left from before for an item that has no model now
        keep = {f"item_{n:02d}" for n, _ in have}
        for sub in ("icons", "models"):
            for f in os.listdir(os.path.join(OUT, sub)):
                if f.startswith("item_") and os.path.splitext(f)[0] not in keep:
                    os.remove(os.path.join(OUT, sub, f))
    for n, path in have:
        spec = importlib.util.spec_from_file_location(f"model{n}", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        kit.new_scene(SCALE)
        k = kit.Kit()
        mod.build(k)
        kit.render(os.path.join(OUT, "icons", f"item_{n:02d}.png"))
        try:
            kit.export_glb(os.path.join(OUT, "models", f"item_{n:02d}.glb"), k.parts)
        except Exception as e:
            print("no glb for", n, e)
        print("rendered", n, os.path.basename(path))
    # Models of things that are not items (the tow-drone): their models, and a picture to look at.
    if not ONLY or "extras" in ARGS:
        for f in sorted(os.listdir(os.path.join(HERE, "extras"))):
            if not f.endswith(".py"):
                continue
            name = f[:-3]
            spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, "extras", f))
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            kit.new_scene(SCALE)
            k = kit.Kit()
            mod.build(k)
            kit.render(os.path.join(OUT, "icons", name + ".png"))
            kit.export_glb(os.path.join(OUT, "models", name + ".glb"), k.parts)
            print("rendered", name)
    if STAMP:
        with open(os.path.join(OUT, "icons", "stamp.txt"), "w") as f:
            f.write(STAMP)


main()
