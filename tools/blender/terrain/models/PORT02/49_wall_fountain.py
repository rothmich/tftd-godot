"""A drinking fountain against the north wall: a pale cyan housing on a stem, a bowl on its west side lower than it,
a gold tap on its east face, a plate fixing it to the wall."""
import importlib.util, os

_HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("port_shared", os.path.join(_HERE, "..", "..", "shared", "port.py"))
port = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(port)


def build(k):
    port.materials(k)
    k.block(0.46, 0.004, 0.44, 0.84, 0.04, 0.96, "office", 0.01, "plate")
    k.block(0.48, 0.05, 0.5, 0.84, 0.44, 0.9, "office_light", 0.03, "housing")
    k.block(0.1, 0.07, 0.62, 0.5, 0.46, 0.76, "office_light", 0.03, "bowl")
    k.block(0.15, 0.12, 0.7, 0.45, 0.41, 0.764, "steel_pale", 0.015, "basin")
    k.column(0.6, 0.3, 0.055, 0.0, 0.52, "office_light", 24, 0.01, "stem")
    k.column(0.6, 0.3, 0.1, 0.0, 0.03, "office", 24, 0.008, "foot")
    # the tap on the east face: a boss, a spout over the bowl, a cross handle
    k.bar((0.83, 0.25, 0.74), (0.9, 0.25, 0.74), 0.03, "yellow", 12, "boss")
    k.bar((0.9, 0.18, 0.74), (0.9, 0.32, 0.74), 0.014, "yellow_bright", 8, "handle")
    k.bar((0.9, 0.25, 0.66), (0.9, 0.25, 0.82), 0.014, "yellow_bright", 8, "handle")
    k.bar((0.5, 0.25, 0.86), (0.38, 0.25, 0.8), 0.016, "yellow", 8, "spout")
