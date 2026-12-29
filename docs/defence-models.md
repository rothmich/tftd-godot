# Defence rooms with rotating turrets

The base planner can use four locally installed GLBs. Put them under `cache/fidelity/defences/models/` with the following names.

| Facility | File |
| --- | --- |
| Gauss Defences | `Gauss_Defences.glb` |
| Sonic Defences | `Sonic_Defences.glb` |
| PWT Defences | `PWT_Defences.glb` |
| Torpedo Defences | `Torpedo_Defences.glb` |

Each model must have a mesh-bearing `Spin_turret` with its origin at the rotation axis, a separate `Shell_Roof` mesh, four meshes named `Door_N`, `Door_E`, `Door_S` and `Door_W`, and at least four `Spot_*` crew markers. Use the standard room coordinates. With a missing or incompatible rig the loader tries the normal `cache/base/models` file, then the procedural stand-in. Other facilities keep their existing model selection.

## Preparing a split from Blender stages

The runtime accepts standard GLBs with the layout above. The helper in `tools/prepare_aaa_defence_turrets.py` is specific to the four Google Antigravity assemblies that stored turret parts in the roof. If you have those source files, use Python and NumPy with an empty output directory.

```sh
python tools/prepare_aaa_defence_turrets.py --stage-dir cache/fidelity/aaa/stage --source-model-dir cache/fidelity/aaa/models --output-root cache/fidelity/defences
```

This writes copies of the NPZ stages. It converts selected vertices to the local frame of each turret while retaining the world coordinates used for ambient occlusion and bounds. It leaves the input stages alone.

For a full bake, add `--forge-dir PATH` to the same command and provide a trusted local copy of the AAABench packer with its native rasterizer, `preserve_nodes` support and the `save_bc7` parameter. The source assemblies, finished GLBs and this external packer are separate inputs. The earlier workshop baker in #12 does not yet support that node mode. The runtime itself has no dependency on Python or the baker.

## Checking a build

Run from the repository root after importing the project with Godot 4.6.3.

```sh
godot --headless --path project --script ../tests/base3d_defences.gd -- installed
godot --path project --script ../tests/base3d_defence_gallery.gd -- before
godot --path project --script ../tests/base3d_defence_gallery.gd -- after
```

The first command requires all four split models, builds rooms through the campaign base planner and checks their source paths, door meshes, roof cutaways, crew positions and spinner registration. Omit `-- installed` to check the fallback in a checkout without these files. The two rendered views in `cache/review` compare procedural stand-ins with the rigged models under the same camera, lighting and roof cutaway.
