"""Build a continuous surface detail pass for the three selected TFTD aliens.

Run with Blender's bundled Python. Outputs are review-only cache copies; source
creature meshes remain untouched.
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fauna_sculpt import smooth_sculpt
from tcr_skin import ROOT, SOURCE, pack, unpack

KEYS = ("gillman", "lobster", "tasoths")
LODS = ("near", "far")
OUTPUT = ROOT / "cache" / "fauna-detail"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def face_normals(pos, faces):
    p = pos[faces]
    return np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])


def protect_packed_folds(original, proposed, faces):
    """Dampen sculpt deltas on faces made degenerate/reversed by TCR quantization."""
    base = face_normals(original, faces)
    out = proposed.copy()
    # TCR stores normalized 16-bit positions. Test a round-trip in the proposed
    # piece's own quantization frame, then locally attenuate offending vertices.
    for _ in range(24):
        lo = out.min(axis=0)
        size = max(float(np.ptp(out, axis=0).max()), 1e-9)
        q = np.rint((out - lo) * (65535.0 / size)).astype(np.uint16)
        decoded = q.astype(float) * (size / 65535.0) + lo
        current = face_normals(decoded, faces)
        denom = np.maximum(np.einsum("ij,ij->i", base, base), 1e-20)
        bad = np.einsum("ij,ij->i", base, current) <= 0.2 * denom
        if not bad.any():
            return out
        affected = np.unique(faces[bad])
        out[affected] = original[affected] + (out[affected] - original[affected]) * 0.5
    raise ValueError("Could not preserve a packed face orientation")


def check_metadata(old, new, old_data, new_data):
    if len(old_data) != len(new_data) or old["pieces"] != new["pieces"]:
        # Only per-piece bounds and counts are allowed to change.
        if len(old["pieces"]) != len(new["pieces"]):
            raise AssertionError("Piece count changed")
        allowed = {"lo", "size", "nv", "nt"}
        for a, b in zip(old["pieces"], new["pieces"]):
            if {k: v for k, v in a.items() if k not in allowed} != {k: v for k, v in b.items() if k not in allowed}:
                raise AssertionError("Non-bounds piece metadata changed")
    for field in old:
        if field != "pieces" and old[field] != new[field]:
            raise AssertionError(f"Non-piece rig/header field changed: {field}")
    for a, b in zip(old_data, new_data):
        if any(not np.array_equal(x, y) for x, y in zip(a[1:], b[1:])):
            raise AssertionError("Vertex color, material or rig/index arrays changed")


def build_one(key, lod):
    name = f"{key}_{lod}.bin"
    source = SOURCE / name
    if not source.is_file():
        raise FileNotFoundError(source)
    header, data = unpack(source)
    changed = 0
    max_delta = 0.0
    updated = []
    for pos, color, material, bones, weights, faces in data:
        old = pos.copy()
        new = smooth_sculpt(old.copy(), color, material, key, lod, faces)
        new = protect_packed_folds(old, new, faces)
        delta = np.linalg.norm(new - old, axis=1)
        changed += int(np.count_nonzero(delta > 1e-8))
        max_delta = max(max_delta, float(delta.max(initial=0)))
        updated.append((new, color, material, bones, weights, faces))
    out = OUTPUT / name
    meta = pack(out, header, updated)
    # Validate the packed copy (including color/rig/index data) against stock.
    check, saved = unpack(out)
    check_metadata(header, check, data, saved)
    if sum(len(p[5]) for p in data) != sum(len(p[5]) for p in saved):
        raise AssertionError("Triangle total changed")
    return {
        "source_sha256": digest(source),
        "result_sha256": digest(out),
        "vertices_changed": changed,
        "max_displacement_m": max_delta,
        "triangles": sum(len(p[5]) for p in data),
        "vertices": sum(len(p[0]) for p in data),
        "pieces": [
            {"name": piece.get("name", str(i)), "vertices": len(arr[0]), "triangles": len(arr[5])}
            for i, (piece, arr) in enumerate(zip(meta["pieces"], saved))
        ],
    }


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if args:
        raise SystemExit("fauna_detail.py processes the selected family by default; no options are accepted")
    manifest = {"species": list(KEYS), "lods": list(LODS), "meshes": {}}
    total_changed = total_triangles = 0
    for key in KEYS:
        for lod in LODS:
            result = build_one(key, lod)
            manifest["meshes"][f"{key}_{lod}"] = result
            total_changed += result["vertices_changed"]
            total_triangles += result["triangles"]
            print(f"{key}_{lod}: {result['vertices_changed']} vertices changed; "
                  f"max delta {result['max_displacement_m']:.5f} m; "
                  f"{result['triangles']} triangles; sha {result['result_sha256'][:12]}")
    manifest["triangles_preserved"] = total_triangles
    manifest["vertices_changed"] = total_changed
    (OUTPUT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf8")
    print(f"FAUNA DETAIL {len(KEYS) * len(LODS)} files; {total_triangles} original triangles preserved; "
          f"{total_changed} vertices changed; output {OUTPUT}")


if __name__ == "__main__":
    main()
