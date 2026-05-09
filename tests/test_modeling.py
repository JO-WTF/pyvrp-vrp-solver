from __future__ import annotations

import unittest
from pathlib import Path

import vrplib

from pyvrp_vrp_solver.modeling import build_solomon_problem_data


ROOT = Path(__file__).resolve().parents[1]


class ModelingTest(unittest.TestCase):
    def test_builds_solomon_problem_data(self) -> None:
        instance = vrplib.read_instance(
            ROOT / "data" / "_sample_solomon.txt",
            instance_format="solomon",
            compute_edge_weights=True,
        )

        problem = build_solomon_problem_data(instance)

        self.assertGreater(problem.num_clients, 0)
        self.assertEqual(problem.num_depots, 1)
        self.assertGreater(problem.num_vehicle_types, 0)


if __name__ == "__main__":
    unittest.main()
