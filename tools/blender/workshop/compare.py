"""Render two GLBs with the same bounding frame, camera and Cycles lights."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

def setup_scene(res_x: int = 1120, res_y: int = 840, samples: int = 24):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.threads_mode = "FIXED"
    sc.render.threads = 6
    sc.render.resolution_x = res_x
    sc.render.resolution_y = res_y
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"

    world = bpy.data.worlds.new("StudioOcean")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.015, 0.032, 0.048, 1.0)
    bg.inputs["Strength"].default_value = 0.65
    sc.world = world
    return sc


def add_light(sc, name, loc, target, power, size, color):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = power
    ld.color = color
    ld.shape = "RECTANGLE"
    ld.size = size
    ld.size_y = size * 0.75
    ob = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(ob)
    ob.location = Vector(loc)
    direction = Vector(target) - ob.location
    ob.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return ob


def import_and_bounds(glb_path: Path):
    prior = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(glb_path), import_pack_images=True)
    bpy.context.view_layer.update()
    objs = [o for o in (set(bpy.data.objects) - prior) if o.type == "MESH"]
    pts = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return objs, lo, hi


def render_view(glb_path: Path, out_png: Path, azim_deg: float, elev_deg: float, frame, dist_mul: float = 1.85,
                res_x: int = 1120, res_y: int = 840, samples: int = 24, z_bias: float = 0.0):
    sc = setup_scene(res_x, res_y, samples)
    import_and_bounds(glb_path)
    lo, hi = frame
    ctr = (lo + hi) * 0.5
    ctr.z += (hi.z - lo.z) * z_bias
    span = max((hi - lo).length, 0.2)

    az = math.radians(azim_deg)
    el = math.radians(elev_deg)
    dist = span * dist_mul
    cam_pos = ctr + Vector((
        dist * math.cos(el) * math.sin(az),
        -dist * math.cos(el) * math.cos(az),
        dist * math.sin(el),
    ))
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.lens = 50.0
    cam_data.clip_start = 0.01
    cam_data.clip_end = max(200.0, span * 30.0)
    cam = bpy.data.objects.new("Cam", cam_data)
    sc.collection.objects.link(cam)
    cam.location = cam_pos
    cam.rotation_euler = (ctr - cam_pos).to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam

    # 3-point hero marine studio lighting scaled to model span
    p_scale = span * span
    add_light(sc, "Key", ctr + Vector((span * 1.4, -span * 1.6, span * 1.5)), ctr, 95.0 * p_scale, span * 0.9, (1.0, 0.97, 0.92))
    add_light(sc, "Fill", ctr + Vector((-span * 1.8, -span * 1.1, span * 0.7)), ctr, 42.0 * p_scale, span * 1.3, (0.68, 0.88, 1.0))
    add_light(sc, "Rim", ctr + Vector((-span * 0.6, span * 1.9, span * 1.2)), ctr, 85.0 * p_scale, span * 1.0, (0.42, 0.92, 1.0))
    add_light(sc, "Bounce", ctr + Vector((0.0, -span * 0.4, -span * 1.5)), ctr, 22.0 * p_scale, span * 1.5, (0.28, 0.58, 0.72))

    sc.render.filepath = str(out_png)
    bpy.ops.render.render(write_still=True)



def main(args):
    if len(args) != 3:
        raise ValueError("Pass -- first.glb second.glb output-directory")
    src, dst, out = (Path(arg).resolve() for arg in args)
    if not src.is_file() or not dst.is_file():
        raise FileNotFoundError("Expected two GLBs")
    out.mkdir(parents=True, exist_ok=True)
    setup_scene()
    _, a, b = import_and_bounds(src)
    _, c, d = import_and_bounds(dst)
    frame = Vector(tuple(map(min, a, c))), Vector(tuple(map(max, b, d)))
    worker = dst.stem == "Worker"
    craft = dst.stem.startswith(("Craft_", "USO_"))
    for model, suffix in [(src, "before"), (dst, "after")]:
        render_view(model, out / f"{dst.stem}-{suffix}.png", 145.0 if craft else 28.0,
                    26.0 if craft else 13.0, frame,
                    dist_mul=2.05 if worker else 1.4, samples=12)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:])
