# Automatic craft selection

The game now checks `cache/fidelity/aaa/models` for locally built craft first.
When the directory is absent or a hull is incomplete, the ordinary craft
loads as before. There is no automatic download or extra bake at startup.

To review a different folder without overwriting a working model, point
`TFTD_CRAFT_PREVIEW_DIR` at an absolute directory of locally built GLBs
before starting Godot. Run these commands from the repository root in PowerShell.

```powershell
blender -b --factory-startup --python-exit-code 1 -P tools/blender/craft/build_craft.py -- cache/preview MANTA
$env:TFTD_CRAFT_PREVIEW_DIR = (Resolve-Path cache/preview).Path
godot --path project
Remove-Item Env:TFTD_CRAFT_PREVIEW_DIR
```

Set this only for trusted model files. Restart after changing files. The
loader caches scenes for the lifetime of the process.

Interception looks for `Craft_MANTA.glb`, `Craft_BARRACUDA.glb`,
`Craft_HAMMERHEAD.glb` and `Craft_LEVIATHAN.glb`. Sub pens share the
Manta and Barracuda previews. The transports in the base still use the
battle map. Launcher, projectile and terrain paths are unchanged.

Each preview needs a nonzero hull volume, `Engine_1` and every numbered
`Hardpoint_` required by its craft rules. A missing or unusable model falls
back to the ordinary lookup for that craft. Set the variable to `stock`
to bypass the workshop for comparisons. Explicit directories passed to `craft_files()` still win.

Run `godot --headless --path project --script ../tests/craft_preview.gd` to
check selection with synthetic hulls. The fixture missing a weapon mount
produces one expected warning. With built hulls and weapons installed, run
`tests/interception_models.gd` the same way with the variable set and unset
to check real weapon attachments.
