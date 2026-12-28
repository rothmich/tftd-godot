"""Prepare offline Geoscape mipmaps from the NASA and NOAA equirectangular layers."""

import argparse
import hashlib
import json
from pathlib import Path

import ispc_texcomp as bc
import numpy as np
import texture2ddecoder as decoder
from PIL import Image

CACHE = Path(__file__).resolve().parents[2] / "cache"

ROOT = CACHE / "fidelity" / "earth"
LAYERS = {
    "day": ("day.jpg", "bc7"),
    "lights": ("night.jpg", "r8"),
    "height": ("height.png", "r8"),
    "relief": ("relief.png", "bc7"),
    "clouds": ("clouds.png", "r8"),
}


def digest(file):
    with file.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def prepare(name, src, codec):
    im = Image.open(src)
    if im.size != (8192, 4096):
        raise ValueError((name, im.size))
    if name == "lights":
        # Separate warm satellite light detections from the blue basemap. Keep
        # weak lights so towns at middle zoom survive mipmapping.
        r, _, b = im.convert("RGB").split()
        intensity = (
            np.asarray(r, dtype=np.int16) * 2 - np.asarray(b, dtype=np.int16) - 9
        )
        im = Image.fromarray(np.clip(intensity, 0, 255).astype(np.uint8))
    if codec == "bc7":
        return im.convert("RGBA")
    return im.convert("L")


def encode(name, image, codec):
    dst = ROOT / (name + "." + codec)
    tmp = dst.with_suffix(".building")
    high = image.width == 16384
    settings = bc.BC7EncSettings.from_profile("veryfast" if high else "fast")
    with tmp.open("wb") as stream:
        for level in range(15 if high else 14):
            w, h = image.size
            if codec == "bc7":
                pw, ph = max(4, w), max(4, h)
                padded = (
                    image
                    if h >= 4
                    else image.resize((pw, ph), Image.Resampling.NEAREST)
                )
                data = bc.compress_blocks_bc7(
                    bc.RGBASurface(padded.tobytes(), pw, ph), settings
                )
                if len(data) != pw * ph:
                    raise ValueError("Bad BC7 payload")
                if not level:
                    rgba = np.frombuffer(
                        decoder.decode_bc7(data, w, h), np.uint8
                    ).reshape(h, w, 4)
                    reference = np.asarray(image)[::23, ::23].astype(np.int16)
                    error = np.abs(rgba[::23, ::23, [2, 1, 0, 3]] - reference).mean()
                    if error > 6.0:
                        raise ValueError((name, error))
            else:
                data = image.tobytes()
            stream.write(data)
            if w > 1:
                image = image.resize((w // 2, max(1, h // 2)), Image.Resampling.BOX)
    if tmp.stat().st_size != (
        178957008 if high else 44739280 if codec == "bc7" else 44739243
    ):
        raise ValueError((dst, tmp.stat().st_size))
    tmp.replace(dst)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--layers", nargs="+", choices=LAYERS)
    args = parser.parse_args()
    manifest = ROOT / "pack.json"
    entries = {}
    if manifest.is_file():
        entries = json.loads(manifest.read_text(encoding="utf8"))
    for name in args.layers or LAYERS:
        source, codec = LAYERS[name]
        src = ROOT / source
        dst = ROOT / (name + "." + codec)
        if not args.verify:
            encode(name, prepare(name, src, codec), codec)
        data = {
            "file": dst.name,
            "bytes": dst.stat().st_size,
            "sha256": digest(dst),
            "source_sha256": digest(src),
        }
        if args.verify and data != entries.get(name):
            raise ValueError("Rebuild " + name)
        entries[name] = data
        print(name, data["bytes"], data["sha256"], flush=True)
        if not args.verify:
            manifest.write_text(json.dumps(entries, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
