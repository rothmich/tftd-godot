# Air Lock · lined dive pool

| Stock profile with `hydraulic=0` | Default lined profile |
| --- | --- |
| ![Original pool, close view](images/air-lock-before.png) | ![Lined pool, same camera](images/air-lock-after.png) |

Both images were rendered from the repository's Blender room kit using the same camera, lights and 16 Cycles samples. The largest visible change is the inner face of the hazard-striped rim. No original game files are needed to generate the model or these images.

The default pass replaces the thin interior wall and cut rim with closed, stepped profiles and adds a recessed ceiling to the removable roof. The central diving aperture remains open. Pass `hydraulic=0` to build the original profile. `hydraulic=1` remains accepted and explicitly selects the lined profile. The option applies only to the Air Lock. The door groups, light positions, water, standing positions and game rules stay in place.

## Reproduce both exports

Use Blender 5.3 from the checkout root. Outputs stay under `cache/`. The two variants can coexist. To install the lined version in a development checkout, generate it into `cache/base` after backing up any locally edited Air Lock export.

```sh
blender -b --factory-startup --python-exit-code 1 --python tools/blender/base/build_rooms.py -- cache/variant-0 Air_Lock hydraulic=0 samples=16
blender -b --factory-startup --python-exit-code 1 --python tools/blender/base/build_rooms.py -- cache/variant-1 Air_Lock samples=16
godot --headless --path project --script ../tests/air_lock_variants.gd
```

Run the Godot check after building and importing the project. With no arguments, it compares the default `cache/variant-1` export against the `hydraulic=0` stock export in `cache/variant-0`. It also accepts two direct GLB paths for checking other build locations. The test compares the transforms of 21 named nodes. The room and removable roof must gain triangles. Door and water triangles must keep their original coordinates. It does not simulate crew movement or evaluate appearance in the campaign.

| Blender 5.3.1 export | `hydraulic=0` | Default (`hydraulic=1`) |
| --- | ---: | ---: |
| Triangles | 26,448 | 31,836 |
| Doors / lights / standing positions | 4 / 6 / 8 | 4 / 6 / 8 |
| Boundary edges | 178 | 60 |
| Edges used by three or more faces | 89 | 54 |
| Duplicate or zero-area triangles | 0 | 0 |

For the edge counts, weld identical vertex positions across material and UV splits within each mesh. Count the incident triangles on each undirected edge. Open sheets and intentional contacts elsewhere in the room contribute to these counts. The model has not been certified watertight.
