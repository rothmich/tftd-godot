"""Optional low-profile pressure hardware for the Triton upper hull and troop deck.

Build the source tile GLBs with render_terrain.py first. This pass imports those
Blender-generated assets, adds only visible surface fittings, then writes the two
named variants to a separate output directory.
"""
import sys
from pathlib import Path

import bpy


def material(name, colour, metallic=0.62, roughness=0.34):
    found = bpy.data.materials.get(name)
    if found:
        return found
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*colour, 1.0)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*colour, 1.0)
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = roughness
    return mat



def box(name, center, size, mat, bevel=0.004):
    bpy.ops.mesh.primitive_cube_add(size=1, location=center)
    obj = bpy.context.object
    obj.name = "Fitting_" + name
    obj.dimensions = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        mod = obj.modifiers.new("machined edge", "BEVEL")
        mod.width = min(bevel, min(size) * 0.35)
        mod.segments = 2
        mod.profile = 0.5
        mod.affect = "EDGES"
        mod2 = obj.modifiers.new("weighted machined normals", "WEIGHTED_NORMAL")
        bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.ops.object.modifier_apply(modifier=mod2.name)
    obj.data.materials.append(mat)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    return obj


def bolt(name, center, radius=0.018):
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=radius, depth=0.009, location=center)
    obj = bpy.context.object
    obj.name = "Captive_bolt_" + name
    obj.data.materials.append(EDGE)
    mod = obj.modifiers.new("rounded head", "BEVEL")
    mod.width = 0.0015
    mod.segments = 2
    bpy.ops.object.modifier_apply(modifier=mod.name)
    for poly in obj.data.polygons:
        if len(poly.vertices) > 4:
            poly.use_smooth = True
    return obj


def deck():
    # The source uses 2 m tiles, with map north at Blender Y=0 and south at -2.
    # Its grate's top is at Z=.0048 m. Keep the fittings low above that surface.
    for x in (0.5, 1.0, 1.5):
        box("bilge seam", (x, -1.0, 0.0055), (0.008, 1.84, 0.004), DARK, 0.002)
    for y in (-0.5, -1.0, -1.5):
        box("bilge seam", (1.0, y, 0.0057), (1.84, 0.008, 0.004), DARK, 0.002)
    # Low tie-down pads, each with two machined locking pins and a painted tab.
    for x in (0.25, 0.75, 1.25, 1.75):
        for s in (0.25, 0.75, 1.25, 1.75):
            y = -s
            box("mooring cleat", (x, y, 0.013), (0.095, 0.082, 0.018), STEEL, 0.008)
            for dx in (-0.032, 0.032):
                bolt(f"deck-{x:.2f}-{s:.2f}-{dx:.2f}", (x + dx, y, 0.025), 0.006)
            if x in (0.25, 1.75):
                box("index stripe", (x, y, 0.0225), (0.012, 0.002, 0.003), AMBER, 0.001)


def roof():
    # A gasketed pressure hatch sits on a plain, walkable upper hull plate.
    # Keep the highest fitting within the 40 mm review budget.
    # The imported TRITON_15 tile's upper face measures 34.8 mm in Blender
    # world units after its source export transform.
    cx, cy, surface = 1.0, -1.0, 0.0348
    box("hatch gasket", (cx, cy, surface + 0.003), (0.80, 0.90, 0.008), DARK, 0.022)
    box("pressure hatch shell", (cx, cy, surface + 0.009), (0.735, 0.835, 0.010), STEEL, 0.024)
    box("recessed access field", (cx, cy, surface + 0.015), (0.57, 0.60, 0.003), DARK, 0.018)
    # Four rounded stiffeners and four quick-release points on the access field.
    for dx in (-0.215, 0.215):
        box("long stiffener", (cx + dx, cy, surface + 0.020), (0.024, 0.49, 0.007), EDGE, 0.01)
    for dz in (-0.20, 0.20):
        box("cross stiffener", (cx, cy + dz, surface + 0.0198), (0.411, 0.022, 0.007), EDGE, 0.009)
    for dx in (-0.32, 0.32):
        for dz in (-0.36, 0.36):
            bolt(f"roof-{dx:.2f}-{dz:.2f}", (cx + dx, cy + dz, surface + 0.018), 0.009)
    # Painted access marks are thin enough to stay readable in the underwater palette.
    for dx in (-0.10, 0.10):
        box("service index", (cx + dx, cy + 0.31, surface + 0.0146), (0.065, 0.012, 0.002), AMBER, 0.002)
    box("inspection label", (cx, cy - 0.31, surface + 0.0146), (0.12, 0.045, 0.002), STEEL, 0.004)


def run(args, keys=("TRITON_02", "TRITON_15")):
    if len(args) != 2:
        raise SystemExit("Pass source directory, output directory")
    source, output = Path(args[0]).resolve(), Path(args[1]).resolve()
    if source == output:
        raise SystemExit("Source and output directories must differ; refusing to overwrite input tiles")
    output.mkdir(parents=True, exist_ok=True)
    for key in keys:
        path = source / (key + ".glb")
        if not path.is_file():
            raise FileNotFoundError(path)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(path))
        original = set(bpy.context.scene.objects)
        global STEEL, EDGE, DARK, AMBER
        STEEL = material("Triton.detail.titanium", (0.29, 0.39, 0.44), 0.73, 0.29)
        EDGE = material("Triton.detail.raised steel", (0.53, 0.62, 0.65), 0.71, 0.27)
        DARK = material("Triton.detail.recess", (0.038, 0.105, 0.135), 0.48, 0.4)
        AMBER = material("Triton.detail.warning enamel", (0.76, 0.29, 0.035), 0.42, 0.35)
        if key == "TRITON_02":
            deck()
        else:
            roof()
        # Keep the stock hierarchy. Batch just the fittings to avoid sending
        # a separate mesh instance to Godot for every bolt and paint stripe.
        bpy.ops.object.select_all(action="DESELECT")
        parts = [obj for obj in bpy.context.scene.objects if obj not in original]
        for part in parts:
            part.select_set(True)
        bpy.context.view_layer.objects.active = parts[0]
        bpy.ops.object.join()
        bpy.context.object.name = key + "_fittings"
        bpy.context.object.data.name = key + "_fittings"
        bpy.ops.object.select_all(action="SELECT")
        target = output / (key + ".glb")
        bpy.ops.export_scene.gltf(filepath=str(target), export_format="GLB", use_selection=True,
                                  export_apply=True, export_yup=True, export_materials="EXPORT")
        print("built", key, target, flush=True)


if __name__ == "__main__":
    run(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
