"""Heavy Gauss Clip: a broad pale blue-grey magazine with a raised feed block on top, standing on a wide foot plate.
Three framed windows down its face, the middle one the tallest (four glowing orange cells) and one either side
(three each), every cell held by a steel contact on a dark back. Steel feed lips and a glowing top round on the feed
block, a chrome corner cap, a darker lower sleeve with a seam, grip serrations on its right side, and a foot plate
with a chrome corner cap, screws and a rubber pad."""


# --- helpers of this file ----------------------------------------------------------------------------------------
def recess(k, target, x0, y0, x1, y1, zf, deep):
    """Cuts a pocket deep into target's face at zf (a real hole, its walls catch the shadow)."""
    c = k.box(x0, y0, x1, y1, deep * 2, "black", 0.0, z=zf, name="cutter")
    k.parts.remove(c)
    c.hide_render = True
    c.display_type = "WIRE"
    m = target.modifiers.new("cut", "BOOLEAN")
    m.operation, m.object, m.solver = "DIFFERENCE", c, "EXACT"
    return c


def materials(k):
    k.material("clip_steel", (176, 204, 220), 0.45, 0.32)
    k.material("clip_low", (106, 148, 176), 0.45, 0.36)
    k.material("clip_dark", (70, 46, 36), 0.2, 0.55)
    k.material("clip_trim", (206, 216, 224), 0.85, 0.25)
    k.material("cell", (255, 84, 0), 0.0, 0.3, 1.1)
    k.material("rubber", (30, 34, 44), 0.0, 0.7)


def column(k, body, x0, x1, y0, y1, n, zf, name="col"):
    """A window cut into body's face at zf, n glowing cells stacked in it on a dark back, each held by a steel
    contact, a bright frame round the window."""
    for b in (body if isinstance(body, (list, tuple)) else (body,)):
        recess(k, b, x0, y0, x1, y1, zf, 0.9)
    k.box(x0, y0, x1, y1, 0.2, "clip_dark", 0.0, z=zf - 0.6, name=name + "_back")
    pitch = (y1 - y0) / n
    for i in range(n):
        ya, yb = y0 + i * pitch + pitch * 0.45, y0 + (i + 1) * pitch - 0.06
        k.cyl(x0 + 0.1, ya, x1 - 0.1, yb, "cell", axis="x", depth=0.7, z=zf - 0.32, verts=16, bevel=0.06, name=name + "_cell")
        k.box(x0 + 0.25, ya - 0.22, x1 - 0.25, ya - 0.02, 0.5, "clip_trim", 0.0, z=zf - 0.4, name=name + "_contact")
    t = 0.16
    for a, b, c, d in ((x0 - t, y0 - t, x1 + t, y0), (x0 - t, y1, x1 + t, y1 + t), (x0 - t, y0, x0, y1), (x1, y0, x1 + t, y1)):
        k.box(a, b, c, d, 0.16, "clip_trim", 0.0, z=zf + 0.06, name=name + "_frame")


def ribs(k, x, y0, y1, n, d, name="rib"):
    """Grip serrations standing out of the right side at x, across the depth d."""
    step = (y1 - y0) / n
    for i in range(n):
        y = y0 + i * step
        k.box(x - 0.1, y, x + 0.14, y + step * 0.4, d - 0.8, "clip_trim", 0.04, name=name)
def build(k):
    materials(k)
    d = 4.0
    f = d / 2
    top = k.box(5.0, 2.8, 11.0, 5.6, d - 0.6, "clip_steel", 0.45, name="top")
    body = k.box(3.0, 5.0, 13.0, 13.0, d, "clip_steel", 0.55, name="body")
    sleeve = k.box(2.9, 10.4, 13.1, 13.0, d + 0.2, "clip_low", 0.4, name="sleeve")
    k.groove(2.9, 10.35, 13.1, 10.5, (d + 0.2) / 2, "clip_dark", name="seam")
    column(k, (top, body, sleeve), 7.2, 9.0, 4.4, 12.2, 4, f, name="mid")
    for x in (3.9, 10.9):
        column(k, (body, sleeve), x, x + 1.2, 6.4, 12.2, 3, f, name="side")
    # the feed block's top
    k.box(5.2, 2.2, 6.8, 3.0, d - 1.0, "clip_trim", 0.2, name="lip")
    k.box(9.2, 2.2, 10.8, 3.0, d - 1.0, "clip_trim", 0.2, name="lip")
    k.box(6.8, 2.5, 9.2, 2.9, d - 1.4, "clip_dark", 0.1, name="feed")
    k.cyl(7.0, 2.3, 9.0, 2.75, "cell", axis="x", depth=1.2, verts=12, bevel=0.05, name="top_cell")
    k.box(4.9, 2.7, 6.1, 4.2, d - 0.5, "clip_trim", 0.3, name="cap")
    for x in (5.8, 10.2):
        k.screw(x, 5.9, f, 0.26, "clip_trim")
    ribs(k, 13.0, 5.8, 10.0, 5, d)
    # the foot plate
    k.box(2.0, 12.0, 14.0, 14.0, d + 0.6, "clip_steel", 0.4, name="foot")
    k.box(1.9, 11.9, 3.0, 13.0, d + 0.7, "clip_trim", 0.25, name="foot_cap")
    for x in (4.4, 12.6):
        k.screw(x, 13.3, (d + 0.6) / 2, 0.28, "clip_trim")
    k.box(2.4, 13.9, 13.6, 14.4, d, "rubber", 0.15, name="pad")
