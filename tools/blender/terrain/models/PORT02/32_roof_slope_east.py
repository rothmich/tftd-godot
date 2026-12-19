"""A corrugated roof sloping up toward the east, a third of a level high at its east edge: ribs running up the
slope, the sheet closing its south end, a dark fascia under its high edge. Stands from u = 0 (not lifted)."""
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
    h = lambda e, s: 0.03 + 0.27 * e
    b6.roof(k, h, "e", lit="trim_light", low="sheet_light")
    b6.gable(k, h, "s")
    k.block(0.972, 0.0, 0.2, 0.996, 1.0, 0.255, "sheet_dark", 0.004, "fascia")
