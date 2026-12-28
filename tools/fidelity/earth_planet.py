"""Build a georeferenced, streamable Earth without assembling a planet-sized GPU texture."""

import argparse
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import imagecodecs
import numpy as np
from earth_sources import BASE, DIM, GRID, ROOT, SOURCES, digest, filename, inspect

OUT = ROOT / "planet"
STAGE = ROOT / "source-elevation" / "15s"
CORE = DIM // 2
BORDER = 28
SIZE = CORE + BORDER * 2
COLS, ROWS = 48, 24
TOTAL = COLS * ROWS
LEVELS = [SIZE >> i for i in range(SIZE.bit_length())]
BYTES = 2 * sum(n * n for n in LEVELS)


def save_json(path, obj):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, indent=1) + "\n", encoding="utf8")
    tmp.replace(path)


def stage(i, wait):
    north, west = GRID[i]
    source = SOURCES / filename(north, west)
    until = time.monotonic() + (900 if wait else 0)
    while not source.is_file() and time.monotonic() < until:
        time.sleep(1)
    data = inspect(source, north, west, True)
    path = STAGE / f"{i:03}.rh"
    scratch = path.with_suffix(".part")
    data.astype("<f2").tofile(scratch)
    scratch.replace(path)
    return {
        "file": source.name,
        "sha256": digest(source),
        "north": north,
        "west": west,
        "min": float(data.min()),
        "max": float(data.max()),
    }


def padded(i):
    # Each page carries a guard band from its eight geographic neighbours.
    # Longitude wraps, including the outside of the two date-line columns.
    # Extend the last sample at the poles, where the projection is singular.
    y, x = divmod(i, COLS)
    a = np.empty((SIZE, SIZE), dtype="<f2")
    for oy in (-1, 0, 1):
        for ox in (-1, 0, 1):
            j = x + ox
            k = y + oy
            if not 0 <= k < ROWS:
                continue
            j %= COLS
            path = STAGE / f"{(k // 2) * 24 + j // 2:03}.rh"
            src = np.memmap(path, mode="r", dtype="<f2", shape=(DIM, DIM))

            def cut(direction, index):
                z = (index % 2) * CORE
                if direction < 0:
                    return slice(0, BORDER), slice(z + CORE - BORDER, z + CORE)
                if direction > 0:
                    return slice(-BORDER, None), slice(z, z + BORDER)
                return slice(BORDER, -BORDER), slice(z, z + CORE)

            ax, sx = cut(ox, j)
            ay, sy = cut(oy, k)
            a[ay, ax] = src[sy, sx]
    if y == 0:
        a[:BORDER] = a[BORDER]
    if y == ROWS - 1:
        a[-BORDER:] = a[-BORDER - 1]
    return a


def mips(base):
    buf = bytearray(base.tobytes())
    a = base.astype(np.float32)
    for n in LEVELS[1:]:
        b = a[: 2 * n, : 2 * n]
        a = (b[0::2, 0::2] + b[0::2, 1::2] + b[1::2, 0::2] + b[1::2, 1::2]) * 0.25
        buf.extend(a.astype("<f2").tobytes())
    if len(buf) != BYTES:
        raise ValueError("Incorrect mip count")
    return buf


def page(i, *, verify, check=None):
    path = OUT / f"{i:04}.rh.zst"
    if verify and (not isinstance(check, dict) or check.get("file") != path.name):
        raise ValueError(f"Missing or misplaced page record for {path.name}")
    src = padded(i)
    if not verify:
        tmp = path.with_suffix(".part")
        tmp.write_bytes(imagecodecs.zstd_encode(mips(src), level=2))
        tmp.replace(path)
    else:
        raw = imagecodecs.zstd_decode(path.read_bytes(), out=BYTES)
        if len(raw) != BYTES or raw != mips(src):
            raise ValueError(
                f"Page {i} differs from NOAA or its neighbouring guard band"
            )
    info = {"file": path.name, "bytes": path.stat().st_size, "sha256": digest(path)}
    if verify and info != check:
        raise ValueError(f"Invalid digest for {path}")
    return info


def pool_map(count, workers, f, label):
    start = time.monotonic()
    results = [None] * count
    with ThreadPoolExecutor(workers) as pool:
        tasks = {pool.submit(f, i): i for i in range(count)}
        for done, job in enumerate(as_completed(tasks), 1):
            results[tasks[job]] = job.result()
            if done % 32 == 0 or done in (1, count):
                print(
                    f"{label} {done}/{count}, {time.monotonic() - start:.1f}s",
                    flush=True,
                )
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--verify",
        action="store_true",
        help="Rebuild reference pages from source and compare every byte",
    )
    parser.add_argument(
        "--wait",
        action="store_true",
        help="Allow a simultaneous source download to finish",
    )
    parser.add_argument("--workers", type=int, default=5, choices=range(1, 9))
    args = parser.parse_args()
    STAGE.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "world.json"
    recorded = json.loads(path.read_text(encoding="utf8")) if args.verify else None
    if args.verify:
        entries = recorded.get("pages") if isinstance(recorded, dict) else None
        if not isinstance(entries, list) or len(entries) != TOTAL:
            raise ValueError(f"Expected {TOTAL} terrain pages in {path}")
        for i, item in enumerate(entries):
            if not isinstance(item, dict) or item.get("file") != f"{i:04}.rh.zst":
                raise ValueError(f"Invalid terrain page {i} in {path}")
    sources = pool_map(288, args.workers, lambda i: stage(i, args.wait), "NOAA tiles")
    pages = pool_map(
        TOTAL,
        args.workers,
        lambda i: page(
            i, verify=args.verify, check=recorded["pages"][i] if args.verify else None
        ),
        "Terrain pages",
    )
    report = {
        "version": 1,
        "dataset": "NOAA NCEI ETOPO 2022 15 arc-second ice surface",
        "doi": "https://doi.org/10.25921/fd45-gt74",
        "url": BASE,
        "layout": "north to south, west to east, -180 to 180, WGS84",
        "encoding": "Zstandard, little-endian IEEE float16 metres, full mip chain",
        "cols": COLS,
        "rows": ROWS,
        "core": CORE,
        "border": BORDER,
        "page_bytes": BYTES,
        "samples": CORE * CORE * TOTAL,
        "sources": sources,
        "pages": pages,
    }
    if recorded is not None:
        if report != recorded:
            raise ValueError("Manifest mismatch")
    else:
        save_json(path, report)
    print(
        "Verified" if args.verify else "Built",
        report["samples"],
        "samples",
        BYTES,
        "bytes per uncompressed page,",
        sum(x["bytes"] for x in pages),
        "bytes on disk",
    )


if __name__ == "__main__":
    main()
