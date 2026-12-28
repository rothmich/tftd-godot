# Fractured volcanic vents

The volcanic terrain generator builds 78 models. By default, nine geothermal
vents include a segmented rim and narrow cooling seams. The blocks follow
the original tile coordinates and use the existing basalt, anhydrite and
mineral palette. Use `--stock-vents` for the original profile. Existing build
commands with `--fissured` continue to work. Rebuild the models once to
refresh an existing export.

Run these commands from the repository root.

```powershell
blender -b --factory-startup --python-exit-code 1 -P tools/blender/terrain/build_volcanic.py -- cache/stock --stock-vents
blender -b --factory-startup --python-exit-code 1 -P tools/blender/terrain/build_volcanic.py -- cache/fissured
godot --headless --path project --script ../tests/volcanic_fissures.gd -- (Resolve-Path cache/stock) (Resolve-Path cache/fissured)
```

The test imports all 78 models, confirms nine expected changes and compares the
hash and triangle count of the other 69. It catches a default build missing the
vent detail and an accidental edit to any neighboring tile. The additions stay
inside the 2 m tile envelope and are visual surface detail. Mission maps,
height data and collision are unchanged.

For an optional topology check, use the [mesh audit from PR #2](https://github.com/rothmich/tftd-godot/pull/2)
on the output directory with `python tools/blender/audit_meshes.py cache/fissured --strict`.
This separate tool checks every exported GLB for duplicate triangles,
degenerate faces, non-manifold shared edges and inconsistent winding. Each closed
basalt sector has a matched bottom face. The eight thin cooling strips
are intentionally open, adding 48 boundary edges per changed model.

For paired Blender renders, use a fixed-camera script to render the upstream
and revised exports together. The submitted review images show `VOLC_15` and
`VOLC_40` with the same orthographic framing, light positions and samples.

The generator uses Blender's bundled tools and materials. No downloaded model,
texture or licensed art is needed. The additive geometry and the `--fissured`
option were developed with AI assistance.
