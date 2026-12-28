"""Build two optional, detailed replacement crew stations for Triton tiles 38 and 39.

Run from the checkout root with Blender 5.3.

    blender -b --factory-startup --python-exit-code 1 \
      --python tools/blender/terrain/triton_stations.py -- cache/triton-seat-review/detailed

Pass a dedicated output directory after ``--``. The generator writes two GLBs,
two editable Blender files, and a JSON geometry report beneath its models
folder. It never defaults to cache/terrain. The source tile scripts remain the
default until the generated GLBs are deliberately installed into that cache.
"""

import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

TILE_X = 2.0
TILE_Y = 2.0
LEVEL_Y = 2.4
COLORS = {
    "ceramic": ((0.37, 0.51, 0.55), 0.35, 0.34),
    "frame": ((0.07, 0.126, 0.158), 0.69, 0.3),
    "alloy": ((0.42, 0.51, 0.53), 0.82, 0.25),
    "trim": ((0.011, 0.021, 0.034), 0.12, 0.47),
    "pad": ((0.052, 0.185, 0.216), 0.07, 0.64),
    "web": ((0.125, 0.25, 0.256), 0.14, 0.61),
    "signal": ((0.95, 0.267, 0.038), 0.34, 0.32),
    "indicator": ((0.023, 0.75, 0.77), 0.05, 0.18),
}
palette: dict[str, bpy.types.Material] = {}


def finish(obj, title, mat, edge=0.0):
    obj.name = title
    obj.data.materials.append(palette[mat])
    if edge:
        mod = obj.modifiers.new("Machined radius", "BEVEL")
        mod.width = edge
        mod.segments = 4
        mod.harden_normals = True
        mod = obj.modifiers.new("Panel normals", "WEIGHTED_NORMAL")
        mod.keep_sharp = True
    for face in obj.data.polygons:
        face.use_smooth = True
    return obj


def block(title, mat, loc, size, radius, angle=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    obj = bpy.context.object
    obj.data.transform(Matrix.Diagonal(Vector((*size, 1))))
    obj.rotation_euler.x = angle
    return finish(obj, title, mat, radius)


def lathe(title, mat, loc, radius, height, bevel=0.004, axis="z", count=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=count, radius=radius, depth=height, location=loc)
    obj = bpy.context.object
    if axis == "x":
        obj.rotation_euler.y = math.pi / 2
    if axis == "y":
        obj.rotation_euler.x = math.pi / 2
    return finish(obj, title, mat, bevel)


def loft(title, mat, rings, bevel):
    """Rounded rectangular vertical sections with a padded, sloped profile."""
    vertices = []
    faces = []
    for z, y, width, depth, radius in rings:
        for quadrant, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
            for step in range(6):
                angle = (quadrant + step / 5) * math.pi / 2
                vertices.append((sx * (width - radius) + radius * math.cos(angle),
                                 y + sy * (depth - radius) + radius * math.sin(angle), z))
    around = 24
    for row in range(len(rings) - 1):
        for column in range(around):
            start = row * around + column
            next_column = row * around + (column + 1) % around
            faces.append((start, next_column, next_column + around, start + around))
    faces.extend([tuple(reversed(range(around))), tuple(range(len(vertices) - around, len(vertices)))])
    mesh = bpy.data.meshes.new(title)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(title, mesh)
    bpy.context.collection.objects.link(obj)
    return finish(obj, title, mat, bevel)


def _materials():
    palette.clear()
    for key, (rgb, metal, roughness) in COLORS.items():
        material = bpy.data.materials.new("station_" + key)
        material.diffuse_color = (*rgb, 1)
        material.use_nodes = True
        node = material.node_tree.nodes.get("Principled BSDF")
        node.inputs["Base Color"].default_value = (*rgb, 1)
        node.inputs["Roughness"].default_value = roughness
        node.inputs["Metallic"].default_value = metal
        palette[key] = material


def build(number):
    if number not in (38, 39):
        raise ValueError("Only the two Triton seat tiles are supported")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _materials()
    pilot = number == 38
    height = 1.727814 if pilot else 1.895814
    tilt = 0.235 if pilot else 0.142
    off = 0.763763 if pilot else 0.59
    nose = 0.63 if pilot else 0.59
    center = Vector((1.36 if pilot else 1.40, -1.24, 0))
    rotation = Matrix.Rotation(math.pi / 2 if pilot else 0, 4, "Z")

    # Wide, low, multi-stage deck swivel with a visible flange and ten deck bolts.
    for z, radius, thickness, material in [
        (0.037, 0.372, 0.074, "frame"), (0.085, 0.311, 0.031, "alloy"),
        (0.155, 0.259, 0.131, "frame"), (0.21, 0.266, 0.025, "trim"),
        (0.32, 0.176, 0.234, "alloy"), (0.398, 0.191, 0.044, "trim"),
        (0.485, 0.237, 0.15, "frame"), (0.55, 0.32, 0.048, "alloy"),
    ]:
        lathe("Swivel carriage", material, (0, 0, z), radius, thickness, 0.009, count=48)
    for index in range(10):
        angle = 2 * math.pi * index / 10
        lathe("Deck anchor", "alloy", (0.335 * math.cos(angle), 0.335 * math.sin(angle), 0.081),
              0.019, 0.016, 0.002, count=6)
    for index in range(7):
        lathe("Isolation bellows", "trim", (0, 0, 0.23 + index * 0.023), 0.207, 0.018, 0.005)

    # Deep bucket, layered edge seal and three separately shaped cushions.
    loft("Bucket shell", "ceramic", [
        (0.56, 0, 0.355, 0.358, 0.11), (0.59, -0.025, 0.421, 0.461, 0.135),
        (0.65, (0.397 - nose) * 0.5, 0.518, (nose + 0.397) * 0.5, 0.142),
        (0.72, (0.397 - nose) * 0.5, 0.518, (nose + 0.397) * 0.5, 0.142),
    ], 0.014)
    depth = nose - 0.04
    loft("Elastomer welt", "trim", [
        (0.714, (0.334 - depth) * 0.5, 0.477, (depth + 0.334) * 0.5, 0.105),
        (0.76, (0.334 - depth) * 0.5, 0.481, (depth + 0.334) * 0.5, 0.113),
    ], 0.012)
    for index in range(3):
        span = (depth + 0.28) / 3
        block("Contour bolster", "pad", (0, -depth + span * (index + 0.5), 0.79 - index * 0.007),
              (0.903, span - 0.006, 0.115), 0.049, -0.021)

    # Continuous pressurized seat back with individually recessed rib and seam detail.
    low = 0.295
    middle = low + tilt * (height - 0.91)

    def rake(z):
        return low + tilt * (z - 0.75)

    angle = -math.atan(tilt)
    loft("Pressure shell", "ceramic", [
        (0.626, 0.315, 0.382, 0.079, 0.069), (0.763, rake(0.763), 0.479, 0.103, 0.09),
        (1.03, rake(1.03), 0.472, 0.128, 0.116),
        (height - 0.328, middle, 0.51, 0.107, 0.094),
        (height - 0.192, rake(height - 0.192), 0.446, 0.102, 0.088),
        (height - 0.148, rake(height - 0.148), 0.331, 0.087, 0.08),
    ], 0.017)
    for index in range(4):
        section = (height - 1.065) / 4
        z = 0.832 + section * (index + 0.5)
        block("Thoracic pad", "pad", (0, rake(z) - 0.14, z),
              (0.744 + (0.028 if index >= 2 else 0), 0.144, section - 0.005), 0.048, angle)
        block("Rear shell inset", "frame", (0, rake(z) + 0.113, z),
              (0.635, 0.04, section - 0.012), 0.019, angle)
    block("Cervical support", "frame", (0, off - 0.108, height - 0.157), (0.526, 0.216, 0.265), 0.07)
    block("Headrest", "pad", (0, off - 0.25, height - 0.112), (0.573, 0.213, 0.224), 0.076)
    block("Carry recess", "trim", (0, off - 0.008, height - 0.136), (0.313, 0.016, 0.081), 0.007)
    block("Carry grip", "alloy", (0, off - 0.012, height - 0.156), (0.271, 0.024, 0.029), 0.009)
    for side in (-1, 1):
        for z, delta_y, width, depth_y, tall, material in [
            ((height - 0.24 + 0.826) / 2, -0.212, 0.084, 0.024,
             (height - 1.05) * math.sqrt(1 + tilt**2), "trim"),
            (height - 0.369, -0.228, 0.117, 0.042, 0.193, "web"),
            (1.045, -0.236, 0.095, 0.032, 0.061, "alloy"),
            (1.044, -0.253, 0.064, 0.012, 0.027, "trim"),
        ]:
            block("Shoulder restraint", material, (side * 0.247, rake(z) + delta_y, z),
                  (width, depth_y, tall), min(0.011, depth_y * 0.45), angle)
        block("Reel cap", "frame", (side * 0.246, rake(height - 0.24) - 0.112, height - 0.241),
              (0.133, 0.236, 0.062), 0.025, angle)
        block("Side wing", "web", (side * 0.408, rake(1.13) - 0.124, 1.13), (0.115, 0.192, 0.55), 0.05, angle)
        block("Arm bracket", "frame", (side * 0.49, 0.117, 0.885), (0.095, 0.131, 0.402), 0.032, -0.16)
        lathe("Arm-rest pivot", "alloy", (side * 0.479, 0.08, 0.79), 0.056, 0.038,
              0.008, axis="x", count=24)
        block("Padded arm rest", "pad", (side * 0.49, -0.03, 0.69), (0.167, 0.44, 0.076), 0.036)
        for z in (0.74, 0.78):
            lathe("Panel fastener", "signal", (side * 0.49, -0.22, z), 0.017, 0.02,
                  0.002, axis="x", count=12)

    # Five-point buckle, visible release key and restrained occupant belt.
    for side in (-1, 1):
        block("Lap belt", "web", (side * 0.18, 0.025, 0.887), (0.37, 0.044, 0.041), 0.012, side * 0.14)
        block("Buckle jaw", "alloy", (side * 0.092, -0.018, 0.894), (0.061, 0.08, 0.048), 0.011)
    block("Buckle housing", "frame", (0, -0.007, 0.902), (0.145, 0.085, 0.07), 0.018)
    block("Release key", "signal", (0, -0.053, 0.905), (0.076, 0.011, 0.028), 0.004)

    for obj in list(bpy.context.scene.objects):
        obj.matrix_world = Matrix.Translation(center) @ rotation @ obj.matrix_world
    bpy.context.view_layer.update()
    return list(bpy.context.scene.objects)


def _export(path, objects):
    bpy.context.view_layer.objects.active = objects[0]
    for obj in objects:
        obj.select_set(True)
    bpy.ops.object.convert(target="MESH")
    bpy.ops.object.join()
    obj = bpy.context.object
    obj.name = "Triton crew station"
    # Keep all station finishes in the GLB. The game can use the surface
    # materials for this object while its surrounding hull remains map-painted.
    obj.data.calc_loop_triangles()
    local_vertices = [v.co.copy() for v in obj.data.vertices]
    world_vertices = [obj.matrix_world @ vertex for vertex in local_vertices]
    def bounds(vertices):
        return {
            "min": [round(min(vertex[i] for vertex in vertices), 6) for i in range(3)],
            "max": [round(max(vertex[i] for vertex in vertices), 6) for i in range(3)],
        }
    record = {
        "vertices": len(obj.data.vertices),
        "triangles": len(obj.data.loop_triangles),
        "materials": sorted({m.name for m in obj.data.materials}),
        "bounds_local": bounds(local_vertices),
        "bounds_world_blender_axes": bounds(world_vertices),
    }
    world_bounds = record["bounds_world_blender_axes"]
    if (world_bounds["min"][0] < -0.001 or world_bounds["max"][0] > TILE_X + 0.001
            or world_bounds["min"][1] < -TILE_Y - 0.001 or world_bounds["max"][1] > 0.001
            or world_bounds["min"][2] < -0.001 or world_bounds["max"][2] > LEVEL_Y + 0.001):
        raise ValueError(f"{obj.name} exceeds its terrain tile/level: {world_bounds}")
    bpy.ops.export_scene.gltf(filepath=str(path), export_format="GLB", use_selection=True,
                             export_texcoords=False, export_normals=True)
    return record


def output_dir(args=None):
    if args is None:
        args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if len(args) != 1 or not args[0].strip():
        raise ValueError("Pass one dedicated output directory after --; cache/terrain is never used by default")
    return Path(args[0])


def main(out=None):
    out = Path(out) if out is not None else output_dir()
    models = out / "models"
    models.mkdir(parents=True, exist_ok=True)
    results = {}
    for number in (38, 39):
        objects = build(number)
        results[f"TRITON_{number:02d}"] = _export(models / f"TRITON_{number:02d}.glb", objects)
        bpy.ops.wm.save_as_mainfile(filepath=str(models / f"TRITON_{number:02d}.blend"), compress=True)
    (models / "triton-stations.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf8")
    print("Triton stations", json.dumps(results, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
