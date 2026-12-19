"""A cyan office chair: a padded seat on a gas column, a curved back on its west side, five legs on castors."""
import importlib.util, os

_HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("port_shared", os.path.join(_HERE, "..", "..", "shared", "port.py"))
port = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(port)
_spec = importlib.util.spec_from_file_location("port_b6", os.path.join(_HERE, "_batch6.py"))
b6 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(b6)


import math


def build(k):
    port.materials(k)
    e, s = 0.6, 0.6
    for i in range(5):
        a = 2 * math.pi * i / 5 + 0.3
        x, y = e + 0.26 * math.cos(a), s + 0.26 * math.sin(a)
        k.bar((e, s, 0.06), (x, y, 0.04), 0.016, "office", 8, "leg")
        k.ball(x, y, 0.025, 0.022, "navy", 1.0, "castor")
    k.column(e, s, 0.03, 0.04, 0.34, "steel_dark", 16, 0.004, "column")
    k.block(e - 0.24, s - 0.26, 0.3, e + 0.26, s + 0.22, 0.4, "office", 0.035, "seat")
    # the back: a curved shell on a stalk from under the seat, on the chair's west side
    k.bar((e - 0.08, s, 0.31), (e - 0.27, s, 0.45), 0.016, "steel_dark", 8, "stalk")
    b6.shell(k, e, s, 0.24, 0.29, -2.65, -0.45, 0.37, 0.78)
