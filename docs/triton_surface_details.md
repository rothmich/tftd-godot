# Triton surface details

The standard `render_terrain.py` build now adds deck tie-down fittings and panel joins to `TRITON_02`, plus a gasketed service hatch to `TRITON_15`. Use `--stock-hull` to explicitly regenerate legacy stock tiles. The standalone `triton_detail.py` pass remains available for compatibility and review. Exported parts are shallow and stay within 40 mm of the original upper surface.

The additions use Blender primitives and four locally defined PBR materials. They need Blender 5.3.1 and the Godot 4.6.3 runtime. The generator batches fittings into a single additional mesh per tile. No game installation or third-party model/texture download is required.

From the repository root, create the stock, default and explicit-stock tiles:

```powershell
blender --background --factory-startup --python-exit-code 1 --python tools/blender/terrain/render_terrain.py -- (Join-Path $PWD "cache/triton-explicit-stock") 8 TRITON_02 TRITON_15 --stock-hull
blender --background --factory-startup --python-exit-code 1 --python tools/blender/terrain/render_terrain.py -- (Join-Path $PWD "cache/triton-default") 8 TRITON_02 TRITON_15
blender --background --factory-startup --python-exit-code 1 --python tools/blender/terrain/triton_detail.py -- cache/triton-explicit-stock/models cache/triton-detailed/models
```

Review exact before/after close-ups from the same camera and lighting:

```powershell
blender --background --factory-startup --python-exit-code 1 --python tools/blender/terrain/triton_detail_review.py -- cache/triton-explicit-stock/models/TRITON_02.glb cache/triton-default/models/TRITON_02.glb cache/triton-review TRITON_02
blender --background --factory-startup --python-exit-code 1 --python tools/blender/terrain/triton_detail_review.py -- cache/triton-explicit-stock/models/TRITON_15.glb cache/triton-default/models/TRITON_15.glb cache/triton-review TRITON_15
```

`cache/triton-review/` contains four 1440 × 1080 example renders made with Blender 5.3.1. Run the headless regression against explicit stock and default output:

```powershell
godot --headless --path project --script ../tests/triton_detail.gd -- ../cache/triton-explicit-stock/models ../cache/triton-default/models
```

The regression imports both GLBs through Godot's glTF parser, counts triangles and compares transformed mesh bounds. It requires a single additional mesh per tile, added triangles, unchanged horizontal footprint and lower datum, and 12–40 mm of added top detail. A negative control can be checked by pointing both arguments at the stock folder. It must exit nonzero because neither tile gains geometry.

The generated GLBs remain build outputs and are not committed. The normal terrain generator now installs the reviewed details; use `--stock-hull` for legacy geometry.
