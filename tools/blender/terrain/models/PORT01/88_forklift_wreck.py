"""The blue forklift's mast and forks wrecked: one upright bent over in an arc to the west, the other twisted, the
carriage torn and the forks curled up off the ground."""
import importlib.util, os

_HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("port_shared", os.path.join(_HERE, "..", "..", "shared", "port.py"))
port = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(port)
_spec = importlib.util.spec_from_file_location("port_b4", os.path.join(_HERE, "..", "PORT01", "_batch4.py"))
b4 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(b4)


def build(k):
    port.materials(k)
    # the west upright, bent over toward the west
    k.pipe([(0.3, 0.3, 0.0), (0.3, 0.3, 0.45), (0.26, 0.38, 0.8), (0.14, 0.55, 0.92), (0.04, 0.78, 0.82),
            (0.0, 0.9, 0.62)], 0.032, "navy", "upright")
    k.pipe([(0.31, 0.33, 0.05), (0.31, 0.33, 0.45), (0.27, 0.4, 0.78)], 0.014, "sheet", "channel")
    # the east upright, twisted
    k.pipe([(0.8, 0.28, 0.0), (0.8, 0.28, 0.5), (0.74, 0.24, 0.85), (0.82, 0.2, 1.1)], 0.032, "navy", "upright")
    k.pipe([(0.83, 0.3, 0.05), (0.83, 0.3, 0.48), (0.77, 0.27, 0.8)], 0.014, "sheet", "channel")
    # what is left of the carriage, hanging
    k.pipe([(0.26, 0.38, 0.32), (0.45, 0.4, 0.22), (0.62, 0.36, 0.3), (0.84, 0.38, 0.26)], 0.018, "trim_light",
           "carriage")
    k.pipe([(0.3, 0.38, 0.05), (0.32, 0.4, 0.25)], 0.016, "office_light", "carriage_bar")
    # the forks, curled
    k.pipe([(0.3, 0.4, 0.04), (0.28, 0.62, 0.03), (0.22, 0.8, 0.1), (0.24, 0.86, 0.28), (0.3, 0.78, 0.34)], 0.022,
           "trim_light", "fork")
    k.pipe([(0.78, 0.4, 0.04), (0.8, 0.6, 0.03), (0.82, 0.76, 0.12), (0.72, 0.84, 0.22), (0.62, 0.76, 0.2)], 0.022,
           "trim_light", "fork")
    port.rubble(k, 0.35, 0.35, 0.75, 0.7, 0.06, ["navy", "trim_light", "steel_dark"], n=8, seed=88, size=(0.02, 0.04))
