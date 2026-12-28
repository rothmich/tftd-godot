# Check exported Blender meshes

Use this read-only diagnostic after generating GLBs. It needs Python 3.10 or later and NumPy. It reads files directly without opening Blender, Godot or the game data. All reports stay in the ignored cache.

```sh
python -m pip install numpy
python tests/audit_meshes.py
python tools/blender/audit_meshes.py cache/terrain/models > cache/terrain-audit.json
python tools/blender/audit_meshes.py cache/base/models --strict > cache/rooms-audit.json
```

Each readable file has a relative name and SHA-256. Compare the same files across revisions and use the mesh index and name to find the relevant part in Blender. The tool records unreadable files under `error` and continues with the rest of the folder. It returns a nonzero status for missing inputs or unreadable geometry. With `--strict` it also fails on duplicate or zero-area triangles.

| Finding | Interpretation |
| --- | --- |
| `degenerate` | The triangle has exactly zero area. It is excluded from edge counts. |
| `duplicate` | An additional face uses the same three positions in either order. Check double-sided surfaces. |
| `open_edges` | One face uses the edge. This is common on sheets, cutaways and vegetation. |
| `shared_by_three_or_more` | Multiple faces meet along the edge. Inspect touching shells and junctions before welding. |
| `same_direction` | Two incident triangles traverse their common edge the same way. Check face winding. |

The scan combines primitives of each mesh and welds identical positions across UV, material and normal splits. It keeps separate meshes independent. Counts are per mesh definition in local coordinates, before instancing, skinning or animation. A zero count does not establish correct shading, visual quality, clearance or collision. No repair is applied.

The tool targets Blender's standard embedded GLB 2 triangle exports, with float positions and optional unsigned indices. Compressed geometry, sparse accessors and external buffers are outside its scope. It is a development tool for locally built models.
