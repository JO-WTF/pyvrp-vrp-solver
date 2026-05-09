from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pyvrp
from pyvrp import _pyvrp
from pyvrp.stop import MaxRuntime

Number = float | int


@dataclass(frozen=True)
class SolveResult:
    """Structured result of solving a problem."""

    time_limit_s: float
    seed: int
    instance: str | None
    round_func: str | None
    objective: Number
    num_routes: int
    routes: list[list[int]]
    distance_cost: Number
    duration_cost: Number
    fixed_vehicle_cost: Number


def _to_number(value: Any) -> float | int:
    try:
        return value.item()  # type: ignore[attr-defined]
    except Exception:
        return value


def _result_cost(result: pyvrp.Result) -> float | int:
    cost = result.cost() if callable(getattr(result, "cost", None)) else result.cost
    return _to_number(cost)


def solve_problem(
    problem: _pyvrp.ProblemData,
    *,
    time_limit_s: float = 10.0,
    seed: int = 0,
    display: bool = False,
) -> SolveResult:
    """
    Solves an in-memory pyvrp problem.

    This is the core solver API. It intentionally does not know about files,
    glob patterns, extensions, output directories, or VRPLIB parsing options.
    """
    result = pyvrp.solve(
        problem,
        stop=MaxRuntime(float(time_limit_s)),
        seed=int(seed),
        display=bool(display),
    )
    solution = result.best
    best_cost = _result_cost(result)

    return SolveResult(
        time_limit_s=float(time_limit_s),
        seed=int(seed),
        instance=None,
        round_func=None,
        objective=best_cost,
        num_routes=int(solution.num_routes()),
        routes=[[int(visit) for visit in route.visits()] for route in solution.routes()],
        distance_cost=_to_number(solution.distance_cost()),
        duration_cost=_to_number(solution.duration_cost()),
        fixed_vehicle_cost=_to_number(solution.fixed_vehicle_cost()),
    )
