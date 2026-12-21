"""Blender background render of our four SWS mounts, in the HUD's two-by-three slot."""
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils import Vector

root=Path(__file__).resolve().parents[3]
if "--" in sys.argv:
    root=Path(sys.argv[sys.argv.index("--")+1])
lib=root/"tools/blender"
sys.path[:0]=[str(lib),str(lib/"creatures")]
sys.dont_write_bytecode=True
import tank01,displacer
from creature_lib import LAMP
dest=Path(__file__).resolve().parents[3]/"project/art/mounts"
dest.mkdir(parents=True,exist_ok=True)

def render(key):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.render.engine="CYCLES"
    scene.cycles.samples=12
    scene.cycles.max_bounces=3
    scene.cycles.use_denoising=True
    scene.render.film_transparent=True
    scene.render.resolution_x=512
    scene.render.resolution_y=768
    scene.render.resolution_percentage=100
    scene.render.image_settings.color_mode="RGBA"
    scene.view_settings.view_transform="AgX"
    scene.view_settings.look="AgX - Medium High Contrast"
    world=bpy.data.worlds.new("Softbox")
    world.color=(.4,.46,.58)
    scene.world=world
    if key in ["gas","jet"]:
        part=tank01.gun(.008,key=="jet")
        tank01.finish(part,rust=.12)
    else:
        part,_=(displacer.sonic if key=="sonic" else displacer.torpedoes)(.008)
        displacer.finish(part)
    verts=part.P[:,[0,2,1]].copy()
    verts[:,1]*=-1
    verts-=(verts.min(0)+verts.max(0))/2
    mesh=bpy.data.meshes.new(key)
    mesh.from_pydata(verts.tolist(),[],part.T.tolist())
    mesh.update()
    mesh.polygons.foreach_set("use_smooth",np.ones(len(mesh.polygons),dtype=bool))
    obj=bpy.data.objects.new(key,mesh)
    scene.collection.objects.link(obj)
    mat=bpy.data.materials.new("Enamel")
    mat.use_nodes=True
    tree=mat.node_tree
    bsdf=tree.nodes.get("Principled BSDF")
    bsdf.inputs["Metallic"].default_value=.38
    bsdf.inputs["Roughness"].default_value=.34
    for name,colors,slot in [("Paint",part.rgb,"Base Color"),("Lens",part.rgb*part.mat(LAMP)[:,None]*2.5,"Emission Color")]:
        attr=mesh.color_attributes.new(name,"FLOAT_COLOR","POINT")
        attr.data.foreach_set("color",np.column_stack((colors,np.ones(len(verts)))).astype(np.float32).ravel())
        node=tree.nodes.new("ShaderNodeVertexColor")
        node.layer_name=name
        tree.links.new(node.outputs["Color"],bsdf.inputs[slot])
    bsdf.inputs["Emission Strength"].default_value=1
    mesh.materials.append(mat)
    bpy.ops.object.camera_add(location=(3.4 if key=="gas" else 1.9,-4,2.45))
    cam=scene.camera=bpy.context.object
    cam.rotation_euler=(-cam.location).to_track_quat("-Z","Y").to_euler()
    cam.data.type="ORTHO"
    cam.rotation_euler.rotate_axis("Z",-.44 if key=="gas" else .12)
    bpy.context.view_layer.update()
    local=verts@np.array(cam.matrix_world.to_3x3())
    bounds=(local.max(0)+local.min(0))*.5
    cam.location+=cam.matrix_world.to_3x3()@Vector((bounds[0],bounds[1],0))
    size=np.ptp(local,axis=0)
    cam.data.ortho_scale=max(size[0]*1.5,size[1])*1.065
    for pos,power,color,width in [((-2,-3,4),360,(1,.86,.69),3),((3,-1,1),130,(.61,.84,1),2),((0,2,3),570,(.57,.85,1),2)]:
        bpy.ops.object.light_add(type="AREA",location=pos)
        light=bpy.context.object
        light.rotation_euler=(-light.location).to_track_quat("-Z","Y").to_euler()
        light.data.energy=power
        light.data.color=color
        light.data.size=width
    scene.render.filepath=str(dest/(key+".png"))
    bpy.ops.render.render(write_still=True)

for name in ["gas","jet","sonic","pwt"]:
    render(name)
