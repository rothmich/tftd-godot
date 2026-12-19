"""An open wooden box heaped with rubbish: plank sides, the south one ochre and the east one weathered, pink
shipping marks on them, wrappers, paper and cans piled above the rim, a stick poking out."""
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
    b6.extra_materials(k)
    b6.rubbish_box(k)
