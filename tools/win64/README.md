# Windows x64 packaging

Build the [project](../../README.md#build-from-source) and import it in Godot first. Use the x64 release template for Godot 4.6.3 and a compatible, self-contained x64 extension at `project/bin/libtftd_godot.dll`. Supply a runtime folder with `windows_release_x86_64.exe`, `Godot-LICENSE.txt`, `Godot-COPYRIGHT.txt` and `Godot-cpp-LICENSE.md`.

Generate the Blender model libraries under `cache/{terrain,base,craft,items}/models` and the item icons under `cache/items/icons`. Check the model and icon lists before publication. The packer includes those local outputs even though Git ignores them. Keep the original installation entirely separate.

With Git, Python 3, Windows PowerShell and the .NET Framework 4.x compiler available, run from the checkout with a new output directory

```powershell
python tools/win64/package.py . C:/runtime C:/builds/beta6
Get-FileHash C:/builds/beta6/TFTD-Godot-Win64-Setup.exe -Algorithm SHA256
```

Inspect the ZIP for local files and proprietary data. Publish only the installer and checksum. The installer embeds the ZIP. Test with an empty destination and a valid TFD folder. The unattended form takes `--extract "destination" "original TFD path"` and skips shortcut creation. Verify both New Game and Battle Only before publishing.
