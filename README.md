# TFTD Godot 4.6 (C++ GDExtension)

A 3D, dynamically lit version of the *X-COM: Terror from the Deep* Battlescape, built on Godot 4.6 and C++20.
It reads the original game files from your own installation. No game assets are included here, and none may be committed.

## Build

1. Get `godot-cpp` (tested with commit `7d69bf214ce5f4bd2a75ce9047f606bdd536e679`):
   ```bash
   git clone https://github.com/godotengine/godot-cpp.git thirdparty/godot-cpp
   git -C thirdparty/godot-cpp checkout 7d69bf214ce5f4bd2a75ce9047f606bdd536e679
   ```
2. Build the extension. It is written straight to `project/bin/`, so close the game first:
   ```bash
   cmake -B build -G Ninja -DCMAKE_BUILD_TYPE=Release -DGODOTCPP_API_VERSION=4.6
   cmake --build build -j
   ```
3. Open `project/project.godot` in Godot 4.6, open `scenes/main.tscn`, and set **Tftd Root** on `TftdMapNode`
   to the folder that contains `GEODATA/`, `MAPS/` and `TERRAIN/`.

## Controls

| Control | Action |
|---|---|
| Left-click | Select a soldier, walk to a tile, or shoot in Snap/Aimed mode |
| Right-click | Turn the selected soldier |
| Right-drag, mouse wheel | Orbit, zoom |
| W A S D (Shift: faster) | Pan |
| Q / E or Page Down / Page Up | Hide / show upper levels |

## Tests

Each script runs the real game and prints its findings:
```bash
godot --path project --script ../tests/autoplay.gd -- <screenshot-prefix> <random-seed>
```
`autoplay.gd` plays a battle on all 13 coral maps and ends with `FAILS=0` when no rule was broken.

| Script | Checks |
|---|---|
| `movement_and_turns.gd -- <map> <screenshot-prefix>` | Path rules on all maps, then walks and turns by mouse click |
| `visibility_and_combat.gd -- <screenshot-prefix>` | Fog, line of sight, shooting, destruction |
| `picking_and_chunks.gd` | Tile picking against real ray hits, stale chunks after destruction |
| `mesh_performance.gd -- <screenshot-prefix>` | Vertex count, rebuild time, reference pictures |
| `unit_models.gd -- <screenshot-prefix>` | The carved unit models from the original viewing angle |

## Credits

Several game rules follow the source code and rulesets of [OpenXcom](https://github.com/OpenXcom/OpenXcom) (GPL-3.0).
Keep that licence in mind before distributing this project.
