"""Downward-facing scan optics fitted flush to the Laboratory scanner head."""
import math
import bmesh


def _annulus(k, x, y, z0, z1, inner_radius, outer_radius, mat, name, segments=40):
    """Closed annular mesh with no overlapping caps in its optical aperture."""
    bm = bmesh.new()
    loops = []
    for z, radius in ((z0, outer_radius), (z1, outer_radius),
                      (z1, inner_radius), (z0, inner_radius)):
        loops.append([bm.verts.new((x + radius * math.cos(math.tau * i / segments),
                                    y + radius * math.sin(math.tau * i / segments), z))
                      for i in range(segments)])
    bottom_outer, top_outer, top_inner, bottom_inner = loops
    for i in range(segments):
        j = (i + 1) % segments
        bm.faces.new((bottom_outer[i], bottom_outer[j], top_outer[j], top_outer[i]))
        bm.faces.new((top_inner[i], top_inner[j], bottom_inner[j], bottom_inner[i]))
        bm.faces.new((top_outer[i], top_outer[j], top_inner[j], top_inner[i]))
        bm.faces.new((bottom_inner[i], bottom_inner[j], bottom_outer[j], bottom_outer[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return k._obj(name, bm, mat, True, 0.0)


def add_scanner_detail(k):
    """Build a connected optical module below the original scanner window."""
    x, y = 0.35, 0.10

    # The original head's underside is z=1.615 m. The tapered housing seats
    # against that face; its open underside leaves the emitter and lens faces
    # exposed to a camera below the unit.
    k.lathe(x, y, [(1.615, 0.0), (1.615, 0.105), (1.598, 0.105),
                   (1.598, 0.054), (1.615, 0.054), (1.615, 0.0)],
            "steel_dark", 48, "scanner_optical_housing")
    _annulus(k, x, y, 1.594, 1.599, 0.048, 0.052,
             "fluid_teal", "scanner_lens_seal")
    k.cyl(x, y, 1.592, 1.596, 0.047, "glass", 40,
          name="scanner_lens")
    k.cyl(x, y, 1.591, 1.593, 0.032, "led_green", 32,
          name="scanner_scan_aperture")

    # Eight independent downward-facing rangefinders. Their windows protrude
    # 4 mm below the housing face, so the colored apertures remain visible.
    for i in range(8):
        angle = i * math.tau / 8.0
        px, py = x + 0.078 * math.cos(angle), y + 0.078 * math.sin(angle)
        k.cyl(px, py, 1.591, 1.598, 0.011, "steel", 16,
              name="scanner_rangefinder_bezel")
        k.cyl(px, py, 1.588, 1.591, 0.007,
              "led_amber" if i == 0 else "led_green", 16,
              name="scanner_rangefinder_lens")

    # Repeated instrument colors and controls on the original mast, plus a
    # protected service conduit following its existing cable path.
    for height, material in ((0.99, "led_amber"),
                             (1.065, "led_green"),
                             (1.14, "fluid_teal")):
        k.box(1.506, 0.82, height, 1.510, 0.94, height + 0.027,
              material, 0.002, "scanner_status_window")
    k.box(1.508, 0.803, 1.28, 1.514, 0.817, 1.38,
          "steel", 0.002, "scanner_switch_rail")
    for i in range(3):
        z = 1.297 + i * 0.032
        k.box(1.514, 0.828, z, 1.518, 0.848, z + 0.014,
              "led_green" if i == 0 else "steel_dark", 0.001, "scanner_switch")

    k.pipe([(1.48, 0.68, 0.22), (1.48, 0.68, 0.43),
            (1.48, 0.69, 1.38), (1.50, 0.72, 1.53)],
           0.009, "steel_dark", 2, "scanner_service_conduit")
