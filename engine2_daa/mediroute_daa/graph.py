from __future__ import annotations

import logging
from typing import Any, Dict, List, Tuple

from .schemas import Driver, Order, Pharmacy, Vehicle, Warehouse

logger = logging.getLogger("mediroute.daa.graph")


def _clock_to_minutes(time_val: Any, fallback_minutes: int = 0) -> int:
    """Normalizes time, timedelta, or 'HH:MM[:SS]' strings to minutes past midnight."""
    if time_val is None:
        return fallback_minutes
    if hasattr(time_val, "seconds"):  # pymysql TIME columns arrive as datetime.timedelta
        return time_val.seconds // 60
    if hasattr(time_val, "hour") and hasattr(time_val, "minute"):
        return time_val.hour * 60 + time_val.minute

    parts = str(time_val).strip().split(":")
    if len(parts) >= 2 and parts[0].isdigit() and parts[1].isdigit():
        return int(parts[0]) * 60 + int(parts[1])
    return fallback_minutes


def parse_time_to_minutes(time_val: Any, base_time_val: Any = "09:00") -> int:
    """Returns signed minutes elapsed from `base_time_val` (shift start, default 09:00)."""
    base_minutes = _clock_to_minutes(base_time_val, fallback_minutes=0)
    target_minutes = _clock_to_minutes(time_val, fallback_minutes=0)
    return target_minutes - base_minutes


def minutes_to_formatted_time(minutes_from_base: int, base_time_val: Any = "09:00") -> str:
    """Formats an offset in minutes from `base_time_val` into 'HH:MM AM/PM'."""
    base_minutes = _clock_to_minutes(base_time_val, fallback_minutes=9 * 60)
    total_minutes = base_minutes + minutes_from_base
    hours = (total_minutes // 60) % 24
    mins = total_minutes % 60
    period = "AM" if hours < 12 else "PM"
    display_hour = hours % 12 or 12
    return f"{display_hour:02d}:{mins:02d} {period}"


class RoutingGraph:
    """
    Graph projection of the twin-city logistics network.
    Consolidates multiple consignments per pharmacy so a vehicle unloads all boxes
    for a facility in one stop while tightening the stop's time window if needed.
    """

    def __init__(
        self,
        warehouse: Warehouse,
        pharmacies: List[Pharmacy],
        orders: List[Order],
        vehicles: List[Vehicle],
        drivers: List[Driver],
        distance_matrix_km: List[List[float]],
        time_matrix_mins: List[List[float]],
        base_shift_start: str = "09:00",
        default_service_time_mins: int = 20,
    ):
        self.warehouse = warehouse
        self.pharmacies = pharmacies
        self.orders = orders
        self.vehicles = vehicles
        self.drivers = drivers
        self.distance_matrix_km = distance_matrix_km
        self.time_matrix_mins = time_matrix_mins
        self.base_shift_start = base_shift_start
        self.default_service_time_mins = default_service_time_mins

        self.warehouse_index = 0
        self.node_to_pharmacy: Dict[int, Pharmacy] = {}
        self.pharmacy_id_to_node: Dict[str, int] = {}
        self.node_to_orders: Dict[int, List[Order]] = {}
        self.node_demands_kg: Dict[int, float] = {0: 0.0}
        self.node_time_windows: Dict[int, Tuple[int, int]] = {}
        self.node_service_times: Dict[int, int] = {0: 0}

        self._register_warehouse_node()
        self._register_pharmacy_nodes()
        self._consolidate_orders_onto_nodes()

    def _register_warehouse_node(self) -> None:
        wh_start = parse_time_to_minutes(self.warehouse.operating_start, self.base_shift_start)
        wh_end = parse_time_to_minutes(self.warehouse.operating_end, self.base_shift_start)
        # Ensure at least an 8h (480m) warehouse horizon so return-leg constraints remain solvable.
        self.node_time_windows[0] = (max(0, wh_start), max(480, wh_end))

    def _register_pharmacy_nodes(self) -> None:
        for node_idx, pharm in enumerate(self.pharmacies, start=1):
            self.node_to_pharmacy[node_idx] = pharm
            self.pharmacy_id_to_node[pharm.id] = node_idx
            self.node_to_orders[node_idx] = []
            self.node_demands_kg[node_idx] = 0.0

            p_start = max(0, parse_time_to_minutes(pharm.delivery_window_start, self.base_shift_start))
            p_end = max(p_start + 30, parse_time_to_minutes(pharm.delivery_window_end, self.base_shift_start))
            self.node_time_windows[node_idx] = (p_start, p_end)
            self.node_service_times[node_idx] = pharm.service_time_mins or self.default_service_time_mins

    def _consolidate_orders_onto_nodes(self) -> None:
        for order in self.orders:
            node_idx = self.pharmacy_id_to_node.get(order.pharmacy_id)
            if node_idx is None:
                continue

            self.node_to_orders[node_idx].append(order)
            self.node_demands_kg[node_idx] += order.total_weight_kg

            # Intersect order-level delivery window with the facility's receiving hours.
            cur_start, cur_end = self.node_time_windows[node_idx]
            if order.delivery_window_start:
                ord_start = max(0, parse_time_to_minutes(order.delivery_window_start, self.base_shift_start))
                cur_start = max(cur_start, ord_start)
            if order.delivery_window_end:
                ord_end = parse_time_to_minutes(order.delivery_window_end, self.base_shift_start)
                cur_end = min(cur_end, ord_end)

            if cur_end > cur_start:
                self.node_time_windows[node_idx] = (cur_start, cur_end)

    @property
    def num_nodes(self) -> int:
        return 1 + len(self.pharmacies)

    def to_ortools_data(self) -> Dict[str, Any]:
        """Serializes graph vectors and matrices into integer structures expected by OR-Tools."""
        active_vehicles = [v for v in self.vehicles if v.is_available]
        active_drivers = [d for d in self.drivers if d.is_available]

        return {
            "warehouse": 0,
            "num_vehicles": len(active_vehicles),
            "capacities": [int(v.capacity_kg) for v in active_vehicles],
            "demands": [int(round(self.node_demands_kg.get(i, 0.0))) for i in range(self.num_nodes)],
            "time_windows": [self.node_time_windows.get(i, (0, 480)) for i in range(self.num_nodes)],
            "service_times": [self.node_service_times.get(i, 0) for i in range(self.num_nodes)],
            "time_matrix": [
                [int(round(self.time_matrix_mins[i][j])) for j in range(self.num_nodes)]
                for i in range(self.num_nodes)
            ],
            "distance_matrix": [
                [int(round(self.distance_matrix_km[i][j] * 1000.0)) for j in range(self.num_nodes)]
                for i in range(self.num_nodes)
            ],
            "max_driver_time_mins": [int(d.max_working_hours * 60) for d in active_drivers],
            "active_vehicles": active_vehicles,
            "active_drivers": active_drivers,
        }
