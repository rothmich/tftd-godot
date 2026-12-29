"""Fit the two Triton workshop frames to their installed tile bounds in Blender.

Run with:
  blender --background --python scripts/fit_triton_static_slots.py -- \
    --input-dir cache/fidelity/aaa/models \
    --output-dir cache/terrain/triton-fitted

The inputs are never modified. Existing output files are never overwritten.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import struct
import sys
from pathlib import Path

import bpy
from mathutils import Vector


# Stock terrain bounds measured from the current Godot Triton MCD bank.
# Blender's imported glTF axes are X=width, Y=depth, Z=height.
SLOTS = {
    "TRITON_44": {"axis": 1, "extent": 0.14, "expected": (2.0, 0.14, 2.4)},
    "TRITON_45": {"axis": 0, "extent": 0.16, "expected": (0.16, 2.0, 2.4)},
}
BOUND_TOLERANCE = 0.025
IMAGE_SIZE = (4096, 4096)


def arguments() -> argparse.Namespace:
    command = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", type=Path, default=Path("cache/fidelity/aaa/models"))
    parser.add_argument("--output-dir", type=Path, default=Path("cache/terrain/triton-fitted"))
    return parser.parse_args(command)


def mesh_object() -> bpy.types.Object:
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    if len(meshes) != 1:
        raise RuntimeError(f"Expected exactly one mesh object, found {len(meshes)}")
    obj = meshes[0]
    if any(abs(v) > 1e-6 for v in obj.location):
        raise RuntimeError(f"Moved origin is not allowed: {tuple(obj.location)}")
    if any(abs(v - 1.0) > 1e-6 for v in obj.scale):
        raise RuntimeError(f"Unapplied object scale is not allowed: {tuple(obj.scale)}")
    if any(abs(v) > 1e-6 for v in obj.rotation_euler):
        raise RuntimeError(f"Unexpected object rotation: {tuple(obj.rotation_euler)}")
    return obj


def world_bounds(obj: bpy.types.Object) -> tuple[Vector, Vector]:
    points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    return (
        Vector(tuple(min(p[i] for p in points) for i in range(3))),
        Vector(tuple(max(p[i] for p in points) for i in range(3))),
    )


def validate_pbr(obj: bpy.types.Object, model: str) -> None:
    images = {
        node.image.name: tuple(node.image.size)
        for material in obj.data.materials
        if material and material.node_tree
        for node in material.node_tree.nodes
        if node.type == "TEX_IMAGE" and node.image
    }
    dimensions = list(images.values())
    if len(dimensions) < 3 or any(size != IMAGE_SIZE for size in dimensions):
        raise RuntimeError(f"{model} needs at least three 4096x4096 PBR images; found {images}")


def validate_glb(path: Path, expected: tuple[float, float, float]) -> None:
    data = path.read_bytes()
    if data[:4] != b"glTF":
        raise RuntimeError(f"Not a binary glTF: {path}")
    json_length, json_type = struct.unpack_from("<II", data, 12)
    if json_type != 0x4E4F534A:
        raise RuntimeError(f"Missing JSON chunk in {path}")
    gltf = json.loads(data[20 : 20 + json_length])
    if len(gltf.get("meshes", [])) != 1 or len(gltf["meshes"][0].get("primitives", [])) != 1:
        raise RuntimeError(f"Expected one mesh primitive in {path}")
    material = gltf["materials"][0]
    pbr = material["pbrMetallicRoughness"]
    if not all(key in pbr for key in ("baseColorTexture", "metallicRoughnessTexture")):
        raise RuntimeError(f"Missing albedo or packed ORM texture in {path}")
    if "normalTexture" not in material or "occlusionTexture" not in material:
        raise RuntimeError(f"Missing normal or occlusion texture in {path}")
    image_sizes = []
    for image in gltf.get("images", []):
        view = gltf["bufferViews"][image["bufferView"]]
        offset = 20 + json_length + 8 + view.get("byteOffset", 0)
        payload = data[offset : offset + view["byteLength"]]
        if image.get("mimeType") == "image/png" and payload.startswith(b"\x89PNG\r\n\x1a\n"):
            image_sizes.append(struct.unpack_from(">II", payload, 16))
        else:
            raise RuntimeError(f"Unsupported or non-embedded PBR image in {path}")
    if len(image_sizes) < 3 or any(size != IMAGE_SIZE for size in image_sizes):
        raise RuntimeError(f"Expected three embedded 4K PBR maps in {path}; found {image_sizes}")
    position_index = gltf["meshes"][0]["primitives"][0]["attributes"]["POSITION"]
    accessor = gltf["accessors"][position_index]
    lo, hi = accessor["min"], accessor["max"]
    gltf_dims = tuple(abs(hi[i] - lo[i]) for i in range(3))
    # glTF stores Y-up; Blender presents X/Y/Z as width/depth/height.
    dims = (gltf_dims[0], gltf_dims[2], gltf_dims[1])
    if not all(abs(dims[i] - expected[i]) <= BOUND_TOLERANCE for i in range(3)):
        raise RuntimeError(f"Position bounds {dims} exceed 25 mm from {expected} in {path}")


def fit(name: str, source: Path, destination: Path) -> dict[str, object]:
    if destination.exists():
        raise FileExistsError(f"Refusing to overwrite fitted asset: {destination}")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(source))
    obj = mesh_object()
    validate_pbr(obj, name)
    target = SLOTS[name]
    before_min, before_max = world_bounds(obj)
    before_dims = before_max - before_min
    expected = Vector(target["expected"])
    fit_axis = target["axis"]
    other_axes_out = [i for i in range(3) if i != fit_axis and abs(before_dims[i] - expected[i]) > BOUND_TOLERANCE]
    if other_axes_out or abs(before_dims[fit_axis] - target["extent"]) > 0.06:
        raise RuntimeError(f"Unexpected {name} dimensions before fit: {tuple(before_dims)}")
    if min(abs(before_min[fit_axis]), abs(before_max[fit_axis])) > 0.001:
        raise RuntimeError(f"Unexpected {name} origin on fit axis: {tuple(before_min)} to {tuple(before_max)}")
    factor = target["extent"] / before_dims[target["axis"]]
    for vertex in obj.data.vertices:
        vertex.co[target["axis"]] *= factor
    obj.data.update()
    bpy.context.view_layer.update()
    after_min, after_max = world_bounds(obj)
    after_dims = after_max - after_min
    if any(abs(after_dims[i] - expected[i]) > 0.001 for i in range(3)):
        raise RuntimeError(f"{name} fit did not match the stock slot: {tuple(after_dims)}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(destination),
        export_format="GLB",
        export_image_format="AUTO",
        export_yup=True,
        export_apply=True,
    )
    validate_glb(destination, target["expected"])
    source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    output_hash = hashlib.sha256(destination.read_bytes()).hexdigest()
    print(
        f"{name}: axis={target['axis']} factor={factor:.8f} "
        f"size {tuple(round(v, 6) for v in before_dims)} -> "
        f"{tuple(round(v, 6) for v in after_dims)}; validated {destination}"
    )
    return {
        "key": name,
        "source": source.name,
        "source_sha256": source_hash,
        "fitted": destination.name,
        "fitted_sha256": output_hash,
        "fit_axis_xyz": fit_axis,
        "fit_factor": factor,
        "bounds_before_blender_xyz": [round(float(value), 6) for value in before_dims],
        "bounds_after_blender_xyz": [round(float(value), 6) for value in after_dims],
    }


def main() -> None:
    options = arguments()
    source_dir = options.input_dir.resolve()
    output_dir = options.output_dir.resolve()
    if output_dir.exists() and any(output_dir.iterdir()):
        raise FileExistsError(f"Use a new output directory: {output_dir}")
    records = []
    for name in SLOTS:
        source = source_dir / f"{name}.glb"
        destination = output_dir / f"{name}.glb"
        if not source.is_file():
            raise FileNotFoundError(source)
        records.append(fit(name, source, destination))
    manifest_path = output_dir / "fit_manifest.json"
    if manifest_path.exists():
        raise FileExistsError(f"Refusing to overwrite fit provenance: {manifest_path}")
    manifest_path.write_text(
        json.dumps(
            {
                "format": "tftd-triton-fitted-assets-v1",
                "blender_version": bpy.app.version_string,
                "stock_bounds_blender_xyz": {name: slots["expected"] for name, slots in SLOTS.items()},
                "max_endpoint_delta_m": BOUND_TOLERANCE,
                "assets": records,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"Wrote separate fitting provenance: {manifest_path}")


if __name__ == "__main__":
    main()
