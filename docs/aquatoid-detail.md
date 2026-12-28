# Optional Aquatoid surface refinement

This pass refines the project's [rigged Aquatoid](../project/meshes/README.md)
in bind space. It splits selected edges once for both incident faces and
interpolates their bone influences. The chest, gills and cranial crest are
shaped and coloured on the existing skin. No extra rib or crest objects are
attached. The far mesh uses a smaller refinement region.

The generator validates the packed vertex positions, skin weights and
indices. It rejects flipped or collapsed triangles after 16-bit rounding,
and checks that every body edge still has two incident faces.

## Reproduce the comparison

Run the commands from the repository root. The headless check requires the
project's native extension built for Godot 4.6.3. Use a console executable to
capture test output. The stock and detailed tests run in fresh processes so
the native model cache cannot mask a change. The driver copies the project
to a temporary folder, omits the game path and local import cache, and
compares both native triangle counts with each input header. It checks the
rig, skin bindings and finite bone transforms before and after a look change.
It does not simulate a battle.

The optional Blender comparison reads both TCR files. Each pair uses the
same camera, lighting and sample count. The saved Blender scene is a static
inspection mesh with studio materials. The native game shader and animation
are exercised separately in Godot.

Install NumPy and SciPy in a Python environment. Blender 5.3.1 is needed
only for the optional studio pictures.

```powershell
python -m pip install numpy scipy
python tools/blender/aquatoid_detail.py
python tools/blender/check_creature_detail.py aquatoid --godot godot
blender -b --factory-startup --python-exit-code 1 -P tools/blender/compare_creatures.py -- cache/aquatoid/aqua_near.bin cache/review
```

Both files and a manifest stay in `cache/aquatoid`. The default game assets
and material system are unchanged. This AI-assisted study uses the stock
procedural mesh and its palette. The near mesh grows from 313,112 to 546,228
triangles, and the far mesh from 34,088 to 36,850. The near cost merits a
crowded battle benchmark and a review of distance thresholds before adoption.
