"""Sonic Defences: a battery of sonic cannon, the deep's own weapon turned on its makers. As the game's picture has
it, four long resonator drums lie in two pairs across the room (north-west and south-east), ribbed, wound in copper,
each with a glowing blue emitter lens at its outer end and a heavy amplifier collar; in the north-east, the
amplifier racks with their level meters and a frequency console; in the south-west, the coolant plant (a tank, a heat
exchanger, pumps) and the fire-control desk. On the roof: four horn emitters on a frame, their throats lit blue."""
import importlib.util, math, os

_here = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("base_kit_for_Sonic_Defences", os.path.join(_here, "..", "kit_base.py"))
kb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(kb)
_spec = importlib.util.spec_from_file_location("defence_for_Sonic_Defences", os.path.join(_here, "_defence.py"))
df = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(df)

DRUM_R = 0.38
DRUM_L = 2.1
DRUM_Z = 0.95


def drum(k):
    """A resonator drum along local +y, its inner end (the collar) at y = 0, its emitter lens at y = DRUM_L."""
    z, r, L = DRUM_Z, DRUM_R, DRUM_L
    prof = [(0.0, r * 0.7), (0.0, r + 0.08), (0.22, r + 0.08), (0.22, r)]
    t = 0.3
    while t < L - 0.35:
        prof += [(t, r), (t + 0.02, r + 0.04), (t + 0.08, r + 0.04), (t + 0.1, r)]
        t += 0.22
    prof += [(L - 0.3, r), (L - 0.25, r + 0.06), (L - 0.05, r + 0.06), (L, r * 0.85), (L, 0.0)]
    df.along(k, (0, 0, z), (0, L, z), prof, "hull_light", 24, "drum")
    # copper windings in the middle, the lens, an end cap at the collar
    df.along(k, (0, 0.65, z), (0, 1.25, z), [(0.0, r + 0.05), (0.6, r + 0.05)], "copper", 24, "winding")
    for t in (0.65, 1.25):
        df.along(k, (0, t - 0.02, z), (0, t + 0.02, z), [(0.0, r + 0.08), (0.04, r + 0.08)], "navy", 24, "winding_flange")
    df.along(k, (0, L - 0.01, z), (0, L + 0.04, z), [(0.0, r * 0.7), (0.05, r * 0.55), (0.05, 0.0)], "glow_blue", 24, "lens")
    k.ring(0, L, z, r * 0.78, 0.03, "steel", "y", 24, 6, "lens_rim")
    df.along(k, (0, -0.18, z), (0, 0.0, z), [(0.0, 0.0), (0.0, r * 0.55), (0.18, r * 0.7)], "navy", 20, "collar_cap")
    k.ring(0, -0.1, z, r * 0.62, 0.03, "hazard", "y", 20, 6, "collar_band")
    # saddles and the feed cables from its collar
    for t in (0.45, L - 0.55):
        k.box(-0.36, t - 0.14, 0.0, 0.36, t + 0.14, z - r + 0.04, "hull_dark", 0.02, "saddle")
        k.box(-0.38, t - 0.15, 0.0, 0.38, t + 0.15, 0.07, "hazard", 0.0, "saddle_foot")


def amp_rack(k, n=3):
    """A row of amplifier cabinets (+y the wall): level meters, rows of lamps, vents, a big dial each."""
    w = 0.6
    for i in range(n):
        x = -n * w / 2 + i * w + w / 2
        k.box(x - w / 2 + 0.01, -0.3, 0.0, x + w / 2 - 0.01, 0.3, 1.95, "navy", 0.01, "amp")
        k.box(x - w / 2 + 0.04, -0.31, 0.08, x + w / 2 - 0.04, -0.3, 1.88, "hull_dark", 0.0, "amp_face")
        for j in range(5):
            h = 0.15 + 0.5 * abs(math.sin(i * 1.7 + j))
            k.box(x - 0.2 + j * 0.09, -0.32, 1.2, x - 0.15 + j * 0.09, -0.31, 1.2 + h * 0.6, "glow_green" if j < 3 else "glow_amber", 0.0, "amp_meter")
        k.disc(x, -0.31, 0.8, 0.12, "white", "y", 16, 0.02, "amp_dial")
        k.box(x - 0.01, -0.33, 0.8, x + 0.01, -0.32, 0.9, "black", 0.0, "dial_needle")
        for j in range(4):
            k.box(x - 0.2, -0.32, 0.25 + j * 0.08, x + 0.2, -0.31, 0.28 + j * 0.08, "black", 0.0, "amp_vent")
        k.box(x - 0.22, -0.32, 1.78, x - 0.16, -0.31, 1.84, "glow_blue", 0.0, "amp_lamp")


def coolant_plant(k):
    """Against a wall (+y): a tall coolant tank, a finned heat exchanger, two pumps, pipes between."""
    k.turned(-0.55, 0.0, [(0.0, 0.4), (1.7, 0.4), (1.85, 0.28), (1.9, 0.0)], "aqua", 20, "coolant_tank")
    k.column(-0.55, 0.0, 0.41, 0.4, 0.5, "hazard", 20, name="tank_band")
    k.quad((-0.55, -0.42, 1.2), 0.28, 0.18, 0.0, "screen_text", 0.0, "tank_screen")
    k.box(0.05, -0.3, 0.0, 0.85, 0.3, 1.4, "steel_dark", 0.02, "exchanger")
    for i in range(10):
        k.box(0.08 + i * 0.075, -0.36, 0.2, 0.11 + i * 0.075, -0.3, 1.25, "steel", 0.0, "exchanger_fin")
    for x in (-0.15, 0.55):
        k.cyl((x, -0.55, 0.22), (x, -0.35, 0.22), 0.16, "teal", 14, "pump")
        k.box(x - 0.15, -0.6, 0.0, x + 0.15, -0.3, 0.06, "hull_dark", 0.0, "pump_foot")
    k.pipe([(-0.55, 0.0, 1.9), (-0.55, 0.0, 2.1), (0.45, 0.0, 2.1), (0.45, 0.0, 1.4)], 0.06, "teal", "coolant_pipe")
    k.pipe([(-0.15, -0.55, 0.22), (-0.15, -0.55, 0.6), (-0.15, -0.3, 0.6)], 0.045, "teal", "coolant_pipe")


def horn(k, r0=0.18, r1=0.55, L=1.3):
    """A horn emitter pointing local +z: a flared bell with a lit throat, a drive housing behind."""
    k.turned(0, 0, [(-0.45, 0.0), (-0.45, 0.26), (0.0, 0.26), (0.0, r0 + 0.04)], "hull_dark", 16, "horn_drive")
    prof = [(0.0, r0 + 0.04)]
    for i in range(1, 7):
        t = i / 6.0
        prof.append((L * t, r0 + 0.04 + (r1 - r0) * t ** 2.2))
    prof += [(L, r1 + 0.04), (L - 0.03, r1 - 0.02)]
    k.turned(0, 0, prof, "hull_light", 20, "horn_bell", caps=False)
    inner = [(0.02, 0.0)] + [(L * i / 6.0 + 0.02, r0 + (r1 - r0) * (i / 6.0) ** 2.2) for i in range(1, 6)] + [(L - 0.03, r1 - 0.02)]
    k.flip(k.turned(0, 0, inner, "navy", 20, "horn_throat", caps=False))
    k.disc(0, 0, 0.06, r0 + 0.02, "glow_blue", "z", 16, 0.04, "horn_driver")
    k.ring(0, 0, L * 0.5 + 0.02, r0 + (r1 - r0) * 0.5 ** 2.2 - 0.01, 0.015, "glow_blue", "z", 20, 4, "horn_glow_ring")
    k.ring(0, 0, L, r1 + 0.02, 0.035, "yellow", "z", 20, 6, "horn_rim")


def oscillator(k):
    """The master oscillator in the middle, between the drum pairs: a round hazard-ringed plinth, a squat drum
    housing with tuning dials round it, a glass bell over a glowing blue resonator sphere on a tuning fork, copper
    rings, cables out over the floor to the drum pairs."""
    k.column(0, 0, 0.95, 0.0, 0.008, "hazard", 40, name="osc_hazard")
    k.column(0, 0, 0.82, 0.0, 0.012, "steel_dark", 40, name="osc_well")
    k.turned(0, 0, [(0.0, 0.62), (0.12, 0.62), (0.16, 0.55), (0.7, 0.55), (0.78, 0.46), (0.8, 0.0)], "hull_light", 32, "osc_housing")
    k.ring(0, 0, 0.45, 0.56, 0.03, "hazard", "z", 32, 4, "osc_band")
    for i in range(6):
        a = i * math.pi / 3 + math.pi / 6
        x, y = 0.56 * math.cos(a), 0.56 * math.sin(a)
        k.cyl((x, y, 0.6), (x * 1.06, y * 1.06, 0.6), 0.07, "gunmetal", 12, "osc_dial")
        k.ball(x * 1.08, y * 1.08, 0.6, 0.035, ("glow_blue", "glow_green", "glow_amber")[i % 3], 1.0, 8, "osc_dial_lamp")
    # the tuning fork and the resonator sphere, under a glass bell
    k.column(0, 0, 0.06, 0.8, 1.05, "steel", 10, name="fork_stem")
    for sx in (-1, 1):
        k.box(sx * 0.13 - 0.025, -0.03, 1.0, sx * 0.13 + 0.025, 0.03, 1.45, "steel", 0.0, "fork_tine")
    k.box(-0.155, -0.03, 1.0, 0.155, 0.03, 1.05, "steel", 0.0, "fork_bridge")
    k.ball(0, 0, 1.25, 0.12, "glow_blue", 1.0, 16, "resonator")
    k.turned(0, 0, [(0.8, 0.36), (1.5, 0.36), (1.62, 0.28), (1.66, 0.0)], "glass", 28, "osc_bell")
    for zz in (0.95, 1.45):
        k.ring(0, 0, zz, 0.37, 0.025, "copper", "z", 28, 4, "osc_ring")
    for i in range(4):
        a = i * math.pi / 2
        k.box(0.36 * math.cos(a) - 0.025, 0.36 * math.sin(a) - 0.025, 0.8, 0.36 * math.cos(a) + 0.025,
              0.36 * math.sin(a) + 0.025, 1.55, "steel_dark", 0.0, "osc_post")
    # cables in floor covers out toward the two drum pairs (NW and SE)
    for sgn in (-1, 1):
        ax, ay = sgn * -0.45, sgn * 0.45
        bx, by = sgn * -1.0, sgn * 1.0
        d = math.hypot(bx - ax, by - ay)
        k.obox(((ax + bx) / 2, (ay + by) / 2, 0.035), (d, 0.26, 0.07), 135.0, "steel_dark", 0.01, "osc_cover")
        k.obox(((ax + bx) / 2, (ay + by) / 2, 0.075), (d, 0.06, 0.01), 135.0, "glow_blue", 0.0, "osc_cover_lamp")


def roof_array(k):
    """Four horns on a square frame, tilted out at the four diagonals, on a turntable."""
    z = k.roof_z
    with k.group("Shell_Roof"):
        k.column(0, 0, 1.6, z, z + 0.15, "hull_dark", 32, name="array_base")
        k.column(0, 0, 1.55, z + 0.15, z + 0.27, "hazard", 32, name="array_band")
        k.box(-1.0, -1.0, z + 0.27, 1.0, 1.0, z + 0.45, "steel_dark", 0.02, "array_frame")
        k.column(0, 0, 0.45, z + 0.45, z + 1.1, "hull", 16, name="array_core")
        k.dome(0, 0, z + 1.1, 0.45, 0.3, "hull_light", 16, "array_cap")
        k.ball(0, 0, z + 1.42, 0.08, "glow_blue", 1.0, 10, "array_lamp")
        for i in range(4):
            a = math.radians(45 + 90 * i)
            cx, cy = 0.95 * math.cos(a), 0.95 * math.sin(a)
            n_before = len(k.parts)
            horn(k)
            # tilt it out by 35 degrees toward its diagonal, then move it onto the frame
            M = df.Matrix.Translation((cx, cy, z + 0.95)) @ df.Matrix.Rotation(a, 4, "Z") @ df.Matrix.Rotation(math.radians(35), 4, "Y")
            for o in k.parts[n_before:]:
                o.matrix_world = M @ o.matrix_world
            k.cyl((cx * 0.4, cy * 0.4, z + 0.45), (cx, cy, z + 0.75), 0.07, "steel", 8, "horn_strut")
        h = k.roof_half
        k.column(h * 0.8, -h * 0.25, 0.05, z, z + 0.9, "steel", 8, name="mast")
        k.ball(h * 0.8, -h * 0.25, z + 0.95, 0.09, "glow_blue", 1.0, 10, "beacon")


def build(k):
    df.extra_materials(k)
    I = k.shell(1, floor="floor_blue", lining="liner_blue", roof_hatch=False)
    roof_array(k)
    # the four drums: two pairs on the NW-SE diagonal, collars toward the middle, lenses out at the cut corners
    for sign, yaw in ((1, 45.0), (-1, -135.0)):
        # NW pair: direction (-1, 1)/sqrt2 for sign 1; SE pair: (1, -1)/sqrt2
        ux, uy = -sign / math.sqrt(2), sign / math.sqrt(2)
        px, py = sign / math.sqrt(2), sign / math.sqrt(2)      # across the pair
        for off in (-0.5, 0.5):
            cx, cy = ux * 2.25 + px * off, uy * 2.25 + py * off
            with k.at(cx, cy, yaw):
                drum(k)
            # its feed cable: up from the collar and over to the cable tray
            bx, by = cx - ux * 0.3, cy - uy * 0.3
            tx, ty = 1.9 * -sign, 1.9 * sign
            k.pipe([(cx - ux * 0.15, cy - uy * 0.15, DRUM_Z), (bx, by, DRUM_Z), (bx, by, 2.38), (tx, ty, 2.5)], 0.045, "black", "drum_cable")
    # the master oscillator in the middle
    oscillator(k)
    # walkways between each pair: a strip of grating, the spots of the two men who tune them
    k.spot(-1.15, 1.15, toward=(-1.6, 1.6))
    k.spot(1.15, -1.15, toward=(1.6, -1.6))
    k.spot(-2.4, 0.9, toward=(-2.4, 1.9))
    k.spot(2.4, -0.9, toward=(2.4, -1.9))
    # north-east: amplifier racks on the north and east walls, a frequency console between
    x, y, yaw = k.on_wall("N", 1.95)
    with k.at(x, y - 0.3, yaw):
        amp_rack(k, 3)
    x, y, yaw = k.on_wall("E", 1.95)
    with k.at(x - 0.3, y, yaw):
        amp_rack(k, 3)
    with k.at(2.15, 2.15, -45.0):
        kb.console(k, 1.2, ("graph", "sonar"), "hull_light")
    k.spot(1.55, 1.55, toward=(2.15, 2.15))
    k.spot(1.95, 3.1, yaw=180.0)
    # south-west: the coolant plant on the west wall, fire control on the south wall
    x, y, yaw = k.on_wall("W", -1.95)
    with k.at(x + 0.45, y, yaw):
        coolant_plant(k)
    k.spot(-2.85, -1.0, toward=(-3.7, -1.6))
    df.fire_control(k, kb, "S", -1.95, ("sonar", "graph", "text"), chair="fabric_teal")
    # cables from the drums to the amplifiers, in trays hung from the ceiling: they go with the roof (Shell_Roof) and
    # fade with it when the camera flies in
    with k.group("Shell_Roof"):
        df.cable_tray(k, [(-1.9, 1.9), (0.3, 1.9), (0.3, 3.0), (1.0, 3.0)], 2.45)
        df.cable_tray(k, [(1.9, -1.9), (1.9, 0.3), (3.0, 0.3), (3.0, 1.0)], 2.45)
    # lights: cool blue working light
    kb.ceiling_lamp(k, -1.3, -1.3, 2.6, 1.0)
    kb.ceiling_lamp(k, 1.3, 1.3, 2.6, 1.0)
    k.light(-2.0, 2.0, 2.2, (110, 190, 255), 40.0, 4.0)
    k.light(2.0, -2.0, 2.2, (110, 190, 255), 40.0, 4.0)
    k.light(0.0, 0.0, 2.3, (230, 240, 255), 60.0, 6.0)
    k.light(0.0, 0.0, 1.85, (110, 190, 255), 20.0, 2.5)
    k.focus = (-0.9, 0.9, 0.9)
