# Triton crew stations

The two seats in the Triton occupy terrain records 38 and 39. Record 38 has its back to the west. Both variants keep the original floor contact, height and facing. The revised frames add contoured cushions, headrests, restraints, armrests, a sprung column and a bolted deck flange.

The standard `render_terrain.py` build now installs the detailed seat GLBs for tiles 38 and 39 by default. Use `--stock-seats` to explicitly regenerate the legacy geometry. The standalone station generator remains available for compatibility and review. It writes two GLBs, two editable `.blend` files and `triton-stations.json` under the chosen output folder's `models` directory. These models use material colors without new texture maps.

## Compare both sets

Run from the repository root with Blender 5.3. These commands leave the active terrain cache alone.

```powershell
blender -b --factory-startup --python-exit-code 1 --python tools/blender/terrain/render_terrain.py -- cache/triton-seat-review/stock 8 TRITON_38 TRITON_39 --stock-seats
blender -b --factory-startup --python-exit-code 1 --python tools/blender/terrain/render_terrain.py -- cache/triton-seat-review/default 8 TRITON_38 TRITON_39
blender -b --factory-startup --python-exit-code 1 --python tools/blender/terrain/triton_stations.py -- cache/triton-seat-review/detailed
blender -b --factory-startup --python-exit-code 1 --python tools/blender/terrain/compare_triton_stations.py -- cache/triton-seat-review/stock/models cache/triton-seat-review/detailed/models cache/triton-seat-review/comparison.png
```

The default terrain build and standalone detailed generator should produce matching station GLBs. The explicit stock build should match the original source-tile output. Open `cache/triton-seat-review/comparison.png` to compare record 39 under the same orthographic camera and studio lights. The original is on the left.

## Check in Godot

After the [source build and initial project import](../README.md#build-from-source), run from the repository root:

```powershell
godot --headless --path project --script ../tests/triton_stations.gd -- ../cache/triton-seat-review/stock/models ../cache/triton-seat-review/default/models
```

The test imports all four GLBs, measures transformed bounds and checks that each revised seat fits the original footprint and retains its height within 1 mm. It checks the 2 m tile width and 2.4 m level height, at least seven surfaces, at least six distinct material colors and a limit of 50,000 triangles per detailed station. This limit guards against accidental increases in mesh complexity. It does not establish a frame rate.

## Try in a battle

Generate the usual Blender Triton terrain. The standard generator now produces the detailed seats automatically. Start a fresh battle with the Blender craft and inspect the cabin on the lowest level. To restore the original seats, rerun the standard generator with `--stock-seats` and restart the battle.
