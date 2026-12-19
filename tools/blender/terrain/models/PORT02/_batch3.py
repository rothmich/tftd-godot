"""Builders for the port's walls batch in PORT02: the blue slatted sliding door (PORT02_73..76) and the wall posters
standing as objects (PORT02_47, _48). Not a part itself (no leading record number); each piece loads it under the
module name "port_b3_p2", and it loads the port's shared helper as "port_shared"."""
import importlib.util, os, math

_spec = importlib.util.spec_from_file_location("port_shared", os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "..", "shared", "port.py"))
port = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(port)

T = port.WALL_T


def materials(k):
    port.materials(k)
    m = k.material
    m("poster", (205, 250, 255), 0.0, 0.6, 0.15)         # a poster's pale cyan paper
    m("poster_edge", (120, 220, 240), 0.0, 0.55)    # its card edge, lit
    m("ink_teal", (0, 150, 192), 0.0, 0.55)         # the X-COM poster's lettering
    m("ink_deep", (0, 112, 160), 0.0, 0.6)
    m("ink_grey", (150, 172, 182), 0.0, 0.6)
    m("chart_orange", (250, 105, 10), 0.0, 0.5)     # the chart's line, colour by colour
    m("chart_gold", (255, 196, 20), 0.0, 0.5)
    m("chart_yellow", (255, 250, 30), 0.0, 0.5)
    m("chart_lime", (190, 245, 70), 0.0, 0.5)
    m("chart_mint", (60, 235, 170), 0.0, 0.5)
    m("chart_cyan", (20, 240, 250), 0.0, 0.5)
    m("chart_pink", (245, 160, 170), 0.0, 0.5)
    m("slat", (48, 168, 214), 0.1, 0.45)            # the sliding door's slats, lit
    m("slat_dark", (22, 108, 176), 0.1, 0.5)        # their shaded faces, the backing and header
    m("chart_bar", (80, 215, 235), 0.0, 0.55)


# --- the sliding door (PORT02_73..76) ---------------------------------------------------------------------------------

HEAD_U = 0.955 # the header's foot: the shut door's slats stop under it


def sliding_door(k, side, shut=True):
    """A blue slatted door that slides up into its header: the header a strip along the wall's top, and (shut) below
    it the door, rows of louvred slats in short staggered lengths, a lit upper lip and a shaded lower face to each
    slat, on a dark backing. Open, only the header is left."""
    W = port.Wall(k, side)
    W.box(0.0, 1.0, -0.006, T + 0.006, HEAD_U, 0.996, "sheet_dark", 0.004, "header")
    W.boxes([(0.0, 1.0, -0.012, -0.004, HEAD_U + 0.008, HEAD_U + 0.026),
             (0.0, 1.0, T + 0.004, T + 0.012, HEAD_U + 0.008, HEAD_U + 0.026)], "sheet_light", 0.003, "header_lip")
    if not shut:
        return W
    W.box(0.012, 0.988, T * 0.3, T * 0.7, 0.0, HEAD_U - 0.004, "sheet_dark", 0.0, "backing")
    n = 12
    h = (HEAD_U - 0.004) / n
    lit, shade = [], []
    seg = 0.25
    for i in range(n):
        v0, v1 = i * h, (i + 1) * h
        off = (i % 2) * seg / 2
        j = -1
        while True:
            a = j * seg + off
            j += 1
            if a >= 1.0:
                break
            p0, p1 = max(0.004, a + 0.005), min(0.996, a + seg - 0.005)
            if p1 - p0 < 0.02:
                continue
            lit.append((p0, p1, -0.004, T + 0.004, v0 + h * 0.5, v1 - 0.004))
            shade.append((p0 + 0.002, p1 - 0.002, 0.006, T - 0.006, v0 + 0.003, v0 + h * 0.5 - 0.003))
    W.boxes(lit, "sheet_light", 0.004, "slat")
    W.boxes(shade, "sheet", 0.003, "slat")
    return W


# --- posters (PORT02_47, _48) -----------------------------------------------------------------------------------------

S0, S1 = 0.135, 0.158        # the poster's card, just in front of a north wall (WALL_T), facing south
F0, F1, U0, U1 = 0.01, 0.99, 0.09, 0.75


def poster_card(k):
    """The card: pale paper on a stiff backing, a lit edge round it, pinned to two brackets that reach back to the
    wall line."""
    W = port.Wall(k, "north")
    W.box(F0, F1, S0, S1, U0, U1, "poster_edge", 0.004, "card")
    W.box(F0 + 0.012, F1 - 0.012, S1 - 0.002, S1 + 0.003, U0 + 0.015, U1 - 0.015, "poster", 0.0, "paper")
    for f in (0.15, 0.85):
        W.box(f - 0.03, f + 0.03, 0.06, S0 - 0.003, U1 - 0.1, U1 - 0.06, "steel_dark", 0.003, "bracket")
        W.box(f - 0.03, f + 0.03, 0.06, S0 - 0.003, U0 + 0.06, U0 + 0.1, "steel_dark", 0.003, "bracket")
    return W


def ink(W, pts, mat, lift=0.0):
    """A shape printed on the paper: an outline [(f, u), ...] a hair proud of it."""
    d = S1 + 0.003 + lift
    W.prism(pts, d, d + 0.002, mat, 0.0, "ink")


def stroke(W, a, b, w, mat, lift=0.0):
    """A straight stroke of ink from (f, u) a to b, w wide (in tiles along the poster, levels up)."""
    (fa, ua), (fb, ub) = a, b
    df, du = fb - fa, (ub - ua) * 1.2  # a level is 1.2 tiles high
    ln = math.hypot(df, du) or 1.0
    nf, nu = -du / ln * w / 2, df / ln * w / 2 / 1.2
    ink(W, [(fa + nf, ua + nu), (fb + nf, ub + nu), (fb - nf, ub - nu), (fa - nf, ua - nu)], mat, lift)


def xcom_poster(k):
    """The X-COM recruiting poster: the letters X-COM in teal across its middle with grey drop shadows, a line of
    small print under them and a band of the deep teal above."""
    W = poster_card(k)
    lo, hi = 0.33, 0.6
    w = 0.035
    x0, cw, gap = 0.1, 0.13, 0.035

    def letter(i, kind, mat, dx=0.0, du=0.0, lift=0.0):
        a = x0 + i * (cw + gap) + dx
        b = a + cw
        l, h = lo + du, hi + du
        m = (l + h) / 2
        n = [0]

        def S(p, q): # each stroke of a letter a little prouder than the last: crossing strokes share no plane
            stroke(W, p, q, w, mat, lift + 0.003 * n[0])
            n[0] += 1
        if kind == "X":
            S((a, h), (b, l)); S((a, l), (b, h))
        elif kind == "-":
            S((a + 0.02, m), (b - 0.02, m))
        elif kind == "C":
            S((a + 0.01, l + 0.02), (a + 0.01, h - 0.02)); S((a, h), (b, h)); S((a, l), (b, l))
        elif kind == "O":
            S((a + 0.01, l), (a + 0.01, h)); S((b - 0.01, l), (b - 0.01, h)); S((a, h), (b, h)); S((a, l), (b, l))
        elif kind == "M":
            S((a + 0.01, l), (a + 0.01, h)); S((b - 0.01, l), (b - 0.01, h)); S((a, h), ((a + b) / 2, m))
            S(((a + b) / 2, m), (b, h))
    for i, c in enumerate("X-COM"):
        letter(i, c, "ink_grey", 0.012, -0.022)
        letter(i, c, "ink_teal" if i % 2 == 0 else "ink_deep", lift=0.014)
    ink(W, [(0.08, 0.66), (0.92, 0.66), (0.92, 0.7), (0.08, 0.7)], "ink_deep")
    for j, (a, b) in enumerate(((0.12, 0.38), (0.42, 0.6), (0.64, 0.86))):
        ink(W, [(a, 0.2), (b, 0.2), (b, 0.23), (a, 0.23)], "ink_grey")
    ink(W, [(0.3, 0.14), (0.7, 0.14), (0.7, 0.165), (0.3, 0.165)], "ink_teal")
    return W


def chart_poster(k):
    """A wall chart: a graph's line climbing and falling across its upper half in bands of colour, orange through
    yellow and green to cyan and pink, on faint axes; rows of cyan bars over its lower half."""
    W = poster_card(k)
    stroke(W, (0.06, 0.38), (0.06, 0.7), 0.012, "ink_grey")
    stroke(W, (0.06, 0.38), (0.95, 0.38), 0.012, "ink_grey", 0.003)
    pts = [(0.06, 0.52), (0.16, 0.6), (0.24, 0.5), (0.34, 0.66), (0.46, 0.6), (0.56, 0.5), (0.64, 0.46), (0.72, 0.58),
           (0.8, 0.64), (0.9, 0.62)]
    mats = ["chart_orange", "chart_gold", "chart_yellow", "chart_lime", "chart_lime", "chart_mint", "chart_cyan",
            "chart_cyan", "chart_pink"]
    for i, (a, b, m) in enumerate(zip(pts, pts[1:], mats)):
        stroke(W, a, b, 0.04, m, 0.003 * (i % 2) + 0.004)
    for j, (u, ln) in enumerate(((0.3, 0.55), (0.25, 0.8), (0.2, 0.4), (0.15, 0.65))):
        ink(W, [(0.08, u), (0.08 + ln * 0.8, u), (0.08 + ln * 0.8, u + 0.03), (0.08, u + 0.03)],
            "chart_bar" if j % 2 == 0 else "ink_teal")
    return W
