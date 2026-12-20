"""X-COM's craft weapons for the interception: the launchers that hang on a craft's hardpoints and the torpedoes they
fire, modelled after the UFOpaedia paintings of the two torpedoes (the game paints the rounds, not the launchers).

  WPN_AJAX.glb  the Ajax launcher: a slab-sided pod of six tubes, three across and two high (the rules give it 6
                rounds), on a short pylon. 0.8 storage units, so the lighter of the two.
  PRJ_AJAX.glb  the Ajax torpedo: a lightweight torpedo 2.4 m long and 0.36 m across (about 6.7 to 1, as stout as the
                painting draws it), pale grey-violet with a red nose, a yellow seeker window at its tip, two red
                bands, a small cruciform of mid-body fins and swept cruciform tail fins; the body ends at the fins,
                as in the painting, with only a small propeller hub between them.
  WPN_DUP.glb   the D.U.P. Head launcher: three heavy tubes side by side (3 rounds), held by clamp bands under a
                saddle fairing on a pylon; capped breeches aft, ringed muzzles forward.
  PRJ_DUP.glb   the D.U.P. Head torpedo: a heavyweight 3.3 m long and 0.43 m across (about 7.7 to 1, as painted),
                with a green nose cone and seeker, one green band, its afterbody a little narrower, small fins well
                aft. The paintings draw the two at about the same length; this one is kept a third longer on
                purpose, so that the heavy round reads as heavy in the 3D fight (its launcher carries 3, not 6).

Each model's top node carries extras: type (the model's key, its file name: WPN_AJAX ...), name (the project's item
name, base_rules.gd: "Ajax Launcher", "Ajax Torpedoes" ...), weapon and round (the rules' names, STR_...), length,
width, height in metres, bow "+Y in Blender (-Z in Godot)", origin. A launcher's origin is its mount point, the top of
its pylon, which sits on a craft's Hardpoint_n empty (the pod hangs below it: -Z in Blender, -Y in Godot); its
Muzzle_1.. empties are the tube mouths a torpedo leaves from (numbered top row first, starboard to port). A torpedo's
origin is its centre of volume; its Propulsor empty is the propeller hub at its tail (the wake starts there) and
Seeker its nose.

Coordinates are metres: x starboard, y forward, z up. Original work: shapes and colours chosen from looking at the
paintings, nothing taken from the game's files.
"""
import math
from mathutils import Vector
from craft_kit import GLOW, GLOW_SOFT, section, ring_materials, lerp

SEGS = 20       # round a torpedo's body


# --- torpedoes -------------------------------------------------------------------------------------------------------

def torpedo_materials(k, nose, band):
    k.material("body", (196, 186, 210), 0.55, 0.3)       # the painting's pale violet-grey
    k.material("body_dark", (120, 108, 136), 0.55, 0.35)  # the afterbody and the fins' shade
    k.material("seam", (52, 46, 62), 0.4, 0.5)
    k.material("nose", nose, 0.2, 0.25)
    k.material("band", band, 0.2, 0.35)
    k.material("seeker", (255, 214, 70) if nose[0] > nose[1] else (150, 255, 190), 0.0, 0.1, GLOW_SOFT)
    k.material("shroud", (70, 66, 80), 0.7, 0.35)
    k.material("rotor", (30, 30, 36), 0.8, 0.3)


def circle(y, r, n=SEGS, cx=0.0, cz=0.0):
    return [Vector((cx + r * math.cos(2 * math.pi * j / n), y, cz + r * math.sin(2 * math.pi * j / n)))
            for j in range(n)]


def torus_band(k, y0, y1, r_in, r_out, mat, name, n=SEGS, cx=0.0, cz=0.0):
    """A closed ring (a duct) round the y axis from y0 (aft) to y1, its wall from r_in to r_out; the leading lip
    rounded a little."""
    prof = [(r_out, y0), (r_out * 1.02, lerp(y0, y1, 0.55)), (r_out * 0.96, y1), (lerp(r_in, r_out, 0.5), y1 + 0.01),
            (r_in, y1 - 0.005), (r_in, y0)]
    verts, faces = [], []
    m = len(prof)
    for r, y in prof:
        verts += [tuple(p) for p in circle(y, r, n, cx, cz)]
    for i in range(m):
        a, b = i * n, ((i + 1) % m) * n
        for j in range(n):
            j2 = (j + 1) % n
            faces.append((a + j, a + j2, b + j2, b + j))
    return k.mesh(name, verts, faces, mat, sharp=40)


def fins(k, rings_at, root_le, root_te, tip_le, tip_te, root_r, tip_r, thick, mat, name, angles=(0, 90, 180, 270)):
    """A cruciform of swept fins: each stands out from the body (radius root_r) to tip_r, chords along y."""
    for a in angles:
        with k.at(0, 0, 0, roll=a):
            k.foil([((0, root_le, root_r), (0, root_te, root_r), thick, (1, 0, 0)),
                    ((0, tip_le, tip_r), (0, tip_te, tip_r), thick * 0.45, (1, 0, 0))], mat, name=name)


def torpedo(k, L, D, profile, spans, tail, mid, hatch=None, nose_point=0.0):
    """A torpedo along y, centred on y = 0 (the kit puts the origin at its centre of volume afterwards).
    profile: (t, r/R) from the tail (t = 0) to where the nose begins; spans: (t0, t1, material) stripes over the
    body; tail and mid: fin plans as fractions; nose_point: how sharp the nose cone is (0 a round ogive)."""
    R = D / 2
    y_of = lambda t: -L / 2 + t * L
    # the body: tail cone, afterbody, the stripes, then the nose
    ts = sorted(set([p[0] for p in profile] + [s for a, b, _ in spans for s in (a, b)]))
    nose_t0 = profile[-1][0]
    def r_at(t):
        for (t0, r0), (t1, r1) in zip(profile, profile[1:]):
            if t0 <= t <= t1:
                return R * lerp(r0, r1, (t - t0) / (t1 - t0) if t1 > t0 else 0.0)
        return R * profile[-1][1]
    def mat_at(t0, t1):
        tm = (t0 + t1) / 2
        for a, b, m in spans:
            if a <= tm <= b:
                return m
        return "body" if tm > 0.14 else "body_dark"
    ts = [t for t in ts if t <= nose_t0]
    rings = [circle(y_of(t), r_at(t)) for t in ts]
    mats = [mat_at(a, b) for a, b in zip(ts, ts[1:])]
    # the nose: an ogive (or a cone with a round shoulder) down to the seeker window
    n_nose = 7
    nose_len = 1.0 - nose_t0
    for i in range(1, n_nose + 1):
        u = i / n_nose * 0.9
        if nose_point:
            r = R * lerp(math.sqrt(max(0.0, 1.0 - u ** 2)), 1.0 - u, nose_point)
        else:
            r = R * math.sqrt(max(0.0, 1.0 - u ** 2.2))
        rings.append(circle(y_of(nose_t0 + u * nose_len), max(r, R * 0.2)))
        mats.append("nose")
    k.loft(rings, "body", mats=mats, cap0=True, cap1=False, cap_mat="shroud", name="body", sharp=35)
    # the seeker window: a glassy dome closing the nose
    y_tip = y_of(nose_t0 + 0.9 * nose_len)
    r_tip = rings[-1][0].x
    with k.at(0, y_tip, 0, pitch=-90):
        k.ball(0, 0, 0, r_tip, "seeker", scale=(1, 1, 0.9 if not nose_point else 1.6), segs=SEGS, rings=4,
               zcut=0.0, name="seeker")
    k.marker("Seeker", (0, y_tip + r_tip, 0))
    # the propeller: a small hub cone out of the tail's end, inside the fins' span (the paintings end at the fins)
    r_end = r_at(0.0)
    y0 = y_of(0.0)
    k.cyl((0, y0 + 0.01, 0), (0, y0 - 0.02 * L, 0), r_end * 0.55, "rotor", segs=12, r_b=r_end * 0.2, name="hub")
    k.marker("Propulsor", (0, y0 - 0.02 * L, 0))
    # the fins
    le, te, tle, tte, span = tail
    fins(k, None, y_of(le), y_of(te), y_of(tle), y_of(tte), R * 0.8, R * span, R * 0.16, "body_dark", "tail_fin")
    if mid:
        le, te, tle, tte, span = mid
        fins(k, None, y_of(le), y_of(te), y_of(tle), y_of(tte), R * 0.9, R * span, R * 0.12, "body", "mid_fin")
    # an access hatch let into each flank, as the painting draws one
    if hatch:
        a, b = hatch
        k.box(R * 0.93, y_of(a), -R * 0.3, R * 1.01, y_of(b), R * 0.3, "seam", mirror=True, name="hatch")
    return L


def build_prj_ajax(k):
    torpedo_materials(k, nose=(214, 30, 34), band=(214, 30, 34))
    L, D = 2.4, 0.36
    torpedo(k, L, D,
            profile=[(0.0, 0.55), (0.04, 0.7), (0.09, 0.84), (0.155, 0.86), (0.165, 1.0), (0.82, 1.0)],
            spans=[(0.165, 0.205, "band"), (0.40, 0.44, "band"), (0.795, 0.82, "seam")],
            tail=(0.17, 0.0, 0.07, 0.01, 1.62),
            mid=(0.29, 0.21, 0.265, 0.23, 1.8),
            hatch=(0.62, 0.69))
    k.extras.update(type="PRJ_AJAX", name="Ajax Torpedoes", weapon="STR_AJAX_LAUNCHER", round="STR_AJAX_TORPEDOES")
    k.centre_origin()


def build_prj_dup(k):
    torpedo_materials(k, nose=(40, 150, 96), band=(40, 160, 100))
    L, D = 3.3, 0.43
    torpedo(k, L, D,
            profile=[(0.0, 0.5), (0.035, 0.68), (0.08, 0.86), (0.2, 0.9), (0.205, 0.94), (0.44, 0.94),
                     (0.45, 1.0), (0.84, 1.0)],
            spans=[(0.10, 0.11, "seam"), (0.14, 0.15, "seam"), (0.46, 0.50, "band"), (0.83, 0.84, "seam")],
            tail=(0.14, 0.0, 0.06, 0.01, 1.6),
            mid=(0.6, 0.53, 0.585, 0.555, 1.75),
            nose_point=0.35)
    k.extras.update(type="PRJ_DUP", name="D.U.P. Head Torpedoes", weapon="STR_DUP_HEAD_LAUNCHER", round="STR_DUP_HEAD_TORPEDOES")
    k.centre_origin()


# --- launchers -------------------------------------------------------------------------------------------------------

def launcher_materials(k):
    k.material("casing", (84, 108, 116), 0.6, 0.35)          # gunmetal with the craft's teal in it
    k.material("casing_top", (112, 138, 146), 0.6, 0.3)
    k.material("casing_dark", (44, 58, 66), 0.6, 0.4)
    k.material("recess", (10, 16, 20), 0.5, 0.55)
    k.material("bore", (4, 6, 8), 0.3, 0.7)
    k.material("rim", (140, 150, 150), 0.85, 0.25)         # the bright muzzle rings
    k.material("hazard_yellow", (232, 196, 40), 0.2, 0.45)
    k.material("hazard_black", (16, 18, 18), 0.2, 0.5)
    k.material("lamp", (255, 90, 40), 0.0, 0.4, GLOW_SOFT)  # the armed light


def pylon(k, depth, chord, y_mid=0.0):
    """The pylon from the mount (z = 0) down to z = -depth, its chord along y; a mounting plate on top."""
    k.box(-0.16, y_mid - chord * 0.55, -0.03, 0.16, y_mid + chord * 0.55, 0.0, "casing_dark", name="mount_plate")
    secs = []
    for z, c, th in ((-0.03, chord, 0.13), (-depth * 0.5, chord * 0.95, 0.15), (-depth - 0.06, chord * 0.92, 0.17)):
        secs.append(((0, y_mid + c / 2, z), (0, y_mid - c / 2, z), th, (1, 0, 0)))
    k.foil(secs, "casing", name="pylon")
    # the lugs that take the craft's ejector rack
    for y in (y_mid + chord * 0.36, y_mid - chord * 0.36):
        k.cyl((-0.06, y, -0.04), (0.06, y, -0.04), 0.035, "recess", segs=8, name="lug")


def hazard_band(k, x0, x1, y0, y1, z, n, name="hazard"):
    """Yellow and black stripes across x on a flat face at z."""
    w = (x1 - x0) / n
    for i in range(n):
        m = "hazard_yellow" if i % 2 == 0 else "hazard_black"
        k.box(x0 + i * w, y0, z - 0.004, x0 + (i + 1) * w, y1, z + 0.012, m, name=name)


def tube_mouth(k, x, y, z, r_bore, wall, nose_mat, nose_r):
    """A tube's mouth on a face at y: a bright rim, the dark bore, and the waiting torpedo's nose inside."""
    torus_band(k, y - 0.02, y + 0.05, r_bore, r_bore + wall, "rim", "rim", n=16, cx=x, cz=z)
    k.cyl((x, y - 0.06, z), (x, y + 0.005, z), r_bore, "bore", segs=16, name="bore")
    with k.at(x, y + 0.03 - 1.25 * nose_r, z, pitch=-90):
        k.ball(0, 0, 0, nose_r, nose_mat, scale=(1, 1, 1.25), segs=12, rings=4, zcut=0.0, name="round_nose")


def build_wpn_ajax(k):
    launcher_materials(k)
    k.material("round", (214, 30, 34), 0.2, 0.25)
    L = 2.7                       # the 2.4 m rounds and their doors
    pitch, bore = 0.42, 0.19      # tube spacing, bore radius (a 0.36 m round)
    W, H = 1.5 * pitch + 0.08, pitch + 0.07   # the pod's half width and half height
    drop = 0.24                   # the pylon's depth: the pod's top sits this far under the mount
    zc = -drop - H
    yf, ya = L * 0.5, -L * 0.5
    pylon(k, drop, 1.3)
    c = 0.15
    def half(s, cz=0.0):
        return [(0.0, zc + H * s), (W * s - c, zc + H * s), (W * s, zc + H * s - c), (W * s, zc - H * s + c),
                (W * s - c, zc - H * s), (0.0, zc - H * s)]
    rings, mats = [], []
    for y, s in ((ya - 0.32, 0.55), (ya - 0.2, 0.8), (ya - 0.08, 0.95), (ya, 1.0), (yf - 0.06, 1.0), (yf, 0.985)):
        rings.append(section(half(s), y))
    rm = ring_materials(["casing_top", "casing_top", "casing", "casing_dark", "casing_dark"])
    k.loft(rings, "casing", ring_mats=rm, cap_mat="casing_dark", name="pod")
    fair = [(0.0, -0.05), (0.2, -0.07), (0.3, zc + H - 0.02), (0.0, zc + H - 0.02)]
    k.loft([section([(x * s, z) for x, z in fair], y) for y, s in ((-1.05, 0.3), (-0.75, 1.0), (0.75, 1.0),
                                                                     (1.0, 0.3))],
           "casing_top", ring_mats=ring_materials(["casing_top", "casing", "casing"]), cap_mat="casing", name="fairing")
    # the six tubes' mouths on the front face, the rounds' red noses waiting in them
    n = 1
    for row, z in enumerate((zc + pitch / 2, zc - pitch / 2)):
        for col, x in enumerate((pitch, 0.0, -pitch)):
            tube_mouth(k, x, yf, z, bore, 0.025, "round", bore * 0.88)
            k.marker("Muzzle_%d" % n, (x, yf + 0.04, z))
            n += 1
    # the frame round the face, the seams of the tube bank, the hazard band and the armed light
    k.box(-W, yf - 0.02, zc - 0.012, W, yf + 0.01, zc + 0.012, "casing_dark", name="face_bar")
    for x in (pitch / 2, -pitch / 2):
        k.box(x - 0.012, yf - 0.02, zc - H + 0.04, x + 0.012, yf + 0.01, zc + H - 0.04, "casing_dark", name="face_bar")
    for y in (yf - 0.55, ya + 0.6):
        k.box(-W - 0.006, y - 0.02, zc - H - 0.006, W + 0.006, y + 0.02, zc + H + 0.006, "recess", name="seam")
    hazard_band(k, -W + 0.12, W - 0.12, yf - 0.42, yf - 0.24, zc + H, 8)
    k.box(W - 0.005, -0.5, zc - 0.12, W + 0.012, 0.3, zc + 0.12, "recess", mirror=True, name="hatch")
    k.ball(W * 0.6, yf - 0.12, zc + H, 0.035, "lamp", segs=8, rings=4, zcut=0.0, name="lamp")
    # the launch-gas vents in the tail fairing
    for x in (0.25, -0.25):
        k.boxc(x, ya - 0.2, zc, 0.12, 0.05, H * 0.7, "recess", name="vent")
    k.extras.update(type="WPN_AJAX", name="Ajax Launcher", weapon="STR_AJAX_LAUNCHER", round="STR_AJAX_TORPEDOES", rounds=6)
    k.waterline(0.0)


def build_wpn_dup(k):
    launcher_materials(k)
    k.material("round", (40, 150, 96), 0.2, 0.25)
    L = 3.6                       # the 3.3 m rounds
    bore, wall = 0.235, 0.045     # a 0.43 m round
    pitch = 2 * (bore + wall) + 0.05
    drop = 0.2
    zc = -drop - 0.12 - (bore + wall)
    yf, ya = L * 0.5, -L * 0.5
    pylon(k, drop, 1.7)
    # the saddle: a flat fairing across the three tubes' tops that the pylon carries
    sh = [(0.0, -drop + 0.02), (pitch * 1.1, -drop + 0.02), (pitch * 1.25, -drop - 0.08), (pitch * 1.28, zc + 0.02),
          (0.0, zc + 0.02)]
    rings = [section([(x * s, z) for x, z in sh], y) for y, s in ((-1.15, 0.85), (-0.95, 1.0), (0.95, 1.0),
                                                                    (1.15, 0.85))]
    k.loft(rings, "casing_top", ring_mats=ring_materials(["casing_top", "casing", "casing", "casing_dark"]),
           cap_mat="casing_dark", name="saddle")
    n = 1
    for x in (pitch, 0.0, -pitch):
        r = bore + wall
        # the tube with a thicker ring at the muzzle, a domed breech cap aft
        k.cyl((x, ya + 0.12, zc), (x, yf - 0.1, zc), r, "casing", segs=20, name="tube")
        k.cyl((x, yf - 0.1, zc), (x, yf, zc), r * 1.07, "casing_dark", segs=20, name="muzzle_band")
        with k.at(x, ya + 0.12, zc, pitch=90):
            k.ball(0, 0, 0, r * 0.98, "casing_dark", scale=(1, 1, 0.55), segs=20, rings=4, zcut=0.0, name="breech")
        k.cyl((x, ya + 0.02, zc), (x, ya - 0.02, zc), r * 0.35, "recess", segs=10, name="breech_valve")
        tube_mouth(k, x, yf, zc, bore, 0.03, "round", bore * 0.85)
        k.marker("Muzzle_%d" % n, (x, yf + 0.04, zc))
        n += 1
        # a seam and the hazard ring near the muzzle
        k.cyl((x, yf - 0.62, zc), (x, yf - 0.56, zc), r * 1.015, "recess", segs=20, name="seam")
    # the clamp bands round all three tubes
    for y in (-1.35, 1.25):
        hw, hh = pitch + bore + wall + 0.035, bore + wall + 0.035
        k.box(-hw, y - 0.08, zc - hh, hw, y + 0.08, zc + hh, "casing_dark", bevel=0.05, segments=2, name="clamp")
    hazard_band(k, -pitch * 1.05, pitch * 1.05, 0.7, 0.9, -drop + 0.02, 10)
    k.ball(pitch * 0.85, 0.6, -drop + 0.02, 0.04, "lamp", segs=8, rings=4, zcut=0.0, name="lamp")
    k.extras.update(type="WPN_DUP", name="D.U.P. Head Launcher", weapon="STR_DUP_HEAD_LAUNCHER", round="STR_DUP_HEAD_TORPEDOES", rounds=3)
    k.waterline(0.0)


def build_sonic(k):
    """One pressure-wave emitter per hardpoint, supplied by the craft's power plant."""
    launcher_materials(k)
    k.material("coil", (40, 203, 246), .14, .24, 2.2)
    k.material("ceramic", (125, 177, 178), .59, .27)
    pylon(k, .36, 1.88)
    z = -.92
    def band(a, b, r, end, mat):
        k.cyl((0, a, z), (0, b, z), r, mat, segs=36, r_b=end)
    band(-1.97, -1.45, .28, .605, "casing_dark")
    band(-1.45, .14, .605, .57, "ceramic")
    band(.12, 1.68, .49, .51, "recess")
    for i in range(5):
        y = .18 + .264*i
        band(y, y+.08, .525, .525, "coil")
        band(y+.08, y+.195, .603, .56, "rim")
    for i in range(6):
        with k.at(0, 0, z, roll=60*i):
            k.boxc(0, -.13, .577, .16, 2.94, .15, "casing_dark", bevel=.054, segments=3)
    band(1.38, 1.72, .59, .73, "ceramic")
    for i, (r,mat) in enumerate([(.735,"rim"),(.66,"recess"),(.552,"coil"),(.47,"bore"),
                                  (.34,"rim"),(.25,"coil"),(.14,"bore")]):
        band(1.71+i*.034, 1.75+i*.034, r, r, mat)
    k.marker("Muzzle_1", (0, 1.99, z))
    k.extras.update(type="WPN_SONIC", name="Sonic Oscillator", weapon="STR_SONIC_OSCILLATOR")
    k.waterline(0.0)


def after_finish(k):
    """The kit writes a moored craft's notes (dock_scale, waterline) for an origin left where it was modelled; a
    launcher's origin is its mount point instead. Names the top node after the file."""
    top = k.top
    if top.get("type", "").startswith("WPN_"):
        for key in ("dock_scale", "waterline"):
            if key in top:
                del top[key]
        top["origin"] = ("mount point: the top of the pylon, on a craft's Hardpoint_n; the pod hangs below it "
                         "(-Z in Blender, -Y in Godot)")
    else:
        top["origin"] = "centre of volume"
    top.name = top["type"]


MODELS = [
    ("WPN_SONIC", "WPN_SONIC.glb", build_sonic),
    ("WPN_AJAX", "WPN_AJAX.glb", build_wpn_ajax),
    ("PRJ_AJAX", "PRJ_AJAX.glb", build_prj_ajax),
    ("WPN_DUP", "WPN_DUP.glb", build_wpn_dup),
    ("PRJ_DUP", "PRJ_DUP.glb", build_prj_dup),
]
