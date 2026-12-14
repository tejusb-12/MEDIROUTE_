import pytest

from mediroute_daa.distance_matrix import (
    DistanceMatrixError,
    DistanceMatrixProvider,
    VERIFIED_ROAD_DISTANCES_KM,
    dijkstra_all_pairs_shortest_paths,
)
from mediroute_daa.geocoding import (
    Geocoder,
    GeocodingNotFoundError,
)
from mediroute_daa.route_generator import solve_delivery_schedule
from mediroute_daa.schemas import (
    Order,
    OrderItem,
    OrderPriority,
    SchedulingStatus,
)
from tests.fixtures import create_standard_problem_input


class TestDAAEngine:
    def test_feasible_schedule(self):
        problem_input = create_standard_problem_input()
        output = solve_delivery_schedule(problem_input)

        assert output.status == SchedulingStatus.FEASIBLE, f"Unexpected status {output.status}: {output.diagnostics}"
        assert len(output.routes) >= 2
        assert len(output.assigned_orders) == len(problem_input.orders)
        assert len(output.unassigned_orders) == 0
        assert output.preserves_previous_schedule is False

        fail_constraints = [c for c in output.constraint_checks if c.status == "FAIL"]
        assert len(fail_constraints) == 0

        wh_id = problem_input.warehouse.id
        for r in output.routes:
            assert r.stops[0].node_id == wh_id
            assert r.stops[-1].node_id == wh_id
            assert r.total_distance_km > 0.0
            assert r.total_shift_duration_mins <= 480.0

    def test_insufficient_vehicle_capacity(self):
        problem_input = create_standard_problem_input()
        for v in problem_input.vehicles:
            v.capacity_kg = 10.0

        output = solve_delivery_schedule(problem_input)

        assert output.status == SchedulingStatus.INFEASIBLE
        assert output.preserves_previous_schedule is True
        assert any("CAPACITY_DEFICIT" in d or "ORDER_OVERSIZE" in d for d in output.diagnostics)

    def test_driver_unavailable(self):
        problem_input = create_standard_problem_input()
        for d in problem_input.drivers:
            d.is_available = False

        output = solve_delivery_schedule(problem_input)

        assert output.status == SchedulingStatus.INFEASIBLE
        assert output.preserves_previous_schedule is True
        assert any("DRIVER" in d for d in output.diagnostics)

    def test_driver_working_hour_conflict(self):
        problem_input = create_standard_problem_input()
        for d in problem_input.drivers:
            d.max_working_hours = 0.5

        output = solve_delivery_schedule(problem_input)

        assert output.status == SchedulingStatus.INFEASIBLE
        assert output.preserves_previous_schedule is True

    def test_pharmacy_time_window_conflict(self):
        problem_input = create_standard_problem_input()
        for p in problem_input.pharmacies:
            if p.id == "PHARM-04":
                p.delivery_window_end = "09:05"

        output = solve_delivery_schedule(problem_input)

        assert output.status == SchedulingStatus.INFEASIBLE
        assert output.preserves_previous_schedule is True
        assert any("WINDOW_UNREACHABLE" in d or "time window" in d.lower() for d in output.diagnostics)

    def test_vehicle_unavailable(self):
        problem_input = create_standard_problem_input()
        for v in problem_input.vehicles:
            v.is_available = False

        output = solve_delivery_schedule(problem_input)

        assert output.status == SchedulingStatus.INFEASIBLE
        assert output.preserves_previous_schedule is True
        assert any("VEHICLE" in d for d in output.diagnostics)

    def test_missing_coordinates(self):
        geocoder = Geocoder()

        with pytest.raises(GeocodingNotFoundError):
            geocoder.geocode("")

        with pytest.raises(GeocodingNotFoundError):
            geocoder.geocode("   ")

    def test_missing_road_travel_time_data(self):
        provider = DistanceMatrixProvider()

        with pytest.raises(DistanceMatrixError):
            provider.validate_matrices([[0.0]], [[0.0]], num_nodes=2)

        with pytest.raises(DistanceMatrixError):
            provider.validate_matrices([[0.0, -1.0], [1.0, 0.0]], [[0.0, 5.0], [5.0, 0.0]], num_nodes=2)

    def test_new_order_dynamic_insertion(self):
        problem_input = create_standard_problem_input()
        problem_input.orders.append(
            Order(
                id="ORD-019",
                pharmacy_id="PHARM-01",
                pharmacy_name="KIMS LifeCare Pharmacy",
                items=[OrderItem(medicine_name="Cardiac Resuscitation Kits", quantity=10, unit_weight_kg=1.5)],
                total_weight_kg=15.0,
                priority=OrderPriority.CRITICAL,
                delivery_window_start="09:00",
                delivery_window_end="12:00",
            )
        )

        output = solve_delivery_schedule(problem_input)

        assert output.status == SchedulingStatus.FEASIBLE
        assert "ORD-019" in output.assigned_orders
        assert len(output.assigned_orders) == 19

    def test_no_feasible_schedule(self):
        problem_input = create_standard_problem_input()
        problem_input.vehicles = [problem_input.vehicles[0]]
        problem_input.vehicles[0].capacity_kg = 20.0

        output = solve_delivery_schedule(problem_input)

        assert output.status == SchedulingStatus.INFEASIBLE
        assert output.preserves_previous_schedule is True
        assert len(output.diagnostics) > 0

    def test_exactly_once_assignment_rule(self):
        problem_input = create_standard_problem_input()
        output = solve_delivery_schedule(problem_input)

        all_input_ids = [o.id for o in problem_input.orders]
        assigned_ids = output.assigned_orders
        unassigned_ids = output.unassigned_orders

        assert set(assigned_ids).isdisjoint(set(unassigned_ids))
        assert len(assigned_ids) + len(unassigned_ids) == len(all_input_ids)
        assert len(assigned_ids) == len(set(assigned_ids))

        route_orders = [oid for r in output.routes for s in r.stops for oid in s.order_ids]
        assert sorted(route_orders) == sorted(assigned_ids)

    def test_dijkstra_shortest_path_hubballi_dharwad(self):
        provider = DistanceMatrixProvider()
        dist_km, path = provider.get_shortest_route_between(0, 4)
        assert dist_km == 14.5
        assert path[0] == 0 and path[-1] == 4

        all_dists = dijkstra_all_pairs_shortest_paths(VERIFIED_ROAD_DISTANCES_KM)
        assert len(all_dists) == 6
        assert all(all_dists[i][i] == 0.0 for i in range(6))
        assert all_dists[0][5] == 15.2
