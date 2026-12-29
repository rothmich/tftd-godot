"""Build a separate tactical texture tier for locally baked static scenery."""
import argparse
import concurrent.futures
import hashlib
from io import BytesIO
import json
from pathlib import Path
import re
import struct
import tempfile

from PIL import Image

TILE = re.compile(r"(?:ISLAND[1-3]|PORT0[12]|PIPES|PLANE|ASUNK|MSUNK[12]|DEBRIS|"
                  r"ATLANTIS|MU|PYRAMID|CRYPT[1-4]|GRUNGE[1-5])_\d{2,3}", re.ASCII)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def resize_glb(raw, size):
    """Repack embedded PNGs without changing geometry, UVs or material links."""
    magic, version, total, length, tag = struct.unpack_from("<4sIII4s", raw)
    require((magic, version, total, tag) == (b"glTF", 2, len(raw), b"JSON"), "bad GLB header")
    doc = json.loads(raw[20:20 + length])
    n, kind = struct.unpack_from("<I4s", raw, 20 + length)
    src = memoryview(raw)[28 + length:]
    require(kind == b"BIN\0" and len(src) == n and len(doc["buffers"]) == 1, "expected one GLB buffer")
    require("uri" not in doc["buffers"][0] and not doc.get("animations") and not doc.get("skins"),
            "expected a self-contained static mesh")
    require(len(doc["nodes"]) == 1 and doc["nodes"][0].get("mesh") == 0
            and len(doc["meshes"]) == 1, "expected a single mesh node")
    require(all({"NORMAL", "POSITION", "TEXCOORD_0"} <= set(p["attributes"])
                and p.get("mode", 4) == 4 for p in doc["meshes"][0]["primitives"]),
            "expected textured triangles with normals")
    require(all(i.get("mimeType") == "image/png" and "uri" not in i for i in doc["images"]),
            "expected embedded PNG textures")
    ids = {i["bufferView"] for i in doc["images"]}
    require(3 <= len(ids) <= 4 and ids <= set(range(len(doc["bufferViews"]))), "expected 3 or 4 maps")
    data = bytearray()
    for idx, view in enumerate(doc["bufferViews"]):
        start = view.get("byteOffset", 0)
        count = view["byteLength"]
        require(view["buffer"] == 0 and start >= 0 and count > 0 and start + count <= n, "bad buffer view")
        payload = src[start:start + count]
        if idx in ids:
            with Image.open(BytesIO(payload), formats=["PNG"]) as image:
                require(image.size == (4096, 4096), "source must be a 4K bake")
                if size < 4096:
                    # Filter the packed material channels without a display color transform.
                    proxy = image.resize((size, size), Image.Resampling.BOX)
                    buf = BytesIO()
                    proxy.save(buf, format="PNG", compress_level=2)
                    payload = buf.getvalue()
                else:
                    image.verify()
        view.update(byteOffset=len(data), byteLength=len(payload))
        data.extend(payload)
        data.extend(b"\0" * (-len(data) % 4))
    if size == 4096:
        return raw
    doc["buffers"][0]["byteLength"] = len(data)
    obj = json.dumps(doc, separators=(",", ":")).encode()
    obj += b" " * (-len(obj) % 4)
    header = struct.pack("<4sIII4s", b"glTF", 2, len(obj) + len(data) + 28, len(obj), b"JSON")
    return header + obj + struct.pack("<I4s", len(data), b"BIN\0") + data


def prepare(src, dest, key, meta, size):
    require(meta["key"] == key and meta.get("uv_overlaps") == 0, "missing clean UV report")
    raw = (src / "models" / (key + ".glb")).read_bytes()
    require(hashlib.sha256(raw).hexdigest() == meta["sha256"], "model digest mismatch")
    result = resize_glb(raw, size)
    out = dest / (key + ".glb")
    tmp = out.with_suffix(".glb.tmp")
    tmp.write_bytes(result)
    tmp.replace(out)
    return hashlib.sha256(result).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="workshop directory containing manifest.json and models/")
    parser.add_argument("dest", type=Path, help="a new directory, normally cache/terrain/scenery")
    parser.add_argument("keys", nargs="*", help="exact tile keys, default to all supported static banks")
    parser.add_argument("--size", type=int, choices=[512, 1024, 2048, 4096], default=1024)
    parser.add_argument("--jobs", type=int, default=2, choices=range(1, 9))
    args = parser.parse_args()
    catalog = json.loads((args.source / "manifest.json").read_text(encoding="utf8"))
    keys = sorted(set(args.keys)) if args.keys else sorted(k for k in catalog if TILE.fullmatch(k))
    if not keys or any(not TILE.fullmatch(k) or k not in catalog for k in keys):
        parser.error("choose supported static scenery keys from the source manifest")
    if args.dest.exists():
        parser.error("build into a new directory so stale models cannot survive a rebuild")
    args.dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.dest.parent) as tmp:
        staging = Path(tmp) / "scenery"
        staging.mkdir()
        return build(staging, catalog, keys, args)


def build(staging, catalog, keys, args):
    report = {"size": args.size, "models": {}, "failed": {}}
    with concurrent.futures.ThreadPoolExecutor(args.jobs) as pool:
        pending = {pool.submit(prepare, args.source, staging, k, catalog[k], args.size): k for k in keys}
        for future in concurrent.futures.as_completed(pending):
            key = pending[future]
            try:
                report["models"][key] = future.result()
            except Exception as error:
                report["failed"][key] = str(error)
                print(f"Rejected {key} ({error})", flush=True)
    (staging / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf8")
    print(f"Prepared {len(report['models'])}/{len(keys)} scenery models at {args.size}px")
    if report["failed"]:
        print("No scenery was installed. Fix the rejected bakes or choose a smaller set.")
        return 1
    staging.rename(args.dest)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
