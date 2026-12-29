# Detailed scenery in battle

A local scenery bank gives static terrain its own baked materials. Install the standard Blender terrain first. Without the corresponding original model, the renderer continues to use its usual terrain path. A separate bank avoids overwriting generated tiles. Rebuild the native extension after applying this change.

## Prepare a set

The converter requires Python 3 and Pillow 9.1 or newer. It accepts the [Blender workshop](https://github.com/rothmich/tftd-godot/pull/12) layout with `models/<KEY>.glb` and a `manifest.json` mapping each key to its `key`, SHA-256 hex digest in `sha256` and a measured `uv_overlaps` count of zero. Use only local bakes you trust. No assets are downloaded or distributed here.

For example, with the pipeline and pyramid models already baked, run from the repository root.

```sh
python tools/blender/terrain/prepare_scenery.py cache/fidelity/aaa cache/terrain/scenery PIPES_00 PYRAMID_16
```

Omit the keys to process all supported families in the manifest. The converter expects static, single-node meshes with UVs, normals and three or four embedded 4096 × 4096 PNGs. It checks each digest before processing the model. A failed batch leaves the destination absent. Build into a new directory each time and switch directories with the game closed.

The default 1024-pixel copies limit texture memory when dozens of different tiles share a mission. The converter resamples images and updates buffer offsets while preserving mesh bytes, UVs and material links. Choose `--size 512`, `--size 2048` or `--size 4096` as needed. At 4096 it keeps the exact source GLB. Three uncompressed 4K RGBA images alone would occupy 192 MiB before mipmaps. Start with a few keys for full resolution. The output report records each installed digest.

## Runtime

The renderer looks for matching keys in `cache/terrain/scenery` automatically. Families cover island and port scenery, pipeline stations, aircraft, Atlantis, Mu, pyramid, alien colony and crypt tiles, seabed debris and submerged wrecks. This is a list of eligible families. Coverage depends on the models actually built and placed.

The map skips craft, doors and open door frames, lifts, raised parts and a pipeline stair cutaway. On first use it checks that the low and high corners of the replacement bounds each match within 25 mm, and that the baked surfaces have normals, UVs and matching color, normal, occlusion, metallic and roughness maps. Transparent untextured glass may accompany a painted surface. All instances of one part share its mesh until the map reloads. The original tile data continues to govern movement, visibility and damage. A failed check retains the existing model. Set `TFTD_SCENERY=stock` before starting the game for a comparison.

## Verification

```sh
python tools/blender/terrain/test_prepare_scenery.py
godot --headless --path project --fixed-fps 60 --script ../tests/scenery_bank.gd -- PIPES ALART
```

The first test is independent of the game. The second requires game data, the native extension and installed compatible tiles that occur on each requested map. It loads both variants of the same deployment and checks tile identity, positions, standability, fog, reveal and mesh sharing. For a wider local bank add `ISLAND PORT PLANE ATLAN MU GAL MSUNK SEABED GRUNGE CRYPT`. GRUNGE and CRYPT use the terrain gallery’s default blocks. Other tests use seed 42 with five blocks per side. If a deployment has no replacements, the test fails to prevent a false pass.
