# A woman in Plastic Aqua-Armour, without the helmet, for battles above water: see aquanaut.py.
import os
exec(compile(open(os.path.join(os.path.dirname(__file__), "aquanaut.py"), encoding="utf8").read(), "aquanaut.py", "exec"))


def build(cell):
    return build_with(cell, "1", True, land=True)
