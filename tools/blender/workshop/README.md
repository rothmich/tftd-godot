# Blender model workshop

Build and inspect one model, an entire family, or all 175 workshop models. The
default `all` selector includes the 86 alien fleet tiles and six Triton interior pieces.
Everything generated here goes under `cache/fidelity/aaa`. No game installation,
texture download, renderer fork or Blender add-on is needed.
The normal build does not run these tools.

| Selector | Models | Source |
| --- | ---: | --- |
| `alien_fleet` | 14 | [Wrecked reactors, open hatches and exposed power pylons on UINT2, UINT3 and UFOBITS](alien_fleet.py) |
| `alien_fleet_w2` | 19 | [UEXT2 and UEXT3 hulls, bulkheads and lift hatch](alien_fleet_w2.py) |
| `alien_fleet_w3` | 15 | [UEXT3 outer hull sections](alien_fleet_w3.py) |
| `alien_fleet_w4` | 19 | [UINT1 interior tiles 00–18](alien_fleet_w4.py) |
| `alien_fleet_w5` | 19 | [Remaining UINT1 fixtures and interior tiles](alien_fleet_w5.py) |
| `fleet` | 6 | [Barracuda, Manta, Hammerhead, Leviathan, Escort and Survey Ship](fleet.py) |
| `worker` | 1 | [Base technician with separate arm, head and body pivots](worker.py) |
| `harbour` | 11 | [Crane, dock equipment, pipes and furniture](harbour.py) |
| `interiors` | 15 | [Stasis pods, consoles, power equipment and doors](interiors.py) |
| `pipes_scenery` | 20 | [Pipeline station decks and walls](pipes_scenery.py) |
| `pyramid_scenery` | 22 | [Pyramid slopes, floors and relief walls](pyramid_scenery.py) |
| `triton_bulkheads` | 6 | [Pressure door, open sill, two posts and two partitions](triton_bulkheads.py) |
| `ruins` | 8 | [Monuments, island vegetation and wreckage](ruins.py) |

The Triton group covers the closed pressure door (16), open threshold (17),
corner post (42), skirting (43) and two partitions (44 and 45). These
are workshop assets. The tactical door code still selects the standard
terrain models. Keep complete open and closed sets together when
reviewing placement, collision and the door animation.

## Alien ship fittings

The UEXT3 exterior now uses a machined hull rib behind the brace, a closed
porthole ring and inset frame corners. The UINT1 interior separates the
lift discs, leaves room between the stairs and their treads and clears the
wall post from its cap. The power collar uses a lighter coil ring.

After baking the following models, check the GLB digests, UV reports,
material bindings and hardware selection with the focused test.

`UEXT3_00`, `UEXT3_01`, `UEXT3_02`, `UEXT3_06`, `UEXT3_09`, `UINT1_15`,
`UINT1_19`, `UINT1_21`, `UINT1_27`, `UINT1_29`, `UINT1_31`, `UINT1_32`,
`UINT1_38`.

```sh
godot --headless --path project --script ../tools/blender/workshop/verify.gd -- fittings
```

[Matched Blender renders](https://github.com/olekspa/tftd-godot/tree/06ee9a23b958dd121b69c5696c95dc1427d5dcb0/fittings)
show the previous and revised workshop exports.

## Build a single model

Run from the repository root. The geometry step uses Blender's bundled
Python. The bake step uses a separate 64-bit Python environment and a C++17
compiler. Windows testing used Blender 5.3.1, Python 3.12, the Visual Studio
2022 C++ workload and Godot 4.6.3. The compiler helper also accepts g++ or
clang++ on PATH. Those compilers have not been tested here.

```powershell
python -m venv cache/model-env
$py = "cache/model-env/Scripts/python.exe"
$tool = "tools/blender/workshop"
& $py -m pip install numpy scipy Pillow embreex
& $py "$tool/build.py" list
blender -b --factory-startup --python-exit-code 1 -P "$tool/build.py" -- stage alien_fleet
& $py "$tool/build.py" bake alien_fleet
blender -b --factory-startup --python-exit-code 1 -P "$tool/build.py" -- stage Craft_MANTA
& $py "$tool/build.py" bake Craft_MANTA
godot --headless --path project --script "../$tool/verify.gd" -- Craft_MANTA
```

Stage and bake the alien fleet recipes directly. Their output is a complete
replacement tile mesh; original terrain GLBs are not required for the bake.
Stock and replacement GLBs may be kept in ignored cache folders for matched
review renders, and are not part of the workshop source.

Replace `Craft_MANTA` in both build commands with a family, a list of exact
keys or `all`. Pass exact keys to the Godot check, or use `all` to require
the complete set of 175. Avoid concurrent bakes into one directory because
the manifest is shared. Allow several GB of free space for a complete build with all five waves of tactical terrain tiles.
The 175 GLBs alone occupied 2.19 GiB in the Windows build. Keep space
for the separate textures, scene files and stage arrays as well.

- **Stage** saves editable scenes to `blend/` and triangulated arrays to
  `stage/`. The Python recipes are canonical. Save manual Blender experiments
  under other names before staging again. The baker reads the arrays and
  does not automatically pick up edits to a saved scene.
- **Bake** compiles a local raster helper on first use, calculates ambient
  occlusion with Embree and unwraps the opaque parts of each model. It
  writes 4096 × 4096 base color, tangent normal and combined occlusion,
  roughness and metalness maps. Emissive models get a fourth map. Glass
  may use a separate material. PNGs in `textures/` are embedded in
  `models/<key>.glb`. The manifest records hashes, bounds and coverage.
- **Verify** imports the GLBs into Godot, checks bound textures, validates
  the manifest hash and compares the crew and craft hierarchies against
  [the attachment coordinates](anchors.json). Coverage checks reject
  repeated samples at texture resolution. They do not certify the absence
  of every subpixel UV overlap, intersection between parts or gameplay
  clearance issue.

Run `& $py "$tool/test_raster.py"` to exercise a shared diagonal across
two raster bands, reversed winding and deliberate double coverage.

## Checking the collection

Generate the entire library with `stage all` and then `bake all`. Use
`verify.gd -- all` to import all 175 models in Godot. The standalone bake
uses the workshop palette for the station and temple parts. The original
game files are unnecessary for generation. The Godot test checks the GLB
hash, UV overlap report, bound maps and the declared attachment points.
It does not prove that tile edges line up in every mission or that moving
parts have enough clearance. Review those in the game before replacing a
terrain bank.

## Compare two versions

Generate the upstream hull into a separate directory, then render both
versions with the same Cycles camera and lights.

```powershell
blender -b --factory-startup --python-exit-code 1 -P tools/blender/craft/build_craft.py -- cache/stock/models MANTA
blender -b --factory-startup --python-exit-code 1 -P "$tool/compare.py" -- cache/stock/models/Craft_MANTA.glb cache/fidelity/aaa/models/Craft_MANTA.glb cache/pairs
```

The result is a studio review pair. The workshop leaves the stock loaders,
terrain rules, collision, saved games and local assets alone. Compare the
model in its intended context before adopting it. The studio lights and PBR
materials can look different under the game's terrain shader.

## Sources

These recipes were developed with AI assistance. The 86 alien fleet
tiles, 20 pipeline tiles and 22 temple tiles were adapted from the Google
Antigravity modeling pass. Their geometry
and material generators are self-contained in this workshop.

The 26 reusable hardware inputs in [machined](machined/) are small, untextured
meshes paired with their editable Rattle Blender CSG recipes. The included
GLBs let ordinary Blender use the parts directly. To reproduce a part with
the optional Rattle CLI, run, for example,

```powershell
rattle-blender eval --json --out cache/dive_gauge.glb tools/blender/workshop/machined/dive_gauge.pipe
```

The anchor list describes the model interface, including named hardpoints,
engine markers and worker pivots. The four player craft and worker layouts
were checked against this repository's Blender generators. The two alien
craft have their own preview layouts. No stock mesh buffers, original game
data or external texture packs are included.
