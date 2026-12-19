# Meshes

`human_body_near.bin` and `human_body_far.bin` are "GEO-body_male_realistic" with its eyes, from Blender Studio's
**Human Base Meshes** bundle (v1.2.0), released under **CC0 1.0** (public domain dedication). Source: the asset bundles
on <https://www.blender.org/download/demo-files/>; news: <https://www.cgchannel.com/2023/06/download-blender-studios-free-human-base-meshes>.
The civilian, the sailor and the zombie are made from it.
`human_woman_near.bin` and `human_woman_far.bin` are "GEO-body_female_realistic" from the same bundle, for the passenger.
`human_tourist_near.bin` and `human_tourist_far.bin` are the male body again, fattened, with sun cap and sunglasses.

They were written with `tools/blender/export_body.py`, which scales the body to the game's people (crown at y 2.60),
lowers the arms from the A-pose, weights it to the seven body parts, dresses it for both men, and starves, bends and tears it for the zombie:

    blender -b human_base_meshes_bundle.blend --factory-startup --python tools/blender/export_body.py -- human_body_near.bin 1
    blender -b human_base_meshes_bundle.blend --factory-startup --python tools/blender/export_body.py -- human_body_far.bin 0
    blender -b human_base_meshes_bundle.blend --factory-startup --python tools/blender/export_body.py -- human_woman_near.bin 1 woman
    blender -b human_base_meshes_bundle.blend --factory-startup --python tools/blender/export_body.py -- human_woman_far.bin 0 woman
    blender -b human_base_meshes_bundle.blend --factory-startup --python tools/blender/export_body.py -- human_tourist_near.bin 1 tourist
    blender -b human_base_meshes_bundle.blend --factory-startup --python tools/blender/export_body.py -- human_tourist_far.bin 0 tourist

`src/mesh/human_body.cpp` reads them.

`creatures/` holds the aquanauts (`tdxcom_0`, `_1`, `_2` and the women `_0f`, `_1f`, `_2f`, and the same six without
helmets for battles above water, `tdxcom_0l` ... `tdxcom_2fl`; all made by `aquanaut.py` on the CC0 bodies and heads), the eleven aliens, the Coelacanth and the Displacer (`tank01s`, `tank01p`; both are made by `displacer.py`), sculpted with our own scripts in `tools/blender/creatures` (one
per unit; the tools are in `creature_lib.py`). Aquatoid, Gillman, Tasoth, Calcinite and Deep One grow on the same CC0
body, reshaped; the others are sculpted from nothing. `src/mesh/creature_model.cpp` reads them, joints and material
included. To build one again, near and far:

    blender -b human_base_meshes_bundle.blend --factory-startup --python tools/blender/creature.py -- gillman <full path of project/meshes/creatures>

`creatures/tdxcom_*_hand.bin` (one for each of the twelve aquanauts) hold that suit's two hands making the rude sign, a
fist with the middle finger up, for the gesture at an alien just seen (`src/bridge/tftd_unit_gesture.cpp`). They are the
same suit built again with other fingers (`rude_fingers()` and `build_rude_hands()` in `aquanaut.py`), of which only
the hands past the wrist are kept:

    blender -b human_base_meshes_bundle.blend --factory-startup --python tools/blender/rude_hands.py -- <full path of project/meshes/creatures> [tdxcom_0 ...]

`craft/petrel.bin` is the Petrel, a transport sub of our own design, sculpted from nothing by `tools/blender/petrel.py`
(hull, roof and the two door leaves, with the colours of its materials); `src/bridge/tftd_map_craft.cpp` reads it:

    blender -b --factory-startup --python tools/blender/petrel.py -- <full path of project/meshes/craft/petrel.bin>

Nothing in this folder comes from the original game.
