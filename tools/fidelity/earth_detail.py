"""Build optional 16K colour and terrain directly from the full source rasters."""

import argparse
import json

import earth_topography as topo
import numpy as np
import tifffile
from earth_pack import ROOT, digest, encode
from PIL import Image

SIZE = (16384, 8192)
SOURCES = {
    "relief": topo.SOURCE_DIR / topo.SOURCE_NAME,
    "day": ROOT
    / "source-optical/blue-marble-next-generation-july-2004-21600x10800.jpg",
}


def terrain(path):
    # Process north-south strips with a 1 row halo. The horizontal derivative
    # wraps around the antimeridian within each complete strip.
    raw = tifffile.imread(path)
    grid = Image.fromarray(raw.astype(np.float32)).resize(
        SIZE, Image.Resampling.LANCZOS
    )
    del raw
    elevation = np.asarray(grid)
    mask = topo.make_ocean_mask(elevation)
    atlas = Image.new("RGBA", SIZE)
    for row in range(0, SIZE[1], 512):
        start = max(row - 1, 0)
        end = row + 513
        normal = topo.make_relief(
            elevation[start:end], mask[start:end], origin_row=start, full_rows=SIZE[1]
        )
        tile = Image.fromarray(normal[row - start : row - start + 512])
        atlas.paste(tile, (0, row))
    return atlas


def optical(path):
    Image.MAX_IMAGE_PIXELS = 250_000_000
    with Image.open(path) as image:
        assert image.size == (21600, 10800)
        return image.resize(SIZE, Image.Resampling.LANCZOS).convert("RGBA")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    index = ROOT / "detail.json"
    entries = {}
    for name, source in SOURCES.items():
        if not args.verify:
            print("Encoding", name, flush=True)
            make = terrain if name == "relief" else optical
            encode(name + "16", make(source), "bc7")
        dest = ROOT / (name + "16.bc7")
        entries[name] = {
            "file": dest.name,
            "bytes": dest.stat().st_size,
            "sha256": digest(dest),
            "source_sha256": digest(source),
            "width": SIZE[0],
            "height": SIZE[1],
        }
        print(name, entries[name], flush=True)
    if args.verify:
        if entries != json.loads(index.read_text(encoding="utf8")):
            raise ValueError("16K sources or textures changed")
        return
    index.write_text(json.dumps(entries, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
