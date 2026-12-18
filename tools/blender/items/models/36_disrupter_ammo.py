"""Disrupter Ammo: three alien pulse charges racked one above another at the top left of the frame, in a red clip.
Each charge is a capsule lying across: a glowing cyan head on the left behind a glass nose cap with a white gleam,
a steel band, then a deep blue tail with two grooves, closed by a steel end cap with a contact pin. The red clip holds
them by four rounded red ribs between and around them, joined by a darker red back plate, with screws on the ribs."""
import math


def capsule(k, x0, x1, cy, r, mat, z, name, round_l=0.6, round_r=0.6, verts=32):
    """A cylinder lying across from x0 to x1, its ends rounded off (a lathe turned on its side)."""
    obj = k.lathe(_prof(x0, x1, r, round_l, round_r), 0.0, mat, verts, name=name)
    # the lathe runs down the picture's y about x = 0: lay it across, about (0, 0), then move it into place
    from mathutils import Matrix, Vector
    obj.data.transform(Matrix.Translation(Vector((0, -48.0, 0))))
    obj.data.transform(Matrix.Rotation(math.radians(90), 4, "Z"))
    obj.data.transform(Matrix.Translation(Vector((0, 48.0 - cy, z))))
    return obj


def _prof(x0, x1, r, el, er):
    prof = [(x0, 0.0)]
    if el > 0:
        for i in range(1, 5):
            a = math.pi / 2 * i / 4
            prof.append((x0 + el - el * math.cos(a), r - el + el * math.sin(a)))
    else:
        prof.append((x0, r))
    if er > 0:
        for i in range(0, 5):
            a = math.pi / 2 * i / 4
            prof.append((x1 - er + er * math.sin(a), r - er + er * math.cos(a)))
    else:
        prof.append((x1, r))
    prof.append((x1, 0.0))
    return prof


def build(k):
    k.material("charge_cyan", (40, 230, 255), 0.1, 0.25, 0.7)
    k.material("coil", (0, 150, 205), 0.5, 0.3, 0.3)
    k.material("charge_blue", (30, 70, 190), 0.4, 0.28)
    k.material("clip_red", (225, 30, 22), 0.3, 0.32)
    k.material("clip_dark", (120, 10, 10), 0.3, 0.45)
    k.material("nose_glass", (200, 250, 255), 0.0, 0.05, 0.6)
    # the clip's back plate
    k.box(4.4, 4.6, 11.0, 20.4, 1.2, "clip_dark", 0.3, z=-1.8, name="clip_back")
    for y in (4.9, 10.0, 15.1, 20.0):
        k.box(4.2, y - 0.85, 11.2, y + 0.85, 4.6, "clip_red", 0.5, z=0.0, name="clip_rib")
        k.groove(4.6, y + 0.5, 10.8, y + 0.65, 2.3, "clip_dark")
        k.screw(10.3, y - 0.1, 2.3, 0.24, "steel")
        k.screw(5.1, y - 0.1, 2.3, 0.24, "steel")
    for y in (7.3, 12.6, 17.6): # the three charges
        r = 1.8
        capsule(k, 2.0, 8.3, y, r, "charge_cyan", 0.4, "charge_head", 0.9, 0.0)
        capsule(k, 8.3, 13.1, y, r, "charge_blue", 0.4, "charge_tail", 0.0, 0.7)
        k.torus(8.3, y, r + 0.02, 0.28, "steel", axis="y", z=0.4, name="band")
        k.turn(k.parts[-1], 90, about=(8.3, y))
        for gx in (10.2, 11.4):
            k.torus(gx, y, r - 0.02, 0.1, "black", axis="y", z=0.4, name="groove", tube_verts=6)
            k.turn(k.parts[-1], 90, about=(gx, y))
        for gx in (4.6, 5.6, 6.6):
            k.torus(gx, y, r + 0.01, 0.12, "coil", axis="y", z=0.4, name="coil", tube_verts=6)
            k.turn(k.parts[-1], 90, about=(gx, y))
        capsule(k, 12.6, 13.6, y, 1.2, "steel", 0.4, "end_cap", 0.3, 0.3)
        capsule(k, 13.4, 13.9, y, 0.4, "steel_dark", 0.4, "pin", 0.1, 0.15)
        capsule(k, 1.7, 3.2, y, 1.4, "nose_glass", 0.4, "nose", 0.7, 0.0)
        k.sphere(3.8, y - 0.9, 0.45, "white", z=2.1, squash=0.5, name="gleam")
