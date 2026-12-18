"""GC-Phosphor Bolts: five fat bolts standing side by side across the top of the frame, pointed pale cyan glass heads
up, held by a yellow-topped olive strap across their middles that bends down at the left into a yellow clip; below
the strap each bolt's body shows its charge, orange for phosphor, and ends in a cyan base ring. The strap carries a patch of
the charge's colour over the fourth bolt."""

CHARGE = (240, 150, 20)


def bolts(k, charge, patch=None):
    head = k.material("bolt_head", (140, 222, 248), 0.1, 0.18)
    charge_m = k.material("bolt_charge", charge, 0.2, 0.35)
    patch_m = k.material("strap_patch", patch or charge, 0.3, 0.35)
    olive = k.material("strap_olive", (140, 140, 100), 0.6, 0.4)
    for cx in (5, 10, 15, 20, 25):
        k.lathe([(0.9, 0.0), (1.05, 0.8), (1.6, 1.5), (2.8, 1.9), (7.4, 1.95)], cx, head, z=0, squash=0.85, name="head")
        k.lathe([(7.0, 1.95), (13.8, 1.95)], cx, charge_m, z=0, squash=0.85, name="body")
        k.lathe([(13.6, 2.05), (14.0, 2.1), (15.0, 1.9), (15.3, 1.3)], cx, "aqua", z=0, squash=0.85, name="base")
        k.box(cx - 1.0, 2.6, cx - 0.4, 6.0, 0.3, "aqua_light", 0.1, z=1.55, name="glint")
    k.box(2.4, 8.0, 28.4, 10.4, 3.8, olive, 0.5, name="strap")
    k.box(2.4, 7.0, 28.4, 8.2, 4.0, "glow_yellow", 0.3, name="strap_top")
    k.box(13.0, 8.2, 17.0, 10.4, 3.9, "navy", 0.2, name="strap_dark")
    k.box(17.4, 7.0, 22.4, 10.4, 4.1, patch_m, 0.3, name="patch")
    k.shape([(0.8, 6.0), (3.6, 6.0), (3.6, 7.4), (2.4, 7.4), (2.4, 13.6), (3.6, 13.6), (3.6, 14.8), (0.8, 14.8)],
            3.6, "glow_yellow", 0.4, name="clip")
    k.box(1.0, 6.4, 1.8, 13.6, 0.4, "white", 0.1, z=1.85, name="clip_shine")


def build(k):
    bolts(k, CHARGE, (240, 160, 20))
