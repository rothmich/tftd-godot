# Tactical static workshop tiles

The battle renderer can draw reviewed workshop models for six static terrain
parts: the Triton corner post `TRITON_42`, structural rib `TRITON_43`,
equipment partition `TRITON_44` and viewing-port partition `TRITON_45`, plus
the two previously supported corner posts `UINT3_09` and `UINT3_10`. Put each
GLB in `cache/fidelity/aaa/models` and keep the regular terrain model bank
installed. These GLBs are local workshop assets; the game continues to load
its installed models when an asset is missing or fails validation.

Each replacement is read on first placement and shared by all occurrences of
that part in the current terrain bank. The installed geometry still drives
tile placement, collision, picking and damage. The drawn instance retains its
regular fog, damage and cutaway behavior. The loader requires one PBR surface,
4096 × 4096 albedo, normal, ambient occlusion, roughness and metallic maps,
with an optional 4096 × 4096 emission map. It rejects moved origins and bounds
that differ from the installed part by more than 25 mm at either end. A
missing or mismatched model keeps the installed mesh. Do not enlarge this fit
limit to accept geometry; reshape the workshop model to the installed slot
and rerun both render modes instead.

`TRITON_16` and `TRITON_17` are the paired closed/open door leaves. They stay
on the installed model path because native door animation matches their
triangles between states. Other animated and walkable pieces remain unchanged.

Set `TFTD_TILE_DIR` to `stock` to skip all workshop models, or to an absolute
directory to load candidates from somewhere else. Leave it unset to use the
default workshop directory. With no override, `TRITON_44` and `TRITON_45`
use a matching GLB in `cache/terrain/triton-fitted` when present. This keeps
the source workshop models and their manifest intact. Restart the game after
changing model files.

## Fit the workshop frames safely

Blender can produce copies of the two oversized frame assets without
overwriting their source GLBs. Run this from the repository root, changing
only the Blender executable path if needed:

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" `
  --background --python scripts/fit_triton_static_slots.py -- `
  --input-dir cache/fidelity/aaa/models `
  --output-dir cache/terrain/triton-fitted
```

The script shrinks only the excess depth of `TRITON_44` and width of
`TRITON_45`, validates the exported single-mesh GLBs and their embedded 4K
PBR maps, and refuses to overwrite outputs. It writes source/output SHA-256
hashes to `cache/terrain/triton-fitted/fit_manifest.json`. This is separate
from `cache/fidelity/aaa/manifest.json`, which keeps the original workshop
asset records unchanged. If re-fitting, choose a new output directory, verify
the images and tests, then promote the two GLBs and fitting record together.

## Check the Survey Ship

Build the native extension and import the project first. Supply local game
data and the original terrain and craft models. Run these commands from the
checkout root:

```powershell
$env:TFTD_TILE_DIR = "stock"
godot --headless --path project --script ../tests/workshop_triton.gd -- stock

$env:TFTD_TILE_DIR = ""
godot --headless --path project --script ../tests/workshop_triton.gd -- detail
```

The new test places the real Blender terrain bank at seed 2, verifies all
three installed-part replacements present there, checks each mesh's shared
PBR resource, fog visibility, unchanged tile placement hash and active native
door rig, then sweeps seeds 1–12 over the Triton parts placed by those
layouts. `TRITON_43` does not occur in those twelve layouts, so its GLB is
also opened directly by Godot and checked for a single 4K PBR mesh surface.
The paired stock and detail runs should have the same seed-2 placement hash
and report zero failures. Run the existing `workshop_posts.gd` the same way
to retain coverage for the original two workshop posts. `battlefield.gd`
continues to test that both Triton door leaves move open for passage and
close on the turn boundary.

The texture maps raise memory use over the stock palette shader. The
on-disk GLB size does not predict its GPU texture cost. No low-memory GPU
performance measurements are available.
