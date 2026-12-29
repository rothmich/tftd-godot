# Battlefield connectivity check
## Purpose
This tests 12 deterministic deployments. It asks the native pathfinder whether the player soldier can reach a clear cardinally adjacent tile for every alien while all currently spawned units are considered occupied.
## Why the previous check was misleading
The test formerly called `reachable_tiles_for(soldier, 100000)` and interpreted all returned tiles as the full connected area of the battlefield. That function deliberately clamps a size-one soldier's movement range to twice their energy. With default energy 60 this only includes paths costing at most 120 TU. Enemies farther away were incorrectly labeled out of reach even when `path_cost_for` found an unbounded path.
## Run
From the repository root, after a headless editor import:
```powershell
$env:APPDATA = (New-Item -Force -ItemType Directory cache/battlefield-roaming).FullName
$env:LOCALAPPDATA = (New-Item -Force -ItemType Directory cache/battlefield-local).FullName
godot --headless --path project --script ../tests/battlefield.gd -- --reachability-only
```
Omit `--reachability-only` to continue with the original Triton door and short-battle checks.
Routes taking more than one turn are reported separately. A deployment still fails if any alien has no path to any of the four adjacent standing tiles under current occupancy and collision rules.
