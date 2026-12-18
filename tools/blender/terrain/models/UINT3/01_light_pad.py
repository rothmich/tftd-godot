"""A lit pad on the sub's deck: a shallow dark-blue tray with a teal rim, raised into horns at its west and east
corners, its floor studded with small glowing yellow lamps; a short grey-teal stalk and a bronze nub stand at its
north corner."""


def build(k):
    k.material("pad", (6, 75, 142), 0.4, 0.4)
    k.material("rim", (35, 195, 179), 0.45, 0.35)
    k.material("rim_dark", (18, 143, 154), 0.45, 0.4)
    k.material("stud_bright", (255, 251, 15), 0.0, 0.3, 2.0)
    k.material("stud", (195, 191, 83), 0.3, 0.35, 0.6)
    k.material("stud_dull", (151, 143, 103), 0.5, 0.4)
    k.material("stalk", (45, 98, 109), 0.6, 0.4)
    k.material("nub", (151, 103, 35), 0.7, 0.35)
    k.block(0.0, 0.0, 0.0, 1.0, 1.0, 0.03, "pad", 0.01, name="tray")
    w, h = 0.09, 0.075
    k.block(0.0, 1.0 - w, 0.0, 1.0, 1.0, h, "rim", 0.015, name="rim_south")
    k.block(1.0 - w, 0.0, 0.0, 1.0, 1.0 - w, h, "rim_dark", 0.015, name="rim_east")
    k.block(0.0, 0.0, 0.0, 1.0, 0.03, 0.04, "rim_dark", 0.008, name="rim_north")
    k.block(0.0, 0.03, 0.0, 0.03, 1.0 - w, 0.04, "rim", 0.008, name="rim_west")
    k.block(0.0, 0.84, 0.0, 0.16, 1.0, 0.17, "rim", 0.03, name="horn_west")
    k.block(0.88, 0.0, 0.0, 1.0, 0.12, 0.29, "rim_dark", 0.03, name="horn_east")
    for e, s, m in ((0.2, 0.29, "stud_bright"), (0.36, 0.64, "stud_bright"), (0.48, 0.51, "stud_bright"),
                    (0.61, 0.39, "stud_bright"), (0.32, 0.79, "stud_bright"), (0.61, 0.64, "stud_bright"),
                    (0.26, 0.61, "stud"), (0.42, 0.45, "stud"), (0.51, 0.36, "stud"), (0.61, 0.26, "stud"),
                    (0.48, 0.66, "stud"), (0.73, 0.51, "stud"), (0.54, 0.82, "stud"), (0.76, 0.61, "stud"),
                    (0.25, 0.38, "stud_dull"), (0.39, 0.34, "stud_dull"), (0.51, 0.21, "stud_dull"),
                    (0.23, 0.66, "stud_dull"), (0.45, 0.55, "stud_dull"), (0.76, 0.23, "stud_dull"),
                    (0.29, 0.84, "stud_dull"), (0.42, 0.72, "stud_dull"), (0.39, 0.88, "stud_dull"),
                    (0.82, 0.42, "stud_dull")):
        k.turned(e, s, [(0.03, 0.022), (0.038, 0.02), (0.046, 0.0)], m, 16, name="stud")
    k.turned(0.12, 0.12, [(0.03, 0.035), (0.08, 0.025), (0.28, 0.018), (0.31, 0.0)], "stalk", 12, name="stalk")
    k.block(0.2, 0.0, 0.03, 0.3, 0.08, 0.13, "nub", 0.015, name="nub")
