from __future__ import annotations

from typing import Any, Mapping

import numpy as np
from pyvrp import _pyvrp


def build_solomon_problem_data(instance: Mapping[str, Any]) -> _pyvrp.ProblemData:
    """
    Builds pyvrp ProblemData from a Solomon VRPTW instance.

    This is the domain modeling layer: depot, clients, vehicle types, cost
    coefficients, and distance/duration matrices are assembled here.
    """
    node_coord = np.asarray(instance["node_coord"])
    demand = np.asarray(instance["demand"])
    time_window = np.asarray(instance["time_window"])
    service_time = np.asarray(instance["service_time"])

    vehicles = int(instance["vehicles"])
    capacity = int(instance["capacity"])

    # Solomon edge weights are Euclidean floats; pyvrp expects integer matrices.
    edge_weight = np.asarray(instance["edge_weight"])
    dist = np.rint(edge_weight).astype(np.int64)
    dur = dist.copy()

    depot = _pyvrp.Depot(
        float(node_coord[0, 0]),
        float(node_coord[0, 1]),
        tw_early=int(time_window[0, 0]),
        tw_late=int(time_window[0, 1]),
        service_duration=int(service_time[0]),
        name="depot",
    )

    clients: list[_pyvrp.Client] = []
    for idx in range(1, node_coord.shape[0]):
        clients.append(
            _pyvrp.Client(
                float(node_coord[idx, 0]),
                float(node_coord[idx, 1]),
                delivery=[int(demand[idx])],
                service_duration=int(service_time[idx]),
                tw_early=int(time_window[idx, 0]),
                tw_late=int(time_window[idx, 1]),
                name=str(idx),
            )
        )

    vehicle_types = [
        _pyvrp.VehicleType(
            num_available=vehicles,
            capacity=[capacity],
            start_depot=0,
            end_depot=0,
            tw_early=int(time_window[0, 0]),
            tw_late=int(time_window[0, 1]),
            unit_distance_cost=1,
            unit_duration_cost=0,
            fixed_cost=0,
            name="vehicle",
        )
    ]

    return _pyvrp.ProblemData(
        clients=clients,
        depots=[depot],
        vehicle_types=vehicle_types,
        distance_matrices=[dist],
        duration_matrices=[dur],
    )
