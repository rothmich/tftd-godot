"""The box of rubbish smashed (PORT02_53 destroyed): its planks broken and scattered, the rubbish spilled low
across the floor."""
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
    b6.plank(k, (0.2, 0.62, 0.0), (0.6, 0.82, 0.03), 0.11, 0.025, "wood_light")
    b6.plank(k, (0.62, 0.25, 0.0), (0.88, 0.6, 0.05), 0.1, 0.025, "wood_grey")
    b6.plank(k, (0.45, 0.4, 0.02), (0.7, 0.45, 0.0), 0.09, 0.022, "wood_light")
    b6.rubbish(k, 0.15, 0.3, 0.9, 0.9, 0.0, 0.24, 40, 54,
               ("office_light", "trim", "navy", "sheet_dark", "scrap_paper", "trim_light", "rust_orange", "black"))
    port.chunk(k, 0.52, 0.58, 0.1, 0.05, "scrap_paper", 541, 0.5, "scrap")
