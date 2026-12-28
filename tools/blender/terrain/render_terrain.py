"""Builds the terrain parts modelled in models/SET/NN_name.py (see kit.py): their models for the game, and a picture
of each as the game draws its part (to set beside the game's own).

blender -b --factory-startup --python tools/blender/terrain/render_terrain.py -- <out dir> [pixels per picture pixel] [SET or SET_NN ...] [--stock-hull] [stamp=TEXT]

Writes detailed Triton hull fittings by default; --stock-hull keeps the legacy hull. Writes <out>/models/SET_NN.glb and <out>/renders/SET_NN.png; when all are done, <out>/models/stamp.txt holds TEXT.
"""
import bpy, importlib.util, os, sys, shutil, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kit

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = ARGS[0] if ARGS else os.path.join(HERE, "out")
SCALE = int(ARGS[1]) if len(ARGS) > 1 and ARGS[1].isdigit() else 8
STAMP = next((a[6:] for a in ARGS if a.startswith("stamp=")), "")
STOCK_HULL = "--stock-hull" in ARGS
ONLY = [a for a in ARGS[2:] if not a.startswith("stamp=") and a != "--stock-hull"]


def parts():
    found = []
    root = os.path.join(HERE, "models")
    for set_name in sorted(os.listdir(root)):
        d = os.path.join(root, set_name)
        if not os.path.isdir(d):
            continue
        for f in sorted(os.listdir(d)):
            if f.endswith(".py") and f[:2].isdigit():
                name = "%s_%02d" % (set_name, int(f[:2]))
                if not ONLY or set_name in ONLY or name in ONLY:
                    found.append((name, os.path.join(d, f)))
    return found


def main():
    os.makedirs(os.path.join(OUT, "models"), exist_ok=True)
    os.makedirs(os.path.join(OUT, "renders"), exist_ok=True)
    for name, path in parts():
        spec = importlib.util.spec_from_file_location(name, path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        kit.new_scene(SCALE)
        k = kit.Kit()
        mod.build(k)
        kit.render(os.path.join(OUT, "renders", name + ".png"))
        kit.export_glb(os.path.join(OUT, "models", name + ".glb"), k.parts)
        print("built", name)
    # Apply the low-profile fittings after the stock tiles have been exported.
    # The detail pass reads stock GLBs and writes separate replacements, so use
    # a temporary output directory and copy only completed variants back.
    selected = set(name for name, _ in parts())
    hull_tiles = {"TRITON_02", "TRITON_15"} & selected
    if hull_tiles and not STOCK_HULL:
        import triton_detail
        with tempfile.TemporaryDirectory(prefix="triton-hull-") as temporary:
            triton_detail.run([os.path.join(OUT, "models"), temporary], tuple(sorted(hull_tiles)))
            for name in sorted(hull_tiles):
                shutil.copy2(os.path.join(temporary, name + ".glb"),
                             os.path.join(OUT, "models", name + ".glb"))
                print("installed detailed", name)
    if STAMP:
        with open(os.path.join(OUT, "models", "stamp.txt"), "w") as f:
            f.write(STAMP)


main()
