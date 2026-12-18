"""The alien sub's deck: a brown metal floor plate. Its middle is a shallow round boss rising in low, soft steps of
nearly the same brown, ringed by a faint dark-blue band, with a dim warm glow at its very centre; seams along the
plate's north and west edges where the plates meet. Kept subtle, as the game's picture is: a pattern in the metal,
not a target."""


def build(k):
    k.material("deck", (110, 66, 32), 0.15, 0.55)
    k.material("deck_step", (122, 74, 34), 0.15, 0.55)
    k.material("deck_step2", (136, 84, 38), 0.15, 0.55)
    k.material("deck_ring", (84, 58, 52), 0.15, 0.55)
    k.material("deck_core", (176, 104, 40), 0.1, 0.5, 0.12)
    k.block(0.0, 0.0, -0.04, 1.0, 1.0, 0.0, "deck", 0.01, name="plate")
    for e0, s0, e1, s1 in ((0, 0, 1, 0.01), (0, 0, 0.01, 1)): # seams on its north and west edges
        k.panel(e0, s0, e1, s1, 0.0, "black", 0.002)
    k.turned(0.5, 0.5, [(0.0, 0.40), (0.002, 0.40), (0.002, 0.36), (0.0, 0.36)], "deck_ring", name="ring")
    # a shallow boss in soft steps: each a hair higher and a shade lighter toward the middle
    k.turned(0.5, 0.5, [(0.0, 0.34), (0.001, 0.335), (0.001, 0.0)], "deck_step", verts=48, name="boss")
    k.turned(0.5, 0.5, [(0.0, 0.22), (0.002, 0.215), (0.002, 0.0)], "deck_step2", verts=48, name="boss_inner")
    k.turned(0.5, 0.5, [(0.0, 0.10), (0.003, 0.095), (0.004, 0.0)], "deck_core", name="core")
