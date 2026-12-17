# The Displacer with its sonic turret: see displacer.py.
exec(compile(open(__file__.replace("tank01s.py", "displacer.py"), encoding="utf8").read(), "displacer.py", "exec"))


def build(cell):
    return build_with(sonic, cell)
