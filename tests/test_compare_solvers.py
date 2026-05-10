from __future__ import annotations

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from compare_solvers import (
    RunResult,
    _completed_keys,
    _extract_objective,
    _load_rows,
    _record,
)


class CompareSolversTest(unittest.TestCase):
    def test_extracts_vrp_cli_cost_line(self) -> None:
        output = """
Route 20: 101 144 119 166 35 126 71 9 1 99 53
Cost 2704.57%
"""

        self.assertEqual(_extract_objective(output), "2704.57")

    def test_extracts_local_runner_objective_line(self) -> None:
        self.assertEqual(
            _extract_objective("C1_2_1.TXT: objective=2690 routes=20"),
            "2690",
        )

    def test_record_upserts_existing_solver_row(self) -> None:
        with TemporaryDirectory() as tmp_dir:
            csv_path = Path(tmp_dir) / "comparison.csv"
            rows = {}
            instance_path = Path("data/C1_2_1.TXT")

            _record(
                csv_path,
                rows,
                instance_path,
                "pyvrp",
                RunResult("100", "error", 1.0, ["cmd"], "failed"),
                100.0,
            )
            _record(
                csv_path,
                rows,
                instance_path,
                "pyvrp",
                RunResult("90", "ok", 2.0, ["cmd"], ""),
                100.0,
            )

            loaded = _load_rows(csv_path)

        self.assertEqual(len(loaded), 1)
        row = next(iter(loaded.values()))
        self.assertEqual(row["objective"], "90")
        self.assertEqual(row["status"], "ok")

    def test_load_rows_collapses_historical_duplicate_keys(self) -> None:
        with TemporaryDirectory() as tmp_dir:
            csv_path = Path(tmp_dir) / "comparison.csv"
            csv_path.write_text(
                "instance,path,solver,time_limit_s,objective,status,elapsed_s,command,error,completed_at\n"
                "a,data/a.TXT,pyvrp,100,100,error,1,cmd,failed,old\n"
                "a,data/a.TXT,pyvrp,100,90,ok,2,cmd,,new\n",
                encoding="utf-8",
            )

            loaded = _load_rows(csv_path)

        self.assertEqual(len(loaded), 1)
        self.assertEqual(loaded[("a", "pyvrp", "100")]["objective"], "90")

    def test_completed_keys_only_include_successful_rows(self) -> None:
        rows = {
            ("a", "pyvrp", "100"): {"instance": "a", "solver": "pyvrp", "time_limit_s": "100", "status": "ok"},
            ("a", "vrp-cli", "100"): {
                "instance": "a",
                "solver": "vrp-cli",
                "time_limit_s": "100",
                "status": "error",
            },
        }

        self.assertEqual(_completed_keys(rows), {("a", "pyvrp", "100")})


if __name__ == "__main__":
    unittest.main()
