"""Render matching close-up views of two generated Triton tile GLBs."""
import sys
from pathlib import Path
import bpy
from mathutils import Vector


def import_model(path):
    bpy.ops.import_scene.gltf(filepath=str(path))
    return [o for o in bpy.context.scene.objects if o.type == "MESH"]


def bounds(objects):
    points = [o.matrix_world @ Vector(c) for o in objects for c in o.bound_box]
    return (Vector(tuple(min(p[i] for p in points) for i in range(3))),
            Vector(tuple(max(p[i] for p in points) for i in range(3))))


def light(scene, name, target, offset, power, colour, size):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = power
    data.color = colour
    data.shape = "DISK"
    data.size = size
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    obj.location = target + Vector(offset)
    obj.rotation_euler = (target - obj.location).to_track_quat("-Z", "Y").to_euler()


def render(stock, revised, target, key):
    target.mkdir(exist_ok=True, parents=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    lo1, hi1 = bounds(import_model(stock))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    lo2, hi2 = bounds(import_model(revised))
    lo = Vector(tuple(min(a, b) for a, b in zip(lo1, lo2)))
    hi = Vector(tuple(max(a, b) for a, b in zip(hi1, hi2)))
    center = (lo + hi) * 0.5
    span = max((hi - lo).x, (hi - lo).y, (hi - lo).z)
    for path, label in ((stock, "before"), (revised, "after")):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        scene.render.engine = "CYCLES"
        scene.cycles.device = "CPU"
        scene.cycles.samples = 40
        scene.cycles.use_denoising = True
        scene.render.resolution_x = 1440
        scene.render.resolution_y = 1080
        scene.render.resolution_percentage = 100
        scene.render.image_settings.file_format = "PNG"
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
        world = bpy.data.worlds.new("Deep ocean studio")
        world.use_nodes = True
        world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.007, 0.018, 0.028, 1)
        world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.38
        scene.world = world
        import_model(path)
        camera_data = bpy.data.cameras.new("Shared orthographic review camera")
        camera = bpy.data.objects.new(camera_data.name, camera_data)
        scene.collection.objects.link(camera)
        camera_data.type = "ORTHO"
        camera_data.ortho_scale = span * 1.51
        camera.location = center + Vector((2.4, 2.2, 2.5)) * span
        camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
        scene.camera = camera
        light(scene, "Key", center, (span * 1.4, span * 2.2, span * 1.8), 720, (0.87, 0.95, 1), span * 1.5)
        light(scene, "Fill", center, (-span * 1.7, span * 0.8, span * 0.2), 420, (0.31, 0.67, 0.82), span * 1.7)
        light(scene, "Rim", center, (-span * 0.5, -span * 1.9, span * 0.8), 620, (0.32, 0.75, 1), span * 1.4)
        scene.render.filepath = str(target / f"{key}-{label}.png")
        bpy.ops.render.render(write_still=True)
        print("saved", scene.render.filepath, flush=True)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]
    render(Path(args[0]).resolve(), Path(args[1]).resolve(), Path(args[2]).resolve(), args[3])
