"""
MEDIROUTE — Engine 2: Data Structures and Algorithms (DAA)
tests/test_daa_engine.py: Complete pytest test suite covering all 10 required test scenarios.
Validates OR-Tools VRPTW solver, 10 hard constraints, diagnostics, and exactly-once rules.
"""

import pytest
from datetime import datetime, timezone

from mediroute_daa.schemas import (
    SchedulingStatus,
    OrderPriority,
    VehicleType,
    ConstraintRule,
    Coordinates,
    Order,
    OrderItem,
    Vehicle,
    Driver,
    Pharmacy,
    ProblemInput,
)
from mediroute_daa.geocoding import (
    Geocoder,
    GeocodingNotFoundError,
    GeocodingAmbiguityError,
)
from mediroute_daa.distance_matrix import (
    DistanceMatrixProvider,
    DistanceMatrixError,
    VERIFIED_ROAD_DISTANCES_KM,
    VERIFIED_ROAD_TIMES_MINS,
    dijkstra_shortest_path,
    dijkstra_all_pairs_shortest_paths,
)
from mediroute_daa.route_generator import solve_delivery_schedule

from tests.fixtures import (
    create_standard_problem_input,
    get_standard_warehouse,
    get_standard_pharmacies,
    get_standard_vehicles,
    get_standard_drivers,
    get_standard_orders,
)


class TestDAAEngine:
    """Complete test suite for MediRoute Engine 2 (DAA)."""

    # 1. Feasible Schedule Test
    def test_feasible_schedule(self):
        """Tests standard feasible scheduling with all 18 sample medicine orders."""
        problem_input = create_standard_problem_input()
        output = solve_delivery_schedule(problem_input)

        assert output.status == SchedulingStatus.FEASIBLE, f"Expected FEASIBLE, got {output.status}. Diags: {output.diagnostics}"
        assert len(output.routes) >= 2, "Expected at least 2 active vehicle routes dispatched."
        assert len(output.assigned_orders) == len(problem_input.orders), "All 18 orders must be assigned."
        assert len(output.unassigned_orders) == 0, "No orders should remain unassigned in feasible schedule."
        assert output.preserves_previous_schedule is False, "Feasible schedule should not trigger fallback lock."

        # Verify all hard constraints pass
        fail_constraints = [c for c in output.constraint_checks if c.status == "FAIL"]
        assert len(fail_constraints) == 0, f"Hard constraints failed: {fail_constraints}"

        # Verify warehouse start and return for every route
        wh_id = problem_input.warehouse.id
        for r in output.routes:
            assert r.stops[0].node_id == wh_id, f"Route {r.route_id} must start at Central Warehouse."
            assert r.stops[-1].node_id == wh_id, f"Route {r.route_id} must return to Central Warehouse."
            assert r.total_distance_km > 0.0
            assert r.total_shift_duration_mins <= 480.0  # 8-hour cap

    # 2. Insufficient Vehicle Capacity Test
    def test_insufficient_vehicle_capacity(self):
        """Tests capacity bottleneck: Fleet capacity far below demand."""
        problem_input = create_standard_problem_input()
        # Reduce all vehicle capacities to 10kg while demand is > 700kg
        for v in problem_input.vehicles:
            v.capacity_kg = 10.0

        output = solve_delivery_schedule(problem_input)

        assert output.status == SchedulingStatus.INFEASIBLE
        assert output.preserves_previous_schedule is True
        assert any("CAPACITY_DEFICIT" in d or "ORDER_OVERSIZE" in d for d in output.diagnostics)

    # 3. Driver Unavailable Test
    def test_driver_unavailable(self):
        """Tests when all drivers are marked unavailable/absent."""
        problem_input = create_standard_problem_input()
        for d in problem_input.drivers:
            d.is_available = False

        output = solve_delivery_schedule(problem_input)

        assert output.status == SchedulingStatus.INFEASIBLE
        assert output.preserves_previous_schedule is True
        assert any("DRIVER" in d for d in output.diagnostics)

    # 4. Driver Working-Hour Conflict Test
    def test_driver_working_hour_conflict(self):
        """Tests working hours conflict: Driver shift ceiling set to 30 mins."""
        problem_input = create_standard_problem_input()
        for d in problem_input.drivers:
            d.max_working_hours = 0.5  # 30 minutes max shift

        output = solve_delivery_schedule(problem_input)

        assert output.status == SchedulingStatus.INFEASIBLE
        assert output.preserves_previous_schedule is True

    # 5. Pharmacy Time-Window Conflict Test
    def test_pharmacy_time_window_conflict(self):
        """Tests unreachable time window: Window closes before driving travel time allows."""
        problem_input = create_standard_problem_input()
        # Dharwad Central MedStore window set to 09:05 (5 mins from warehouse start, but transit is 26 mins)
        for p in problem_input.pharmacies:
            if p.id == "PHARM-04":
                p.delivery_window_end = "09:05"

        output = solve_delivery_schedule(problem_input)

        assert output.status == SchedulingStatus.INFEASIBLE
        assert output.preserves_previous_schedule is True
        assert any("WINDOW_UNREACHABLE" in d or "time window" in d.lower() for d in output.diagnostics)

    # 6. Vehicle Unavailable Test
    def test_vehicle_unavailable(self):
        """Tests when all fleet vehicles are undergoing maintenance."""
        problem_input = create_standard_problem_input()
        for v in problem_input.vehicles:
            v.is_available = False

        output = solve_delivery_schedule(problem_input)

        assert output.status == SchedulingStatus.INFEASIBLE
        assert output.preserves_previous_schedule is True
        assert any("VEHICLE" in d for d in output.diagnostics)

    # 7. Missing Coordinates Test
    def test_missing_coordinates(self):
        """Tests Geocoder handling of empty or missing addresses."""
        geocoder = Geocoder()

        with pytest.raises(GeocodingNotFoundError):
            geocoder.geocode("")

        with pytest.raises(GeocodingNotFoundError):
            geocoder.geocode("   ")

    # 8. Missing or Invalid Road Travel-Time Data Test
    def test_missing_road_travel_time_data(self):
        """Tests validation rejects invalid road matrices (negative values or dimension mismatch)."""
        provider = DistanceMatrixProvider()

        # Dimension mismatch
        with pytest.raises(DistanceMatrixError):
            provider.validate_matrices([[0.0]], [[0.0]], num_nodes=2)

        # Negative travel time
        bad_dist = [[0.0, -1.0], [1.0, 0.0]]
        bad_time = [[0.0, 5.0], [5.0, 0.0]]
        with pytest.raises(DistanceMatrixError):
            provider.validate_matrices(bad_dist, bad_time, num_nodes=2)

    # 9. Dynamic Insertion of New Urgent Order Test
    def test_new_order_dynamic_insertion(self):
        """Tests dynamic replanning when a 19th high-priority emergency order arrives."""
        problem_input = create_standard_problem_input()

        # Add 19th order
        new_order = Order(
            id="ORD-019",
            pharmacy_id="PHARM-01",
            pharmacy_name="KIMS LifeCare Pharmacy",
            items=[OrderItem(medicine_name="Cardiac Resuscitation Kits", quantity=10, unit_weight_kg=1.5)],
            total_weight_kg=15.0,
            priority=OrderPriority.CRITICAL,
            delivery_window_start="09:00",
            delivery_window_end="12:00",
        )
        problem_input.orders.append(new_order)

        output = solve_delivery_schedule(problem_input)

        assert output.status == SchedulingStatus.FEASIBLE
        assert "ORD-019" in output.assigned_orders
        assert len(output.assigned_orders) == 19

    # 10. No Feasible Schedule Test
    def test_no_feasible_schedule(self):
        """Tests extreme constraint conflict where zero vehicles can satisfy orders."""
        problem_input = create_standard_problem_input()
        # Single Cargo Auto with 20kg capacity, 18 orders totaling >700kg
        problem_input.vehicles = [problem_input.vehicles[0]]
        problem_input.vehicles[0].capacity_kg = 20.0

        output = solve_delivery_schedule(problem_input)

        assert output.status == SchedulingStatus.INFEASIBLE
        assert output.preserves_previous_schedule is True
        assert len(output.diagnostics) > 0

    # 11. Exactly-Once Assignment Verification Test
    def test_exactly_once_assignment_rule(self):
        """Verifies that no order is duplicated and every order is accounted for."""
        problem_input = create_standard_problem_input()
        output = solve_delivery_schedule(problem_input)

        all_input_ids = [o.id for o in problem_input.orders]
        assigned_ids = output.assigned_orders
        unassigned_ids = output.unassigned_orders

        # Check disjoint sets
        assert set(assigned_ids).isdisjoint(set(unassigned_ids)), "Assigned and unassigned must be mutually exclusive."

        # Check total count conservation
        assert len(assigned_ids) + len(unassigned_ids) == len(all_input_ids)

        # Check no duplicates within assigned orders
        assert len(assigned_ids) == len(set(assigned_ids)), "Duplicate order ID detected in assigned orders."

        # Verify stop-level order IDs in routes match assigned list
        route_orders = []
        for r in output.routes:
            for s in r.stops:
                route_orders.extend(s.order_ids)

        assert sorted(route_orders) == sorted(assigned_ids), "Stops order IDs must match assigned orders exactly."

    # 12. Dijkstra Shortest Path Verification on Hubballi-Dharwad Network
    def test_dijkstra_shortest_path_hubballi_dharwad(self):
        """Verifies Dijkstra's algorithm computes valid shortest paths and full matrix across Hubballi-Dharwad."""
        provider = DistanceMatrixProvider()
        dist_km, path = provider.get_shortest_route_between(0, 4)  # APMC Warehouse -> Dharwad Central
        assert dist_km == 14.5
        assert path[0] == 0 and path[-1] == 4

        all_dists = dijkstra_all_pairs_shortest_paths(VERIFIED_ROAD_DISTANCES_KM)
        assert len(all_dists) == 6
        assert all(all_dists[i][i] == 0.0 for i in range(6))
        assert all_dists[0][5] == 15.2
