"""Prepare the 8192x4096 NASA Blue Marble cloud-only observation mosaic.

The verified TIFF contains the same density in all three colour channels.
At default resolution the opacity layer has one texel per source pixel.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import tempfile
import urllib.request
from collections.abc import Iterable
from pathlib import Path

try:
    from PIL import Image, ImageStat
except ImportError as exc:  # pragma: no cover - dependency message
    raise SystemExit(
        "Pillow is required: install it with `python -m pip install Pillow`."
    ) from exc


SOURCE_URL = "https://eoimages.gsfc.nasa.gov/images/imagerecords/57000/57747/cloud_combined_8192.tif"
MIRROR = "https://raw.githubusercontent.com/voltura/voltura-worlds/main/assets/orbit/earth-clouds-8192.tif"
SHA256 = "d137775d8966ab8d443fd5126dc6e7ad72072bc1ed50555c5818d221735daf0f"
SOURCE_PAGE = "https://science.nasa.gov/earth/earth-observatory/the-blue-marble-true-color-global-imagery-at-1km-resolution/"
NASA_CREDIT = (
    "NASA Earth Observatory; Blue Marble global cloud composite from MODIS/Terra. "
    "Cloud layer credit: Reto Stöckli (NASA/GSFC), NASA Earth Observatory, "
    "with enhancements by Robert Simmon."
)


def repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def download(url: str, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(
        url, headers={"User-Agent": "TFTD-Godot Earth Fidelity asset prep/1.0"}
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        if response.status != 200:
            raise RuntimeError(f"NASA returned HTTP {response.status}")
        with tempfile.NamedTemporaryFile(dir=destination.parent, delete=False) as temp:
            temp_path = Path(temp.name)
            while block := response.read(1024 * 1024):
                temp.write(block)
    try:
        with Image.open(temp_path) as image:
            image.verify()
    except Exception as exc:
        temp_path.unlink(missing_ok=True)
        raise RuntimeError("NASA response was not a valid image") from exc
    os.replace(temp_path, destination)


def make_cloud_opacity(source: Image.Image, width: int, height: int) -> Image.Image:
    """Resample NASA's monochrome cloud composite while retaining its density."""
    # The source is already grayscale cloud coverage (black = clear, white =
    # dense clouds), without land/ocean RGB or a geographic annotation overlay.
    cloud = source.convert("L")
    if cloud.size != (width, height):
        cloud = cloud.resize((width, height), Image.Resampling.LANCZOS)
    return cloud


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--width", type=int, default=8192, help="output width; default 8192"
    )
    parser.add_argument("--height", type=int, help="output height; defaults to width/2")
    parser.add_argument(
        "--source", type=Path, help="reuse a local copy of NASA's cloud image"
    )
    args = parser.parse_args(argv)
    width = args.width
    height = args.height or width // 2
    if width < 4096 or height < 2048 or width != height * 2:
        parser.error("dimensions must be equirectangular 2:1 and at least 4096x2048")

    root = repo_root()
    output_dir = root / "cache/fidelity/earth"
    source_dir = output_dir / "source-cloud"
    source_path = args.source or source_dir / "cloud_combined_8192.tif"
    if args.source is None and not source_path.exists():
        print(
            "Downloading NASA Blue Marble global cloud-only composite (8192x4096)",
            flush=True,
        )
        try:
            download(SOURCE_URL, source_path)
        except OSError:
            download(MIRROR, source_path)
    elif args.source is not None:
        source_path = args.source.resolve()
        if not source_path.is_file():
            parser.error(f"source image does not exist: {source_path}")
    else:
        print(f"Using cached NASA source: {source_path}", flush=True)

    if sha256(source_path) != SHA256:
        raise ValueError("Unrecognized cloud mosaic")
    with Image.open(source_path) as source:
        source.load()
        source_dimensions = source.size
        cloud = make_cloud_opacity(source, width, height)

    if source_dimensions != (8192, 4096):
        raise SystemExit(
            f"Expected NASA cloud composite at 8192x4096, received {source_dimensions}"
        )
    target = output_dir / "clouds.png"
    target.parent.mkdir(parents=True, exist_ok=True)
    cloud.save(target, format="PNG", compress_level=3)

    preview_path = source_dir / "clouds_quicklook.png"
    preview = cloud.copy()
    preview.thumbnail((2048, 1024), Image.Resampling.LANCZOS)
    preview.save(preview_path, format="PNG", optimize=True)

    stats = ImageStat.Stat(cloud)
    histogram = cloud.histogram()
    total = width * height
    metadata = {
        "asset": "Earth cloud opacity map",
        "file": target.name,
        "width": width,
        "height": height,
        "format": "PNG, 8-bit grayscale (L)",
        "orientation": "north-up, equirectangular / Plate Carree; longitude -180 to 180, latitude 90 to -90",
        "meaning": "0 is clear sky; 255 is opaque/dense cloud. Grayscale intensity preserves cloud density from the NASA composite.",
        "source_product": "NASA Blue Marble global cloud composite (MODIS/Terra)",
        "source_resolution": {
            "width": source_dimensions[0],
            "height": source_dimensions[1],
        },
        "source_url": SOURCE_URL,
        "mirror_url": MIRROR,
        "source_page": SOURCE_PAGE,
        "source_sha256": sha256(source_path),
        "nasa_source_and_credit": NASA_CREDIT,
        "source_notes": "Native 8K grayscale mosaic, independent of the land and ocean colour base.",
        "resampling": "No spatial resampling"
        if cloud.size == source_dimensions
        else "Lanczos",
        "output_sha256": sha256(target),
        "quicklook": preview_path.relative_to(root).as_posix(),
        "stats": {
            "mean_opacity_percent": round(stats.mean[0] * 100 / 255, 4),
            "opaque_pixel_percent_threshold_128": round(
                sum(histogram[128:]) * 100 / total, 4
            ),
            "clear_pixel_percent_threshold_8": round(
                sum(histogram[:9]) * 100 / total, 4
            ),
            "min_grayscale": min(i for i, count in enumerate(histogram) if count),
            "max_grayscale": max(i for i, count in enumerate(histogram) if count),
            "grayscale_unique_values": sum(1 for count in histogram if count),
        },
    }
    metadata_path = output_dir / "clouds.json"
    metadata_path.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {target} ({width}x{height}, 8-bit grayscale)", flush=True)
    print(json.dumps(metadata["stats"], indent=2))
    print(f"SHA-256: {metadata['output_sha256']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
