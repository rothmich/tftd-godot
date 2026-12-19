"""Living Quarters: bunks for the aquanauts and staff along the west wall, lockers, a mess table and a galley to the
north-east, a lounge with a big screen to the south-east; green-grey floor tiles, sage lining (as the game's picture
has it: bunks down the left side, a green floor, tables to the right)."""
import importlib.util, math, os

_spec = importlib.util.spec_from_file_location(
    "base_kit_for_Living_Quarters", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "kit_base.py"))
kb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(kb)


def bunk(k, blanket=("fabric_blue", "fabric_teal")):
    """A two-tier bunk 2.0 m along x (head to -x, against a west wall), 0.9 wide; its ladder on the -y side."""
    L, W = 2.0, 0.9
    for x in (-L / 2, L / 2 - 0.05):
        for y in (-W / 2, W / 2 - 0.05):
            k.box(x, y, 0.0, x + 0.05, y + 0.05, 1.85, "hull_dark", 0.0, "bunk_post")
    k.box(-L / 2, -W / 2, 0.2, -L / 2 + 0.05, W / 2, 1.8, "hull", 0.0, "bunk_head")
    for z, cover in ((0.3, blanket[0]), (1.25, blanket[1])):
        k.box(-L / 2, -W / 2, z, L / 2, W / 2, z + 0.12, "hull_dark", 0.0, "bunk_frame")
        k.box(-L / 2 + 0.06, -W / 2 + 0.05, z + 0.12, L / 2 - 0.06, W / 2 - 0.05, z + 0.26, "mattress", 0.04, "mattress")
        k.box(-L / 2 + 0.1, -0.3, z + 0.26, -L / 2 + 0.5, 0.3, z + 0.36, "white", 0.05, "pillow")
        k.box(-L / 2 + 0.7, -W / 2 + 0.02, z + 0.2, L / 2 - 0.03, W / 2 - 0.02, z + 0.3, cover, 0.04, "blanket")
        k.box(-L / 2 + 0.66, -W / 2 + 0.02, z + 0.27, -L / 2 + 0.78, W / 2 - 0.02, z + 0.31, "white", 0.02, "sheet_fold")
        k.box(-L / 2 + 0.06, -0.1, z + 0.55, -L / 2 + 0.1, 0.1, z + 0.62, "lamp", 0.0, "reading_lamp")
    # the upper bunk's guard rail and the ladder
    k.box(-0.4, -W / 2, 1.55, L / 2, -W / 2 + 0.04, 1.6, "steel", 0.0, "bunk_guard")
    for x in (0.55, 0.85):
        k.box(x, -W / 2 - 0.06, 0.0, x + 0.04, -W / 2 - 0.02, 1.6, "steel", 0.0, "ladder_side")
    for i in range(4):
        k.box(0.55, -W / 2 - 0.06, 0.4 + i * 0.32, 0.89, -W / 2 - 0.02, 0.43 + i * 0.32, "steel", 0.0, "ladder_rung")
    k.box(-L / 2 + 0.2, -W / 2 + 0.02, 0.04, L / 2 - 0.2, -W / 2 + 0.06, 0.26, "hull_light", 0.0, "bunk_drawer")


def sofa(k, w=2.0, mat="fabric_red"):
    """A low sofa w wide, sitting to -y."""
    k.box(-w / 2, -0.4, 0.0, w / 2, 0.4, 0.38, "hull_dark", 0.02, "sofa_base")
    n = 3
    cw = (w - 0.3) / n
    for i in range(n):
        x = -w / 2 + 0.15 + i * cw
        k.box(x + 0.01, -0.4, 0.38, x + cw - 0.01, 0.2, 0.5, mat, 0.05, "cushion")
        k.box(x + 0.01, 0.18, 0.4, x + cw - 0.01, 0.4, 0.92, mat, 0.06, "back_cushion")
    k.box(-w / 2, -0.4, 0.0, -w / 2 + 0.15, 0.4, 0.66, mat, 0.05, "sofa_arm")
    k.box(w / 2 - 0.15, -0.4, 0.0, w / 2, 0.4, 0.66, mat, 0.05, "sofa_arm")


def galley(k, w=2.0):
    """A galley counter w wide against a wall (+y): cupboards, a sink, a hob, wall cupboards, a coffee machine."""
    k.box(-w / 2, -0.3, 0.0, w / 2, 0.3, 0.86, "white", 0.01, "counter")
    k.box(-w / 2 - 0.02, -0.32, 0.86, w / 2 + 0.02, 0.32, 0.92, "steel", 0.01, "counter_top")
    for i in range(4):
        x = -w / 2 + 0.05 + i * (w - 0.1) / 4
        k.box(x + 0.02, -0.31, 0.1, x + (w - 0.1) / 4 - 0.02, -0.3, 0.8, "hull_light", 0.0, "cupboard_door")
        k.box(x + 0.1, -0.33, 0.68, x + 0.3, -0.31, 0.71, "steel_dark", 0.0, "cupboard_handle")
    k.box(-0.65, -0.2, 0.86, -0.15, 0.15, 0.925, "steel_dark", 0.0, "sink")
    k.box(-0.6, -0.15, 0.87, -0.2, 0.1, 0.926, "black", 0.0, "sink_hole")
    k.pipe([(-0.4, 0.22, 0.92), (-0.4, 0.22, 1.15), (-0.4, 0.05, 1.15)], 0.02, "steel", "tap")
    for i in range(2):
        for j in range(2):
            k.column(0.25 + i * 0.25, -0.12 + j * 0.25, 0.09, 0.92, 0.93, "black", 12, name="hob_ring")
    k.box(0.68, -0.05, 0.92, 0.95, 0.25, 1.28, "gunmetal", 0.02, "coffee_machine")
    k.box(0.72, -0.06, 1.16, 0.84, -0.04, 1.22, "glow_red", 0.0, "coffee_lamp")
    k.column(0.8, 0.0, 0.04, 0.95, 1.05, "white", 10, name="mug")
    k.box(-w / 2, -0.05, 1.45, w / 2, 0.3, 2.05, "hull_light", 0.02, "wall_cupboards")
    for i in range(4):
        x = -w / 2 + i * w / 4
        k.box(x + 0.03, -0.06, 1.48, x + w / 4 - 0.03, -0.05, 2.02, "cream", 0.0, "wall_cupboard_door")
    k.box(-w / 2 + 0.05, 0.1, 1.42, w / 2 - 0.05, 0.25, 1.45, "lamp", 0.0, "under_light")


def table_round(k, r=0.6):
    k.column(0, 0, 0.3, 0.0, 0.04, "gunmetal", 16, name="table_foot")
    k.column(0, 0, 0.06, 0.04, 0.72, "steel", 10, name="table_post")
    k.column(0, 0, r, 0.72, 0.76, "cream", 28, name="table_top")
    k.column(0, 0, r + 0.02, 0.7, 0.72, "teal", 28, name="table_edge")
    k.column(0.15, 0.1, 0.04, 0.76, 0.86, "white", 10, name="cup")
    k.column(-0.2, -0.05, 0.12, 0.76, 0.78, "white", 14, name="plate")
    k.box(-0.1, 0.2, 0.76, 0.12, 0.36, 0.77, "orange", 0.0, "magazine")


def build(k):
    I = k.shell(1, floor="floor_green", lining="liner_green")
    # --- west: four bunks, heads to the wall, two each side of the west door
    for y in (1.35, 2.45, -1.35, -2.45):
        with k.at(-I + 1.0, y, 0.0):
            bunk(k, ("fabric_blue", "fabric_teal") if y > 0 else ("fabric_teal", "fabric_red"))
    k.light(-2.4, 1.9, 2.3, (255, 214, 170), 40.0, 4.0)
    k.light(-2.4, -1.9, 2.3, (255, 214, 170), 40.0, 4.0)
    with k.at(*k.on_wall("W")):
        kb.wall_pipes(k, -3.0, 3.0, 2.5, 2, 0.05, 0.13)
    # --- lockers on the north and south walls' west parts
    for side in ("N", "S"):
        x, y, yaw = k.on_wall(side, -1.95)
        with k.at(x, y - (0.25 if side == "N" else -0.25), yaw):
            kb.locker_row(k, 4, 0.5, 2.0, 0.5, "hull_light")
    # --- north-east: the galley and the mess table
    x, y, yaw = k.on_wall("N", 1.95)
    with k.at(x, y - 0.3, yaw):
        galley(k, 2.0)
    with k.at(1.9, 1.85):
        table_round(k, 0.6)
    for a in (0, 90, 180, 270):
        with k.at(1.9 + 0.85 * math.cos(math.radians(a)), 1.85 + 0.85 * math.sin(math.radians(a))):
            kb.stool(k, "fabric_red")
    x, y, yaw = k.on_wall("E", 1.75)
    with k.at(x - 0.2, y, yaw):
        kb.shelf(k, 1.3, 0.4, 1.8, 4, True, 7)
    kb.ceiling_lamp(k, 1.9, 1.85, 2.55, 1.2)
    # --- south-east: the lounge, a sofa facing a big screen on the east wall, a low table, a rug
    x, y, yaw = k.on_wall("E", -1.9)
    k.box(x - 0.08, y - 1.0, 0.75, x, y + 1.0, 1.95, "gunmetal", 0.01, "tv_case")
    k.quad((x - 0.085, y, 1.35), 1.85, 1.1, -90.0, "screen_map", 0.0, "tv_screen")
    k.box(x - 0.45, y - 0.8, 0.0, x - 0.05, y + 0.8, 0.45, "hull_dark", 0.02, "tv_cabinet")
    with k.at(0.95, -1.9, 90.0):
        sofa(k, 2.0, "fabric_red")
    k.box(1.55, -2.5, 0.0, 2.45, -1.3, 0.38, "wood", 0.02, "coffee_table")
    k.column(2.1, -1.7, 0.04, 0.38, 0.48, "white", 10, name="cup2")
    k.prism([(0.7, -3.1), (3.1, -3.1), (3.1, -0.85), (0.7, -0.85)], 0.0, 0.012, "navy", 0.0, "rug")
    kb.ceiling_lamp(k, 2.0, -1.9, 2.55, 1.2)
    # --- plants in the cut corners
    for cx, cy in ((3.0, 3.0), (3.0, -3.0), (-3.0, 3.25), (-3.0, -3.25)):
        if cx < 0:
            continue
        with k.at(cx, cy):
            kb.plant(k, 0.25, 1.0)
    # --- a notice board by the north door, a clock by the south door
    k.quad((-1.2, I - 0.01, 1.5), 0.8, 0.55, 0.0, "screen_text", 0.0, "notice")
    k.light(1.9, 1.85, 2.2, (255, 220, 170), 50.0, 5.0)
    k.light(2.0, -1.9, 2.2, (255, 220, 170), 50.0, 5.0)
    # --- where the staff go
    k.spot(1.9 + 0.85, 1.85, toward=(1.9, 1.85))
    k.spot(1.9, 1.0, toward=(1.9, 1.85))
    k.spot(1.95, 3.25, yaw=180.0)                       # at the galley, facing north
    k.spot(1.5, -1.9, toward=(4.0, -1.9))               # in front of the sofa, watching the screen
    k.spot(-1.95, 3.15, yaw=180.0)                      # at the north lockers
    k.spot(-1.95, -3.15, yaw=0.0)                       # at the south lockers
    k.spot(-1.7, -1.9, toward=(-3.0, -1.9))             # making a bunk
    k.spot(-1.7, 1.9, toward=(-3.0, 1.9))
    k.spot(3.0, 1.75, toward=(4.2, 1.75))               # at the shelves
    k.focus = (-1.0, 0.8, 0.9)
