"""Continuous spanwise sections for the two flying-wing combat subs. Metres, bow +Y."""
from math import sin, cos, pi, copysign


def power(t, exponent):
    return copysign(abs(t) ** exponent, t)


def shell(k, name, profile, width, exponent, top, bottom, rim, steps=80):
    # One continuous skin across the centreline. Keep fine inlaid strips at each lip.
    rings = []
    count = 64
    for i in range(-steps, steps + 1):
        t = sin(pi * .5 * i / steps)
        front, back, mid, depth = profile(abs(t))
        ring = []
        for j in range(count):
            a = 2 * pi * j / count
            y = (front + back + (front - back) * power(cos(a), exponent)) * .5
            ring.append((width * t, y, mid + depth * power(sin(a), exponent)))
        rings.append(ring)
    band = [rim if j in (0, 31, 32, 63) else top if j < 32 else bottom for j in range(count)]
    skin = k.loft(rings, top, ring_mats=band, cap_mat=rim, name=name, sharp=48)
    if name in ("Crescent", "Foil"):
        # The skin itself carries panels, so there is no second surface to flicker.
        mesh = skin.data
        slots = {}
        for finish in ("inlay", "well", "light", "panel"):
            slots[finish] = len(mesh.materials)
            mesh.materials.append(k.mat(finish))
        for face in mesh.polygons[:steps*2*count]:
            i, j = divmod(face.index, count)
            i = abs(i + .5 - steps) - .5
            j = min(j, 63-j)
            finish = None
            if name == "Crescent":
                if (i in (19, 45) and 12 <= j <= 30) or (19<i<45 and j==12):
                    finish = "inlay"
                if 20<=i<45 and 26<=j<=30:
                    finish = "panel"
                if 24<=i<=35 and 20<=j<=24:
                    finish = "panel" if i%2 else "well"
                if 52<=i<=63 and j in (4,5):
                    finish = "light" if j==4 else "well"
            else:
                if (i in (25, 44) and 9<=j<=30) or (25<i<44 and j in (9,26)):
                    finish = "inlay"
                if 25<i<44 and 26<j<=30:
                    finish = "panel"
                if 30<=i<=39 and 19<=j<=23:
                    finish = "well" if j%2 else "panel"
                if 49<=i<=59 and j==4:
                    finish = "light"
            if finish:
                face.material_index = slots[finish]


def rack(k, x, y, z, index):
    # Recessed socket and a narrow mounting shoe above the pod's origin.
    k.boxc(x, y, z + .24, .84, 1.65, .46, "edge", bevel=.14, segments=3)
    k.boxc(x, y, z + .05, .62, 1.28, .1, "well", bevel=.04, segments=2)
    k.marker(f"Hardpoint_{index}", (x, y, z))


def jets(k, x, y, z, size):
    for i, side in enumerate((1, -1), 1):
        with k.at(x * side, y, z):
            for w, h, dy, mat in [(1.12,.37,0,"edge"),(.99,.275,-.055,"well"),(.8,.095,-.11,"light")]:
                k.boxc(0, dy*size, 0, w*size, .36*size, h*size, mat, bevel=.044*size, segments=3)
            for dx in (-.25, 0, .25):
                k.boxc(dx*size, -.282*size, 0, .025*size, .045*size, .19*size, "edge")
        k.marker(f"Engine_{i}", (side*x, y-.3*size, z))
