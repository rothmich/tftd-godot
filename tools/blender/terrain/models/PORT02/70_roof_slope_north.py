"""A corrugated roof sloping up toward the north, a third of a level high at its north edge: ribs running up
the slope, the sheet closing its east end."""
import importlib.util, os

_HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("port_shared", os.path.join(_HERE, "..", "..", "shared", "port.py"))
port = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(port)
_spec = importlib.util.spec_from_file_location("port_b6", os.path.join(_HERE, "_batch6.py"))
b6 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(b6)


def build(k):
    port.materials(k)
    h = lambda e, s: 0.03 + 0.31 * (1.0 - s)
    b6.roof(k, h, "s", lit="trim_light", low="sheet_light")
    b6.gable(k, h, "e")
