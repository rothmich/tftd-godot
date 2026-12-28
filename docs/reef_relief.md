# Refined contours for limestone and boulders

The standard `tools/blender/terrain/build_coral.py` export now includes more irregular profiles on 25 limestone walls and 11 rock tiles. It also shades recesses and adds mineral streaks to the existing vertex colors. The height and color variation fades out at tile boundaries. Pass `--stock-relief` to recreate the previous contours. The old `--relief` flag remains supported.

The displacement fades out at the tile edge and foundation. The generator reduces the offset on an entire part if a triangle would fold or lose too much projected area. It leaves the walkable caps in place. There is no runtime modifier, extra texture lookup or triangle subdivision.

## Generate both styles for comparison

Run the commands from the repository root with Blender 5.3. The first export uses the improved default. The second recreates the previous contours. Both sets and editable Blender libraries stay under `cache`.

```sh
blender -b --factory-startup --python-exit-code 1 -P tools/blender/terrain/build_coral.py -- cache/reef-relief cache/reef-relief.blend
blender -b --factory-startup --python-exit-code 1 -P tools/blender/terrain/build_coral.py -- cache/reef-stock cache/reef-stock.blend --stock-relief
blender -b --factory-startup --python-exit-code 1 -P tools/blender/terrain/render_reef_compare.py -- cache/reef-stock cache/reef-relief cache/reef-review
```

The comparison renders four 1440 × 1080 PNGs. Use the two `coral-` frames to check the side of `CORAL_10` and the two `rocks-` frames to check the assembled `ROCKS_03` through `ROCKS_06`. The camera and lights are fixed within each pair.

## Validate the exports

After the [initial Godot import](../README.md#build-from-source), run the following check from the repository root.

```sh
godot --headless --path project --script ../tests/reef_relief.gd -- ../cache/reef-stock ../cache/reef-relief
```

The check imports the 36 affected GLBs from each set. It compares triangle counts, unique point heights, tile boundaries, shared boulder edges and all 625 grid points on each limestone cap. It checks that the other 34 files match byte for byte. Generate both sets with the same Blender build.

## Try in a battle

For a local comparison, back up custom terrain first. Copy `CORAL_00.glb` through `CORAL_24.glb` and `ROCKS_00.glb` through `ROCKS_10.glb` from `cache/reef-relief` to `cache/terrain/models`. Restart a Coral battle with the Blender terrain installed. Restore the same files from `cache/reef-stock` or your backup to reverse the change. The movement rules, collision records and animated game objects are unchanged.
