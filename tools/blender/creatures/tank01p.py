# The Displacer with its torpedoes turret: see displacer.py.
exec(compile(open(__file__.replace("tank01p.py", "displacer.py"), encoding="utf8").read(), "displacer.py", "exec"))


def build(cell):
    return build_with(torpedoes, cell)
