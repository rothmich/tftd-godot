"""Test stock and detailed aliens in an isolated Godot project."""
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from tcr_skin import SOURCE, unpack

ROOT = Path(__file__).resolve().parents[2]
GENERATED = ROOT / "cache" / "fauna-detail"
KEYS = ("gillman", "lobster", "tasoths")


def triangle_count(path):
    _, pieces = unpack(path)
    return sum(len(piece[5]) for piece in pieces)


def import_project(godot, project, env):
    result = subprocess.run(
        [godot, "--headless", "--editor", "--path", str(project), "--import"],
        cwd=ROOT,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf8",
        errors="replace",
        timeout=240,
    )
    if result.returncode or "ERROR:" in result.stdout or "SCRIPT ERROR:" in result.stdout:
        raise RuntimeError("Godot import failed\n" + result.stdout[-3000:])


def run_godot(godot, project, script, mode, out, env):
    result = subprocess.run(
        [godot, "--headless", "--path", str(project),
         "--script", str(script), "--", mode],
        cwd=ROOT,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf8",
        errors="replace",
        timeout=240,
    )
    if result.returncode or "FAUNA DETAIL FAILS=0" not in result.stdout or re.search(
        r"(?m)^(?:SCRIPT ERROR|ERROR|FAIL)[: ]", result.stdout
    ):
        raise RuntimeError(result.stdout[-5000:] or f"Godot exited {result.returncode}")
    values = {}
    for key, near, far, digest, far_digest in re.findall(
        r"^FAUNA (GILLMAN|LOBSTER|TASOTHS) near=(\d+) far=(\d+) sha256=([0-9a-f]{64}) far_sha256=([0-9a-f]{64})",
        result.stdout,
        re.MULTILINE,
    ):
        values[key.lower()] = (int(near), int(far), digest, far_digest)
    if set(values) != set(KEYS):
        raise ValueError(f"Godot did not load all requested species: {values}")
    print(mode, values)
    return values


def main():
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("godot", help="Godot 4.6.3 console executable")
    args = parser.parse_args()
    for key in KEYS:
        for lod in ("near", "far"):
            if not (SOURCE / f"{key}_{lod}.bin").is_file():
                parser.error(f"Missing stock {key}_{lod}.bin")
            if not (GENERATED / f"{key}_{lod}.bin").is_file():
                parser.error(f"Build the family first. Missing {key}_{lod}.bin")
    if not (GENERATED / "manifest.json").is_file():
        parser.error("Build the full family first. The manifest is missing.")

    output = ROOT / "cache" / "review"
    output.mkdir(parents=True, exist_ok=True)
    script = ROOT / "tests" / "fauna_detail.gd"
    with tempfile.TemporaryDirectory(prefix="tftd-fauna-") as temporary:
        tmp = Path(temporary)
        project = tmp / "project"
        shutil.copytree(
            ROOT / "project", project,
            ignore=shutil.ignore_patterns(".godot", "tftd-path.txt"),
        )
        temporary_script = shutil.copyfile(script, tmp / script.name)
        env = os.environ.copy()
        for name in ("APPDATA", "LOCALAPPDATA", "XDG_CACHE_HOME",
                     "XDG_CONFIG_HOME", "XDG_DATA_HOME"):
            path = tmp / name
            path.mkdir()
            env[name] = str(path)
        local_data = env["LOCALAPPDATA"]
        env["APPDATA"] = local_data
        env["GODOT_SILENCE_ROOT_WARNING"] = "1"

        import_project(args.godot, project, env)

        before = run_godot(args.godot, project, temporary_script, "stock",
                           output / "before", env)
        if any(min(pair[:2]) <= 0 for pair in before.values()):
            raise AssertionError(f"Godot did not report positive stock mesh counts {before}")

        # A repeated, unmodified input is the negative control. It must preserve
        # both LOD vertex digests and counts across separate Godot processes.
        control = run_godot(args.godot, project, temporary_script, "stock-control",
                            tmp / "stock-control", env)
        if control != before:
            raise AssertionError("Repeated unmodified Godot load changed counts")

        for key in KEYS:
            for lod in ("near", "far"):
                filename = f"{key}_{lod}.bin"
                shutil.copyfile(GENERATED / filename, project / "meshes/creatures" / filename)
        after = run_godot(args.godot, project, temporary_script, "detail",
                          output / "after", env)
        manifests = json.loads((GENERATED / "manifest.json").read_text(encoding="utf8"))
        for key, (old_near, old_far, old_sha, old_far_sha) in before.items():
            new_near, new_far, new_sha, new_far_sha = after[key]
            source_changed = any(
                (SOURCE / f"{key}_{lod}.bin").read_bytes()
                != (GENERATED / f"{key}_{lod}.bin").read_bytes()
                for lod in ("near", "far")
            )
            if not source_changed or new_sha == old_sha or new_far_sha == old_far_sha:
                raise AssertionError(f"{key}: Godot loaded unchanged near or far vertices")
            expected_lods = tuple(
                manifests["meshes"][f"{key}_{lod}"]["triangles"]
                for lod in ("near", "far")
            )
            actual_lods = tuple(
                triangle_count(GENERATED / f"{key}_{lod}.bin")
                for lod in ("near", "far")
            )
            if actual_lods != expected_lods:
                raise AssertionError(
                    f"{key}: generated native TCR counts {actual_lods} differ from manifest {expected_lods}"
                )
            if (new_near, new_far) != (old_near, old_far):
                raise AssertionError(f"{key}: surface-only edit changed triangle counts")
            print(key, "TCR triangles", actual_lods, "native vertices changed")
        print(f"FAUNA GODOT {len(KEYS)} species, 6 native meshes, bounds and rig passed")
        print(f"FAUNA NEGATIVE repeated stock control passed")
        print(f"FAUNA native headless check passed; review images are in {output}")


if __name__ == "__main__":
    main()
