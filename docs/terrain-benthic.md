# Folded kelp and seagrass

The standard coral generator now gives all ten `WEEDS` tiles closed, folded blades
and a second layer of finer leaves. The addition uses the existing vertex colors,
tile names and placement. Pass `--stock-benthic` to build the earlier ribbon
geometry. The old `--benthic` flag remains supported. No game data or additional
Blender packages are needed.

Run these commands from the repository root. Supply an optional library
filename after the output directory if you also want a Blender file.

```powershell
blender -b --factory-startup --python-exit-code 1 -P tools/blender/terrain/build_coral.py -- cache/stock --stock-benthic
blender -b --factory-startup --python-exit-code 1 -P tools/blender/terrain/build_coral.py -- cache/benthic
godot --headless --path project --script ../tests/benthic.gd -- (Resolve-Path cache/stock) (Resolve-Path cache/benthic)
```

Each tile gains 5,492 triangles. For example, `WEEDS_03` goes from 6,160 to
11,652. The test imports both versions of all ten tiles and compares the other
60 GLBs by hash. Compare the default against the stock export with the same
Blender version. These review directories keep the game's existing model cache
intact.
