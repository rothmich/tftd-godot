"""Detailed three-dimensional kelp and grass for coral terrain tiles.

The routines sweep closed, folded leaf profiles instead of flat ribbon strips.
Coordinates match build_coral.py's unit vegetation patches.
"""

from math import cos, pi, sin
import random


def blade(mesh, material, position, sections, broad):
    """Sweep a folded cross-section into a tapered, double-sided leaf."""
    profile = (
        [(-1.0, 0.0), (-0.35, 0.46), (0.0, 0.96), (0.35, 0.46),
         (1.0, 0.0), (0.32, -0.10), (0.0, 0.18), (-0.32, -0.10)]
        if broad else
        [(-1.0, 0.0), (0.0, 1.0), (1.0, 0.0), (0.0, -0.55)]
    )
    ring_size = len(profile)
    points = [position(j / sections, side, ridge)
              for j in range(sections) for side, ridge in profile]
    faces = []
    for j in range(1, sections):
        for k in range(ring_size):
            a = (j - 1) * ring_size + k
            b = (j - 1) * ring_size + (k + 1) % ring_size
            faces.append((a, b, b + ring_size, a + ring_size))
    points.append(position(1.0, 0.0, 0.0))
    base = (sections - 1) * ring_size
    tip = len(points) - 1
    for k in range(ring_size):
        faces.append((base + k, base + (k + 1) % ring_size, tip))
    faces.append(tuple(reversed(range(ring_size))))
    return mesh("Bull kelp" if broad else "Fine seagrass", points, faces, [material])


def kelp(mesh, material, angle, radius, height, width):
    def shape(t, side, ridge):
        phi = angle + 0.28 * t
        bend = radius + 0.22 * t * t + 0.014 * sin(3 * pi * t + angle) * t * (1 - t)
        half = width * (0.30 + 0.70 * sin(pi * t)) * (1 - t ** 5)
        w = half * side * (1 + 0.07 * sin(5 * pi * t + angle + side))
        rib = bend + ridge * (0.011 + 0.006 * sin(angle)) * (1 - 0.76 * t)
        z = height * t - 0.020 * (1 - t) * abs(side) + side * 0.008 * sin(3 * pi * t) * (1 - t)
        return rib * cos(phi) - w * sin(phi), rib * sin(phi) + w * cos(phi), z
    return blade(mesh, material, shape, 11, True)


def eelgrass(mesh, material, x, y, angle, radius, height):
    def shape(t, side, ridge):
        u = x + radius * cos(angle) * (0.32 + t * t) + 0.07 * t
        v = y + radius * sin(angle) * (0.32 + t * t)
        phi = angle + 0.39 * t + 0.095 * sin(5 * t)
        w = 0.013 * (1 - t * t) * side
        rib = 0.0021 * (1 - 0.66 * t) * ridge
        return (u - sin(phi) * w + cos(phi) * rib,
                v + cos(phi) * w + sin(phi) * rib, height * t - 0.032)
    return blade(mesh, material, shape, 8, False)


def garden(mesh, material, variant):
    """Add a deterministic, varied canopy to one WEEDS tile."""
    rng = random.Random(0xB37 + variant)
    # The outside blades spread over the tile without crossing its cell edge.
    for j in range(30):
        angle = j * 2.399963229728653
        radius = rng.uniform(0.51, 0.68)
        tall = rng.uniform(0.25, 0.53) if variant <= 2 else rng.uniform(0.25, 0.46)
        kelp(mesh, material, angle, radius, tall, rng.uniform(0.052, 0.105))
    # Fine, visibly separate leaves fill the understory and soften the cutout.
    for j in range(16):
        angle = j * 2.399963229728653 + 0.27
        radius = rng.uniform(0.10, 0.40)
        x = radius * cos(angle)
        y = radius * sin(angle)
        eelgrass(mesh, material, x, y, angle, rng.uniform(0.07, 0.16),
                 rng.uniform(0.11, 0.23))
