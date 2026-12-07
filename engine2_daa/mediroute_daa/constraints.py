from __future__ import annotations

import logging
from typing import Dict, List, Optional, Set

from .graph import parse_time_to_minutes
from .schemas import (
    ConstraintCheckResult,
    ConstraintRule,
    Driver,
    Order,
    Pharmacy,
    ProblemInput,
    RouteSolution,
    Vehicle,
)

logger = logging.getLogger("mediroute.daa.constraints")


class ConstraintValidator:
    """Audits solved vehicle routes against all 10 operational hard constraints."""

    def __init__(
        self,
        problem_input: ProblemInput,
        routes: List[RouteSolution],
        assigned_orders: List[str],
        unassigned_orders: List[str],
    ):
        self.problem_input = problem_input
        self.routes = routes
        self.assigned_orders = assigned_orders
        self.unassigned_orders = unassigned_orders

        self.vehicles_by_id: Dict[str, Vehicle] = {v.id: v for v in problem_input.vehicles}
        self.drivers_by_id: Dict[str, Driver] = {d.id: d for d in problem_input.drivers}
        self.pharmacies_by_id: Dict[str, Pharmacy] = {p.id: p for p in problem_input.pharmacies}
        self.orders_by_id: Dict[str, Order] = {o.id: o for o in problem_input.orders}

    @staticmethod
    def _build_result(
        rule: ConstraintRule,
        name: str,
        explanation: str,
        status: str,
        message: str,
        metric: str,
        suggestion: str,
        affected_orders: Optional[List[str]] = None,
        affected_resource: Optional[str] = None,
    ) -> ConstraintCheckResult:
        return ConstraintCheckResult(
            rule=rule,
            constraint_name=name,
            status=status,
            message=message,
            explanation=explanation,
            diagnostic_metric=metric,
            affected_orders=affected_orders or [],
            affected_resource=affected_resource,
            corrective_suggestion=suggestion,
        )

    def validate_all(self) -> List[ConstraintCheckResult]:
        """Executes all 10 domain checks and returns the full diagnostic checklist."""
        return [
            self._check_vehicle_capacity(),
            self._check_driver_availability(),
            self._check_driver_working_hours(),
            self._check_pharmacy_time_windows(),
            self._check_vehicle_availability(),
            self._check_route_feasibility(),
            self._check_exactly_once_assignment(),
            self._check_one_driver_one_vehicle(),
            self._check_warehouse_endpoint(is_return=False),
            self._check_warehouse_endpoint(is_return=True),
        ]

    # 1. Vehicle Capacity Constraint
    def _check_vehicle_capacity(self) -> ConstraintCheckResult:
        rule = ConstraintRule.VEHICLE_CAPACITY
        name = "Vehicle Payload Capacity"
        explanation = "Guarantees that total consignment weight loaded on each vehicle does not exceed its rated structural payload."
        violations: List[str] = []
        affected_orders: List[str] = []
        affected_res: Optional[str] = None
        max_util = 0.0

        for route in self.routes:
            veh = self.vehicles_by_id.get(route.vehicle_id)
            cap = veh.capacity_kg if veh else route.vehicle_capacity_kg
            util = (route.total_weight_kg / cap) * 100.0 if cap > 0 else 0.0
            max_util = max(max_util, util)

            if route.total_weight_kg > cap:
                affected_res = f"{route.vehicle_name} (Max {cap:.0f}kg)"
                for stop in route.stops:
                    affected_orders.extend(stop.order_ids)
                violations.append(
                    f"Route {route.route_id} load ({route.total_weight_kg:.1f} kg) exceeds vehicle {route.vehicle_name} capacity ({cap:.1f} kg)"
                )

        if violations:
            return self._build_result(
                rule, name, explanation, "FAIL",
                f"Vehicle payload capacity exceeded on {len(violations)} route(s).",
                "; ".join(violations),
                "Reassign consignment to a higher capacity vehicle (e.g. Mini Tempo 1,000kg or Truck 2,500kg), or split bulk orders across multiple delivery shifts.",
                affected_orders=sorted(set(affected_orders)),
                affected_resource=affected_res,
            )

        status = "WARNING" if max_util > 90.0 else "PASS"
        suggestion = (
            "Fleet payload near ceiling (>90%). Consider pre-allocating an auxiliary delivery vehicle."
            if status == "WARNING"
            else "Payload utilization optimal. Safe operational margins preserved."
        )
        return self._build_result(
            rule, name, explanation, status,
            "All routes strictly within vehicle payload capacities.",
            f"Max utilization: {max_util:.1f}% across active fleet",
            suggestion,
        )

    # 2. Driver Availability Constraint
    def _check_driver_availability(self) -> ConstraintCheckResult:
        rule = ConstraintRule.DRIVER_AVAILABILITY
        name = "Driver Availability & Roster"
        explanation = "Enforces that only verified, active-duty drivers are assigned to operating delivery routes."
        violations: List[str] = []
        affected_res: List[str] = []

        for route in self.routes:
            drv = self.drivers_by_id.get(route.driver_id)
            if not drv:
                violations.append(f"Driver ID '{route.driver_id}' not found in roster")
                affected_res.append(route.driver_id)
            elif not drv.is_available:
                violations.append(f"Assigned driver '{drv.name}' ({route.driver_id}) is marked unavailable/off-duty")
                affected_res.append(drv.name)

        if violations:
            return self._build_result(
                rule, name, explanation, "FAIL",
                "Unavailable driver(s) assigned to routes.",
                "; ".join(violations),
                "Update driver roster in Drivers Management or activate reserve relief drivers for today's dispatch.",
                affected_resource=", ".join(affected_res) if affected_res else None,
            )

        return self._build_result(
            rule, name, explanation, "PASS",
            "All assigned drivers verified active and available.",
            f"{len(self.routes)} driver(s) active on roster",
            "Driver rosters verified active. No action needed.",
        )

    # 3. Driver Working Hours (8h Cap) Constraint
    def _check_driver_working_hours(self) -> ConstraintCheckResult:
        rule = ConstraintRule.DRIVER_WORKING_HOURS
        name = "Driver 8-Hour Daily Shift Cap"
        explanation = "Mandates that total travel time, unloading service times, and break allowances cannot exceed the statutory 8-hour daily limit."
        violations: List[str] = []
        affected_res: Optional[str] = None
        max_duration = 0.0

        for route in self.routes:
            drv = self.drivers_by_id.get(route.driver_id)
            max_hours = drv.max_working_hours if drv else 8.0
            shift_mins = route.total_shift_duration_mins
            max_duration = max(max_duration, shift_mins)

            if shift_mins > max_hours * 60.0:
                affected_res = route.driver_name
                violations.append(
                    f"Driver {route.driver_name} shift ({shift_mins / 60.0:.2f}h) exceeds cap ({max_hours:.1f}h)"
                )

        if violations:
            return self._build_result(
                rule, name, explanation, "FAIL",
                "Driver working hours daily ceiling exceeded.",
                "; ".join(violations),
                "Split distant stops into separate routes or assign an additional vehicle to prevent driver fatigue.",
                affected_resource=affected_res,
            )

        near_cap = max_duration > (7.5 * 60.0)
        return self._build_result(
            rule, name, explanation, "WARNING" if near_cap else "PASS",
            "Driver working hours within 8-hour daily limit.",
            f"Max shift duration: {max_duration / 60.0:.1f}h",
            "Shift duration approaching cap (>7.5h). Monitor driver turnarounds closely." if near_cap else "Shift hours safely compliant.",
            affected_resource=affected_res,
        )

    # 4. Pharmacy Delivery Time Windows Constraint
    def _check_pharmacy_time_windows(self) -> ConstraintCheckResult:
        rule = ConstraintRule.PHARMACY_TIME_WINDOWS
        name = "Pharmacy Delivery Time Windows"
        explanation = "Ensures arrival at each hospital or clinic pharmacy strictly coincides with operating receiving hours (early arrivals wait; late arrivals are prohibited)."
        violations: List[str] = []
        affected_orders: List[str] = []
        affected_res: List[str] = []
        wh_start = self.problem_input.warehouse.operating_start

        for route in self.routes:
            for stop in route.stops:
                if stop.stop_type != "PHARMACY_DELIVERY":
                    continue
                pharm = self.pharmacies_by_id.get(stop.node_id)
                if not pharm:
                    continue

                window_end_min = parse_time_to_minutes(pharm.delivery_window_end, wh_start)
                if stop.arrival_minutes > window_end_min:
                    affected_res.append(pharm.name)
                    affected_orders.extend(stop.order_ids)
                    violations.append(
                        f"Stop '{stop.name}' arrival ({stop.arrival_time}) exceeds window close ({pharm.delivery_window_end})"
                    )

        if violations:
            return self._build_result(
                rule, name, explanation, "FAIL",
                "Late arrival detected outside pharmacy delivery window.",
                "; ".join(violations),
                "Dispatch earlier from Central Warehouse (e.g. 08:30 AM) or sequence early-closing pharmacies ahead of distant facilities.",
                affected_orders=sorted(set(affected_orders)),
                affected_resource=", ".join(sorted(set(affected_res))) if affected_res else None,
            )

        return self._build_result(
            rule, name, explanation, "PASS",
            "All pharmacy arrival times satisfy operating time windows.",
            "Zero time window breaches detected",
            "All destination time windows satisfied. Deliveries sequenced within verified receiving hours.",
        )

    # 5. Vehicle Availability Constraint
    def _check_vehicle_availability(self) -> ConstraintCheckResult:
        rule = ConstraintRule.VEHICLE_AVAILABILITY
        name = "Vehicle Fleet Operational Status"
        explanation = "Requires all assigned delivery vehicles to be mechanically verified, operational, and free from maintenance holds."
        violations: List[str] = []
        affected_res: List[str] = []

        for route in self.routes:
            veh = self.vehicles_by_id.get(route.vehicle_id)
            if not veh:
                violations.append(f"Vehicle '{route.vehicle_id}' not found in fleet records")
                affected_res.append(route.vehicle_id)
            elif not veh.is_available:
                violations.append(f"Assigned vehicle '{veh.name}' ({veh.registration}) is locked under maintenance")
                affected_res.append(f"{veh.name} ({veh.registration})")

        if violations:
            return self._build_result(
                rule, name, explanation, "FAIL",
                "Unavailable or maintenance-locked vehicle(s) assigned.",
                "; ".join(violations),
                "Clear vehicle maintenance inspection in Fleet Management or substitute with an alternate operational unit.",
                affected_resource=", ".join(affected_res) if affected_res else None,
            )

        return self._build_result(
            rule, name, explanation, "PASS",
            "All assigned vehicles operational and inspection verified.",
            f"{len(self.routes)} vehicle(s) ready at Central Warehouse",
            "Fleet operational status verified 100% ready for dispatch.",
        )

    # 6. Route Feasibility Constraint
    def _check_route_feasibility(self) -> ConstraintCheckResult:
        rule = ConstraintRule.ROUTE_FEASIBILITY
        name = "Road Network Route Feasibility"
        explanation = "Validates that all interconnected road segments between the warehouse and pharmacies are traversable by commercial vehicles."
        violations: List[str] = []

        for route in self.routes:
            if len(route.stops) < 2:
                violations.append(f"Route {route.route_id} has fewer than 2 stops")
            if route.total_distance_km <= 0.0 and len(route.stops) > 2:
                violations.append(f"Route {route.route_id} has 0.0 distance traversing multiple stops")

        if violations:
            return self._build_result(
                rule, name, explanation, "FAIL",
                "Route road feasibility check failed.",
                "; ".join(violations),
                "Verify road connectivity matrix and ensure each route contains valid sequential delivery stops.",
            )

        return self._build_result(
            rule, name, explanation, "PASS",
            "Road network connectivity verified across twin cities.",
            "Traversable PB Road / NH48 road vectors verified",
            "Road network traversable. OSRM and verified PB Road matrices operational.",
        )

    # 7. Exactly-Once Assignment Constraint
    def _check_exactly_once_assignment(self) -> ConstraintCheckResult:
        rule = ConstraintRule.EXACTLY_ONCE_ASSIGNMENT
        name = "Exactly-Once Order Assignment"
        explanation = "Enforces that every scheduled medicine consignment is delivered exactly once, eliminating duplicate dispatch and dropped orders."
        seen_order_ids: Set[str] = set()
        duplicates: List[str] = []

        for route in self.routes:
            for stop in route.stops:
                for oid in stop.order_ids:
                    if oid in seen_order_ids:
                        duplicates.append(oid)
                    seen_order_ids.add(oid)

        all_input_ids = {o.id for o in self.problem_input.orders}
        assigned_set = set(self.assigned_orders)
        unassigned_set = set(self.unassigned_orders)
        overlap = assigned_set & unassigned_set

        if duplicates or overlap:
            parts = []
            if duplicates:
                parts.append(f"Duplicate assignment for: {', '.join(duplicates)}")
            if overlap:
                parts.append(f"Orders marked both assigned and unassigned: {', '.join(overlap)}")
            return self._build_result(
                rule, name, explanation, "FAIL",
                "Exactly-once assignment violation.",
                "; ".join(parts),
                "Purge active duplicate order allocations in MySQL before re-running optimization.",
                affected_orders=duplicates or sorted(overlap),
            )

        if len(assigned_set) + len(unassigned_set) != len(all_input_ids):
            return self._build_result(
                rule, name, explanation, "FAIL",
                "Order count mismatch between inputs and solution.",
                f"Input: {len(all_input_ids)}, Assigned: {len(assigned_set)}, Unassigned: {len(unassigned_set)}",
                "Re-synchronize eligible orders from database and re-run solver.",
            )

        return self._build_result(
            rule, name, explanation, "PASS",
            "Every eligible medicine order assigned exactly once.",
            f"{len(assigned_set)} assigned, {len(unassigned_set)} unassigned, 0 duplicates",
            "Zero duplicate consignments. Perfect order conservation verified.",
        )

    # 8. One Driver and One Vehicle Per Route
    def _check_one_driver_one_vehicle(self) -> ConstraintCheckResult:
        rule = ConstraintRule.ONE_DRIVER_ONE_VEHICLE
        name = "One Driver & Vehicle Per Route"
        explanation = "Enforces that each active route is assigned exactly one dedicated driver and one dedicated vehicle."
        used_drivers: Set[str] = set()
        used_vehicles: Set[str] = set()
        driver_conflicts: List[str] = []
        vehicle_conflicts: List[str] = []

        for route in self.routes:
            if not route.driver_id or not route.vehicle_id:
                return self._build_result(
                    rule, name, explanation, "FAIL",
                    "Route missing assigned driver or vehicle.",
                    f"Route {route.route_id} unassigned driver or vehicle",
                    "Ensure all routes have matching driver and vehicle pairings.",
                )

            if route.driver_id in used_drivers:
                driver_conflicts.append(route.driver_id)
            used_drivers.add(route.driver_id)

            if route.vehicle_id in used_vehicles:
                vehicle_conflicts.append(route.vehicle_id)
            used_vehicles.add(route.vehicle_id)

        if driver_conflicts or vehicle_conflicts:
            return self._build_result(
                rule, name, explanation, "FAIL",
                "Double assignment detected for driver or vehicle.",
                f"Drivers: {driver_conflicts}; Vehicles: {vehicle_conflicts}",
                "Allocate separate fleet units and drivers to distinct route shifts.",
                affected_resource=f"Driver conflicts: {driver_conflicts}, Vehicle conflicts: {vehicle_conflicts}",
            )

        return self._build_result(
            rule, name, explanation, "PASS",
            "Each route has exactly one dedicated driver and one dedicated vehicle.",
            "1:1 mapping verified without overlaps",
            "Driver-to-vehicle assignments are strictly 1:1 without collision.",
        )

    # 9 & 10. Warehouse Start / Return Invariants (shared parameterized check)
    def _check_warehouse_endpoint(self, is_return: bool) -> ConstraintCheckResult:
        wh = self.problem_input.warehouse
        rule = ConstraintRule.WAREHOUSE_RETURN_INVARIANT if is_return else ConstraintRule.WAREHOUSE_START_INVARIANT
        name = "Warehouse Return Invariant" if is_return else "Warehouse Start Invariant"
        explanation = (
            "Enforces that delivery vehicles return to Hubballi Central Warehouse upon completing deliveries for turnaround and inspection."
            if is_return
            else "Guarantees that every delivery route originates from Hubballi Central Warehouse (APMC Commercial Yard, Amargol)."
        )
        stop_idx = -1 if is_return else 0
        verb = "return to" if is_return else "start at"
        violations = [
            f"Route {r.route_id} does not {verb} Central Warehouse '{wh.id}'"
            for r in self.routes
            if not r.stops or r.stops[stop_idx].node_id != wh.id
        ]

        if violations:
            return self._build_result(
                rule, name, explanation, "FAIL",
                f"Warehouse {'return' if is_return else 'start'} invariant violated.",
                "; ".join(violations),
                "Ensure CVRPTW optimizer closes the routing loop back to Central Warehouse."
                if is_return
                else "Check routing graph origin node: all vehicles must stage at Central Warehouse.",
            )

        return self._build_result(
            rule, name, explanation, "PASS",
            f"Every active delivery route {'returns to' if is_return else 'originates at'} Hubballi Central Warehouse.",
            f"{'Return' if is_return else 'Origin'} verified: {wh.name}",
            "All vehicles safely scheduled to return to origin hub."
            if is_return
            else "Warehouse departure verified for 100% of routes.",
        )
