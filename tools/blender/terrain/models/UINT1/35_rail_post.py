"""The corner post of the railing round the alien sub's stairwell, at a tile's north-west corner: a square teal
pillar, light green where the light falls on it, with a row of dark slots up each face, on a dark foot and under a
bevelled cap."""


def post(k, top=0.55):
    k.material("post", (35, 205, 179), 0.4, 0.35)
    k.material("post_light", (43, 223, 179), 0.4, 0.3)
    k.material("post_dark", (12, 110, 145), 0.45, 0.4)
    k.material("post_slot", (6, 75, 142), 0.35, 0.5)
    w = 0.19
    k.block(0.004, 0.004, 0.0, w - 0.004, w - 0.004, 0.04, "post_dark", 0.008, name="foot")
    k.block(0.006, 0.006, 0.04, w - 0.006, w - 0.006, top - 0.04, "post", 0.012, name="shaft")
    k.block(0.0, 0.0, top - 0.045, w, w, top, "post_light", 0.012, name="cap")
    k.block(0.04, 0.04, top, w - 0.04, w - 0.04, top + 0.012, "post_dark", 0.006, name="cap_top")
    for i, u in enumerate((0.12, 0.25, 0.38)): # slots up the east and south faces (and their backs)
        k.block(w - 0.014, 0.07, u, w - 0.002, 0.12, u + 0.07, "post_slot", 0.0, name="slot_e")
        k.block(0.07, w - 0.014, u, 0.12, w - 0.002, u + 0.07, "post_dark", 0.0, name="slot_s")
        k.block(0.002, 0.07, u, 0.014, 0.12, u + 0.07, "post_slot", 0.0, name="slot_w")
        k.block(0.07, 0.002, u, 0.12, 0.014, u + 0.07, "post_slot", 0.0, name="slot_n")


def build(k):
    post(k)
