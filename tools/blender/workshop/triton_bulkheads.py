"""Triton pressure door, open sill, posts and interior partitions."""

from aaa_forge import AAABench


def _box(
    bench,
    name: str,
    paint: str,
    gx0: float,
    gy0: float,
    gz0: float,
    gx1: float,
    gy1: float,
    gz1: float,
    bevel: float = 0.012,
    segs: int = 2,
    sharp: float = 36.0,
    rot: tuple[float, float, float] | None = None,
):
    """Add a bevelled watertight box to AAABench using glTF meter bounds."""
    x0, x1 = min(gx0, gx1), max(gx0, gx1)
    y0, y1 = -max(gz0, gz1), -min(gz0, gz1)
    z0, z1 = min(gy0, gy1), max(gy0, gy1)
    sx, sy, sz = x1 - x0, y1 - y0, z1 - z0
    if min(sx, sy, sz) < 1e-4:
        return None
    return bench.block(
        name,
        paint,
        ((x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5),
        (sx, sy, sz),
        bevel=min(bevel, sx * 0.38, sy * 0.38, sz * 0.38),
        segs=segs,
        sharp=sharp,
        rot=rot,
    )


def build_triton_16():
    """Closed West Watertight Bulkhead Pressure Door (glTF x:[0..0.219], y:[0..2.4], z:[0..2.0])."""
    b = AAABench("TRITON_16", "Triton West Bulkhead Pressure Door Closed")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    # The threshold and closed door share the same tile origin.
    _box(b, "Door_Wall_Slab", "hull_plate", 0.00, 0.00, 0.005, 0.125, 2.35, 1.995, bevel=0.008)
    _box(b, "Door_Wall_Coping", "hull_edge", 0.00, 2.31, 0.00, 0.155, 2.40, 2.00, bevel=0.008)
    _box(b, "Door_Wall_Kick", "hull_liner", 0.00, 0.00, 0.00, 0.160, 0.24, 2.00, bevel=0.008)
    _box(b, "Door_Hazard_Kick", "hazard_gold", 0.145, 0.21, 0.04, 0.166, 0.255, 1.96, bevel=0.003)

    # Jambs and lintel around the recessed door leaf.
    _box(b, "Door_Frame_N", "hull_edge", 0.11, 0.26, 0.15, 0.185, 2.21, 0.27, bevel=0.012)
    _box(b, "Door_Frame_S", "hull_edge", 0.11, 0.26, 1.79, 0.185, 2.21, 1.91, bevel=0.012)
    _box(b, "Door_Frame_Top", "hull_edge", 0.11, 2.08, 0.15, 0.188, 2.22, 1.91, bevel=0.012)
    _box(b, "Door_Leaf", "hull_teal", 0.095, 0.26, 0.27, 0.148, 2.08, 1.79, bevel=0.010)
    for ry in (0.68, 1.54):
        _box(b, f"Door_Rib_{ry:.2f}", "hull_edge", 0.138, ry - 0.055, 0.34, 0.172, ry + 0.055, 1.72, bevel=0.010)
    # Handwheel and amber lock indicator
    b.rattle("airlock_bulkhead_wheel", "steel", (0.176, -1.03, 1.08), (0.38, 0.38, 0.075), rot=(0, 90, 0))
    _box(b, "Door_Status_Bezel", "hull_liner", 0.172, 2.10, 0.84, 0.205, 2.20, 1.22, bevel=0.006)
    _box(b, "Door_Status_Lamp", "glow_amber", 0.194, 2.125, 0.90, 0.214, 2.175, 1.16, bevel=0.005)
    # Four locking dogs sit along the jambs.
    for gz in (0.21, 1.85):
        for gy in (0.65, 1.50):
            _box(b, f"Door_Dog_{gz:.2f}_{gy:.2f}", "steel", 0.170, gy - 0.045, gz - 0.032, 0.208, gy + 0.045, gz + 0.032, bevel=0.006)
    b.export_stage({"category": "troop_craft_triton"})


def build_triton_17():
    """Open West Door Threshold Sill (glTF x:[0..0.186], y:[0..0.156], z:[0..2.0])."""
    b = AAABench("TRITON_17", "Triton West Bulkhead Door Threshold Open")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    # Keep the low sill when the door is open.
    _box(b, "Sill_Base", "hull_liner", 0.00, 0.00, 0.00, 0.170, 0.105, 2.00, bevel=0.010)
    _box(b, "Sill_Tread", "steel", 0.006, 0.100, 0.01, 0.136, 0.154, 1.99, bevel=0.008)
    _box(b, "Sill_Hazard", "hazard_gold", 0.136, 0.088, 0.03, 0.176, 0.120, 1.97, bevel=0.005)
    _box(b, "Sill_Track_Rail", "gunmetal", 0.158, 0.00, 0.01, 0.184, 0.045, 1.99, bevel=0.005)
    # Anti-slip cross tread cleats & retainer bolts
    for i in range(10):
        gz = 0.12 + i * 0.195
        _box(b, f"Tread_Cleat_{i}", "hull_edge", 0.022, 0.144, gz - 0.024, 0.120, 0.156, gz + 0.024, bevel=0.004)
        b.lathe_z(f"Sill_Bolt_{i}", "chrome", [(0.014, 0.080), (0.012, 0.114)], center=(0.156, -gz, 0.0), segs=8)
    b.export_stage({"category": "troop_craft_triton"})


def build_triton_42():
    """Corner Structural Bulkhead Post (glTF x:[-0.004..0.113], y:[0..2.4], z:[-0.004..0.113])."""
    b = AAABench("TRITON_42", "Triton Bulkhead Corner Structural Stanchion")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    _box(b, "Post_Foot", "hull_liner", 0.00, 0.00, 0.00, 0.110, 0.18, 0.110, bevel=0.008)
    _box(b, "Post_Shaft", "hull_plate", 0.004, 0.16, 0.004, 0.098, 2.31, 0.098, bevel=0.010)
    _box(b, "Post_Band_Low", "hull_edge", 0.00, 0.62, 0.00, 0.110, 0.72, 0.110, bevel=0.008)
    _box(b, "Post_Band_Mid", "steel", 0.00, 1.12, 0.00, 0.112, 1.24, 0.112, bevel=0.008)
    _box(b, "Post_Band_Hi", "hull_edge", 0.00, 1.72, 0.00, 0.110, 1.82, 0.110, bevel=0.008)
    _box(b, "Post_Cap", "hull_edge", 0.00, 2.29, 0.00, 0.112, 2.40, 0.112, bevel=0.008)
    # Bolted diagonal tie bosses
    for gy in (0.42, 0.94, 1.48, 2.02):
        b.sphere_sculpt(f"Post_Bolt_{gy:.2f}", "chrome", (0.098, -0.098, gy), (0.015, 0.015, 0.015), segs=10, rings_v=6)
    b.export_stage({"category": "troop_craft_triton"})


def build_triton_43():
    """Bulkhead Skirting End-Stub (glTF x:[1.891..2.009], y:[0..0.648], z:[-0.004..0.113])."""
    b = AAABench("TRITON_43", "Triton Bulkhead Skirting End-Stub")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    _box(b, "Stub_Foot", "hull_liner", 1.896, 0.00, 0.00, 2.004, 0.20, 0.108, bevel=0.008)
    _box(b, "Stub_Band", "hull_teal", 1.902, 0.19, 0.004, 2.002, 0.39, 0.102, bevel=0.008)
    _box(b, "Stub_Body", "hull_plate", 1.902, 0.38, 0.004, 2.002, 0.62, 0.102, bevel=0.010)
    _box(b, "Stub_Cap", "hull_edge", 1.896, 0.60, 0.00, 2.004, 0.648, 0.108, bevel=0.008)
    _box(b, "Stub_Trim", "hazard_gold", 1.894, 0.17, 0.01, 2.006, 0.21, 0.100, bevel=0.004)
    b.export_stage({"category": "troop_craft_triton"})


def build_triton_44():
    """North Troop-Bay Partition Bulkhead (glTF x:[0..2.0], y:[0..2.4], z:[0..0.189])."""
    b = AAABench("TRITON_44", "Triton North Troop-Bay Partition Bulkhead")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    # Main ribbed marine-titanium interior partition wall
    _box(b, "Part_Slab", "hull_plate", 0.00, 0.00, 0.00, 1.92, 2.34, 0.130, bevel=0.008)
    _box(b, "Part_Coping", "hull_edge", 0.00, 2.31, 0.00, 2.00, 2.40, 0.156, bevel=0.008)
    _box(b, "Part_EndPost", "hull_edge", 1.90, 0.00, 0.00, 2.00, 2.34, 0.160, bevel=0.008)
    _box(b, "Part_Kick", "hull_liner", 0.00, 0.00, 0.00, 1.92, 0.16, 0.154, bevel=0.006)
    # Structural vertical stiffener ribs & recessed equipment panels
    for gx in (0.06, 0.96, 1.84):
        _box(b, f"Part_Rib_{gx:.2f}", "hull_edge", gx - 0.032, 0.14, 0.11, gx + 0.032, 2.32, 0.168, bevel=0.008)
    for gx0, gx1, idx in ((0.14, 0.88, 0), (1.04, 1.76, 1)):
        _box(b, f"Part_Pan_{idx}", "hull_teal", gx0, 0.30, 0.120, gx1, 1.98, 0.148, bevel=0.010)
    # Brushed steel horizontal grab rail + copper hydraulic conduit
    _box(b, "Part_GrabRail", "steel", 0.08, 1.10, 0.140, 1.84, 1.16, 0.180, bevel=0.008)
    b.capsule("Part_Conduit", "copper", (0.06, -0.160, 2.14), (1.88, -0.160, 2.14), 0.018, 0.018, segs=10, rings_cap=2)
    b.export_stage({"category": "troop_craft_triton"})


def build_triton_45():
    """West Viewing-Port Bulkhead (glTF x:[0..0.219], y:[0..2.4], z:[0..2.0])."""
    b = AAABench("TRITON_45", "Triton West Viewing-Port Bulkhead")
    b.set_node("Hull", (0.0, 0.0, 0.0))
    # Main watertight bulkhead slab + coping + kickplate
    _box(b, "Port_Wall_Slab", "hull_plate", 0.00, 0.00, 0.005, 0.125, 2.35, 1.995, bevel=0.008)
    _box(b, "Port_Wall_Coping", "hull_edge", 0.00, 2.31, 0.00, 0.155, 2.40, 2.00, bevel=0.008)
    _box(b, "Port_Wall_Kick", "hull_liner", 0.00, 0.00, 0.00, 0.160, 0.24, 2.00, bevel=0.008)
    _box(b, "Port_Hazard", "hazard_gold", 0.145, 0.21, 0.04, 0.166, 0.255, 1.96, bevel=0.003)

    # Armored observation viewport bezel + rubber gasket + dark reflective pressure glass + mullions
    _box(b, "Viewport_Bezel", "hull_edge", 0.115, 1.38, 0.11, 0.188, 1.84, 1.62, bevel=0.014)
    _box(b, "Viewport_Gasket", "hull_liner", 0.155, 1.44, 0.17, 0.198, 1.78, 1.56, bevel=0.008)
    _box(b, "Viewport_Glass", "canopy_glass", 0.175, 1.48, 0.21, 0.205, 1.74, 1.52, bevel=0.004)
    for gz in (0.64, 1.09):
        _box(b, f"Viewport_Mullion_{gz:.2f}", "hull_edge", 0.178, 1.46, gz - 0.024, 0.212, 1.76, gz + 0.024, bevel=0.005)

    # Twin horizontal blast-stiffening ribs + central vertical plate seam + pressure gauges
    for gy in (0.66, 1.06):
        _box(b, f"Blast_Rib_{gy:.2f}", "hull_edge", 0.118, gy - 0.042, 0.00, 0.176, gy + 0.042, 2.00, bevel=0.010)
        _box(b, f"Blast_Groove_{gy:.2f}", "hull_liner", 0.118, gy - 0.068, 0.00, 0.146, gy - 0.042, 2.00, bevel=0.003)
    _box(b, "Vert_Seam", "hull_liner", 0.118, 0.24, 0.985, 0.142, 2.31, 1.015)
    b.rattle("dive_gauge", "brass", (0.172, -1.78, 1.68), (0.14, 0.14, 0.04), rot=(0, 90, 0))
    b.rattle("dive_gauge", "steel", (0.172, -1.78, 1.48), (0.14, 0.14, 0.04), rot=(0, 90, 0))
    b.export_stage({"category": "troop_craft_triton"})


RECIPES = {
    "TRITON_16": (build_triton_16, 1.15, 0x347CB660),
    "TRITON_17": (build_triton_17, 1.15, 0x5ADDB756),
    "TRITON_42": (build_triton_42, 1.35, 0x4B309F55),
    "TRITON_43": (build_triton_43, 1.35, 0x27B0A798),
    "TRITON_44": (build_triton_44, 1.15, 0x1E20F5B1),
    "TRITON_45": (build_triton_45, 1.15, 0x1D2F6CE1),
}
