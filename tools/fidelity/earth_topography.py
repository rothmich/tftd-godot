#!/usr/bin/env python3
"""Build the strategic globe's equirectangular elevation and tangent-normal maps.

Source: NOAA NCEI ETOPO 2022 global 60-arc-second ice-surface GeoTIFF.
Download is reproducible and outputs include source URL, SHA-256 and encoding.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import tifffile
from PIL import Image
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[2]
EARTH_DIR = ROOT / "cache" / "fidelity" / "earth"
SOURCE_DIR = EARTH_DIR / "source-elevation"
SOURCE_NAME = "ETOPO_2022_v1_60s_N90W180_surface.tif"
SOURCE_URL = (
    "https://www.ngdc.noaa.gov/mgg/global/relief/ETOPO2022/data/60s/"
    "60s_surface_elev_gtif/" + SOURCE_NAME
)
PRODUCT_URL = "https://www.ncei.noaa.gov/products/etopo-global-relief-model"
DOI = "https://doi.org/10.25921/fd45-gt74"
WIDTH, HEIGHT = 8192, 4096
EARTH_RADIUS_M = 6_371_000.0


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(4 * 1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def download_source(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.stat().st_size > 0:
        print(f"Using existing source {path} ({path.stat().st_size:,} bytes)")
        return
    partial = path.with_suffix(path.suffix + ".part")
    request = urllib.request.Request(
        SOURCE_URL, headers={"User-Agent": "TFTD-Godot-topography/1.0"}
    )
    print(f"Downloading official NOAA ETOPO source: {SOURCE_URL}")
    with (
        urllib.request.urlopen(request, timeout=120) as response,
        partial.open("wb") as out,
    ):
        total = response.headers.get("Content-Length")
        expected = int(total) if total else None
        done = 0
        while True:
            block = response.read(4 * 1024 * 1024)
            if not block:
                break
            out.write(block)
            done += len(block)
            if expected:
                print(
                    f"\r{done:,}/{expected:,} bytes ({done / expected:.0%})",
                    end="",
                    flush=True,
                )
    if expected and done != expected:
        partial.unlink(missing_ok=True)
        raise RuntimeError(
            f"incomplete NOAA download: got {done} bytes, expected {expected}"
        )
    partial.replace(path)
    print(f"\nDownloaded {done:,} bytes; SHA-256 {sha256(path)}")


def resample_float(elevation: np.ndarray) -> np.ndarray:
    """LANCZOS resample an ETOPO raster to exact 2:1 UV dimensions in metres."""
    if elevation.ndim != 2:
        raise ValueError(f"Expected a single-band raster, got shape {elevation.shape}")
    # Pillow's float mode accepts LANCZOS and avoids quantizing the DEM before
    # calculating gradients. This also supplies proper low-pass filtering.
    source_image = Image.fromarray(elevation.astype(np.float32, copy=False), mode="F")
    out_image = source_image.resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS)
    return np.asarray(out_image, dtype=np.float32).copy()


def encode_height(elevation_m: np.ndarray) -> np.ndarray:
    """Piecewise 8-bit code preserving an exact sea level code of 128."""
    out = np.empty(elevation_m.shape, dtype=np.uint8)
    ocean = elevation_m < 0.0
    # Map [-11000, 0] -> [0, 128]. Land maps [0, 9000] -> [128, 255].
    out[ocean] = np.clip(
        np.rint(128.0 + elevation_m[ocean] * (128.0 / 11000.0)), 0, 127
    ).astype(np.uint8)
    out[~ocean] = np.clip(
        np.rint(128.0 + elevation_m[~ocean] * (127.0 / 9000.0)), 128, 255
    ).astype(np.uint8)
    return out


def decode_height(code: int) -> float:
    return (
        (code - 128) * (11000.0 / 128.0)
        if code < 128
        else (code - 128) * (9000.0 / 127.0)
    )


def make_ocean_mask(elevation_m: np.ndarray) -> np.ndarray:
    """Separate connected ocean from below-sea inland basins (e.g. Dead Sea)."""
    wet = elevation_m < 0.0
    # Eight-neighbour connectivity keeps narrow channels connected after
    # downsampling. The map is periodic in longitude, so union wet components
    # that touch opposite image edges before selecting the Pacific-seeded sea.
    labels, _ = ndimage.label(wet, structure=np.ones((3, 3), dtype=np.uint8))
    parent = np.arange(int(labels.max()) + 1, dtype=np.int32)

    def root(label: int) -> int:
        while parent[label] != label:
            parent[label] = parent[parent[label]]
            label = int(parent[label])
        return label

    for left, right in zip(labels[:, 0], labels[:, -1]):
        a, b = int(left), int(right)
        if a and b:
            ra, rb = root(a), root(b)
            if ra != rb:
                parent[rb] = ra
    ocean_label = int(
        labels[wet.shape[0] // 2, int(wet.shape[1] * (30.0 / 360.0))]
    )  # lon -150, lat 0
    if ocean_label == 0:
        raise RuntimeError("Pacific ocean seed unexpectedly classified as land")
    ocean_root = root(ocean_label)
    # Map component IDs through union roots; this is small compared with the
    # raster and makes the final mask a single explicit comparison.
    roots = np.arange(len(parent), dtype=np.int32)
    for idx in range(1, len(roots)):
        roots[idx] = root(idx)
    return roots[labels] == ocean_root


def make_relief(
    elevation_m: np.ndarray,
    ocean_mask: np.ndarray | None = None,
    *,
    origin_row=0,
    full_rows=None,
) -> np.ndarray:
    """Return packed RGB tangent normal (east,north,water), with ridge boost."""
    # Smooth only at sub-output-pixel scale to suppress quantization/single-cell
    # noise without erasing bathymetric structures. The DEM is already filtered
    # by LANCZOS during its 60s -> 2.64 arcmin resampling.
    rows, cols = elevation_m.shape
    total = full_rows or rows
    lat_centers = np.deg2rad(
        90.0 - (np.arange(rows, dtype=np.float32) + origin_row + 0.5) * (180.0 / total)
    )
    dlat = math.pi / total
    dlon = 2.0 * math.pi / cols
    # np.gradient returns derivatives in pixel units. Convert to dimensionless
    # surface slopes using local metric distances on a spherical Earth.
    # Rows increase southward, so the geographic north derivative is the
    # negative of the image-row derivative. East-west longitude wraps exactly
    # at the raster seam; using roll avoids a false cliff at +/-180 degrees.
    dz_row_px = np.empty_like(elevation_m)
    dz_row_px[1:-1] = 0.5 * (elevation_m[2:] - elevation_m[:-2])
    dz_row_px[0] = elevation_m[1] - elevation_m[0]
    dz_row_px[-1] = elevation_m[-1] - elevation_m[-2]
    dz_north_px = -dz_row_px
    dz_east_px = 0.5 * (
        np.roll(elevation_m, -1, axis=1) - np.roll(elevation_m, 1, axis=1)
    )
    north_slope = dz_north_px / (EARTH_RADIUS_M * dlat)
    cos_lat = np.maximum(np.cos(lat_centers), 0.025)[:, None]
    east_slope = dz_east_px / (EARTH_RADIUS_M * dlon * cos_lat)
    # Keep vertical cliffs finite at the poles; globe texture poles have tiny
    # projected area. Land gets clear detail; bathymetry is additionally boosted
    # to reveal spreading ridges and trench walls at strategic-globe scale.
    is_water = ocean_mask if ocean_mask is not None else elevation_m < 0.0
    strength = np.where(is_water, 15.0, 7.0).astype(np.float32)
    east_component = np.clip(-east_slope * strength, -0.96, 0.96)
    north_component = np.clip(-north_slope * strength, -0.96, 0.96)
    length = np.sqrt(
        east_component * east_component + north_component * north_component + 1.0
    )
    east_component /= length
    north_component /= length
    red = np.clip(np.rint((east_component * 0.5 + 0.5) * 255.0), 0, 255).astype(
        np.uint8
    )
    green = np.clip(np.rint((north_component * 0.5 + 0.5) * 255.0), 0, 255).astype(
        np.uint8
    )
    blue = np.where(is_water, 255, 0).astype(np.uint8)
    return np.stack((red, green, blue), axis=-1)


def main() -> int:
    global WIDTH, HEIGHT
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source",
        type=Path,
        default=SOURCE_DIR / SOURCE_NAME,
        help="NOAA 60s GeoTIFF cache path",
    )
    parser.add_argument(
        "--no-download", action="store_true", help="fail if source GeoTIFF is absent"
    )
    parser.add_argument("--width", type=int, default=WIDTH)
    parser.add_argument("--height", type=int, default=HEIGHT)
    args = parser.parse_args()
    if args.width != 8192 or args.height != 4096:
        WIDTH, HEIGHT = args.width, args.height
    if WIDTH != HEIGHT * 2:
        parser.error("target raster must be 2:1 equirectangular")
    source = args.source.resolve()
    if not source.exists():
        if args.no_download:
            raise FileNotFoundError(source)
        download_source(source)
    print(f"Inspecting {source} ({source.stat().st_size:,} bytes)")
    with tifffile.TiffFile(source) as tif:
        page = tif.pages[0]
        raw_shape = page.shape
        raw_dtype = str(page.dtype)
        # Read one TIFF page. It is a global ~466 MB int16 grid; downsampling is
        # done before the derived maps are allocated to keep peak memory modest.
        src = page.asarray()
        tags = {
            tag.name: str(tag.value)[:300]
            for tag in page.tags.values()
            if tag.name
            in {
                "ImageWidth",
                "ImageLength",
                "BitsPerSample",
                "SampleFormat",
                "ModelPixelScaleTag",
                "ModelTiepointTag",
            }
        }
    if src.ndim != 2:
        raise RuntimeError(f"Expected 2-D global elevation grid, found {raw_shape}")
    if src.dtype.kind not in "if":
        raise RuntimeError(f"Expected signed/integer metres in TIFF, found {raw_dtype}")
    if src.shape[0] < 1000 or src.shape[1] != src.shape[0] * 2:
        raise RuntimeError(f"Unexpected global 2:1 GeoTIFF dimensions: {src.shape}")
    src = np.asarray(src, dtype=np.float32)
    if not np.isfinite(src).all():
        raise RuntimeError("Source contains NaN or infinite elevations")
    print(
        f"Source raster {src.shape[1]}x{src.shape[0]}, dtype={raw_dtype}, range={src.min():.0f}..{src.max():.0f} m"
    )
    elevation = resample_float(src)
    del src
    height = encode_height(elevation)
    water = make_ocean_mask(elevation)
    relief = make_relief(elevation, water)

    EARTH_DIR.mkdir(parents=True, exist_ok=True)
    height_path, relief_path = EARTH_DIR / "height.png", EARTH_DIR / "relief.png"
    Image.fromarray(height, mode="L").save(height_path, optimize=True)
    Image.fromarray(relief, mode="RGB").save(relief_path, optimize=True)
    digest = sha256(source)
    metadata = {
        "generator": {
            "script": "tools/fidelity/earth_topography.py",
            "dependencies": "Python 3.12+, numpy, Pillow, scipy, tifffile, imagecodecs",
            "rebuild": "python tools/fidelity/earth_topography.py",
        },
        "source": {
            "provider": "NOAA National Centers for Environmental Information",
            "product": "ETOPO 2022 global relief model, 60 arc-second ice-surface elevation",
            "url": SOURCE_URL,
            "product_page": PRODUCT_URL,
            "doi": DOI,
            "local_file": str(Path("source-elevation") / source.name),
            "sha256": digest,
            "bytes": source.stat().st_size,
            "source_shape_rows_columns": list(raw_shape),
            "source_dtype": raw_dtype,
            "geotiff_tags": tags,
        },
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "projection": "equirectangular (Plate Carree), global, west -180 degrees at left, north at top",
        "dimensions": [WIDTH, HEIGHT],
        "height": {
            "file": "height.png",
            "format": "8-bit grayscale PNG",
            "units": "metres, clamped to -11000..+9000",
            "encoding": "sea level=128; for z<0, round(128 + z*128/11000); for z>=0, round(128 + z*127/9000)",
            "decode": "if byte<128: metres=(byte-128)*11000/128; else metres=(byte-128)*9000/127",
            "resampling": "Pillow LANCZOS in floating-point metres before encoding",
        },
        "relief": {
            "file": "relief.png",
            "format": "8-bit RGB PNG; channels are linear data and must not be sRGB-decoded",
            "channels": {
                "R": "east tangent normal component mapped [-1,+1] to [0,255]",
                "G": "north tangent normal component mapped [-1,+1] to [0,255]",
                "B": "global ocean mask: 255 for ocean connected to the Pacific, 0 for land and enclosed inland basins",
            },
            "decode": "east=R/127.5-1; north=G/127.5-1; radial=sqrt(max(0,1-east^2-north^2)); map east/north/radial into local globe basis then normalize",
            "normal_exaggeration": "7x land and 15x bathymetry slopes; water boost specifically improves mid-ocean ridge and trench readability",
            "sign_convention": "north derivative accounts for image rows increasing southward; east derivative wraps across the +/-180 degree seam; components are the normal tilt in east/north tangent basis",
        },
        "validation": {
            "resampled_elevation_min_m": float(elevation.min()),
            "resampled_elevation_max_m": float(elevation.max()),
            "encoded_height_min": int(height.min()),
            "encoded_height_max": int(height.max()),
            "ocean_pixel_count": int(np.count_nonzero(water)),
            "land_pixel_count": int(water.size - np.count_nonzero(water)),
            "below_sea_level_land_pixels": int(
                np.count_nonzero((elevation < 0.0) & ~water)
            ),
            "water_mask_blue_values": [0, 255],
            "water_mask_method": "negative-elevation cells connected to the Pacific ocean under 8-neighbour connectivity, with periodic longitude seam union; enclosed below-sea basins stay land",
            "orientation_check": "row 0 is north; column 0 begins at longitude -180 degrees",
            "coordinate_samples": {},
        },
    }
    for label, lat, lon in (
        ("Everest", 27.9881, 86.9250),
        ("Dead Sea", 31.5, 35.5),
        ("Mariana Trench", 11.35, 142.2),
        ("Mid-Atlantic Ridge", 0.0, -30.0),
        ("Central Pacific abyss", 0.0, -150.0),
        ("Sahara", 23.0, 13.0),
    ):
        y = int(np.clip(np.floor((90.0 - lat) * HEIGHT / 180.0), 0, HEIGHT - 1))
        x = int(np.floor((lon + 180.0) * WIDTH / 360.0)) % WIDTH
        code = int(height[y, x])
        metadata["validation"]["coordinate_samples"][label] = {
            "latitude": lat,
            "longitude": lon,
            "pixel_xy": [x, y],
            "height_code": code,
            "decoded_elevation_m": round(decode_height(code), 1),
            "water_mask": "water" if water[y, x] else "land",
        }
    metadata_path = EARTH_DIR / "topography.json"
    metadata_path.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {height_path} and {relief_path}; dimensions {WIDTH}x{HEIGHT}")
    print(
        f"Height samples: min={height.min()}, sea=128, max={height.max()}; ocean={int(water.sum()):,}, land={int(water.size - water.sum()):,}"
    )
    print(f"NOAA source SHA-256: {digest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
