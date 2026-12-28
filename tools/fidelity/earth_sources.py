"""Fetch or verify the global ETOPO 2022 15 arc-second surface elevation tiles."""

import argparse
import concurrent.futures
import hashlib
import http.client
import shutil
import time
import urllib.request
from pathlib import Path

import numpy as np
import tifffile

ROOT = Path(__file__).resolve().parents[2] / "cache/fidelity/earth"
SOURCES = ROOT / "regions/source"
BASE = "https://www.ngdc.noaa.gov/mgg/global/relief/ETOPO2022/data/15s/15s_surface_elev_gtif/"
DIM = 3600
GRID = [(90 - y * 15, x * 15 - 180) for y in range(12) for x in range(24)]


def filename(north, west):
    return f"ETOPO_2022_v1_15s_{'N' if north >= 0 else 'S'}{abs(north):02d}{'E' if west >= 0 else 'W'}{abs(west):03d}_surface.tif"


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def inspect(path, north, west, decode=False):
    with tifffile.TiffFile(path) as t:
        page = t.pages[0]
        scale = page.tags["ModelPixelScaleTag"].value[:2]
        origin = page.tags["ModelTiepointTag"].value[3:5]
        if (
            page.shape != (DIM, DIM)
            or page.dtype.kind != "f"
            or not np.allclose(scale, [1 / 240] * 2, atol=1e-12, rtol=0)
            or not np.allclose(origin, (west, north), atol=1e-10, rtol=0)
        ):
            raise ValueError(f"Invalid grid {path} {page.shape} {origin} {scale}")
        if (
            max(int(o) + int(n) for o, n in zip(page.dataoffsets, page.databytecounts))
            > path.stat().st_size
        ):
            raise ValueError("Incomplete tile " + str(path))
        if decode:
            a = page.asarray(maxworkers=2)
            if not np.isfinite(a).all() or a.min() < -12000 or a.max() > 9100:
                raise ValueError(f"Unexpected data range {path} {a.min()} {a.max()}")
            return a


def fetch(coord, verify):
    north, west = coord
    name = filename(north, west)
    path = SOURCES / name
    if path.exists() or verify:
        inspect(path, north, west, verify)
        return path.stat().st_size
    part = path.with_suffix(".tif.part")
    for attempt in range(5):
        try:
            request = urllib.request.Request(
                BASE + name,
                headers={
                    "User-Agent": "TFTD-Godot-planet/1.0 (NOAA ETOPO 2022 visualization)"
                },
            )
            with (
                urllib.request.urlopen(request, timeout=90) as source,
                part.open("wb") as out,
            ):
                shutil.copyfileobj(source, out, 1024 * 512)
            inspect(part, north, west)
            part.replace(path)
            return path.stat().st_size
        except (OSError, ValueError, KeyError, http.client.HTTPException) as exc:
            if attempt == 4:
                raise
            print("Retry", name, str(exc)[:130], flush=True)
            time.sleep(2**attempt)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--verify",
        action="store_true",
        help="Offline verification, decoding every TIFF",
    )
    parser.add_argument("--workers", type=int, default=5, choices=range(1, 9))
    args = parser.parse_args()
    SOURCES.mkdir(parents=True, exist_ok=True)
    start = time.monotonic()
    failed = []
    size = 0
    with concurrent.futures.ThreadPoolExecutor(args.workers) as pool:
        pending = {pool.submit(fetch, coord, args.verify): coord for coord in GRID}
        for i, task in enumerate(concurrent.futures.as_completed(pending), 1):
            try:
                size += task.result()
            except (OSError, ValueError, KeyError, http.client.HTTPException) as e:
                failed.append(pending[task])
                print("ERROR", pending[task], str(e), flush=True)
            if i % 8 == 0 or i == 1:
                print(
                    f"{i}/288, {size / 1e9:.3f} GB, {time.monotonic() - start:.1f}s, {len(failed)} failed",
                    flush=True,
                )
    if failed:
        raise SystemExit(str(failed))


if __name__ == "__main__":
    main()
