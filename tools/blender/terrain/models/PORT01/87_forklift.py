"""The blue forklift's mast and forks: two tall channel uprights joined at their heads, the pale cyan fork carriage
low on them with its ram, and the two forks reaching out south along the ground."""
import importlib.util, os

_HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("port_shared", os.path.join(_HERE, "..", "..", "shared", "port.py"))
port = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(port)
_spec = importlib.util.spec_from_file_location("port_b4", os.path.join(_HERE, "..", "PORT01", "_batch4.py"))
b4 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(b4)


def mast(k, e, s, u1):
    k.block(e - 0.035, s - 0.03, 0.0, e + 0.035, s + 0.03, u1, "navy", 0.006, "upright")
    k.block(e - 0.012, s + 0.03, 0.06, e + 0.012, s + 0.036, u1 - 0.06, "sheet", 0.0, "channel")


def build(k):
    port.materials(k)
    L, R = (0.3, 0.3), (0.8, 0.28)
    mast(k, L[0], L[1], 1.12)
    mast(k, R[0], R[1], 1.08)
    for u in (1.0,):
        k.bar((L[0] + 0.03, 0.29, u), (R[0] - 0.03, 0.29, u - 0.02), 0.022, "navy", 8, "head")
    # the fork carriage: a frame of pale bars standing just south of the mast
    sc = 0.36
    k.block(L[0] - 0.04, sc, 0.05, R[0] + 0.04, sc + 0.03, 0.09, "trim_light", 0.006, "carriage")
    k.block(L[0] - 0.04, sc, 0.3, R[0] + 0.04, sc + 0.03, 0.34, "trim_light", 0.006, "carriage")
    for e in (L[0] + 0.02, (L[0] + R[0]) / 2, R[0] - 0.02):
        k.block(e - 0.02, sc + 0.004, 0.09, e + 0.02, sc + 0.026, 0.3, "office_light", 0.004, "carriage_bar")
    # the lift ram between the uprights
    k.column(0.55, 0.3, 0.025, 0.0, 0.55, "steel_pale", 16, 0.004, "ram")
    k.block(0.5, 0.27, 0.36, 0.6, 0.34, 0.44, "yellow_dirty", 0.006, "ram_head")
    # the forks
    for e in (L[0], R[0]):
        k.block(e - 0.035, sc + 0.03, 0.0, e + 0.035, 0.99, 0.035, "trim_light", 0.006, "fork")
        k.block(e - 0.035, sc - 0.0, 0.035, e + 0.035, sc + 0.03, 0.3, "trim_light", 0.006, "fork_heel")
