from __future__ import annotations

import logging
import time
from typing import Any, Dict, List, Optional, Tuple

from ortools.constraint_solver import pywrapcp, routing_enums_pb2

from .graph import RoutingGraph
from .schemas import OrderPriority

logger = logging.getLogger("mediroute.daa.optimizer")

MAX_ROUTE_DISTANCE_METERS = 150_000  # 150 km safety cap for Hubballi-Dharwad local fleet
MAX_WAITING_SLACK_MINS = 240         # Allow vehicles to stage up to 4h ahead of window open
HORIZON_MINUTES = 1440               # 24-hour solver scheduling horizon
WORKLOAD_SPAN_COST = 100             # Encourages balanced shift durations across drivers

PRIORITY_DROP_PENALTY: Dict[OrderPriority, int] = {
    OrderPriority.CRITICAL: 2_000_000,
    OrderPriority.HIGH: 1_000_000,
    OrderPriority.STANDARD: 500_000,
}


class VRPTWSolver:
    """
    Encapsulates OR-Tools CVRPTW model construction, dimension binding, and
    solution extraction for Hubballi-Dharwad pharmacy routes.
    """

    def __init__(
        self,
        routing_graph: RoutingGraph,
        time_limit_seconds: int = 30,
        enable_soft_disjunctions: bool = True,
    ):
        self.graph = routing_graph
        self.time_limit_seconds = time_limit_seconds
        self.enable_soft_disjunctions = enable_soft_disjunctions

    def _register_dimensions(
        self,
        routing: pywrapcp.RoutingModel,
        manager: pywrapcp.RoutingIndexManager,
        data: Dict[str, Any],
    ) -> pywrapcp.RoutingDimension:
        """Attaches travel-time cost, distance, payload capacity, and time-window dimensions."""
        def travel_time_cb(from_idx: int, to_idx: int) -> int:
            return data["time_matrix"][manager.IndexToNode(from_idx)][manager.IndexToNode(to_idx)]

        transit_idx = routing.RegisterTransitCallback(travel_time_cb)
        routing.SetArcCostEvaluatorOfAllVehicles(transit_idx)

        def distance_cb(from_idx: int, to_idx: int) -> int:
            return data["distance_matrix"][manager.IndexToNode(from_idx)][manager.IndexToNode(to_idx)]

        dist_idx = routing.RegisterTransitCallback(distance_cb)
        routing.AddDimension(dist_idx, 0, MAX_ROUTE_DISTANCE_METERS, True, "Distance")

        def demand_cb(from_idx: int) -> int:
            return data["demands"][manager.IndexToNode(from_idx)]

        demand_idx = routing.RegisterUnaryTransitCallback(demand_cb)
        routing.AddDimensionWithVehicleCapacity(demand_idx, 0, data["capacities"], True, "Capacity")

        def time_plus_service_cb(from_idx: int, to_idx: int) -> int:
            u = manager.IndexToNode(from_idx)
            v = manager.IndexToNode(to_idx)
            return data["time_matrix"][u][v] + data["service_times"][u]

        time_idx = routing.RegisterTransitCallback(time_plus_service_cb)
        routing.AddDimension(time_idx, MAX_WAITING_SLACK_MINS, HORIZON_MINUTES, False, "Time")
        time_dim = routing.GetDimensionOrDie("Time")

        for node_idx, (win_start, win_end) in enumerate(data["time_windows"]):
            time_dim.CumulVar(manager.NodeToIndex(node_idx)).SetRange(win_start, win_end)

        # Bound warehouse return timestamp by each driver's statutory shift ceiling.
        max_times = data["max_driver_time_mins"]
        for v_idx in range(data["num_vehicles"]):
            shift_cap = max_times[v_idx] if v_idx < len(max_times) else 480
            time_dim.CumulVar(routing.End(v_idx)).SetRange(0, shift_cap)

        time_dim.SetGlobalSpanCostCoefficient(WORKLOAD_SPAN_COST)
        return time_dim

    def _apply_priority_disjunctions(
        self,
        routing: pywrapcp.RoutingModel,
        manager: pywrapcp.RoutingIndexManager,
    ) -> None:
        """
        Adds high-cost drop penalties on pharmacy nodes so partial schedules can still
        surface unassigned bottlenecks instead of failing silently inside OR-Tools.
        """
        for node_idx in range(1, self.graph.num_nodes):
            orders = self.graph.node_to_orders.get(node_idx, [])
            highest_penalty = max(
                (PRIORITY_DROP_PENALTY.get(o.priority, 500_000) for o in orders),
                default=500_000,
            )
            routing.AddDisjunction([manager.NodeToIndex(node_idx)], highest_penalty)

    def _build_search_parameters(self) -> pywrapcp.RoutingSearchParameters:
        params = pywrapcp.DefaultRoutingSearchParameters()
        params.first_solution_strategy = routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
        params.local_search_metaheuristic = routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
        params.time_limit.seconds = self.time_limit_seconds
        return params

    def _extract_solution(
        self,
        routing: pywrapcp.RoutingModel,
        manager: pywrapcp.RoutingIndexManager,
        solution: pywrapcp.Assignment,
        data: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Reads solved vehicle chains and cumulative metrics from the OR-Tools assignment."""
        time_dim = routing.GetDimensionOrDie("Time")
        cap_dim = routing.GetDimensionOrDie("Capacity")
        dist_dim = routing.GetDimensionOrDie("Distance")

        extracted_routes: List[Dict[str, Any]] = []
        assigned_nodes = set()

        for v_idx in range(data["num_vehicles"]):
            index = routing.Start(v_idx)
            route_nodes: List[Dict[str, Any]] = []

            while not routing.IsEnd(index):
                node_idx = manager.IndexToNode(index)
                route_nodes.append({
                    "node_idx": node_idx,
                    "arrival_minutes": solution.Min(time_dim.CumulVar(index)),
                    "loaded_weight_kg": solution.Value(cap_dim.CumulVar(index)),
                    "cumulative_distance_m": solution.Value(dist_dim.CumulVar(index)),
                    "service_time_mins": data["service_times"][node_idx],
                })
                if node_idx != 0:
                    assigned_nodes.add(node_idx)
                index = solution.Value(routing.NextVar(index))

            end_node = manager.IndexToNode(index)
            route_nodes.append({
                "node_idx": end_node,
                "arrival_minutes": solution.Min(time_dim.CumulVar(index)),
                "loaded_weight_kg": solution.Value(cap_dim.CumulVar(index)),
                "cumulative_distance_m": solution.Value(dist_dim.CumulVar(index)),
                "service_time_mins": 0,
            })

            # Ignore unused fleet units that only contain warehouse start -> warehouse end.
            if len(route_nodes) > 2:
                extracted_routes.append({
                    "vehicle_index": v_idx,
                    "vehicle": data["active_vehicles"][v_idx],
                    "driver": data["active_drivers"][v_idx],
                    "nodes": route_nodes,
                })

        return {
            "routes": extracted_routes,
            "assigned_nodes": list(assigned_nodes),
            "unassigned_nodes": [n for n in range(1, self.graph.num_nodes) if n not in assigned_nodes],
        }

    def solve(self) -> Tuple[Optional[Dict[str, Any]], float, int]:
        """Runs the CVRPTW solver and returns (raw_solution, wall_time_ms, status_code)."""
        start_ts = time.time()
        data = self.graph.to_ortools_data()

        if data["num_vehicles"] == 0:
            logger.error("No active vehicles available for routing.")
            return None, 0.0, 2

        try:
            manager = pywrapcp.RoutingIndexManager(self.graph.num_nodes, data["num_vehicles"], data["warehouse"])
            routing = pywrapcp.RoutingModel(manager)

            self._register_dimensions(routing, manager, data)
            if self.enable_soft_disjunctions:
                self._apply_priority_disjunctions(routing, manager)

            logger.info("Invoking Google OR-Tools CVRPTW solver (Limit: %ss)...", self.time_limit_seconds)
            solution = routing.SolveWithParameters(self._build_search_parameters())
            wall_time_ms = round((time.time() - start_ts) * 1000.0, 2)
            solver_status = routing.status()

            if not solution:
                logger.warning("OR-Tools found no feasible solution. Status code: %s", solver_status)
                return None, wall_time_ms, solver_status

            return self._extract_solution(routing, manager, solution, data), wall_time_ms, solver_status

        except Exception as exc:
            logger.warning("OR-Tools model setup or solve encountered domain conflict: %s", exc)
            return None, round((time.time() - start_ts) * 1000.0, 2), 2
