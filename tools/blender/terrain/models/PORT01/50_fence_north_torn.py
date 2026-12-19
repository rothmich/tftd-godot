"""The north fence (PORT01_46) torn: its posts standing, the mesh ripped away above a ragged line."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location("port_shared", os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "..", "shared", "port.py"))
port = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(port)
_spec = importlib.util.spec_from_file_location("port_b3_p1", os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "_batch3.py"))
b3 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(b3)


def build(k):
    b3.materials(k)
    port.fence(k, "north", u1=0.97, mesh_mat="fence_mesh", post_mat="steel_mid", top=b3.torn_top(50), pitch=0.125)
