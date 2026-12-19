"""The base's staff: a diver-technician in coveralls (Body, Head, Arm_L, Arm_R), 1.75 m, facing -y (Godot: +z)."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location(
    "base_kit_for_worker", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "kit_base.py"))
kb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(kb)


def build(k):
    kb.worker(k)
    k.cells = 0
    k.focus = (0.0, 0.0, 1.1)
    k.view = {"target": (0.0, 0.0, 0.9), "dist": 4.0, "elevation": 15.0, "azimuth": 25.0,
              "close": 2.6, "close_azimuth": 20.0, "close_elevation": 10.0}
