"""Build fresh temporary project copies and test the default Laboratory model."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def run(command: list[str], env: dict[str, str], log: Path, success: str | None = None,
        expect_failure: str | None = None) -> str:
    result = subprocess.run(command, cwd=ROOT, env=env, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, errors="replace", timeout=240)
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text(result.stdout, encoding="utf8")
    if expect_failure is not None:
        if result.returncode == 0 or expect_failure not in result.stdout:
            raise RuntimeError(f"Negative control was not caught. See {log}")
        print("PASS stock-as-detail negative control")
        return result.stdout
    if result.returncode or (success and success not in result.stdout):
        raise RuntimeError(f"Godot failed ({result.returncode}). See {log}\\n{result.stdout[-2500:]}")
    if "SCRIPT ERROR:" in result.stdout:
        raise RuntimeError(f"Godot script error. See {log}")
    return result.stdout


def verify_pair(stock: Path, detailed: Path, godot: Path, logs: Path) -> None:
    if not stock.is_file() or not detailed.is_file():
        raise ValueError("Build both Laboratory GLBs first.")
    if hashlib.sha256(stock.read_bytes()).digest() == hashlib.sha256(detailed.read_bytes()).digest():
        raise ValueError("Default detail pass did not change the Laboratory GLB.")
    stock_spots = stock.with_name("Laboratory_spots.json")
    detailed_spots = detailed.with_name("Laboratory_spots.json")
    if not stock_spots.is_file() or not detailed_spots.is_file():
        raise ValueError("Build both Laboratory exports with their spot JSON files.")
    stock_layout = json.loads(stock_spots.read_text(encoding="utf8"))
    detailed_layout = json.loads(detailed_spots.read_text(encoding="utf8"))
    stock_layout.pop("triangles", None)
    detailed_layout.pop("triangles", None)
    if stock_layout != detailed_layout:
        raise ValueError("Scanner detail changed Laboratory staff spots.")
    with tempfile.TemporaryDirectory(prefix="tftd-lab-detail-") as temp:
        base = Path(temp)
        for label, source, required in (("stock", stock, "LABORATORY DETAIL PASS"),
                                         ("detailed", detailed, "LABORATORY DETAIL PASS")):
            work = base / label
            project = work / "project"
            shutil.copytree(ROOT / "project", project, ignore=shutil.ignore_patterns(".godot"))
            tests = work / "tests"
            tests.mkdir()
            shutil.copyfile(ROOT / "tests/base3d_lab.gd", tests / "base3d_lab.gd")
            shutil.copyfile(ROOT / "tests/base3d_lab_detail.gd", tests / "base3d_lab_detail.gd")
            models = work / "cache/base/models"
            models.mkdir(parents=True)
            shutil.copyfile(source, models / "Laboratory.glb")
            shutil.copyfile(source.with_name("Laboratory_spots.json"),
                            models / "Laboratory_spots.json")
            env = os.environ.copy()
            for variable in ("APPDATA", "LOCALAPPDATA"):
                path = work / variable.lower()
                path.mkdir(parents=True, exist_ok=True)
                env[variable] = str(path)
            imported = run([str(godot), "--headless", "--editor", "--path", str(project), "--import"],
                           env, logs / f"{label}-import.log")
            run([str(godot), "--headless", "--path", str(project),
                 "--script", "../tests/base3d_lab.gd"],
                env, logs / f"{label}-native-lab.log", "FAILS=0")
            run([str(godot), "--headless", "--path", str(project),
                 "--script", "../tests/base3d_lab_detail.gd", "--",
                 str(stock), str(source)],
                env, logs / f"{label}-native-detail.log", required,
                expect_failure="LABORATORY DETAIL FAILS=1" if label == "stock" else None)
            print("PASS", label, "base3d_lab.gd", "and native GLB anchor test")
        # Compare the actual detailed model to stock in a clean native process.
        work = base / "detailed"
        project = work / "project"
        env = os.environ.copy()
        for variable in ("APPDATA", "LOCALAPPDATA"):
            env[variable] = str(work / variable.lower())
        run([str(godot), "--headless", "--path", str(project),
             "--script", "../tests/base3d_lab_detail.gd", "--", str(stock), str(detailed)],
            env, logs / "native-detail-positive.log", "LABORATORY DETAIL PASS")
    print("Verified default Laboratory detail and stock regression")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stock", type=Path)
    parser.add_argument("detailed", type=Path)
    parser.add_argument("--godot", type=Path, default=Path("godot"),
                        help="Godot 4.6.3 console executable")
    parser.add_argument("--logs", type=Path, default=ROOT / "cache/laboratory-detail-checks")
    args = parser.parse_args()
    verify_pair(args.stock.resolve(), args.detailed.resolve(), args.godot.resolve(),
                args.logs.resolve())


if __name__ == "__main__":
    main()
