from __future__ import annotations

import unittest
from pathlib import Path

from pyvrp_vrp_solver.reader import read_problem_data


ROOT = Path(__file__).resolve().parents[1]


class ReaderTest(unittest.TestCase):
    def test_reads_sample_solomon_problem(self) -> None:
        problem = read_problem_data(ROOT / "data" / "_sample_solomon.txt")

        self.assertGreater(problem.num_clients, 0)
        self.assertGreater(problem.num_vehicle_types, 0)


if __name__ == "__main__":
    unittest.main()
