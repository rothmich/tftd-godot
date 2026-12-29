"""The two halves of a panel must cover every texel once, in either winding."""
import unittest

import numpy as np

from aaa_forge import N_TEX, _load_pbr_dll


class RasterTest(unittest.TestCase):
    def test_shared_edge_and_real_overlap(self):
        lib = _load_pbr_dll()
        vertices = np.zeros((4, 16), np.float32)
        vertices[:, :2] = [[0, 0], [1, 0], [1, 1], [0, 1]]
        colors = [np.zeros((N_TEX, N_TEX, 3), np.uint8) for _ in range(4)]
        used = np.zeros((N_TEX, N_TEX), np.uint8)
        for order in ([[0, 1, 2], [0, 2, 3]], [[2, 1, 0], [3, 2, 0]]):
            used.fill(0)
            faces = np.asarray(order, np.uint32)
            # The shared diagonal passes through sample centers and a thread band boundary.
            uv = np.ascontiguousarray(vertices[faces, :2] * 16 + 56, np.float32)
            args = [vertices.ctypes.data, faces.ctypes.data, uv.ctypes.data, len(faces),
                    5, 1.0, *(c.ctypes.data for c in colors), used.ctypes.data]
            self.assertEqual(lib.raster_pbr(*args), 0)
            self.assertEqual(np.count_nonzero(used), 16 * 16)
            self.assertTrue(used[56:72, 56:72].all())
            self.assertEqual(lib.raster_pbr(*args), 16 * 16)


if __name__ == "__main__":
    unittest.main()
