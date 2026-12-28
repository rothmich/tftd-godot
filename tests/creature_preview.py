"""Check native near/far preview selection without editing the game project."""
import argparse
import json
import os
import shutil
import struct
import subprocess
import tempfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "project/meshes/creatures"
ENV = "TFTD_CREATURE_DIR"


def fixture(path, fault=""):
    raw = (SOURCE / path.name).read_bytes()
    data = zlib.decompress(raw[8:])
    at = 4 + int.from_bytes(data[:4], "little")
    head = json.loads(data[4:at])
    piece = head["pieces"][0]
    payload = bytearray(data[at:])
    # Drop one face and lift the renderable surface a little. The native
    # physics rig must keep exactly the same extents despite this shift.
    first_index = piece["nv"] * 26
    del payload[first_index:first_index + 12]
    piece["nt"] -= 1
    piece["lo"][1] += 0.025
    if fault == "index":
        struct.pack_into("<I", payload, first_index, piece["nv"])
    elif fault == "rig":
        head["hip"][1] += 0.15
    elif fault == "weight":
        payload[22 * piece["nv"]:22 * piece["nv"] + 4] = bytes(4)
    elif fault == "slot":
        piece["slot"] = "shell"
    elif fault == "size":
        piece["nv"] = 2**31
    elif fault == "truncated":
        payload.pop()
    header = json.dumps(head, separators=(",", ":")).encode()
    body = struct.pack("<I", len(header)) + header + payload
    path.write_bytes(b"TCR1" + struct.pack("<I", len(body)) + zlib.compress(body, 1))


def probe(exe, folder="stock", project=ROOT / "project"):
    env = os.environ.copy()
    env.pop(ENV, None)
    if folder:
        env[ENV] = str(folder)
    command = [exe, "--headless", "--path", str(project), "--script", str(ROOT / "tests/creature_preview.gd")]
    result = subprocess.run(command, cwd=ROOT, env=env, text=True, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, timeout=90)
    reports = [line[12:] for line in result.stdout.splitlines() if line.startswith("MODEL_PROBE ")]
    if result.returncode or "ERROR:" in result.stdout or len(reports) != 1:
        raise RuntimeError(result.stdout)
    return json.loads(reports[0])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", default="godot")
    args = parser.parse_args()
    stock = probe(args.godot)
    with tempfile.TemporaryDirectory(prefix="tftd-preview-") as tmp:
        folder = Path(tmp)
        expected = json.loads(json.dumps(stock))

        def check(label):
            actual = probe(args.godot, folder)
            for key in expected:
                if actual[key] != expected[key]:
                    raise ValueError(f"{label}: {key} expected {expected[key]}, found {actual[key]}")
            print("PASS", label)

        check("empty directory")
        fixture(folder / "aqua_near.bin")
        check("missing far file")
        for key in ("AQUA", "LOBSTER", "TDXCOM_0"):
            for lod in ("near", "far"):
                fixture(folder / f"{key.lower()}_{lod}.bin")
            expected[key]["faces"] = [n - 1 for n in stock[key]["faces"]]
        check("skinned, rigid and multi-piece pairs with unchanged rig extents")
        # Use a private project copy so the developer's own exports are never touched.
        project = folder / "project"
        shutil.copytree(ROOT / "project", project, ignore=shutil.ignore_patterns(".godot", "tftd-path.txt"))
        subprocess.run([args.godot, "--headless", "--path", str(project), "--import"],
                       check=True, timeout=120, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        for key, bank in (("aqua", "aquatoid"), ("lobster", "fauna-detail"), ("tdxcom_0", "aquanaut")):
            dest = folder / "cache" / bank
            dest.mkdir(parents=True)
            for lod in ("near", "far"):
                shutil.copy2(folder / f"{key}_{lod}.bin", dest)
        if probe(args.godot, None, project) != expected or probe(args.godot, "stock", project) != stock:
            raise ValueError("automatic discovery or stock override")
        print("PASS automatic discovery and stock override")
        expected["AQUA"] = stock["AQUA"]
        for fault in ("index", "rig", "weight", "slot", "size", "truncated"):
            fixture(folder / "aqua_far.bin", fault)
            check("both distances fall back on bad far " + fault)
        fixture(folder / "aqua_far.bin")
        (folder / "aqua_near.bin").write_bytes(b"TCR1" + bytes([255]) * 4)
        check("oversized near header")
    print("CREATURE PREVIEW PASS")


if __name__ == "__main__":
    main()
