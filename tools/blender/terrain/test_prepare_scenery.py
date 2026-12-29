"""Offline checks for the scenery repacker. No game files required."""
from io import BytesIO
import json
from pathlib import Path
import struct
import tempfile
import unittest

from PIL import Image

from prepare_scenery import prepare, resize_glb


def fixture(pixels=4096, animated=False):
    buf = BytesIO()
    Image.new("L", (pixels, pixels), 91).save(buf, format="PNG")
    data = bytearray()
    views = []
    for payload in [b"geometry", buf.getvalue(), buf.getvalue(), buf.getvalue(), b"more"]:
        views.append(dict(buffer=0, byteOffset=len(data), byteLength=len(payload)))
        data.extend(payload)
        data.extend(b"\0" * (-len(data) % 4))
    # The repacker treats geometry as opaque bytes. Only PNG views should change.
    primitive = {"attributes": {"POSITION": 0, "TEXCOORD_0": 1, "NORMAL": 2}}
    doc = dict(nodes=[dict(mesh=0)], meshes=[dict(primitives=[primitive])],
               buffers=[dict(byteLength=len(data))], bufferViews=views,
               images=[dict(mimeType="image/png", bufferView=i) for i in [1, 2, 3]])
    if animated:
        doc["animations"] = [{}]
    obj = json.dumps(doc).encode()
    obj += b" " * (-len(obj) % 4)
    return (struct.pack("<4sIII4s", b"glTF", 2, 28 + len(obj) + len(data), len(obj), b"JSON")
            + obj + struct.pack("<I4s", len(data), b"BIN\0") + data)


class RepackTest(unittest.TestCase):
    def test_preserves_geometry_and_map_links(self):
        raw = fixture()
        self.assertEqual(resize_glb(raw, 4096), raw)
        packed = resize_glb(raw, 512)
        length = struct.unpack_from("<I", packed, 12)[0]
        doc, data = json.loads(packed[20:20 + length]), packed[28 + length:]
        self.assertEqual(doc["buffers"][0]["byteLength"], len(data))
        self.assertEqual([i["bufferView"] for i in doc["images"]], [1, 2, 3])
        for index, view in enumerate(doc["bufferViews"]):
            start = view["byteOffset"]
            self.assertEqual(start % 4, 0)
            payload = data[start:start + view["byteLength"]]
            if index in [0, 4]:
                self.assertEqual(payload, b"geometry" if index == 0 else b"more")
            else:
                with Image.open(BytesIO(payload)) as image:
                    self.assertEqual(image.size, (512, 512))
                    self.assertEqual(image.getpixel((23, 12)), 91)

    def test_rejects_invalid_bakes(self):
        for raw in [fixture(32), fixture(32, animated=True), fixture(32)[:-1]]:
            with self.assertRaises(ValueError):
                resize_glb(raw, 512)

    def test_provenance_before_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "models").mkdir()
            (root / "models/PIPES_00.glb").write_bytes(fixture(32))
            meta = dict(key="PIPES_00", uv_overlaps=1, sha256="wrong")
            with self.assertRaisesRegex(ValueError, "UV"):
                prepare(root, root, "PIPES_00", meta, 512)
            meta["uv_overlaps"] = 0
            with self.assertRaisesRegex(ValueError, "digest"):
                prepare(root, root, "PIPES_00", meta, 512)
            self.assertFalse((root / "PIPES_00.glb").exists())


if __name__ == "__main__":
    unittest.main()
