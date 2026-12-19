"""A rusty oil drum as 93, splashed with something green: runs of it down its side from the lid and a pool at its foot."""
import importlib.util, os

_HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("port_shared", os.path.join(_HERE, "..", "..", "shared", "port.py"))
port = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(port)
_spec = importlib.util.spec_from_file_location("port_b4", os.path.join(_HERE, "..", "PORT01", "_batch4.py"))
b4 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(b4)
import random


def run(k, rnd, a, u_top, u_bot, w, mats):
    """A run of the green stuff down the drum's side from u_top: a drip that narrows and wanders a little as it
    falls, laid on the drum in short strips, a blob where it stops."""
    n = max(2, int((u_top - u_bot) / 0.045))
    for j in range(n):
        u1 = u_top - (u_top - u_bot) * j / n
        u0 = u_top - (u_top - u_bot) * (j + 1) / n - 0.006
        ww = w * (1.0 - 0.45 * j / n) * rnd.uniform(0.85, 1.15)
        b4.patch(k, 0.42, 0.42, 0.4, a, u0, u1, ww, mats[0] if rnd.random() < 0.75 else mats[1], 0.010, "splash")
        a += rnd.uniform(-2.5, 2.5)
    b4.patch(k, 0.42, 0.42, 0.4, a, u_bot - 0.03, u_bot + 0.01, w * 0.9, mats[1], 0.013, "splash")


def build(k):
    port.materials(k)
    k.material("slime", (167, 223, 75), 0.0, 0.45)     # the bright green of the splashes
    k.material("slime_dark", (71, 95, 27), 0.0, 0.6)   # where it has dried dark
    b4.rusty_drum(k, port, 0.42, 0.42, 0.39, 0.6, seed=94)
    rnd = random.Random(94)
    # runs down from the lid's rim, on the side seen (south-west round to east): yellow-green, bright where fresh
    for a, top, bot, w, mats in ((118, 0.6, 0.12, 0.05, ("yellow_dirty", "slime")),
                                 (100, 0.55, 0.3, 0.035, ("slime", "slime_dark")),
                                 (84, 0.6, 0.02, 0.06, ("yellow_dirty", "slime_dark")),
                                 (62, 0.5, 0.2, 0.04, ("slime", "yellow_dirty")),
                                 (40, 0.6, 0.36, 0.045, ("yellow_dirty", "slime")),
                                 (12, 0.45, 0.18, 0.035, ("slime_dark", "yellow_dirty")),
                                 (-18, 0.6, 0.4, 0.04, ("yellow_dirty", "slime_dark"))):
        run(k, rnd, a, top, bot, w, mats)
    # a few spots on the lid's rim and splashed on the ground at its foot
    for a in (70, 95, 120, 20):
        b4.patch(k, 0.42, 0.42, 0.4, a, 0.56, 0.605, 0.05, "slime", 0.012, "splash")
    for e, s, r, m in ((0.62, 0.84, 0.05, "yellow_dirty"), (0.47, 0.87, 0.04, "slime"), (0.75, 0.74, 0.035, "slime_dark"),
                       (0.3, 0.84, 0.03, "yellow_dirty")):
        k.column(e, s, r, 0.0, 0.006, m, 12, 0.0, "pool")
