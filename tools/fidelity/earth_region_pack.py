"""Mip the 15 arc-second terrain for GPU upload, keeping depth independent of block compression."""

import argparse
import json

import ispc_texcomp as bc
import numpy as np
import texture2ddecoder as decoder
from earth_regions import REGION_DIR, TILE, sha256
from PIL import Image

SIZE = 2 * TILE
SLOPE = REGION_DIR / "normal.bc5"
HEIGHT = REGION_DIR / "height.r8"
MANIFEST = REGION_DIR / "pack.json"


def build(src):
    field = np.memmap(src, dtype=np.uint8, mode="r", shape=(SIZE, SIZE, 3))
    img = Image.fromarray(np.asarray(field))
    with (
        SLOPE.with_suffix(".building").open("wb") as normals,
        HEIGHT.with_suffix(".building").open("wb") as heights,
    ):
        while True:
            width = img.width
            pad = (-width) % 4
            img_data = np.asarray(img)
            heights.write(img_data[:, :, 2].tobytes())
            xy = np.pad(img_data[:, :, :2], ((0, pad), (0, pad), (0, 0)), mode="edge")
            side = xy.shape[0]
            # The ISPC BC5 entry point expects packed two-channel input.
            packed = bc.compress_blocks_bc5(
                bc.RGBASurface(xy.tobytes(), side, side, 2 * side)
            )
            if len(packed) != side * side:
                raise ValueError("Unexpected BC5 block count")
            if width == SIZE:
                decoded = np.frombuffer(
                    decoder.decode_bc5(packed, side, side), np.uint8
                ).reshape(side, side, 4)
                error = np.abs(
                    decoded[::11, ::11, [2, 1]].astype(np.int16) - xy[::11, ::11]
                ).mean()
                if error > 4.0:
                    raise ValueError(("BC5 round trip failed", error))
                print(f"Mean absolute channel error {error:.3f}/255")
            normals.write(packed)
            if width == 1:
                break
            img = img.resize((width // 2, width // 2), Image.Resampling.BOX)
    for path in (SLOPE, HEIGHT):
        path.with_suffix(".building").replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    src = REGION_DIR / "terrain.rgb"
    meta = json.loads((REGION_DIR / "terrain.json").read_text(encoding="utf8"))
    if sha256(src) != meta["atlas_sha256"]:
        raise ValueError("Rebuild source tiles first")
    if not args.verify:
        build(src)
    entries = {"atlas": meta["atlas_sha256"]}
    for path, size in ((SLOPE, 69123104), (HEIGHT, 69119844)):
        if path.stat().st_size != size:
            raise ValueError("Incomplete mip chain " + path.name)
        entries[path.name] = sha256(path)
    if args.verify:
        if entries != json.loads(MANIFEST.read_text(encoding="utf8")):
            raise ValueError("Regional data mismatch")
    else:
        MANIFEST.write_text(json.dumps(entries, indent=2) + "\n", encoding="utf8")
    print("Regional pack", entries)


if __name__ == "__main__":
    main()
