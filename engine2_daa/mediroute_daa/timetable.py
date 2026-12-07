from __future__ import annotations

import logging
from typing import Any, Dict, List

from .graph import RoutingGraph, minutes_to_formatted_time
from .schemas import Driver, ProblemInput, RouteSolution, TimetableStop, Vehicle

logger = logging.getLogger("mediroute.daa.timetable")

# Canonical route codes mapped to fleet registration suffixes for demo readability.
REGISTRATION_ROUTE_CODES = {
    "1001": "RT-HUB-01",
    "2002": "RT-HUB-02",
    "3003": "RT-DHW-03",
}


class TimetableGenerator:
    """Converts solved OR-Tools node sequences into structured stop timetables."""

    def __init__(self, problem_input: ProblemInput, routing_graph: RoutingGraph):
        self.problem_input = problem_input
        self.graph = routing_graph
        self.base_shift_start = problem_input.warehouse.operating_start or "09:00"

    @staticmethod
    def _derive_route_id(vehicle: Vehicle) -> str:
        for reg_suffix, canonical_id in REGISTRATION_ROUTE_CODES.items():
            if reg_suffix in vehicle.registration:
                return canonical_id
        return f"RT-{vehicle.registration.split('-')[-1]}"

    def _build_warehouse_stop(self, sequence: int, arrival_min: int, service_mins: int, is_return: bool) -> TimetableStop:
        wh = self.problem_input.warehouse
        formatted = minutes_to_formatted_time(arrival_min, self.base_shift_start)
        return TimetableStop(
            sequence=sequence,
            stop_type="WAREHOUSE_RETURN" if is_return else "WAREHOUSE_DEPARTURE",
            node_id=wh.id,
            name=wh.name,
            address=wh.address,
            order_ids=[],
            consignment_weight_kg=0.0,
            arrival_time=formatted,
            arrival_minutes=arrival_min,
            waiting_time_mins=0,
            service_time_mins=0 if is_return else service_mins,
            departure_time=formatted,
            departure_minutes=arrival_min,
            time_window_start=wh.operating_start,
            time_window_end=wh.operating_end,
            status="COMPLETED" if is_return else "DEPARTED",
        )

    def _build_pharmacy_stop(self, sequence: int, n_info: Dict[str, Any]) -> TimetableStop:
        node_idx = n_info["node_idx"]
        arrival_min = n_info["arrival_minutes"]
        service_mins = n_info["service_time_mins"]

        pharm = self.graph.node_to_pharmacy[node_idx]
        orders = self.graph.node_to_orders.get(node_idx, [])
        stop_weight = sum(o.total_weight_kg for o in orders)

        # Early arrivals wait until the pharmacy receiving window opens before unloading.
        win_start, _ = self.graph.node_time_windows[node_idx]
        waiting_mins = max(0, win_start - arrival_min)
        departure_min = arrival_min + waiting_mins + service_mins

        return TimetableStop(
            sequence=sequence,
            stop_type="PHARMACY_DELIVERY",
            node_id=pharm.id,
            name=pharm.name,
            address=pharm.address,
            order_ids=[o.id for o in orders],
            consignment_weight_kg=round(stop_weight, 1),
            arrival_time=minutes_to_formatted_time(arrival_min, self.base_shift_start),
            arrival_minutes=arrival_min,
            waiting_time_mins=waiting_mins,
            service_time_mins=service_mins,
            departure_time=minutes_to_formatted_time(departure_min, self.base_shift_start),
            departure_minutes=departure_min,
            time_window_start=pharm.delivery_window_start,
            time_window_end=pharm.delivery_window_end,
            status="SCHEDULED",
        )

    def build_routes_and_timetables(self, raw_solution: Dict[str, Any]) -> List[RouteSolution]:
        """Builds full RouteSolution objects with stop timelines and utilization metrics."""
        route_solutions: List[RouteSolution] = []

        for r_data in raw_solution.get("routes", []):
            vehicle: Vehicle = r_data["vehicle"]
            driver: Driver = r_data["driver"]
            nodes = r_data["nodes"]

            stops: List[TimetableStop] = []
            last_idx = len(nodes) - 1
            for seq, n_info in enumerate(nodes):
                if seq == 0 or seq == last_idx:
                    stops.append(
                        self._build_warehouse_stop(
                            sequence=seq,
                            arrival_min=n_info["arrival_minutes"],
                            service_mins=n_info["service_time_mins"],
                            is_return=(seq == last_idx),
                        )
                    )
                else:
                    stops.append(self._build_pharmacy_stop(sequence=seq, n_info=n_info))

            total_weight_kg = sum(s.consignment_weight_kg for s in stops)
            total_dist_km = round(nodes[-1]["cumulative_distance_m"] / 1000.0, 1)
            total_shift_duration = stops[-1].arrival_minutes - stops[0].departure_minutes
            utilization_pct = (
                round((total_weight_kg / vehicle.capacity_kg) * 100.0, 1)
                if vehicle.capacity_kg > 0
                else 0.0
            )

            route_solutions.append(
                RouteSolution(
                    route_id=self._derive_route_id(vehicle),
                    driver_id=driver.id,
                    driver_name=driver.name,
                    vehicle_id=vehicle.id,
                    vehicle_name=f"{vehicle.name} ({vehicle.registration})",
                    vehicle_type=vehicle.vehicle_type.value,
                    vehicle_capacity_kg=vehicle.capacity_kg,
                    total_weight_kg=round(total_weight_kg, 1),
                    capacity_utilization_pct=utilization_pct,
                    total_distance_km=total_dist_km,
                    total_travel_time_mins=round(total_shift_duration * 0.65, 1),
                    total_shift_duration_mins=total_shift_duration,
                    stops=stops,
                )
            )

        logger.info("Generated %d chronological route timetables.", len(route_solutions))
        return route_solutions
