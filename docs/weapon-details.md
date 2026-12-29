# Marine ordnance detailing

The regular 47-item Blender export now adds flush fasteners, cooling louvers,
charge indicators and pressure fittings to the four supported weapons. Other
item builders run as before. The fittings stay inside each original model
bound and use its existing palette, camera and mesh kit.

Supported item IDs are 00 Gauss Rifle, 05 Gauss Pistol, 06 Heavy Gauss and 07
Hydro-Jet Cannon. The normal build includes the complete item set. With no
item IDs, `--ordnance-detail` builds only these four weapons. A specific
subset works when every selected item has a detail recipe. `--stock-ordnance`
gives an unmodified model baseline and also works with the full set or a
subset. The detail and stock flags cannot be used together.

Set `BLENDER_EXE` and `GODOT_EXE` in PowerShell. Run these
commands from the repository root.

```powershell
$repo = (Get-Location).Path
$stock = Join-Path $repo "cache/stock"
$detail = Join-Path $repo "cache/detail"
& $env:BLENDER_EXE -b --factory-startup --python-exit-code 1 -P tools/blender/items/render_items.py -- $stock 8 stamp=weapon-default-5 --stock-ordnance
& $env:BLENDER_EXE -b --factory-startup --python-exit-code 1 -P tools/blender/items/render_items.py -- $detail 8 stamp=weapon-default-5
& $env:GODOT_EXE --headless --path project --script ../tests/weapon_details.gd -- (Join-Path $stock "models") (Join-Path $detail "models")
```

For compatibility, `--ordnance-detail` with no item IDs produces only the
four detailed weapons. Explicit IDs work for those supported recipes; an
unsupported ID fails with an explanation instead of silently making a stock
model.

The Godot test compares triangle counts and model bounds. The same stock
directory used for both arguments is a negative control and should fail all
four checks.

The game item picture cache stamp was advanced to version 5 so the updated
inventory pictures are regenerated on the next normal build. Generated GLBs
and inventory pictures stay under cache. These procedural additions use the
existing item kit and were developed with AI assistance.
