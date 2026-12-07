from __future__ import annotations

from datetime import datetime, timezone
import logging
from typing import List, Optional

from .constraints import ConstraintValidator
from .diagnostics import DiagnosticEngine
from .distance_matrix import DistanceMatrixProvider
from .graph import RoutingGraph
from .optimizer import VRPTWSolver
from .schemas import (
    ConstraintCheckResult,
    ConstraintRule,
    ProblemInput,
    SchedulingStatus,
    SolutionOutput,
)
from .timetable import TimetableGenerator

logger = logging.getLogger("mediroute.daa.route_generator")


def _build_infeasible_output(
    problem_input: ProblemInput,
    timestamp: str,
    constraint_checks: List[ConstraintCheckResult],
    wall_time_ms: float = 0.0,
) -> SolutionOutput:
    """Shared failure response that flags `preserves_previous_schedule=True` for safety locks."""
    order_ids = [o.id for o in problem_input.orders]
    reasons = DiagnosticEngine(problem_input).analyze_bottlenecks(
        unassigned_order_ids=order_ids,
        constraint_results=constraint_checks,
    )
    return SolutionOutput(
        status=SchedulingStatus.INFEASIBLE,
        routes=[],
        assigned_orders=[],
        unassigned_orders=order_ids,
        constraint_checks=constraint_checks,
        diagnostics=reasons,
        total_fleet_distance_km=0.0,
        total_fleet_time_mins=0.0,
        solver_wall_time_ms=wall_time_ms,
        preserves_previous_schedule=True,
        timestamp=timestamp,
    )


def _ensure_road_matrices(problem_input: ProblemInput) -> None:
    """Populates distance and time matrices on demand when callers omit precomputed matrices."""
    if problem_input.road_distance_matrix_km and problem_input.road_time_matrix_mins:
        return

    provider = DistanceMatrixProvider()
    coords = [problem_input.warehouse.coordinates] + [p.coordinates for p in problem_input.pharmacies]
    dist_matrix, time_matrix = provider.get_matrices(coords, use_osrm=False)
    problem_input.road_distance_matrix_km = dist_matrix
    problem_input.road_time_matrix_mins = time_matrix


def solve_delivery_schedule(problem_input: ProblemInput) -> SolutionOutput:
    """
    Computes an optimal, 10-constraint-verified delivery schedule via Google OR-Tools CVRPTW.
    Never marks an infeasible or partial schedule as FEASIBLE; sets `preserves_previous_schedule`
    whenever hard constraints or resource shortages block a full dispatch.
    """
    iso_now = datetime.now(timezone.utc).isoformat()

    if not problem_input.orders:
        return SolutionOutput(
            status=SchedulingStatus.FEASIBLE,
            routes=[],
            assigned_orders=[],
            unassigned_orders=[],
            constraint_checks=[],
            diagnostics=["[EMPTY_ORDERS_POOL] No orders provided for scheduling."],
            total_fleet_distance_km=0.0,
            total_fleet_time_mins=0.0,
            solver_wall_time_ms=0.0,
            preserves_previous_schedule=False,
            timestamp=iso_now,
        )

    avail_vehicles = [v for v in problem_input.vehicles if v.is_available]
    avail_drivers = [d for d in problem_input.drivers if d.is_available]
    if not avail_vehicles or not avail_drivers:
        missing_rule = ConstraintRule.VEHICLE_AVAILABILITY if not avail_vehicles else ConstraintRule.DRIVER_AVAILABILITY
        return _build_infeasible_output(
            problem_input,
            iso_now,
            constraint_checks=[
                ConstraintCheckResult(
                    rule=missing_rule,
                    status="FAIL",
                    message="Zero operational fleet units or drivers available.",
                    diagnostic_metric=f"Vehicles: {len(avail_vehicles)}, Drivers: {len(avail_drivers)}",
                )
            ],
        )

    _ensure_road_matrices(problem_input)

    graph = RoutingGraph(
        warehouse=problem_input.warehouse,
        pharmacies=problem_input.pharmacies,
        orders=problem_input.orders,
        vehicles=problem_input.vehicles,
        drivers=problem_input.drivers,
        distance_matrix_km=problem_input.road_distance_matrix_km,
        time_matrix_mins=problem_input.road_time_matrix_mins,
        base_shift_start=problem_input.warehouse.operating_start or "09:00",
        default_service_time_mins=problem_input.default_service_time_mins,
    )

    solver = VRPTWSolver(
        routing_graph=graph,
        time_limit_seconds=problem_input.time_limit_seconds,
        enable_soft_disjunctions=True,
    )
    raw_solution, wall_time_ms, solver_status = solver.solve()

    if not raw_solution:
        return _build_infeasible_output(
            problem_input,
            iso_now,
            wall_time_ms=wall_time_ms,
            constraint_checks=[
                ConstraintCheckResult(
                    rule=ConstraintRule.ROUTE_FEASIBILITY,
                    status="FAIL",
                    message=f"OR-Tools solver could not find a feasible schedule (Status Code: {solver_status}).",
                    diagnostic_metric="Conflict detected in capacity, time windows, or driver hours",
                )
            ],
        )

    route_solutions = TimetableGenerator(problem_input, graph).build_routes_and_timetables(raw_solution)

    assigned_set = {oid for r in route_solutions for s in r.stops for oid in s.order_ids}
    all_order_ids = [o.id for o in problem_input.orders]
    assigned_orders = [oid for oid in all_order_ids if oid in assigned_set]
    unassigned_orders = [oid for oid in all_order_ids if oid not in assigned_set]

    constraint_results = ConstraintValidator(
        problem_input=problem_input,
        routes=route_solutions,
        assigned_orders=assigned_orders,
        unassigned_orders=unassigned_orders,
    ).validate_all()

    diagnostic_messages = DiagnosticEngine(problem_input).analyze_bottlenecks(
        unassigned_order_ids=unassigned_orders,
        constraint_results=constraint_results,
    )

    has_failure = any(c.status == "FAIL" for c in constraint_results) or bool(unassigned_orders)
    return SolutionOutput(
        status=SchedulingStatus.INFEASIBLE if has_failure else SchedulingStatus.FEASIBLE,
        routes=route_solutions,
        assigned_orders=assigned_orders,
        unassigned_orders=unassigned_orders,
        constraint_checks=constraint_results,
        diagnostics=diagnostic_messages,
        total_fleet_distance_km=round(sum(r.total_distance_km for r in route_solutions), 1),
        total_fleet_time_mins=round(sum(r.total_travel_time_mins for r in route_solutions), 1),
        solver_wall_time_ms=wall_time_ms,
        preserves_previous_schedule=has_failure,
        timestamp=iso_now,
    )
