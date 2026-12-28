# Optional Aquanaut suit detail

Build the three armour tiers on both body variants, with and without helmets,
at both distances. The Blender pass shapes the suit fabric, gloves and visor.
It fits rigid equipment to the bind pose and attaches each piece to the
corresponding bone. The far pass simplifies curves and omits small fittings.
The original body weights stay intact. The sculpt checks face orientation
after rounding to the native position grid.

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

```powershell
blender -b --factory-startup --python-exit-code 1 -P tools/blender/aquanaut_detail.py
python tools/blender/check_creature_detail.py aquanaut --godot godot
blender -b --factory-startup --python-exit-code 1 -P tools/blender/compare_creatures.py -- cache/aquanaut/tdxcom_0_near.bin cache/review
```

Blender 5.3.1 includes NumPy. The test driver uses Python 3.9+ and its
standard library. For a quick single-suit export, append `-- tdxcom_0` to
the first command. The full check needs all 24 files. The standalone game
factory takes unit type keys. The driver therefore puts bare-headed land
meshes into the matching underwater type slots in a second temporary pass.
It tests the meshes independently of the map's equipment and sprite loader.

## Assets and cost

The inputs are the project's own rigged [Aquanauts](../project/meshes/README.md)
and the original fittings in `tools/blender/aquanaut_parts.glb`. The latter is a
library of 346 reusable shapes, without character meshes or textures. The
shape recipes and placement rules are in `aquanaut_kit.py`. To regenerate
the library with Rattle and a Python environment with NumPy installed, run
`python tools/blender/aquanaut_kit.py path/to/rattle`. The command writes the
scene recipe and GLB under `cache/aquanaut`. Review them before replacing the
source library. Rattle is optional for the normal build.

The near TDXCOM_0 body grows from 524,936 to 551,152 triangles. This is an
opt-in geometry study. Test animation, clearance and frame time in a full
squad before choosing a shipping budget. All 24 outputs and a manifest stay
in `cache/aquanaut`. The default game assets and material system are unchanged.
The procedural additions were developed with AI assistance.
