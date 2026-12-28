"""Run the native rig test on stock and generated TCRs in a temporary project."""
import argparse
import json
import os
import re
import zlib
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def run(command, env, marker=None):
    result = subprocess.run(command, env=env, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, encoding="utf8", errors="replace", timeout=180)
    if (result.returncode or (marker and marker not in result.stdout)
            or "SCRIPT ERROR:" in result.stdout or "ERROR:" in result.stdout):
        raise RuntimeError(result.stdout[-4000:] or f"Godot exited with {result.returncode}")
    for line in result.stdout.splitlines():
        if line.startswith("CREATURE "):
            print(line)
    return result.stdout


def triangles(path):
    data = zlib.decompress(path.read_bytes()[8:])
    header = json.loads(data[4:4 + int.from_bytes(data[:4], "little")])
    return header["pieces"][0]["nt"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bank", choices=["aquanaut", "aquatoid"])
    parser.add_argument("--godot", default="godot", help="Godot 4.6.3 console executable")
    args = parser.parse_args()
    source = ROOT / "cache" / args.bank
    names = ["aqua"] if args.bank == "aquatoid" else [
        f"tdxcom_{armour}{suffix}" for armour in range(3) for suffix in ("", "f", "l", "fl")
    ]
    models = [source / f"{key}_{lod}.bin" for key in names for lod in ("near", "far")]
    for model in models:
        if not model.is_file():
            parser.error(f"Build the complete {args.bank} set first. Missing {model.name}")
    with tempfile.TemporaryDirectory(prefix="tftd-rig-") as tmp:
        work = Path(tmp)
        env = os.environ.copy()
        for key in ("APPDATA", "LOCALAPPDATA", "XDG_DATA_HOME", "XDG_CONFIG_HOME", "XDG_CACHE_HOME"):
            directory = work / key
            directory.mkdir()
            env[key] = str(directory)
        project = work / "project"
        shutil.copytree(ROOT / "project", project,
                        ignore=shutil.ignore_patterns(".godot", "tftd-path.txt"))
        test = shutil.copyfile(ROOT / "tests/creature_detail.gd", work / "creature_detail.gd")
        command = [args.godot, "--headless", "--path", str(project)]
        run(command + ["--import"], env)
        check = command + ["--script", str(test), "--", args.bank]
        # The standalone unit factory accepts type IDs. The map adds the
        # land suffix and loads held items from a game install. Exercise
        # both sets without requiring the original item sprites, using
        # temporary type slots and a fresh native model cache each run.
        stock = ROOT / "project/meshes/creatures"
        for land in ([False, True] if args.bank == "aquanaut" else [False]):
            baseline = {}
            for folder in (stock, source):
                expected = {}
                for name in names:
                    if name.endswith("l") != land:
                        continue
                    slot = name.removesuffix("l")
                    counts = []
                    for lod in ("near", "far"):
                        path = folder / f"{name}_{lod}.bin"
                        shutil.copyfile(path, project / "meshes/creatures" / f"{slot}_{lod}.bin")
                        counts.append(triangles(path))
                    expected[slot.upper()] = tuple(counts)
                print("Stock" if folder == stock else "Detailed", "land" if land else args.bank)
                output = run(check, env, "CREATURE DETAIL FAILS=0")
                loaded = {key: (int(a), int(b)) for key, a, b in re.findall(
                    r"^CREATURE (\w+) near=(\d+) far=(\d+)", output, re.MULTILINE)}
                if loaded != expected:
                    raise ValueError(f"Wrong native mesh counts. Expected {expected}, loaded {loaded}")
                if folder == stock:
                    baseline = loaded
                elif any(min(a - c, b - d) <= 0 for key, (a, b) in loaded.items()
                         for c, d in [baseline[key]]):
                    raise ValueError("Expected added geometry at both distances for each model")
    print(f"Verified {len(models)} {args.bank} meshes")


if __name__ == "__main__":
    main()
