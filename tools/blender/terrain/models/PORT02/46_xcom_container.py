"""An X-COM supply container filling the tile: a pale cyan box with X-COM stencilled on its south side, its lid
set in a cream rim studded with cyan, a pale TOP SECRET label on its south side, a gold guard on its south-east corner."""
import importlib.util, os

_HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("port_shared", os.path.join(_HERE, "..", "..", "shared", "port.py"))
port = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(port)
_spec = importlib.util.spec_from_file_location("port_b6", os.path.join(_HERE, "_batch6.py"))
b6 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(b6)


# the stencil letters on a 3 x 5 grid, row 0 at the top
LETTERS = {
    "X": ["X.X", "X.X", ".X.", "X.X", "X.X"],
    "-": ["...", "...", "XXX", "...", "..."],
    "C": ["XXX", "X..", "X..", "X..", "XXX"],
    "O": ["XXX", "X.X", "X.X", "X.X", "XXX"],
    "M": ["X.X", "XXX", "X.X", "X.X", "X.X"],
    "T": ["XXX", ".X.", ".X.", ".X.", ".X."],
    "P": ["XXX", "X.X", "XXX", "X..", "X.."],
    "S": ["XXX", "X..", "XXX", "..X", "XXX"],
    "E": ["XXX", "X..", "XX.", "X..", "XXX"],
    "R": ["XX.", "X.X", "XX.", "X.X", "X.X"],
}


def build(k):
    port.materials(k)
    a, b, h = 0.02, 0.98, 0.66
    k.block(a, a, 0.0, b, b, h, "office_light", 0.012, "box")
    # the lid: a cream rim round a grey-cyan panel, cyan studs along the rim
    r = 0.08
    port.boxes(k, [(a - 0.01, a - 0.01, h - 0.02, b + 0.01, a + r, h + 0.05),
                   (a - 0.01, b - r, h - 0.02, b + 0.01, b + 0.01, h + 0.05),
                   (a - 0.01, a + r - 0.004, h - 0.02, a + r, b - r + 0.004, h + 0.054),
                   (b - r, a + r - 0.004, h - 0.02, b + 0.01, b - r + 0.004, h + 0.054)], "cream", 0.008, "rim")
    k.block(a + r - 0.01, a + r - 0.01, h - 0.01, b - r + 0.01, b - r + 0.01, h + 0.035, "mint", 0.004, "lid")
    studs = []
    for i in range(9):
        t = a + 0.06 + (b - a - 0.12) * i / 8
        for e, s in ((t, a + r / 2), (t, b - r / 2), (a + r / 2, t), (b - r / 2, t)):
            studs.append((e - 0.014, s - 0.014, h + 0.045, e + 0.014, s + 0.014, h + 0.065))
    port.boxes(k, studs, "trim_light", 0.004, "stud")
    # the gold corner guard, south-east
    k.block(b - 0.09, b - 0.09, 0.02, b + 0.012, b + 0.012, h - 0.04, "yellow", 0.008, "guard")
    # a pale label across the south side: TOP SECRET over X-COM in blue
    k.material("label_pale", (175, 236, 250), 0.1, 0.35)  # the label's pale cyan, paler than the box
    port.boxes(k, [(0.05, b - 0.002, 0.08, 0.86, b + 0.004, 0.53)], "label_pale", 0.003, "label")
    pw, pu = 0.032, 0.026
    cells = []
    for text, u_top in (("TOP", 0.505), ("SECRET", 0.36), ("X-COM", 0.215)):
        x = 0.455 - (len(text) * 4 - 1) * pw / 2
        for ch in text:
            for j, row in enumerate(LETTERS[ch]):
                for i, c in enumerate(row):
                    if c == "X":
                        e0, u1 = x + i * pw, u_top - j * pu
                        cells.append((e0, b, u1 - pu, e0 + pw, b + 0.008, u1))
            x += 4 * pw
    port.boxes(k, cells, "sheet", 0.0, "stencil")
