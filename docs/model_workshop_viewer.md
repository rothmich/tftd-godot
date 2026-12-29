# Local model workshop

The **Terrain** gallery opens **3D Model Workshop** when one of the local model banks is present. The viewer scans local cache folders at runtime, so generated GLB files and texture banks stay out of the repository. Each entry shows its key and source. When several banks contain the same key, each source remains individually selectable.

| Source label | GLB directory |
| --- | --- |
| Workshop | `cache/fidelity/aaa/models` |
| Local | `cache/fidelity/google-dec29/models` |
| Extra | `cache/fidelity/google-extra/models` |
| Defence | `cache/fidelity/defences/models` |
| Fitted | `cache/terrain/triton-fitted` |
| Scenery | `cache/terrain/scenery` |

Any one directory is sufficient. Only load models you trust. Workshop entries sort first for a key. This viewer does not change gameplay asset selection.

Select a row or search by model key. Drag over the preview to orbit, use the mouse wheel to zoom, or press the arrow keys to move between filtered entries. **Reset View** restores the framing. The detail panel reports triangles, surfaces, the largest texture dimensions and material map types. The viewer releases the previous GLB before replacing it, so inspection does not accumulate model instances.

If `cache/terrain/models/<KEY>.glb` exists, **Show Stock Match** toggles between that model and the selected local variant. The stock button stays disabled when no matching comparison model is available. **Close** or Escape returns to Terrain.

## Headless check

From the repository root, with Godot 4.6.3 on `PATH`, run the following command.

```powershell
godot --headless --path project --script ../tests/model_workshop_viewer.gd
```

The check expects at least one local model. Install matching keys in different folders to exercise duplicate selection. It exercises source discovery, duplicate visibility, search, model loading, mesh metrics, selection, one-at-a-time replacement, stock comparison availability and camera controls.

The viewer uses Godot's built-in GLTF loader and renderer. A 4K source texture is retained at its source resolution when the GLB embeds it. The detail panel reports texture dimensions found in loaded PBR material maps. A GLB without those maps cannot be upgraded by this inspection view, and this tool does not claim ray tracing, path tracing or DLSS support.
