"""Blue sparkles of loose energy in the sub: small glowing star glints and short bright streaks hanging low along
the tile's north and west walls, a few more floating higher up. (Its picture animates: model frame 0.)"""
import math


def glint(k, e, s, u, r, mat="spark"):
    """A four-pointed star: a bright core and two thin crossed rays, upright and across."""
    k.ball(e, s, u, r * 0.35, "spark_core", name="glint_core")
    k.bar((e, s, u - r / 0.6 * 0.5), (e, s, u + r / 0.6 * 0.5), r * 0.12, mat, 8, name="ray")
    d = r * 0.7 / math.sqrt(2)
    k.bar((e - d, s + d, u), (e + d, s - d, u), r * 0.12, mat, 8, name="ray")


def build(k):
    k.material("spark", (45, 158, 193), 0.0, 0.4, 1.5)
    k.material("spark_core", (150, 230, 245), 0.0, 0.3, 3.0)
    k.material("spark_dim", (15, 80, 155), 0.0, 0.5, 1.0)
    # low along the north wall
    glint(k, 0.46, 0.05, 0.19, 0.12)
    k.bar((0.48, 0.05, 0.16), (0.74, 0.05, 0.05), 0.008, "spark", name="streak")
    k.bar((0.74, 0.05, 0.05), (0.86, 0.05, 0.0), 0.006, "spark_dim", name="streak")
    glint(k, 0.93, 0.05, 0.3, 0.1)
    k.ball(0.97, 0.05, 0.03, 0.012, "spark_dim", name="mote")
    # low along the west wall
    glint(k, 0.05, 0.24, 0.06, 0.1)
    k.bar((0.05, 0.24, 0.06), (0.05, 0.55, 0.15), 0.008, "spark", name="streak")
    k.bar((0.05, 0.56, 0.06), (0.05, 0.56, 0.3), 0.008, "spark", name="streak")
    k.ball(0.05, 0.56, 0.2, 0.016, "spark_core", name="mote")
    # floating higher
    glint(k, 0.3, 0.45, 0.79, 0.1, "spark_dim")
    k.ball(0.2, 0.48, 0.5, 0.012, "spark", name="mote")
    k.ball(0.6, 0.2, 0.95, 0.012, "spark_dim", name="mote")
