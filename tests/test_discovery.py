from __future__ import annotations

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from pyvrp_vrp_solver.discovery import iter_instance_paths, normalise_extensions


class DiscoveryTest(unittest.TestCase):
    def test_normalise_extensions_accepts_csv_and_iterables(self) -> None:
        self.assertEqual(normalise_extensions("vrp,.TXT, sol"), {"vrp", "txt", "sol"})
        self.assertEqual(normalise_extensions([".VRP", "txt"]), {"vrp", "txt"})

    def test_iter_instance_paths_filters_by_extension(self) -> None:
        with TemporaryDirectory() as tmp_dir:
            base = Path(tmp_dir)
            vrp = base / "a.vrp"
            txt = base / "b.TXT"
            ignored = base / "c.sol"
            vrp.write_text("", encoding="utf-8")
            txt.write_text("", encoding="utf-8")
            ignored.write_text("", encoding="utf-8")

            self.assertEqual(iter_instance_paths(base, "*.*", "vrp,txt"), [vrp, txt])


if __name__ == "__main__":
    unittest.main()
