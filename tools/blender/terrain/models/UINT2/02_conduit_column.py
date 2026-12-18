"""An alien sub's conduit column: a teal drum on a base ringed with orange lamps, a band of yellow-green lights round
its waist, and above it a cage of bronze ribs climbing the drum and arching over its dome to a bronze hub on top; two
thick gold pipes run up its flanks."""
import math


def _ring_point(c, r, a, u):
    return (c + r * math.cos(math.radians(a)), c + r * math.sin(math.radians(a)), u)


def build(k):
    k.material("teal", (44, 216, 184), 0.35, 0.3)
    k.material("teal_light", (70, 250, 190), 0.3, 0.25)
    k.material("teal_dark", (16, 130, 148), 0.5, 0.38)
    k.material("sub_blue", (4, 64, 142), 0.5, 0.35)
    k.material("bronze", (134, 86, 44), 0.7, 0.4)
    k.material("gold", (214, 140, 20), 0.8, 0.3)
    k.material("lamp_orange", (240, 92, 8), 0.1, 0.4, 1.0)
    k.material("lamp_green", (200, 240, 60), 0.1, 0.4, 1.2)
    c = 0.5
    k.turned(c, c, [(0.0, 0.42), (0.28, 0.42), (0.30, 0.41), (0.30, 0.0)], "teal_dark", 48, name="base")
    for u in (0.07, 0.17): # the base's lamps
        for i in range(16):
            a = i * 22.5 + (11.25 if u > 0.1 else 0)
            k.ball(*_ring_point(c, 0.415, a, u), 0.022, "lamp_orange", name="lamp")
    k.turned(c, c, [(0.0, 0.43), (0.025, 0.43), (0.03, 0.0)], "sub_blue", 48, name="foot")
    k.turned(c, c, [(0.29, 0.425), (0.37, 0.425), (0.37, 0.0)], "teal_light", 48, name="waist")
    for i in range(12): # the waist lights, between the ribs
        k.ball(*_ring_point(c, 0.425, i * 30 + 60, 0.33), 0.026, "lamp_green", 0.9, name="light")
    k.turned(c, c, [(0.36, 0.39), (0.86, 0.39), (0.91, 0.37), (0.94, 0.32), (0.95, 0.2), (0.955, 0.0)], "teal", 48,
             name="drum")
    for i in range(12): # the ribs, up the drum and over the dome
        a = i * 30 + 45
        if a % 180 == 135:
            continue
        pts = [_ring_point(c, 0.405, a, 0.37), _ring_point(c, 0.405, a, 0.86), _ring_point(c, 0.385, a, 0.93),
               _ring_point(c, 0.3, a, 0.965), _ring_point(c, 0.17, a, 0.97)]
        k.pipe(pts, 0.016, "bronze", name="rib")
    for a in (135, -45): # the gold pipes
        k.bar(_ring_point(c, 0.44, a, 0.30), _ring_point(c, 0.44, a, 0.90), 0.028, "gold", name="pipe")
        k.pipe([_ring_point(c, 0.44, a, 0.86), _ring_point(c, 0.405, a, 0.88)], 0.02, "gold", name="pipe_stay")
        k.pipe([_ring_point(c, 0.44, a, 0.55), _ring_point(c, 0.395, a, 0.55)], 0.02, "gold", name="pipe_stay")
        k.ball(*_ring_point(c, 0.44, a, 0.90), 0.03, "gold", 0.7, name="pipe_cap")
        k.turned(*_ring_point(c, 0.44, a, 0.0)[:2], [(0.26, 0.04), (0.31, 0.04), (0.31, 0.0)], "gold", 16, name="collar")
    k.turned(c, c, [(0.95, 0.19), (0.97, 0.19), (0.99, 0.15), (1.0, 0.0)], "bronze", 32, name="hub")
    k.turned(c, c, [(0.99, 0.08), (1.02, 0.07), (1.03, 0.0)], "lamp_orange", 24, name="hub_light")
