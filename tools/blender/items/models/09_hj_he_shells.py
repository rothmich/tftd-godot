"""HJ-HE Shells: the HJ-AP Shells' clip (see 08_hj_ap_shells.py: a steel-blue sheet-metal clip lying across the top of
the frame, a rounded end cap with ribbed grip and cyan release button at its left, a framed window along its right two
thirds), the row of shells in its window a round-bodied cartridge each with a crimp band and a pointed nose poking out
of the top edge. HE shells are red, bright and dark in turn, the bright ones with pale noses."""

import importlib.util, os

SHELL = ((230, 30, 24), (120, 10, 14))


def build(k):
    spec = importlib.util.spec_from_file_location("hj_clip", os.path.join(os.path.dirname(__file__), "08_hj_ap_shells.py"))
    base = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(base)
    base.clip(k, SHELL)
