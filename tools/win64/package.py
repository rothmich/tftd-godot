"""Pack a full Windows playtest from a built checkout and release template."""
import argparse
from pathlib import Path
import subprocess
import zipfile

parser = argparse.ArgumentParser()
parser.add_argument("checkout", type=Path)
parser.add_argument("runtime", type=Path, help="Godot template and notices")
parser.add_argument("output", type=Path, help="New working directory")
args = parser.parse_args()
root = args.checkout.resolve()
runtime = args.runtime.resolve()
out = args.output.resolve()
out.mkdir(parents=True, exist_ok=False)
project = root / "project"
here = Path(__file__).resolve().parent
tracked = subprocess.check_output(["git", "-C", str(root), "ls-files", "-z", "project"]).decode().split("\0")
allowed = {".gd", ".tscn", ".gdshader", ".gdshaderinc", ".gdextension", ".godot", ".bin", ".res", ".png", ".uid"}
with zipfile.ZipFile(out / "payload.zip", "x", zipfile.ZIP_DEFLATED, compresslevel=4) as z:
    for name in sorted(tracked):
        src = root / name
        if src.suffix in allowed:
            z.write(src, "game/" + src.relative_to(project).as_posix())
    z.write(project / "bin/libtftd_godot.dll", "game/bin/libtftd_godot.dll")
    z.write(project / ".godot/global_script_class_cache.cfg", "game/.godot/global_script_class_cache.cfg")
    z.writestr("game/.godot/extension_list.cfg", "res://bin/tftd.gdextension\n")
    z.write(runtime / "windows_release_x86_64.exe", "game/TFTD-Godot.exe")
    for filename in ("Godot-LICENSE.txt", "Godot-COPYRIGHT.txt", "Godot-cpp-LICENSE.md"):
        z.write(runtime / filename, filename)
    z.write(root / "LICENSE", "LICENSE")
    z.write(here / "Readme.txt", "Readme.txt")
    for folder, pattern in (("terrain/models", "*.glb"), ("base/models", "*.glb"),
                            ("craft/models", "*.glb"), ("items/models", "*.glb"),
                            ("items/icons", "item_*.png")):
        sources = sorted((root / "cache" / folder).glob(pattern))
        if not sources:
            raise SystemExit("Generate the missing model library in cache/" + folder)
        for src in sources:
            z.write(src, src.relative_to(root).as_posix())
    for src in sorted((root / "cache/base/models").glob("*_spots.json")):
        z.write(src, src.relative_to(root).as_posix())
    assert "game/scripts/game_data.gd" in z.namelist()
    print(len(z.infolist()), "files,", sum(i.file_size for i in z.infolist()), "bytes unpacked")
subprocess.run(["powershell.exe", "-NoProfile", "-File", str(here / "installer.ps1"),
                "-Payload", str(out / "payload.zip"), "-Output", str(out / "TFTD-Godot-Win64-Setup.exe")], check=True)
