"""Low quay steps rising to the west (the twin of PORT01_20), knocked about: nosings chipped, lumps fallen off."""
import importlib.util, os

_here = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("port_shared", os.path.join(_here, "..", "..", "shared", "port.py"))
port = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(port)
_spec = importlib.util.spec_from_file_location("port_batch1", os.path.join(_here, "_batch1.py"))
b1 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(b1)


def build(k):
    port.materials(k)
    b1.materials(k)
    b1.steps(k, port, 0.0, 0.125, 4, up="w", band_faces="s", seed=23, broken=True)
    # where the band was sheared off the south face, the rusted reinforcing bar laid bare along the break
    k.bar((0.45, 1.008, 0.2), (0.9, 1.008, 0.03), 0.009, "rust_orange", 8, "rebar")
