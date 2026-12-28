"""Edit the game's skinned TCR1 meshes, retaining the original rig and palette.

See creature_lib.save and src/mesh/creature_model.cpp. Positions are in sculpt
space. Color, material shares, bone IDs and weights stay in their packed form.
"""
import json
import struct
import zlib
from copy import deepcopy
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "project" / "meshes" / "creatures"


def unpack(path):
    raw = path.read_bytes()
    if len(raw) < 12 or raw[:4] != b"TCR1":
        raise ValueError(f"Expected a TCR1 mesh in {path.name}")
    payload = zlib.decompress(raw[8:])
    if len(payload) != int.from_bytes(raw[4:8], "little"):
        raise ValueError(f"Incorrect payload size in {path.name}")
    n = int.from_bytes(payload[:4], "little")
    header = json.loads(payload[4:4 + n])
    data = []
    start = n + 4
    for piece in header["pieces"]:
        nv, nt = piece["nv"], piece["nt"]
        fields = []
        for dtype, width, rows in (
            ("<u2", 3, nv), ("u1", 4, nv), ("u1", 8, nv),
            ("u1", 4, nv), ("u1", 4, nv), ("<u4", 3, nt),
        ):
            if rows <= 0:
                raise ValueError("Empty TCR piece")
            a = np.frombuffer(payload, dtype, width * rows, start).reshape(rows, width).copy()
            fields.append(a)
            start += a.nbytes
        fields[0] = fields[0].astype(float) * (piece["size"] / 65535) + piece["lo"]
        data.append(fields)
    if start != len(payload) or not data:
        raise ValueError(f"Unexpected TCR layout in {path.name}")
    return header, data


def pack(path, header, data):
    """Publish a verified cache copy. Never replace a tracked creature."""
    if SOURCE.resolve() in path.resolve().parents:
        raise ValueError("Choose a destination outside the stock mesh directory")
    if len(data) != len(header["pieces"]):
        raise ValueError("Piece count changed")
    updated = deepcopy(header)
    payload = bytearray()
    for meta, (pos, color, material, bones, weights, tri) in zip(updated["pieces"], data):
        lo, size = pos.min(0), np.ptp(pos, axis=0).max()
        if (not size > 0 or not np.isfinite(pos).all() or tri.max() >= len(pos)
                or tri.min() < 0 or bones.max() >= 10 or not (weights.sum(axis=1) == 255).all()):
            raise ValueError(f"Invalid positions, indices or rig in {path.name}")
        meta.update(lo=lo.tolist(), size=float(size), nv=len(pos), nt=len(tri))
        raw = np.rint((pos - lo) * (65535 / size)).astype("<u2")
        for field in (raw, color, material, bones, weights, tri.astype("<u4")):
            payload.extend(field.tobytes())
    js = json.dumps(updated, separators=(",", ":")).encode()
    body = struct.pack("<I", len(js)) + js + payload
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(b"TCR1" + struct.pack("<I", len(body)) + zlib.compress(body, 4))
    check, pieces = unpack(tmp)
    if check != updated:
        raise ValueError("TCR metadata changed on readback")
    for expected, saved, piece in zip(data, pieces, updated["pieces"]):
        if (not np.allclose(saved[0], expected[0], rtol=0, atol=piece["size"] / 65535)
                or any(not np.array_equal(a, b) for a, b in zip(expected[1:], saved[1:]))):
            raise ValueError(f"TCR readback failed for {path.name}")
    tmp.replace(path)
    return updated
