"""Render matching, direct-view comparison of stock and revised TRITON_39."""

import sys
from pathlib import Path

import bpy
from mathutils import Vector


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if len(args) != 3:
        raise ValueError("Expected stock models dir, revised models dir and PNG path")
    stock, improved, destination = Path(args[0]), Path(args[1]), Path(args[2])
    destination.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)

    for model_dir, target_center_x in ((stock, -1.15), (improved, 1.15)):
        before = set(bpy.context.scene.objects)
        bpy.ops.import_scene.gltf(filepath=str((model_dir / "TRITON_39.glb").resolve()))
        imported = set(bpy.context.scene.objects) - before
        meshes = [obj for obj in imported if obj.type == "MESH"]
        if not meshes:
            raise ValueError(f"No root node in {model_dir}")
        for mesh in meshes:
            mesh.matrix_world.translation.x += target_center_x - 1.4
        print("Import", model_dir, len(meshes), "meshes", flush=True)

    world = bpy.data.worlds.new("Deep water hangar")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.035, 0.065, 0.089, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.33
    scene = bpy.context.scene
    scene.world = world
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 32
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 2000
    scene.render.resolution_y = 1280
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.view_settings.view_transform = "AgX"

    for location, energy, color, width in (
        ((-3, -3, 4.5), 510, (0.77, 0.88, 1), 4),
        ((3, 1.0, 3.5), 650, (0.44, 0.79, 1), 3),
        ((0, 3.5, 2.1), 260, (1, 0.61, 0.36), 3),
    ):
        bpy.ops.object.light_add(type="AREA", location=location)
        light = bpy.context.object
        light.data.energy = energy
        light.data.color = color
        light.data.shape = "DISK"
        light.data.size = width
        light.rotation_euler = (Vector((0, 0, 0.94)) - light.location).to_track_quat("-Z", "Y").to_euler()

    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -0.07))
    floor = bpy.context.object
    floor.name = "Neutral review surface"
    floor_mat = bpy.data.materials.new("Neutral review surface")
    floor_mat.diffuse_color = (0.025, 0.065, 0.086, 1)
    floor_mat.use_nodes = True
    floor_mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.025, 0.065, 0.086, 1)
    floor_mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.62
    floor.data.materials.append(floor_mat)

    bpy.ops.object.camera_add(location=(0, -5.8, 1.45))
    camera = bpy.context.object
    camera.rotation_euler = (Vector((0, 0, 0.92)) - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 4.1
    scene.camera = camera
    scene.render.filepath = str(destination.resolve())
    bpy.ops.render.render(write_still=True)
    print("TRITON comparison", destination, "2000 x 1280, 32 Cycles samples", flush=True)


if __name__ == "__main__":
    main()
