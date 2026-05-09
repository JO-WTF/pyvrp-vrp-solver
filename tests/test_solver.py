from __future__ import annotations

import unittest
from pathlib import Path

from pyvrp_vrp_solver import SolveResult, read_problem_data, solve_instance, solve_problem


ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "data" / "_sample_solomon.txt"


class SolverTest(unittest.TestCase):
    def test_solve_problem_returns_structured_result(self) -> None:
        problem = read_problem_data(SAMPLE)
        result = solve_problem(problem, time_limit_s=0.1, seed=0)

        self.assertIsInstance(result, SolveResult)
        self.assertEqual(result.objective, 42)
        self.assertEqual(result.num_routes, 1)

    def test_solve_instance_adds_source_metadata(self) -> None:
        output = solve_instance(SAMPLE, time_limit_s=0.1, seed=0)

        self.assertIsInstance(output, SolveResult)
        self.assertEqual(output.instance, "_sample_solomon.txt")
        self.assertEqual(output.objective, 42)


if __name__ == "__main__":
    unittest.main()
