"""Inspect triangle topology in Blender's GLB exports without changing the files.

Run in ordinary Python with NumPy. A boundary can be an intentional sheet and
coincident shells can share edges. Review findings before changing a model.
"""

import argparse
import hashlib
import json
import struct
from collections import Counter
from pathlib import Path

import numpy as np


def record(value, label):
    if not isinstance(value, dict):
        raise ValueError(f"expected a JSON object for {label}")
    return value


def unpack(data):
    if len(data) < 28 or struct.unpack_from("<4sII", data) != (b"glTF", 2, len(data)):
        raise ValueError("invalid GLB 2 header or length")
    offset = 12
    chunks = []
    for tag in (b"JSON", b"BIN\0"):
        if offset + 8 > len(data):
            raise ValueError("missing chunk")
        length, kind = struct.unpack_from("<I4s", data, offset)
        offset += 8
        if tag != kind or length % 4 or offset + length > len(data):
            raise ValueError("invalid chunk type, length or padding")
        chunks.append(data[offset : offset + length])
        offset += length
    doc = record(json.loads(chunks[0]), "document")
    (buf,) = doc["buffers"]
    size = record(buf, "buffer")["byteLength"]
    if "uri" in buf or not 0 <= len(chunks[1]) - size <= 3:
        raise ValueError("expected one embedded buffer")
    return doc, chunks[1][:size]


def attribute(doc, data, index, position):
    if not 0 <= index < len(doc["accessors"]):
        raise ValueError("invalid accessor index")
    acc = record(doc["accessors"][index], "accessor")
    if "sparse" in acc or acc.get("normalized") or "bufferView" not in acc:
        raise ValueError("expected a dense, uncompressed accessor")
    if not 0 <= acc["bufferView"] < len(doc["bufferViews"]):
        raise ValueError("invalid buffer view index")
    view = record(doc["bufferViews"][acc["bufferView"]], "buffer view")
    if view["buffer"] != 0 or view.get("extensions"):
        raise ValueError("external or compressed view")
    if position:
        if (acc["type"], acc["componentType"]) != ("VEC3", 5126):
            raise ValueError("expected float positions")
        dims, dtype = 3, np.dtype("<f4")
    else:
        if acc["type"] != "SCALAR" or acc["componentType"] not in (5121, 5123, 5125):
            raise ValueError("expected unsigned indices")
        dims, dtype = 1, np.dtype({5121: "u1", 5123: "<u2", 5125: "<u4"}[acc["componentType"]])
    size = dims * dtype.itemsize
    start = view.get("byteOffset", 0)
    offset = acc.get("byteOffset", 0)
    count = acc["count"]
    stride = view.get("byteStride", size)
    if min(start, offset) < 0 or count < 1 or stride < size or stride % dtype.itemsize:
        raise ValueError("invalid accessor layout")
    if start + view["byteLength"] > len(data) or offset + (count - 1) * stride + size > view["byteLength"]:
        raise ValueError("accessor or buffer view out of bounds")
    return np.ndarray((count, dims), dtype, data, start + offset, (stride, dtype.itemsize))


def topology(points, faces):
    """Weld exact positions across UV, normal and material splits within one mesh."""
    if not np.isfinite(points).all():
        raise ValueError("non-finite position")
    points = np.ascontiguousarray(points, dtype=np.float64) + 0.0  # unify signed zeros
    _, inverse = np.unique(points.view("V24").ravel(), return_inverse=True)
    triangles = inverse.ravel()[faces].astype(np.int64)
    a, b, c = points[faces].transpose(1, 0, 2)
    valid = np.any(np.cross(b - a, c - a) != 0, axis=1)
    triangles = triangles[valid]
    canonical = np.sort(triangles, axis=1)
    duplicates = len(triangles) - len(np.unique(np.ascontiguousarray(canonical).view("V24")))
    edges = np.concatenate([triangles[:, pair] for pair in ([0, 1], [1, 2], [2, 0])])
    u, v = edges.T
    keys = np.minimum(u, v) * len(points) + np.maximum(u, v)
    _, inv, count = np.unique(keys, return_inverse=True, return_counts=True)
    balance = np.bincount(inv.ravel(), weights=np.where(u > v, 1, -1))
    return {
        "triangles": len(faces),
        "degenerate": int((~valid).sum()),
        "duplicate": duplicates,
        "open_edges": int((count == 1).sum()),
        "shared_by_three_or_more": int((count > 2).sum()),
        "same_direction": int(((count == 2) & (balance != 0)).sum()),
    }


def inspect_mesh(doc, data, mesh):
    vertices, faces = [], []
    offset = 0
    for part in record(mesh, "mesh")["primitives"]:
        record(part, "primitive")
        if part.get("mode", 4) != 4 or "KHR_draco_mesh_compression" in part.get("extensions", {}):
            raise ValueError("expected uncompressed triangles")
        points = attribute(doc, data, part["attributes"]["POSITION"], True)
        if "indices" in part:
            ids = attribute(doc, data, part["indices"], False).astype(np.int64).ravel()
        else:
            ids = np.arange(len(points), dtype=np.int64)
        if len(ids) % 3 or ids.max() >= len(points):
            raise ValueError("invalid triangle indices")
        vertices.append(points)
        faces.append(ids.reshape(-1, 3) + offset)
        offset += len(points)
    return topology(np.concatenate(vertices), np.concatenate(faces))


def scan(path):
    payload = path.read_bytes()
    doc, data = unpack(payload)
    if not doc.get("meshes"):
        raise ValueError("no meshes")
    totals = Counter()
    findings = []
    for i, mesh in enumerate(doc["meshes"]):
        stats = inspect_mesh(doc, data, mesh)
        totals.update(stats)
        if any(n for k, n in stats.items() if k != "triangles"):
            findings.append({"index": i, "name": mesh.get("name", ""), **stats})
    return {"sha256": hashlib.sha256(payload).hexdigest(), "totals": dict(totals), "findings": findings}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--strict", action="store_true", help="also fail on duplicate or degenerate faces")
    args = parser.parse_args()
    files = {}
    totals = Counter()
    errors = 0
    for path in sorted(args.folder.rglob("*.glb")):
        name = path.relative_to(args.folder).as_posix()
        try:
            files[name] = scan(path)
            totals.update(files[name]["totals"])
        except (OSError, ValueError, KeyError, TypeError, IndexError, OverflowError, struct.error) as exc:
            files[name] = {"error": str(exc)}
            errors += 1
    if not files:
        parser.error("no GLB files found")
    print(json.dumps({"files": files, "totals": dict(totals), "errors": errors}, indent=2))
    return int(errors > 0 or (args.strict and (totals["duplicate"] + totals["degenerate"]) > 0))


if __name__ == "__main__":
    raise SystemExit(main())
