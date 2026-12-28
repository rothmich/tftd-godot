# Continuous alien surface detail

This contribution adds a reproducible Blender generator for the Gillman,
Lobster Man, and Tasoth near/far creature meshes. It sculpts the existing
continuous piece surfaces in place: it does not add detached ribs, tubes, or
other applique geometry. The near and far variants retain their original
topology, indices, piece order, skin weights, and rig data. Only vertex
positions and per-vertex colors are edited; piece bounds are regenerated.
The tool also checks packed face orientation and backs off edits that would
fold faces after TCR's 16-bit position quantization.

## Build

Use Blender 5.3 or newer with the repository's normal project files present.
From the repository root:

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe' --background --python tools/blender/fauna_detail.py
```

By default this processes all three selected species and both LODs. Outputs
are written to the ignored `cache/fauna-detail/` directory, including
`gillman_near.bin`, `gillman_far.bin`, `lobster_near.bin`, `lobster_far.bin`,
`tasoths_near.bin`, `tasoths_far.bin`, and `manifest.json`. With the loader from #18, the battle uses these outputs automatically. The manifest
records each generated mesh's source and result hashes, per-piece counts,
changed vertex counts, and maximum displacement. Generated files are local
review/build outputs, not source assets to commit.

The editable implementation is in `tools/blender/fauna_detail.py`; the
species-specific continuous sculpt fields are in
`tools/blender/fauna_sculpt.py`. `tools/blender/tcr_skin.py` handles native
TCR1 serialization while preserving non-geometry metadata.

## Native Godot check

Pass a Godot 4.6.3 console executable to the isolated headless harness:

```powershell
python -B tools/blender/test_fauna_detail.py 'C:\path\to\Godot_v4.6.3-stable_win64_console.exe' 2>&1 | Tee-Object cache/fauna-test.log
```

The harness copies the project to a temporary directory while omitting local
Godot imports and the private game path, sets temporary Godot user/cache
directories, and then runs stock, repeated-stock negative-control, and
generated-mesh loads in fresh native headless processes. The GDScript test
constructs all three species through the project's native `TftdUnitNode`,
checks the near/far body meshes, valid bounds and rig/pose behavior where a
skeleton is used, and hashes the actual Godot `Mesh` vertex arrays. The
negative control requires two stock loads to produce the same digest. Each
generated species must preserve stock triangle totals while changing the
runtime vertex digest, which catches a generator or loader that only changes
counts or merely rewrites an identical file.

## Matched visual review

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe' --background --python tools/blender/review_fauna_detail.py -- cache/review
```

The renderer loads the stock and generated near meshes under identical studio
materials, lighting, cameras, and framing. It writes a full-body and close-up
before/after pair for every selected species under ignored
`cache/review/`. It also saves an editable Blender scene for each selected species.
These images are visual review artifacts, not game assets.

## Scope and limitations

This is a surface and color pass on the existing game-compatible meshes, not
a topology rebuild or a new rig/animation set. It cannot establish AAA asset
quality by itself. The Blender renders are controlled previews; the native
Godot harness checks loading, mesh buffers, and rig behavior, but it is not a
full gameplay acceptance run. It does not change materials globally, weapons,
other species, or project rendering settings.
