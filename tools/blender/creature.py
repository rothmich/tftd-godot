# blender -b human_base_meshes_bundle.blend --factory-startup --python creature.py -- <name> <out dir> [near|far|draft ...]
#
# Runs creatures/<name>.py, whose build(cell) returns (pieces, meta), and writes <out dir>/<name>_near.bin and _far.bin.
# draft: one coarse near file without the far one, for a quick look.
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import creature_lib as L

args = sys.argv[sys.argv.index("--") + 1:]
name, out, what = args[0], args[1], args[2:] or ["near", "far"]
src = os.path.join(L.HERE, "creatures", name + ".py")
mod = {"__file__": src, "__name__": "creature_" + name}
exec(compile(open(src, encoding="utf8").read(), src, "exec"), mod)
cell = mod.get("CELL", 0.008)
for w in what:
    t = time.time()
    pieces, meta = mod["build"]({"near": cell, "far": cell * mod.get("FAR", 3.0), "draft": cell * 1.5}[w])
    L.save(os.path.join(out, "%s_%s.bin" % (name, "far" if w == "far" else "near")), pieces, meta)
    if w == "draft" and os.path.exists(os.path.join(out, name + "_far.bin")):
        os.remove(os.path.join(out, name + "_far.bin"))  # it belongs to an older shape
    print("DONE %s %s in %.0f s" % (name, w, time.time() - t))
