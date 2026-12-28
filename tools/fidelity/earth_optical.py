#!/usr/bin/env python3
"""Prepare NASA Blue Marble day and Black Marble night equirectangular maps.

The output textures are presentation maps, not scientific radiance/color products.
NASA's source assets are preserved unchanged under cache/fidelity/earth/source-optical.
Requires Pillow (tested with Pillow 12.3.0); download uses only Python's stdlib.

Run from the repository root:
    python tools/fidelity/earth_optical.py
    python tools/fidelity/earth_optical.py --offline  # rebuild from cached sources
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image, ImageCms, ImageStat

# NASA publishes a legitimate 21600x10800 monthly plate (233 megapixels), above
# Pillow's conservative default bomb threshold. Keep a bounded threshold instead
# of disabling decompression checks globally.
Image.MAX_IMAGE_PIXELS = 250_000_000

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "cache" / "fidelity" / "earth"
SRC_DIR = OUT_DIR / "source-optical"
SRGB_PROFILE = SRC_DIR / "sRGB.icc"
OUT_SIZE = (8192, 4096)
SOURCES = {
    "day": {
        "file": "blue-marble-next-generation-july-2004-21600x10800.jpg",
        "url": "https://assets.science.nasa.gov/content/dam/science/esd/eo/images/bmng/bmng-base/july/world.200407.3x21600x10800.jpg",
        "source_name": "NASA Blue Marble: Next Generation, July 2004 global base map",
        "credit": "NASA Earth Observatory; produced by Reto Stöckli, NASA Goddard Space Flight Center",
        "kind": "cloud-removed MODIS true-color land surface composite; deep ocean is a uniform blue base",
        "reference": "https://science.nasa.gov/earth/earth-observatory/blue-marble-next-generation/",
        "limit": "NASA describes 500 m/pixel for the underlying monthly product; this global delivered JPEG is 21600x10800 (~2 km/pixel). It is not an 8K native source.",
    },
    "night": {
        "file": "nasa-black-marble-2016-global-3km.jpg",
        "url": "https://assets.science.nasa.gov/content/dam/science/esd/eo/images/imagerecords/144000/144898/BlackMarble_2016_3km.jpg",
        "source_name": "NASA Earth at Night / Black Marble, 2016 global 3 km color map",
        "credit": "NASA Earth Observatory; 2016 VIIRS Day/Night Band composite",
        "kind": "cloud-free 2016 nighttime light observations, color visualization",
        "reference": "https://science.nasa.gov/earth/earth-observatory/earth-at-night/maps/",
        "limit": "NASA also provides the 500 m annual product as tiles; this is the global 3 km JPEG. Output is upsampled to 8192x4096 for texture sampling and does not add source detail.",
    },
}


def srgb_profile_bytes() -> bytes:
    """Use a pinned profile so repeated exports produce byte-identical JPEGs."""
    if not SRGB_PROFILE.exists():
        SRGB_PROFILE.parent.mkdir(parents=True, exist_ok=True)
        generated = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
        SRGB_PROFILE.write_bytes(generated)
    return SRGB_PROFILE.read_bytes()


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download(url: str, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(
        url, headers={"User-Agent": "TFTD-Godot Earth texture preparation/1.0"}
    )
    temp = path.with_suffix(path.suffix + ".download")
    with (
        urllib.request.urlopen(request, timeout=120) as response,
        temp.open("wb") as output,
    ):
        while block := response.read(1024 * 1024):
            output.write(block)
    temp.replace(path)


def lonlat_to_pixel(lon: float, lat: float, size: tuple[int, int]) -> tuple[int, int]:
    """Map geographic longitude/latitude to north-up, -180..180 equirectangular pixels."""
    width, height = size
    x = min(width - 1, max(0, int((lon + 180.0) / 360.0 * width)))
    y = min(height - 1, max(0, int((90.0 - lat) / 180.0 * height)))
    return x, y


def convert(asset: dict, output: Path, offline: bool) -> dict:
    source = SRC_DIR / asset["file"]
    if not source.exists():
        if offline:
            raise FileNotFoundError(f"offline mode requires cached source: {source}")
        download(asset["url"], source)

    with Image.open(source) as raw:
        raw.load()
        source_size = raw.size
        if source_size[0] != source_size[1] * 2:
            raise ValueError(f"NASA source is not 2:1 equirectangular: {source_size}")
        rgb = raw.convert("RGB")
        icc = raw.info.get("icc_profile")
        # Pillow's RGB decode is already sRGB for untagged NASA JPEGs. Convert tagged
        # input through its profile so saved textures have explicit sRGB interpretation.
        if icc:
            src_profile = ImageCms.ImageCmsProfile(io.BytesIO(icc))
            dst_profile = ImageCms.createProfile("sRGB")
            rgb = ImageCms.profileToProfile(
                rgb, src_profile, dst_profile, outputMode="RGB"
            )
        if source_size != OUT_SIZE:
            rgb = rgb.resize(OUT_SIZE, Image.Resampling.LANCZOS, reducing_gap=3.0)
        output.parent.mkdir(parents=True, exist_ok=True)
        srgb_icc = srgb_profile_bytes()
        rgb.save(
            output,
            "JPEG",
            quality=95,
            subsampling=0,
            optimize=True,
            progressive=True,
            icc_profile=srgb_icc,
        )

    with Image.open(output) as result:
        result.load()
        samples = {}
        locations = {
            "Greenwich": (0.0, 51.5),
            "New_York": (-74.0, 40.7),
            "Sahara": (15.0, 23.0),
            "Tokyo": (139.7, 35.7),
            "Equator_Pacific": (-150.0, 0.0),
            "South_Pole": (0.0, -89.0),
        }
        for name, (lon, lat) in locations.items():
            samples[name] = {
                "lon": lon,
                "lat": lat,
                "pixel_xy": list(lonlat_to_pixel(lon, lat, result.size)),
                "rgb": list(result.getpixel(lonlat_to_pixel(lon, lat, result.size))),
            }
        stat = ImageStat.Stat(result)
        return {
            "output": str(output.relative_to(ROOT)).replace("\\", "/"),
            "dimensions": list(result.size),
            "format": "JPEG",
            "mode": result.mode,
            "quality": 95,
            "chroma_subsampling": "4:4:4 (subsampling=0)",
            "color_space": "sRGB (embedded ICC profile)",
            "icc_profile_sha256": sha256(SRGB_PROFILE),
            "source_file": str(source.relative_to(ROOT)).replace("\\", "/"),
            "source_sha256": sha256(source),
            "source_dimensions": list(source_size),
            "source_size_bytes": source.stat().st_size,
            "output_sha256": sha256(output),
            "output_size_bytes": output.stat().st_size,
            "source_url": asset["url"],
            "source_name": asset["source_name"],
            "credit": asset["credit"],
            "source_kind": asset["kind"],
            "reference": asset["reference"],
            "resolution_limit": asset["limit"],
            "projection": {
                "type": "equirectangular / geographic plate carrée",
                "longitude_range_degrees": [-180, 180],
                "latitude_range_degrees": [90, -90],
                "north_up": True,
                "pixel_center_mapping": "x=(longitude+180)/360*width; y=(90-latitude)/180*height",
            },
            "mean_rgb": [round(v, 3) for v in stat.mean],
            "geographic_samples_rgb": samples,
        }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--offline",
        action="store_true",
        help="use preserved NASA source files without network access",
    )
    args = parser.parse_args()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    entries = {}
    for name, asset in SOURCES.items():
        entries[name] = convert(asset, OUT_DIR / f"{name}.jpg", args.offline)
    day_samples = entries["day"]["geographic_samples_rgb"]
    night_samples = entries["night"]["geographic_samples_rgb"]
    day_luma = lambda rgb: 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]
    if not (
        day_luma(day_samples["Sahara"]["rgb"])
        > day_luma(day_samples["Equator_Pacific"]["rgb"])
    ):
        raise ValueError(
            "geographic check failed: Sahara should be land, Equator_Pacific should be open ocean"
        )
    if not (
        day_luma(day_samples["Greenwich"]["rgb"])
        > day_luma(day_samples["Equator_Pacific"]["rgb"])
    ):
        raise ValueError(
            "geographic check failed: Greenwich should be land, Equator_Pacific should be open ocean"
        )
    if not (
        day_luma(night_samples["New_York"]["rgb"])
        > day_luma(night_samples["Sahara"]["rgb"]) + 30
        and day_luma(night_samples["Tokyo"]["rgb"])
        > day_luma(night_samples["Sahara"]["rgb"]) + 30
    ):
        raise ValueError(
            "geographic check failed: Black Marble major cities must be brighter than Sahara sample"
        )
    metadata = {
        "schema_version": 1,
        "generated_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "generator": "tools/fidelity/earth_optical.py",
        "license_note": "NASA imagery is generally made available for public use; NASA Earth Observatory asks users to credit NASA Earth Observatory. Preserve attribution and product context.",
        "assets": entries,
        "verification": {
            "required_size": list(OUT_SIZE),
            "day_land_vs_ocean_sample_checked": "Sahara and Greenwich luminance exceed Equator_Pacific",
            "night_major_city_samples_checked": "New York and Tokyo exceed Sahara luminance by >30/255",
            "no_stars_or_synthetic_clouds_added": True,
        },
    }
    manifest = OUT_DIR / "optical.json"
    manifest.write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {
                key: {
                    "dimensions": value["dimensions"],
                    "source_dimensions": value["source_dimensions"],
                    "output_sha256": value["output_sha256"],
                    "geographic_samples_rgb": value["geographic_samples_rgb"],
                }
                for key, value in entries.items()
            },
            indent=2,
        )
    )
    print(f"wrote {manifest.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
