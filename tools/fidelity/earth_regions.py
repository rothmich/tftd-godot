from __future__ import annotations

import argparse
import hashlib
import json
import urllib.request
from pathlib import Path

import numpy as np
import tifffile

ROOT = Path(__file__).resolve().parents[2]
REGION_DIR = ROOT / "cache/fidelity/earth/regions"
SOURCE_DIR = REGION_DIR / "source"
BASE = "https://www.ngdc.noaa.gov/mgg/global/relief/ETOPO2022/data/15s/15s_surface_elev_gtif"
URL_TEMPLATE = BASE + "/ETOPO_2022_v1_15s_N{north:02d}{ew}{west:03d}_surface.tif"
TILE = 3600
STEP_DEG = 15.0 / TILE
EARTH_RADIUS = 6_371_000.0
# Location, north-west longitude/latitude of source TIFF, atlas quadrant.
REGIONS = [
    {
        "name": "Mariana Trench",
        "lat": 11.35,
        "lon": 142.2,
        "north": 15,
        "west": 135,
        "row": 0,
        "col": 0,
    },
    {
        "name": "Himalayas",
        "lat": 27.9881,
        "lon": 86.925,
        "north": 30,
        "west": 75,
        "row": 0,
        "col": 1,
    },
    {
        "name": "Mid-Atlantic Ridge",
        "lat": 26.1,
        "lon": -44.8,
        "north": 30,
        "west": -45,
        "row": 1,
        "col": 0,
    },
    {
        "name": "Puerto Rico Trench",
        "lat": 19.7,
        "lon": -66.5,
        "north": 30,
        "west": -75,
        "row": 1,
        "col": 1,
    },
]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(4 * 1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def tile_path(tile: dict) -> Path:
    ew = "E" if tile["west"] >= 0 else "W"
    name = (
        f"ETOPO_2022_v1_15s_N{tile['north']:02d}{ew}{abs(tile['west']):03d}_surface.tif"
    )
    return SOURCE_DIR / name


def download(path: Path, tile: dict) -> str:
    expected = URL_TEMPLATE.format(
        north=tile["north"],
        ew="E" if tile["west"] >= 0 else "W",
        west=abs(tile["west"]),
    )
    if path.exists() and path.stat().st_size:
        return expected
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_suffix(path.suffix + ".part")
    request = urllib.request.Request(
        expected, headers={"User-Agent": "TFTD-Godot-regional-relief/1.0"}
    )
    with (
        urllib.request.urlopen(request, timeout=120) as response,
        partial.open("wb") as target,
    ):
        while block := response.read(1024 * 1024):
            target.write(block)
    partial.replace(path)
    return expected


def decode_height(elevation: np.ndarray) -> np.ndarray:
    """Match the global map: sea level 128, -11000 m=0, +9000 m=255."""
    out = np.empty(elevation.shape, dtype=np.uint8)
    ocean = elevation < 0
    out[ocean] = np.clip(
        np.rint(128 + elevation[ocean] * (128 / 11000)), 0, 127
    ).astype(np.uint8)
    out[~ocean] = np.clip(
        np.rint(128 + elevation[~ocean] * (127 / 9000)), 128, 255
    ).astype(np.uint8)
    return out


def tile_normals(elevation: np.ndarray, north: int) -> np.ndarray:
    """Return encoded east/north normal and height on the native 15 arc-sec grid."""
    rows, cols = elevation.shape
    if (rows, cols) != (TILE, TILE):
        raise ValueError(
            f"NOAA tile has invalid shape {elevation.shape}, expected {TILE} square"
        )
    # 15 arc seconds. Pixel centres use the GeoTIFF's upper-left tie point.
    dlat = np.deg2rad(STEP_DEG)
    dlon = np.deg2rad(STEP_DEG)
    lat_center = np.deg2rad(
        north - (np.arange(rows, dtype=np.float64) + 0.5) * STEP_DEG
    )
    dz_row = np.empty_like(elevation)
    dz_row[1:-1] = (elevation[2:] - elevation[:-2]) * 0.5
    dz_row[0] = elevation[1] - elevation[0]
    dz_row[-1] = elevation[-1] - elevation[-2]
    # Image rows increase toward the south. Slope points in the direction of ascent.
    north_slope = -dz_row / (EARTH_RADIUS * dlat)
    dz_east = np.empty_like(elevation)
    dz_east[:, 1:-1] = (elevation[:, 2:] - elevation[:, :-2]) * 0.5
    dz_east[:, 0] = elevation[:, 1] - elevation[:, 0]
    dz_east[:, -1] = elevation[:, -1] - elevation[:, -2]
    east_slope = dz_east / (
        EARTH_RADIUS * dlon * np.maximum(np.cos(lat_center), 0.025)[:, None]
    )
    underwater = elevation < 0
    boost = np.where(underwater, 15.0, 7.0)
    # Encoded components are the normal direction, opposite to terrain ascent.
    east = np.clip(-east_slope * boost, -0.96, 0.96)
    geographic_north = np.clip(-north_slope * boost, -0.96, 0.96)
    length = np.sqrt(1.0 + east * east + geographic_north * geographic_north)
    rgb = np.empty((rows, cols, 3), dtype=np.uint8)
    rgb[..., 0] = np.clip(np.rint((east / length * 0.5 + 0.5) * 255), 0, 255).astype(
        np.uint8
    )
    rgb[..., 1] = np.clip(
        np.rint((geographic_north / length * 0.5 + 0.5) * 255), 0, 255
    ).astype(np.uint8)
    rgb[..., 2] = decode_height(elevation)
    return rgb


def read_tile(path: Path, tile: dict) -> tuple[np.ndarray, dict]:
    with tifffile.TiffFile(path) as tif:
        page = tif.pages[0]
        if page.shape != (TILE, TILE) or page.dtype.kind != "f":
            raise ValueError(
                f"Unexpected dimensions or dtype: {page.shape} / {page.dtype}"
            )
        scale = page.tags.get("ModelPixelScaleTag")
        tie = page.tags.get("ModelTiepointTag")
        if not scale or not tie:
            raise ValueError(f"Missing GeoTIFF georeference: {path.name}")
        sx, sy = scale.value[:2]
        lon0, lat0 = tie.value[3:5]
        if not np.allclose((sx, sy), (STEP_DEG, STEP_DEG), atol=1e-12):
            raise ValueError(f"Expected 15-arc-second geotransform, got {(sx, sy)}")
        if not np.allclose((lon0, lat0), (tile["west"], tile["north"]), atol=1e-10):
            raise ValueError(
                f"Wrong NOAA tile location: {(lon0, lat0)} vs {(tile['west'], tile['north'])}"
            )
        nodata = page.tags.get("GDAL_NODATA")
        nodata_value = float(nodata.value) if nodata else -99999.0
        elevation = page.asarray().astype(np.float32)
    invalid = (
        ~np.isfinite(elevation)
        | np.isclose(elevation, nodata_value)
        | (elevation <= -90000)
    )
    invalid_count = int(invalid.sum())
    elevation[invalid] = 0.0
    encoded = tile_normals(elevation, tile["north"])
    info = {
        "source_file": path.name,
        "source_sha256": sha256(path),
        "source_bytes": path.stat().st_size,
        "source_url": URL_TEMPLATE.format(
            north=tile["north"],
            ew="E" if tile["west"] >= 0 else "W",
            west=abs(tile["west"]),
        ),
        "georeference_checked": {
            "upper_left_lon": lon0,
            "upper_left_lat": lat0,
            "pixel_size_deg": [sx, sy],
        },
        "bounds_degrees": {
            "west": tile["west"],
            "east": tile["west"] + 15,
            "north": tile["north"],
            "south": tile["north"] - 15,
        },
        "invalid_source_samples_set_to_sea_level_m": 0,
        "invalid_sample_count": invalid_count,
        "elevation_range_m": [float(elevation.min()), float(elevation.max())],
    }
    return encoded, info


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--verify",
        action="store_true",
        help="check all sources and the generated atlas without rewriting it",
    )
    args = parser.parse_args()
    REGION_DIR.mkdir(parents=True, exist_ok=True)
    atlas = np.empty((TILE * 2, TILE * 2, 3), dtype=np.uint8)
    manifest_regions = []
    print("NOAA ETOPO2022 15 arc-second 15-degree regional relief")
    for tile in REGIONS:
        source = tile_path(tile)
        if args.verify and not source.is_file():
            raise FileNotFoundError(source)
        if not args.verify:
            download(source, tile)
        pixels, info = read_tile(source, tile)
        row, col = tile["row"], tile["col"]
        y, x = row * TILE, col * TILE
        atlas[y : y + TILE, x : x + TILE] = pixels
        lat, lon = tile["lat"], tile["lon"]
        py = min(TILE - 1, max(0, int((tile["north"] - lat) / STEP_DEG)))
        px = min(TILE - 1, max(0, int((lon - tile["west"]) / STEP_DEG)))
        code = int(pixels[py, px, 2])
        decoded = (code - 128) * (11000 / 128 if code < 128 else 9000 / 127)
        info.update(
            {
                "landmark": tile["name"],
                "landmark_latitude": lat,
                "landmark_longitude": lon,
                "atlas_bounds_uv": {
                    "u0": col * 0.5,
                    "v0": row * 0.5,
                    "u1": (col + 1) * 0.5,
                    "v1": (row + 1) * 0.5,
                },
                "landmark_atlas_pixel": [x + px, y + py],
                "landmark_15s_height_code": code,
                "landmark_15s_height_m": round(decoded, 1),
            }
        )
        manifest_regions.append(info)
        print(
            f"{tile['name']}: 15s height {decoded:.1f} m; source {info['source_bytes']:,} B",
            flush=True,
        )

    output = REGION_DIR / "terrain.rgb"
    if args.verify:
        if not output.is_file():
            raise FileNotFoundError(output)
        expected_bytes = TILE * 2 * TILE * 2 * 3
        if output.stat().st_size != expected_bytes:
            raise ValueError(
                f"Expected {expected_bytes} output bytes, found {output.stat().st_size}"
            )
        actual = np.memmap(
            output, dtype=np.uint8, mode="r", shape=(TILE * 2, TILE * 2, 3)
        )
        for row in range(0, actual.shape[0], 256):
            if not np.array_equal(actual[row : row + 256], atlas[row : row + 256]):
                raise ValueError(f"Regional atlas differs from source near row {row}")
        manifest_path = REGION_DIR / "terrain.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf8"))
        recorded = manifest.get("quadrants", [])
        if len(recorded) != len(manifest_regions):
            raise ValueError("Regional source manifest has the wrong tile count")
        for current, previous in zip(manifest_regions, recorded):
            if current.get("source_sha256") != previous.get("source_sha256"):
                raise ValueError("NOAA source changed for " + current["landmark"])
            if current.get("georeference_checked") != previous.get(
                "georeference_checked"
            ):
                raise ValueError(
                    "NOAA source registration changed for " + current["landmark"]
                )
            if current.get("landmark_15s_height_code") != previous.get(
                "landmark_15s_height_code"
            ):
                raise ValueError("Decoded relief changed for " + current["landmark"])
        if manifest["atlas_sha256"] != sha256(output):
            raise ValueError("Regional atlas digest mismatch")
        print(
            f"Verified regional 15s atlas: {output.stat().st_size:,} bytes, {manifest['atlas_sha256']}"
        )
        return

    with output.open("wb") as stream:
        atlas.tofile(stream)
    manifest = {
        "product": "NOAA NCEI ETOPO 2022 15 arc-second surface elevation GeoTIFF tiles",
        "product_page": "https://www.ncei.noaa.gov/products/etopo-global-relief-model",
        "doi": "https://doi.org/10.25921/fd45-gt74",
        "geographic_coordinate_system": "WGS84, EPSG:4326",
        "native_sample_spacing": "15 arc-seconds, 3600 by 3600 samples per 15-degree tile",
        "atlas": {
            "file": "terrain.rgb",
            "format": "RGB8, row-major, no compression, no mips",
            "width": TILE * 2,
            "height": TILE * 2,
            "bytes_per_pixel": 3,
            "bytes": int(atlas.nbytes),
            "orientation": "north-up; east right; four 3600x3600 tiles in named quadrant order",
        },
        "channel_encoding": {
            "R": "east-facing tangent normal; [-1,+1] mapped to [0,255], 7x land or 15x submerged slope boost",
            "G": "north-facing tangent normal; [-1,+1] mapped to [0,255], image rows increase southward",
            "B": "height metres using the global code; 128 is sea level, below sea maps -11000..0 to 0..127, above sea maps 0..9000 to 128..255",
            "source_nodata": "NOAA GDAL_NODATA samples are set to 0 m before normal calculation",
        },
        "source_grid_registration": "GeoTIFF upper-left tie point is the north-west cell corner; derived landmark samples use containing-cell centers",
        "quadrants": [
            {
                "name": t["name"],
                "atlas_pixel_origin": [t["col"] * TILE, t["row"] * TILE],
                **x,
            }
            for t, x in zip(REGIONS, manifest_regions)
        ],
        "atlas_sha256": sha256(output),
    }
    (REGION_DIR / "terrain.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf8"
    )
    print(
        f"Wrote {output}: {output.stat().st_size:,} bytes, SHA-256 {manifest['atlas_sha256']}"
    )


if __name__ == "__main__":
    main()
