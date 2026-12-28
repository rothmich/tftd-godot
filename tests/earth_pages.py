"""Offline regression fixtures for the planetary page builder. No Earth downloads."""

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools/fidelity"))
import earth_planet as planet
import numpy as np


class PlanetPages(unittest.TestCase):
    def test_verify_never_replaces_a_page_when_manifest_is_invalid(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            tile = root / "0000.rh.zst"
            for invalid in [{}, {"pages": [None]}, {"pages": [{}]}, {"pages": []}]:
                with self.subTest(manifest=invalid):
                    tile.write_bytes(b"keep")
                    (root / "world.json").write_text(
                        json.dumps(invalid), encoding="utf8"
                    )
                    with (
                        patch.multiple(
                            planet,
                            OUT=root,
                            STAGE=root,
                            TOTAL=1,
                            stage=lambda *args: {},
                            padded=lambda i: None,
                            mips=lambda src: b"new",
                        ),
                        patch.object(sys, "argv", ["earth_planet.py", "--verify"]),
                        self.assertRaises(ValueError),
                    ):
                        planet.main()
                    self.assertEqual(tile.read_bytes(), b"keep")

    def test_page_round_trip_and_changed_source(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            samples = np.arange(16, dtype="<f2").reshape(4, 4)
            with patch.multiple(
                planet, OUT=root, LEVELS=[4, 2, 1], BYTES=42, padded=lambda i: samples
            ):
                info = planet.page(0, verify=False)
                original = (root / info["file"]).read_bytes()
                self.assertEqual(planet.page(0, verify=True, check=info), info)
                samples[0, 0] += 1
                with self.assertRaisesRegex(ValueError, "differs"):
                    planet.page(0, verify=True, check=info)
                self.assertEqual((root / info["file"]).read_bytes(), original)

    def test_guard_bands_wrap_at_date_line_and_stop_at_poles(self):
        # Four by four source grids, split in both directions into tiny two by two pages.
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            reference = np.arange(8 * 96, dtype="<f2").reshape(8, 96)
            for i in range(48):
                y, x = divmod(i, 24)
                reference[4 * y : 4 * y + 4, 4 * x : 4 * x + 4].tofile(
                    root / f"{i:03}.rh"
                )
            with patch.multiple(
                planet, STAGE=root, DIM=4, SIZE=4, CORE=2, BORDER=1, ROWS=4
            ):
                for i in [0, 47, 48, 71, 144, 191]:
                    y, x = divmod(i, 48)
                    rows = np.clip(np.arange(-1, 3) + 2 * y, 0, 7)
                    cols = (np.arange(-1, 3) + 2 * x) % 96
                    np.testing.assert_array_equal(
                        planet.padded(i), reference[np.ix_(rows, cols)]
                    )

    def test_mip_order_and_lengths(self):
        with patch.multiple(planet, LEVELS=[4, 2, 1], BYTES=42):
            stream = planet.mips(np.arange(16, dtype="<f2").reshape(4, 4))
            np.testing.assert_array_equal(
                np.frombuffer(stream, dtype="<f2"),
                [*range(16), 2.5, 4.5, 10.5, 12.5, 7.5],
            )


if __name__ == "__main__":
    unittest.main()
