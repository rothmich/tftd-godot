# blender -b human_base_meshes_bundle.blend --factory-startup --python rude_hands.py -- <out dir> [tdxcom_0 tdxcom_1f ...]
#
# The rude hands of the aquanauts (a fist with the middle finger up, for the gesture at an alien), both sides, each suit
# with and without helmet: writes <out dir>/<name>_hand.bin (pieces rude_hand_r and rude_hand_l, near detail only; they
# are small). The name says the suit: tdxcom_<0 diving suit, 1 Plastic Aqua-Armour, 2 Ion Armour>[f woman][l no helmet].
# Without names it makes all twelve. See build_rude_hands() in creatures/aquanaut.py.
import os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import creature_lib as L

args = sys.argv[sys.argv.index("--") + 1:]
out, names = args[0], args[1:] or ["tdxcom_%s%s%s" % (a, f, l) for a in "012" for f in ("", "f") for l in ("", "l")]
src = os.path.join(L.HERE, "creatures", "aquanaut.py")
mod = {"__file__": src, "__name__": "creature_aquanaut"}
exec(compile(open(src, encoding="utf8").read(), src, "exec"), mod)
for name in names:
    m = re.fullmatch(r"tdxcom_([012])(f?)(l?)", name)
    if not m:
        sys.exit("not an aquanaut: " + name)
    t = time.time()
    pieces, meta = mod["build_rude_hands"](mod["CELL"], m.group(1), m.group(2) == "f", land=m.group(3) == "l")
    L.save(os.path.join(out, name + "_hand.bin"), pieces, meta)
    print("DONE %s in %.0f s" % (name, time.time() - t))
