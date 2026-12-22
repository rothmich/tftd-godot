# TFTD Godot

An unofficial 3D remake of *X-COM: Terror from the Deep* in Godot 4.6 and C++20. Build an underwater base, intercept alien subs and send a squad down the Triton ramp into the dark. The aim is to keep the tension of the original turn-based game while making depth, damage and movement easier to read.

**[Download the Windows x64 beta](https://github.com/rothmich/tftd-godot/releases/download/v0.1.0-beta.6/TFTD-Godot-Win64-Setup.exe)** · [Release notes and checksum](https://github.com/rothmich/tftd-godot/releases/tag/v0.1.0-beta.6) · [Report a bug](https://github.com/rothmich/tftd-godot/issues/new)

**Requires your own installed English copy of Terror from the Deep.** The beta includes the campaign, individual battles and terrain viewer. The original game data stays on your computer.

![Aquanauts inside the Triton on the seabed before deployment](docs/images/battle.png)

## Play on Windows

1. Install the original game. Find its `TFD` folder containing `GEODATA`, `GEOGRAPH`, `MAPS`, `ROUTES`, `TERRAIN` and `UNITS`.
2. Run the unsigned x64 installer. Select that data folder and a separate, empty installation directory for the remake. The installer recognises the default Steam location.
3. Start `game\TFTD-Godot.exe` or use the shortcut. Choose **New Game** to select a difficulty and place your first base. **Skirmish** lets you configure a mission, squad and loadout. **Battle Only** starts a quick battle after you pick a difficulty. **Terrain** opens the map gallery.

If you move the original game, update the single line in `game\tftd-path.txt`. Keep separate beta saves for now. Save compatibility across releases is still being tested.

## From first contact to recovery

| Geoscape | Base management |
| --- | --- |
| ![Picking a site in the North Atlantic](docs/images/globe.png) | ![Meridian base and its facilities](docs/images/base.png) |

Manage research, production, crews, fuel and funding as alien activity changes across the globe. Choose which contacts to chase, how close to engage and when to pull back.

![A Barracuda closing on an alien survey ship](docs/images/fight.png)

Damage from an interception carries over to the crash site. On the ground, floors can collapse, light affects sight and surviving aliens can be stunned for capture. Bring the squad and recovered equipment home, then prepare for the next contact.

## Original artwork and rebuilt terrain

Each pair shows the same map block and camera in Godot. The left side uses upscaled sprites from an original installation. The right side uses the Blender terrain library. Some tiles still use fallback artwork.

| Original artwork in Godot | Rebuilt in Blender |
| --- | --- |
| ![Island building with original sprites](docs/images/island-original.png) | ![Island building with rebuilt palms, railings and walls](docs/images/island-blender.png) |
| ![Original underwater ruins](docs/images/atlantis-original.png) | ![Rebuilt underwater ruins](docs/images/atlantis-blender.png) |

## Beta status

The campaign runs from base placement through the T’leth mission. A complete playthrough still needs testing. Especially useful reports cover long campaigns, multi-stage missions, terrain gaps, targeting, and saves before and after a crash recovery. See [campaign checks](docs/campaign_parity.md), [base operations](docs/base_operations.md), [interception](docs/interception.md) and [mission rules](docs/original_missions.md).

[Controls, technical notes and tests](docs/reference.md) · [How to contribute](CONTRIBUTING.md)

## Build from source

Use Godot 4.6.3, a C++20 compiler, Python 3, CMake, Ninja and Git. From the repository root, with the game closed, run

```sh
git clone https://github.com/godotengine/godot-cpp.git thirdparty/godot-cpp
git -C thirdparty/godot-cpp checkout 7d69bf214ce5f4bd2a75ce9047f606bdd536e679
cmake -B build -G Ninja -DCMAKE_BUILD_TYPE=Release -DGODOTCPP_API_VERSION=4.6
cmake --build build -j
godot --headless --editor --path project --import
```

Put the absolute path to your original game’s `TFD` directory on one line in `project/tftd-path.txt` or use the default Steam path. Run `godot --path project`. To reproduce an island mission, run `godot --path project -- --terrain=ISLAND --seed=42 --hour=12`.

Generated Blender libraries live under `cache/` outside version control. A fresh checkout can look different from the packaged beta. See the [terrain notes](docs/reference.md#terrain-modelled-in-blender) and [Windows packaging guide](tools/win64/README.md).

## Credits and license

Project code and original contributions are released under the [GNU GPL v3.0](LICENSE). Rules draw on [OpenXcom](https://github.com/OpenXcom/OpenXcom) (GPL-3.0). Instruments come from [VSCO 2 Community Edition](https://github.com/sgossner/VSCO-2-CE) by Versilian Studios (CC0). See the [mesh credits](project/meshes/README.md) for Blender Studio’s human base meshes (CC0).

This unofficial fan project has no affiliation with or endorsement from the owners of X-COM. The original game and artwork visible in screenshots remain the property of their respective owners. Please keep original game files out of the repository and releases.
