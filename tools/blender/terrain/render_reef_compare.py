"""Compare two exports with identical lighting and cameras, including a four-tile boulder."""

import sys
from pathlib import Path

import bpy
from mathutils import Vector


def add_part(path, offset):
    previous = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    meshes = [obj for obj in bpy.context.scene.objects if obj not in previous and obj.type == "MESH"]
    if len(meshes) != 1:
        raise ValueError(f"Expected one merged terrain mesh in {path}, got {len(meshes)}")
    meshes[0].matrix_world.translation += Vector(offset)


def aim(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def render(folder, subject, output):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 12
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1440
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.render.filepath = str(output)

    if subject == "coral":
        add_part(folder / "CORAL_10.glb", (-1, 1, 0))
        target = (0, 0, 0.42)
        base = -0.425
    else:
        # glTF tiles arrive in Blender at (x + 1, y - 1, z). Align their
        # interior corners at the origin, keeping all four fracture planes.
        for number, (sx, sy) in enumerate([(1, 1), (-1, -1), (1, -1), (-1, 1)], start=3):
            add_part(folder / f"ROCKS_{number:02d}.glb", (-1 - sx, 1 - sy, 0))
        target = (0, 0, 0.50)
        base = 0.07

    scene.world = bpy.data.worlds.new("Studio")
    scene.world.color = (0.025, 0.052, 0.083)
    bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 0, base))
    floor = bpy.data.materials.new("Slate")
    floor.diffuse_color = (0.016, 0.032, 0.053, 1.0)
    bpy.context.object.data.materials.append(floor)
    for position, color, energy, size in [
        ((-3.3, -2.4, 3.2), (1, 0.91, 0.79), 255, 1.6),
        ((2.5, -1.5, 1.8), (0.42, 0.65, 1), 90, 2.6),
        ((1.5, 2.5, 3.5), (0.37, 0.8, 1), 355, 1.8),
    ]:
        bpy.ops.object.light_add(type="AREA", location=position)
        light = bpy.context.object
        light.data.energy = energy
        light.data.size = size
        light.data.color = color
        aim(light, target)
    bpy.ops.object.camera_add(location=(2.8, -6.8, 3.15 if subject == "coral" else 4.5))
    camera = bpy.context.object
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 3.56 if subject == "coral" else 3.1
    aim(camera, target)
    scene.camera = camera
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if len(args) != 3:
        raise ValueError("Expected -- <stock directory> <relief directory> <output directory>")
    stock, relief, destination = [Path(arg).resolve() for arg in args]
    destination.mkdir(parents=True, exist_ok=True)
    for folder, label in [(stock, "stock"), (relief, "relief")]:
        for subject in ["coral", "rocks"]:
            render(folder, subject, destination / f"{subject}-{label}.png")
