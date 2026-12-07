from __future__ import annotations

import logging
from typing import List

from .graph import parse_time_to_minutes
from .schemas import ConstraintCheckResult, ProblemInput

logger = logging.getLogger("mediroute.daa.diagnostics")


class DiagnosticEngine:
    """
    Runs lightweight mathematical feasibility checks independent of OR-Tools so
    managers receive concrete bottlenecks (capacity deficit, unreachable windows,
    or shift overload) rather than an opaque solver failure code.
    """

    def __init__(self, problem_input: ProblemInput):
        self.problem_input = problem_input
        self.base_shift_start = problem_input.warehouse.operating_start or "09:00"

    def _check_capacity_bottlenecks(self, diagnostics: List[str]) -> None:
        avail_vehicles = [v for v in self.problem_input.vehicles if v.is_available]
        if not avail_vehicles:
            diagnostics.append("[ZERO_VEHICLES_AVAILABLE] All fleet vehicles are marked unavailable or under maintenance.")
            return

        total_capacity = sum(v.capacity_kg for v in avail_vehicles)
        total_demand = sum(o.total_weight_kg for o in self.problem_input.orders)
        if total_demand > total_capacity:
            shortfall = total_demand - total_capacity
            diagnostics.append(
                f"[CAPACITY_DEFICIT] Total consignment demand ({total_demand:.1f} kg) exceeds total "
                f"available fleet payload ({total_capacity:.1f} kg) by {shortfall:.1f} kg. Additional vehicles required."
            )

        largest_cap = max(v.capacity_kg for v in avail_vehicles)
        for order in self.problem_input.orders:
            if order.total_weight_kg > largest_cap:
                diagnostics.append(
                    f"[ORDER_OVERSIZE] Order '{order.id}' demand ({order.total_weight_kg:.1f} kg) exceeds the "
                    f"maximum capacity of any active fleet unit ({largest_cap:.1f} kg)."
                )

    def _check_time_window_reachability(self, diagnostics: List[str]) -> None:
        time_matrix = self.problem_input.road_time_matrix_mins
        if not time_matrix:
            return

        for idx, pharm in enumerate(self.problem_input.pharmacies, start=1):
            if idx >= len(time_matrix):
                continue
            direct_travel_mins = time_matrix[0][idx]
            win_end_mins = parse_time_to_minutes(pharm.delivery_window_end, self.base_shift_start)
            if direct_travel_mins > win_end_mins:
                diagnostics.append(
                    f"[WINDOW_UNREACHABLE] Pharmacy '{pharm.name}' window closes at {pharm.delivery_window_end} "
                    f"({win_end_mins} mins from shift start), but direct travel from Central Warehouse requires "
                    f"{direct_travel_mins:.1f} mins. Arrival before closure is physically impossible."
                )

    def _check_driver_shift_capacity(self, diagnostics: List[str]) -> None:
        avail_drivers = [d for d in self.problem_input.drivers if d.is_available]
        if not avail_drivers:
            diagnostics.append("[ZERO_DRIVERS_AVAILABLE] No drivers are currently active or on duty. Cannot dispatch any routes.")
            return

        time_matrix = self.problem_input.road_time_matrix_mins
        max_driver_hours = max(d.max_working_hours for d in avail_drivers)
        total_service_time = sum(p.service_time_mins for p in self.problem_input.pharmacies)
        min_road_time = sum(time_matrix[0][i] for i in range(1, len(time_matrix))) if time_matrix else 0

        if (total_service_time + min_road_time) > (len(avail_drivers) * max_driver_hours * 60):
            diagnostics.append(
                f"[WORKLOAD_BOTTLENECK] Required delivery service times ({total_service_time} mins) and transit "
                f"times place excessive pressure on available driver shifts ({max_driver_hours}h max per driver)."
            )

    def analyze_bottlenecks(
        self,
        unassigned_order_ids: List[str],
        constraint_results: List[ConstraintCheckResult],
    ) -> List[str]:
        """Collects operational bottleneck explanations across fleet, windows, and orders."""
        diagnostics: List[str] = []

        self._check_capacity_bottlenecks(diagnostics)
        self._check_time_window_reachability(diagnostics)
        self._check_driver_shift_capacity(diagnostics)

        if unassigned_order_ids:
            unassigned_orders = [o for o in self.problem_input.orders if o.id in unassigned_order_ids]
            unassigned_weight = sum(o.total_weight_kg for o in unassigned_orders)
            diagnostics.append(
                f"[UNASSIGNED_ORDERS_POOL] {len(unassigned_order_ids)} order(s) totaling {unassigned_weight:.1f} kg "
                f"could not be assigned to any route without violating payload or time window constraints."
            )

        for check in constraint_results:
            if check.status == "FAIL":
                diagnostics.append(f"[CONSTRAINT_FAIL: {check.rule.value}] {check.message} Details: {check.diagnostic_metric}")

        if not diagnostics:
            diagnostics.append("[OPTIMAL_CONVERGENCE] All operational constraints successfully satisfied. No bottlenecks detected.")

        return diagnostics
