"""Inspect a pair of TCR1 meshes with a fixed camera and studio lights."""
import argparse
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tcr_skin import SOURCE, unpack

ROOT = Path(__file__).resolve().parents[2]
GENERATED = ROOT / "cache" / "fauna-detail"


def mesh_of(name, coords, indices):
    mesh = bpy.data.meshes.new(name)
    v = np.ascontiguousarray(coords[:, [0, 2, 1]] * [1, -1, 1], dtype=np.float32)
    mesh.vertices.add(len(v))
    mesh.vertices.foreach_set("co", v.ravel())
    mesh.loops.add(indices.size)
    mesh.loops.foreach_set("vertex_index", np.asarray(indices, dtype=np.int32).ravel())
    mesh.polygons.add(len(indices))
    mesh.polygons.foreach_set(
        "loop_start", np.arange(0, indices.size, 3, dtype=np.int32)
    )
    mesh.polygons.foreach_set("use_smooth", np.ones(len(indices), dtype=bool))
    mesh.update(calc_edges=True)
    return mesh


def actor(key, path):
    _, data = unpack(path)
    for i, (pos, col, mat, bones, weights, idx) in enumerate(data):
        mesh = mesh_of(key + str(i), pos, idx)
        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.collection.objects.link(obj)
        if i and key.startswith("tdxcom"):
            glass = bpy.data.materials.new("Dome")
            glass.use_nodes = True
            tree = glass.node_tree
            bs = tree.nodes.get("Principled BSDF")
            bs.inputs["Base Color"].default_value = (0.43, 0.79, 0.92, 1)
            bs.inputs["Roughness"].default_value = 0.069
            bs.inputs["Transmission Weight"].default_value = 0.93
            bs.inputs["IOR"].default_value = 1.14
            mesh.materials.append(glass)
            continue
        tint = (col / 255.0) ** 2
        tint[:, :3] *= 0.63 + 0.37 * (col[:, 3:] / 255)
        tint[:, 3] = 1
        if key.startswith("tdxcom"):
            tint[:, :3] *= 1 - (mat[:, 6:7] / 255) * [0.035, 0.36, 0.53]
        m = bpy.data.materials.new(mesh.name)
        m.use_nodes = True
        nodes = m.node_tree.nodes
        bs = nodes.get("Principled BSDF")

        def field(name, values, slot, mesh=mesh, nodes=nodes, m=m, bs=bs):
            attr = mesh.color_attributes.new(
                name=name, type="FLOAT_COLOR", domain="POINT"
            )
            attr.data.foreach_set(
                "color", np.ascontiguousarray(values, dtype=np.float32).ravel()
            )
            node = nodes.new("ShaderNodeVertexColor")
            node.layer_name = name
            m.node_tree.links.new(node.outputs[0], bs.inputs[slot])

        field("Paint", tint, "Base Color")
        field("Alloy", np.tile(mat[:, 3:4] / 255, (1, 4)) * 0.8, "Metallic")
        rough = (
            0.65
            - 0.25 * mat[:, 6:7] / 255
            - 0.38 * mat[:, 3:4] / 255
            - 0.18 * mat[:, 1:2] / 255
            - 0.50 * mat[:, 4:5] / 255
        )
        field("Finish", np.tile(rough, (1, 4)), "Roughness")
        light = tint.copy()
        light[:, :3] *= mat[:, 5:6] / 255
        field("Diodes", light, "Emission Color")
        bs.inputs["Emission Strength"].default_value = 2.0
        mesh.materials.append(m)


def aim(obj, target):
    obj.rotation_euler = (
        (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()
    )


def render(model, out, detail, samples):
    key = model.stem.rsplit("_", 1)[0]
    alien = key == "aqua"
    label = "after" if detail else "before"
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 4
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.world = bpy.data.worlds.new("Studio")
    scene.world.color = (0.004, 0.012, 0.022)
    scene.view_settings.look = "AgX - Medium High Contrast"
    actor(key, model)
    for loc, color, power, size in [
        ((-2.1, -2.8, 3.2), (0.76, 0.91, 1.0), 225, 1.7),
        ((2.1, -2.1, 1.8), (0.95, 0.68, 0.40), 130, 1.2),
        ((-0.2, 1.5, 3.0), (0.22, 0.66, 1.0), 390, 1.25),
        ((0.2, -1.7, 0.35), (0.13, 0.58, 0.69), 35, 0.8),
    ]:
        bpy.ops.object.light_add(type="AREA", location=loc)
        lamp = bpy.context.object
        lamp.data.energy = power
        lamp.data.color = color
        lamp.data.shape = "DISK"
        lamp.data.size = size
        aim(lamp, (0.0, 0.0, 1.55))
    bpy.ops.object.camera_add()
    camera = scene.camera = bpy.context.object
    camera.data.type = "ORTHO"
    views = [
        ("body", (1.7, -5.1, 1.7), 1.10 if alien else 1.72, 2.55 if alien else 3.65),
        ("detail", (-1.10, -4.4, 2.1 if alien else 2.45), 1.53 if alien else 2.20,
         1.57 if alien else 2.05),
    ]
    for view, location, height, scale in views:
        camera.location = location
        camera.data.ortho_scale = scale
        aim(camera, (0, 0, height))
        scene.render.resolution_x, scene.render.resolution_y = (840, 1120) if view == "body" else (1200, 1100)
        scene.render.filepath = str(out / f"{model.stem}-{view}-{label}.png")
        bpy.ops.render.render(write_still=True)
    if detail:
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(out / f"{model.stem}.blend"), compress=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("species", nargs="*", choices=["gillman", "lobster", "tasoths"])
    parser.add_argument("--samples", type=int, default=16)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    out = args.output.resolve()
    out.mkdir(exist_ok=True, parents=True)
    selected = args.species or ["gillman", "lobster", "tasoths"]
    for key in selected:
        name = key + "_near.bin"
        stock = SOURCE / name
        revised = GENERATED / name
        if not stock.is_file() or not revised.is_file() or stock.read_bytes() == revised.read_bytes():
            parser.error(f"Build a distinct revised mesh for {key}")
        render(stock, out, False, args.samples)
        render(revised, out, True, args.samples)


if __name__ == "__main__":
    main()
