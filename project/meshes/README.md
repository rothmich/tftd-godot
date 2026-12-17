# Meshes

`human_head_near.bin` and `human_head_far.bin` are the head and neck of "GEO-body_male_realistic" from
Blender Studio's **Human Base Meshes** bundle (v1.2.0), released under **CC0 1.0** (public domain dedication),
with its eyes. Source: <https://www.blender.org/download/demo-files/> (asset bundles), news:
<https://www.cgchannel.com/2023/06/download-blender-studios-free-human-base-meshes>.

They were cut out, scaled to the game's people (crown at y 2.60) and written with `tools/blender/export_head.py`:

    blender -b human_base_meshes_bundle.blend --factory-startup --python tools/blender/export_head.py -- human_head_near.bin 2 2.215 0.071
    blender -b human_base_meshes_bundle.blend --factory-startup --python tools/blender/export_head.py -- human_head_far.bin 0 2.215 0.071

`src/mesh/mesh_head.cpp` reads them. Nothing in this folder comes from the original game.
