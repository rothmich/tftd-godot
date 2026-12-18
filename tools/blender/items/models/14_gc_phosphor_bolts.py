"""GC-Phosphor Bolts: the GC-AP Bolts' set (see 12_gc_ap_bolts.py: five fat bolts across the top of the frame, pointed
pale cyan glass heads with darker cores in steel collars, held by a stitched olive strap with a yellow top edge and a
bent yellow clip at its left, a navy tag and a charge-coloured patch on it), each bolt's grooved body below the strap
showing its charge, orange for phosphor, over a cyan base ring and steel primer."""

import importlib.util, os

CHARGE = (240, 150, 20)


def build(k):
    spec = importlib.util.spec_from_file_location("gc_bolts", os.path.join(os.path.dirname(__file__), "12_gc_ap_bolts.py"))
    base = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(base)
    base.bolts(k, CHARGE, (240, 160, 20))
