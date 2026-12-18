"""GC-AP Bolts: five fat gas-cannon bolts standing side by side across the top of the frame. Each has a pointed pale
cyan glass head with a darker penetrator core showing through it, seated in a steel collar; below, its body in the
charge's colour (green for AP), its light side and shaded side, with two pressed grooves, and a cyan base ring with a
steel primer cap at its foot. Across their middles runs an olive webbing strap with a bright yellow top edge, stitched,
with a loop round each bolt; at its left it ends in a bent yellow metal clip with two screws; on it a navy tag over the
third bolt and a patch of the charge's colour with stencil marks over the fourth. bolts() is shared by the HE and
Phosphor bolts."""

CHARGE = (120, 210, 50)


def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c)


def bolts(k, charge, patch=None):
    head = k.material("bolt_head", (150, 232, 255), 0.05, 0.08, 0.32)
    b = head.node_tree.nodes["Principled BSDF"]
    b.inputs["Transmission Weight"].default_value = 0.7
    b.inputs["IOR"].default_value = 1.3
    core = k.material("bolt_core", (40, 130, 200), 0.4, 0.2)
    charge_m = k.material("bolt_charge", charge, 0.15, 0.3, 0.1)
    charge_d = k.material("bolt_charge_dark", shade(charge, 0.6), 0.2, 0.35)
    patch_m = k.material("strap_patch", patch or charge, 0.1, 0.4, 0.1)
    olive = k.material("strap_olive", (150, 146, 96), 0.1, 0.7)
    yellow = k.material("strap_yellow", (255, 228, 40), 0.3, 0.3, 0.2)
    clipm = k.material("clip_yellow", (255, 222, 40), 0.6, 0.25)
    thread = k.material("strap_thread", shade((150, 146, 96), 0.55), 0.0, 0.8)
    olive_d = k.material("strap_olive_dark", shade((150, 146, 96), 0.75), 0.1, 0.7)
    SQ = 0.85
    for cx in (5, 10, 15, 20, 25):
        # the glass head with its core
        k.lathe([(0.8, 0.0), (0.95, 0.45), (1.6, 0.95), (2.6, 1.45), (3.8, 1.8), (5.0, 1.95), (6.6, 1.95)], cx, head, z=0, squash=SQ,
                name="head")
        k.lathe([(1.4, 0.0), (2.4, 0.35), (4.0, 0.75), (6.4, 0.8)], cx, core, z=0, squash=SQ, name="core")
        k.lathe([(5.9, 2.0), (6.0, 2.15), (7.2, 2.15), (7.3, 2.0)], cx, "steel", z=0, squash=SQ, name="collar")
        # the body
        k.lathe([(7.0, 1.95), (13.6, 1.95)], cx, charge_m, z=0, squash=SQ, name="body")
        for y in (11.2, 12.6):
            k.torus(cx, y, 1.97, 0.09, charge_d, axis="y", squash=SQ, verts=24, tube_verts=6, name="groove")
        # the base
        k.lathe([(13.5, 2.05), (13.7, 2.15), (14.7, 2.15), (15.0, 1.9), (15.3, 1.3)], cx, "aqua", z=0, squash=SQ,
                name="base")
        k.cyl(cx - 0.6, 15.1, cx + 0.6, 15.5, "steel", axis="y", depth=1.2, verts=16, bevel=0.05, name="primer")

    # the strap
    k.box(2.4, 8.0, 28.4, 10.4, 4.6, olive, 0.5, name="strap")
    k.box(2.4, 7.0, 28.4, 8.2, 4.8, yellow, 0.35, name="strap_top")
    for x in [3.2 + 0.9 * i for i in range(28)]:
        k.box(x, 8.5, x + 0.45, 8.65, 0.1, thread, 0.0, z=2.33, name="stitch")
        k.box(x, 9.9, x + 0.45, 10.05, 0.1, thread, 0.0, z=2.33, name="stitch")
    for cx in (5, 10, 15, 20, 25): # the loops: the strap bulges round each bolt
        k.box(cx - 2.1, 8.2, cx - 1.7, 10.4, 4.9, olive_d, 0.15, name="loop_edge")
    k.box(13.0, 8.3, 17.0, 10.3, 0.4, "navy", 0.15, z=2.4, name="tag")
    k.screw(13.6, 9.3, 2.5, 0.25, "steel")
    k.box(17.4, 7.2, 22.4, 10.3, 0.5, patch_m, 0.15, z=2.45, name="patch")
    for y in (8.3, 9.2):
        k.box(18.2, y, 21.6, y + 0.3, 0.1, "black", 0.0, z=2.72, name="stencil")
    # the clip at its left
    k.shape([(0.8, 6.0), (3.6, 6.0), (3.6, 7.4), (2.4, 7.4), (2.4, 13.6), (3.6, 13.6), (3.6, 14.8), (0.8, 14.8)],
            4.2, clipm, 0.35, name="clip")
    k.screw(1.6, 8.6, 2.1, 0.3, "steel")
    k.screw(1.6, 12.2, 2.1, 0.3, "steel")
    k.box(1.0, 9.6, 1.4, 11.2, 0.3, "gold_dark", 0.05, z=2.15, name="clip_slot")


def build(k):
    bolts(k, CHARGE, (150, 210, 70))
