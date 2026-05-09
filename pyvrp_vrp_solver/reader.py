from __future__ import annotations

from pathlib import Path

import pyvrp
import vrplib
from pyvrp import _pyvrp

from pyvrp_vrp_solver.core import SolveResult, solve_problem
from pyvrp_vrp_solver.modeling import build_solomon_problem_data


def _solomon_to_problem_data(path: Path, *, compute_edge_weights: bool = True) -> _pyvrp.ProblemData:
    inst = vrplib.read_instance(path, instance_format="solomon", compute_edge_weights=compute_edge_weights)
    return build_solomon_problem_data(inst)


def read_problem_data(path: str | Path, *, round_func: str = "none") -> _pyvrp.ProblemData:
    """
    Reads an instance file into pyvrp ProblemData.

    VRPLIB files are handled by pyvrp.read(). Solomon .txt files fall back to
    vrplib and are converted into pyvrp's in-memory model.
    """
    p = Path(path)
    try:
        return pyvrp.read(p, round_func=round_func)
    except Exception:
        if p.suffix.lower() == ".txt":
            return _solomon_to_problem_data(p)
        raise


def solve_instance(
    path: str | Path,
    *,
    time_limit_s: float = 10.0,
    seed: int = 0,
    round_func: str = "none",
    display: bool = False,
) -> SolveResult:
    """Reads and solves one instance file."""
    instance_path = Path(path)
    result = solve_problem(
        read_problem_data(instance_path, round_func=round_func),
        time_limit_s=time_limit_s,
        seed=seed,
        display=display,
    )
    return SolveResult(
        instance=instance_path.name,
        round_func=str(round_func),
        time_limit_s=result.time_limit_s,
        seed=result.seed,
        objective=result.objective,
        num_routes=result.num_routes,
        routes=result.routes,
        distance_cost=result.distance_cost,
        duration_cost=result.duration_cost,
        fixed_vehicle_cost=result.fixed_vehicle_cost,
    )
