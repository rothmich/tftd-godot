"""The Triton's crew seat turned the other way: as 39, its round padded back (violet here) to the west, the shell on a single post with a footrest bar across it, the post standing on a small round base
bolted to the deck."""
import math, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from _inside import materials, merge

E, S = 0.70, 0.62 # the post


def build(k):
    materials(k)
    k.paint("cushion", "seagreen", 4, walk=1.5, foot=0.5) # the seats' sea-green
    k.paint("cushion_hi", "mauve", 6.5, walk=1.5, foot=0.5) # this one's back is violet
    k.paint("shell", "mauve", 9, walk=1, foot=0.5)
    k.paint("chrome", "ice", 6, walk=1.5, foot=0)
    # the base and post
    k.turned(E, S, [(0.0, 0.07), (0.015, 0.07), (0.025, 0.05), (0.03, 0.0)], "navy", name="base")
    k.column(E, S, 0.018, 0.0, 0.26, "chrome", 16, 0.0, "post")
    k.bar((E - 0.16, S + 0.16, 0.12), (E + 0.16, S - 0.16, 0.12), 0.018, "chrome", name="footrest")
    for d in (-1, 1):
        k.ball(E + d * 0.16, S - d * 0.16, 0.12, 0.022, "navy", 1.0, "footrest_end")
    # the shell and the cushion
    k.turned(E, S, [(0.24, 0.0), (0.24, 0.08), (0.255, 0.25), (0.285, 0.29), (0.30, 0.295), (0.30, 0.0)],
             "shell", 32, "shell")
    k.turned(E, S, [(0.295, 0.0), (0.295, 0.275), (0.315, 0.27), (0.33, 0.22), (0.345, 0.0)],
             "cushion", 32, "cushion")
    for a in range(0, 360, 60): # buttoned
        r = 0.09
        k.ball(E + r * math.cos(math.radians(a)), S + r * math.sin(math.radians(a)), 0.333, 0.008, "shell", 0.6,
               "button")
    # the back: a round pad standing on struts behind the seat, tipped back a little
    bs = S - 0.15
    for d in (-0.07, 0.07):
        k.bar((E + d, S - 0.1, 0.29), (E + 0.05 + d, bs - 0.01, 0.48), 0.011, "shell", name="strut")
    back = k.turned(E, 0.0, [(0.0, 0.0), (0.0, 0.23), (0.02, 0.245), (0.045, 0.235), (0.05, 0.0)], "shell", 32, "back")
    pad = k.turned(E, 0.0, [(0.045, 0.0), (0.045, 0.22), (0.065, 0.21), (0.075, 0.0)], "cushion_hi", 32, "pad")
    from mathutils import Matrix
    import math as m
    c = k.to3(E, 0.0, 0.0)
    for ob in (back, pad):
        # stand the disc up facing south (+s), its middle at (E, bs, 0.64), tipped back 12 degrees
        ob.matrix_world = Matrix.Translation(k.to3(E + 0.05, bs, 0.60)) @ Matrix.Rotation(m.radians(58), 4, "X") @ \
            Matrix.Translation(-c)
    from mathutils import Vector
    for ob in list(k.parts): # its back to the west, not the north
        k.spin(ob, 90, E, S)
        if ob.name.startswith(("back", "pad", "strut")): # and set off to the west, as the picture has it
            ob.matrix_world.translation += k.to3(-0.13, 0.05, -0.07)
    merge(k)
