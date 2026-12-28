"""Run with python tests/audit_meshes.py. All fixtures are generated in memory."""

import hashlib
import json
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "blender"))
import audit_meshes as audit


def fixture(indices=(0, 1, 2), *, stride=16, count=3, use_indices=True, meshes=None):
    raw = b"".join(struct.pack("<fffI", *v, 0) for v in [(0, 0, 0), (1, 0, 0), (0, 1, 0)])
    ids = struct.pack("<" + "H" * len(indices), *indices)
    part = {"attributes": {"POSITION": 0}}
    if use_indices:
        part["indices"] = 1
    doc = {
        "asset": {"version": "2.0"},
        "buffers": [{"byteLength": len(raw) + len(ids)}],
        "bufferViews": [
            {"buffer": 0, "byteLength": len(raw), "byteStride": stride},
            {"buffer": 0, "byteOffset": len(raw), "byteLength": len(ids)},
        ],
        "accessors": [
            {"bufferView": 0, "type": "VEC3", "componentType": 5126, "count": count},
            {"bufferView": 1, "type": "SCALAR", "componentType": 5123, "count": len(indices)},
        ],
        "meshes": [{"primitives": [part]}] if meshes is None else meshes,
    }
    meta = json.dumps(doc).encode()
    meta += b" " * (-len(meta) % 4)
    body = raw + ids + bytes(-len(ids) % 4)
    return (struct.pack("<4sIII4s", b"glTF", 2, 28 + len(meta) + len(body), len(meta), b"JSON")
            + meta + struct.pack("<I4s", len(body), b"BIN\0") + body)


class ModelAudit(unittest.TestCase):
    def scan(self, data):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "sample.glb"
            path.write_bytes(data)
            report = audit.scan(path)
            self.assertEqual(path.read_bytes(), data)
            self.assertEqual(report["sha256"], hashlib.sha256(data).hexdigest())
            return report["totals"]

    def test_interleaved_and_unindexed(self):
        self.assertEqual(self.scan(fixture()), self.scan(fixture(use_indices=False)))
        self.assertEqual(self.scan(fixture())["open_edges"], 3)

    def test_exact_weld_across_materials_only_inside_one_mesh(self):
        doc, raw = audit.unpack(fixture())
        mesh = doc["meshes"][0]
        mesh["primitives"].append(mesh["primitives"][0])
        result = audit.inspect_mesh(doc, raw, mesh)
        self.assertEqual(result["duplicate"], 1)
        self.assertEqual(result["same_direction"], 3)
        self.assertEqual(result["open_edges"], 0)

    def test_reversed_duplicate_and_collapsed_face(self):
        result = self.scan(fixture((0, 1, 2, 2, 1, 0, 1, 1, 2)))
        self.assertEqual(result["duplicate"], 1)
        self.assertEqual(result["degenerate"], 1)
        self.assertEqual(result["same_direction"], 0)

    def test_nonmanifold_edges_are_reported(self):
        result = self.scan(fixture((0, 1, 2) * 3))
        self.assertEqual(result["shared_by_three_or_more"], 3)
        self.assertEqual(result["duplicate"], 2)

    def test_all_flat(self):
        result = self.scan(fixture((1, 1, 1)))
        self.assertEqual(result["degenerate"], 1)
        self.assertEqual(result["open_edges"], 0)

    def test_reject_invalid_data(self):
        for bad in [fixture()[:-1], fixture(count=4), fixture(stride=4),
                    fixture((0, 2, 3)), fixture((0, 1))]:
            with self.subTest(length=len(bad)), self.assertRaises(ValueError):
                self.scan(bad)

    def test_coincident_meshes_stay_independent(self):
        mesh = {"primitives": [{"attributes": {"POSITION": 0}, "indices": 1}]}
        result = self.scan(fixture(meshes=[mesh, mesh]))
        self.assertEqual(result["open_edges"], 6)
        self.assertEqual(result["duplicate"], 0)

    def cli(self, files, *args):
        with tempfile.TemporaryDirectory() as folder:
            for name, data in files.items():
                (Path(folder) / name).write_bytes(data)
            result = subprocess.run([sys.executable, audit.__file__, folder, *args],
                                    capture_output=True, text=True, timeout=30)
            self.assertTrue(result.stdout, result.stderr)
            return result.returncode, json.loads(result.stdout)

    def test_bad_mesh_does_not_hide_other_results(self):
        code, report = self.cli({"broken.glb": fixture(meshes=[{"primitives": [None]}]),
                                 "valid.glb": fixture()})
        self.assertEqual(code, 1)
        self.assertEqual(report["errors"], 1)
        self.assertIn("error", report["files"]["broken.glb"])
        self.assertEqual(report["files"]["valid.glb"]["totals"]["triangles"], 1)

    def test_strict_exit_status(self):
        files = {"dup.glb": fixture((0, 1, 2, 0, 1, 2))}
        self.assertEqual(self.cli(files)[0], 0)
        self.assertEqual(self.cli(files, "--strict")[0], 1)
        self.assertEqual(self.cli({"sheet.glb": fixture()}, "--strict")[0], 0)


if __name__ == "__main__":
    unittest.main()
