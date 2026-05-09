from __future__ import annotations

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from pyvrp_vrp_solver.discovery import list_instance_paths, resolve_instance_path


class LocalRunTest(unittest.TestCase):
    def test_resolves_name_without_extension_inside_data_dir(self) -> None:
        with TemporaryDirectory() as tmp_dir:
            instance = Path(tmp_dir) / "C1_2_1.TXT"
            instance.write_text("", encoding="utf-8")

            self.assertEqual(resolve_instance_path("C1_2_1", tmp_dir), instance)

    def test_resolves_explicit_file_path(self) -> None:
        with TemporaryDirectory() as tmp_dir:
            instance = Path(tmp_dir) / "sample.vrp"
            instance.write_text("", encoding="utf-8")

            self.assertEqual(resolve_instance_path(str(instance), "data"), instance)

    def test_rejects_ambiguous_name_without_extension(self) -> None:
        with TemporaryDirectory() as tmp_dir:
            Path(tmp_dir, "sample.vrp").write_text("", encoding="utf-8")
            Path(tmp_dir, "sample.TXT").write_text("", encoding="utf-8")

            with self.assertRaises(ValueError):
                resolve_instance_path("sample", tmp_dir)

    def test_lists_runnable_instances(self) -> None:
        with TemporaryDirectory() as tmp_dir:
            base = Path(tmp_dir)
            vrp = base / "a.vrp"
            txt = base / "b.TXT"
            ignored = base / "c.sol"
            vrp.write_text("", encoding="utf-8")
            txt.write_text("", encoding="utf-8")
            ignored.write_text("", encoding="utf-8")

            self.assertEqual(list_instance_paths(base), [vrp, txt])


if __name__ == "__main__":
    unittest.main()
