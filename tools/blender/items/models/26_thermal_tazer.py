"""Thermal Tazer: an upright yellow stun rod with a red point, a glowing red-orange bulb a third of the way down, three
dark red grip rings round its middle, and a blue-grey handle with a black collar and a yellow butt cap at its foot."""


def build(k):
    k.material("yellow", (250, 225, 40), 0.3, 0.3, 0.1)
    k.material("lavender", (150, 150, 200), 0.3, 0.4)
    cx = 9.2
    k.lathe([(0.8, 0.0), (1.4, 0.9), (3.0, 1.3), (3.4, 1.3)], cx, "red", name="point")
    k.lathe([(3.2, 1.5), (14.5, 1.9), (17.0, 2.0)], cx, "yellow", name="shaft")
    k.lathe([(15.6, 2.0), (16.6, 3.6), (18.4, 4.6), (21.0, 4.6), (23.0, 3.6), (24.2, 2.0)], cx, "red", name="bulb")
    k.sphere(cx - 2.2, 19.6, 1.9, "glow_orange", z=2.4, name="bulb_glow")
    k.sphere(cx - 2.6, 20.2, 0.8, "glow_yellow", z=3.6, name="bulb_hot")
    k.lathe([(23.0, 2.0), (24.5, 2.2), (36.5, 2.2), (37.4, 2.0)], cx, "yellow", name="grip")
    for y in (28.0, 30.2, 32.4):
        k.lathe([(y, 2.2), (y + 0.3, 4.0), (y + 1.1, 4.0), (y + 1.4, 2.2)], cx, "red", name="ring")
    k.lathe([(37.2, 2.3), (38.6, 2.3)], cx, "black", name="collar")
    k.lathe([(38.5, 2.0), (45.0, 2.0)], cx, "lavender", name="handle")
    k.lathe([(44.8, 2.1), (46.0, 2.0), (46.6, 1.2)], cx, "gold", name="cap")
