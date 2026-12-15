import os
import sys
import pytest
import requests

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "engine3_dbms")))
from db_client import MediRouteDatabase

BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000/api")


@pytest.fixture(scope="module")
def manager_token():
    resp = requests.post(f"{BASE_URL}/auth/login", json={
        "email": "manager@mediroute.io",
        "password": "MediRoute2026!",
        "role": "MANAGER",
    })
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


@pytest.fixture(autouse=True, scope="module")
def reset_db_state():
    db = MediRouteDatabase()
    with db.get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM order_items WHERE order_id LIKE 'ORD-TEST-%'")
            cur.execute("DELETE FROM orders WHERE order_id LIKE 'ORD-TEST-%'")
            cur.execute("UPDATE orders SET status = 'PENDING' WHERE order_id LIKE 'ORD-%'")
            cur.execute("DELETE FROM active_order_assignments")
            cur.execute("DELETE FROM route_stops")
            cur.execute("DELETE FROM routes")
    yield


class TestSchedulingIntelligenceWorkflow:
    def test_scenario_1_normal_feasible_schedule(self, manager_token):
        headers = {"Authorization": f"Bearer {manager_token}"}
        resp = requests.post(f"{BASE_URL}/schedule/generate", json={"time_limit_seconds": 15, "test_scenario": "NORMAL_FEASIBLE"}, headers=headers)
        assert resp.status_code == 200
        data = resp.json()

        assert data["status"] == "FEASIBLE"
        assert data["failure_type"] is None
        assert data["assigned_orders_count"] >= 18
        assert len(data["routes"]) >= 2
        assert data["preserves_previous_schedule"] is False

        assert len(data["stages"]) == 12
        for stg in data["stages"]:
            assert stg["status"] in ("SUCCESS", "WARNING")

        assert len(data["constraint_checks"]) == 10
        assert all(c["status"] in ("PASS", "WARNING") for c in data["constraint_checks"])
        for c in data["constraint_checks"]:
            assert c["constraint_name"] != "" and c["explanation"] != ""

    def test_scenario_2_insufficient_capacity(self, manager_token):
        headers = {"Authorization": f"Bearer {manager_token}"}
        resp = requests.post(f"{BASE_URL}/schedule/generate", json={"time_limit_seconds": 15, "test_scenario": "INSUFFICIENT_CAPACITY"}, headers=headers)
        assert resp.status_code == 200
        data = resp.json()

        assert data["status"] == "INFEASIBLE"
        assert data["failure_type"] == "CONSTRAINT_INFEASIBLE"
        assert data["preserves_previous_schedule"] is True
        assert len(data["routes"]) == 0
        assert next(s for s in data["stages"] if s["stage_id"] == "CHECK_CAPACITIES")["status"] == "FAILED"
        assert any("CAPACITY_DEFICIT" in d for d in data["diagnostics"])
        assert len(data["corrective_actions"]) > 0
        assert any(link["url"] == "/manager/vehicles" for link in data["management_links"])

    def test_scenario_3_unavailable_driver(self, manager_token):
        headers = {"Authorization": f"Bearer {manager_token}"}
        resp = requests.post(f"{BASE_URL}/schedule/generate", json={"time_limit_seconds": 15, "test_scenario": "UNAVAILABLE_DRIVER"}, headers=headers)
        assert resp.status_code == 200
        data = resp.json()

        assert data["status"] == "INFEASIBLE"
        assert data["failure_type"] == "CONSTRAINT_INFEASIBLE"
        assert data["preserves_previous_schedule"] is True
        assert next(s for s in data["stages"] if s["stage_id"] == "CHECK_DRIVERS")["status"] == "FAILED"
        assert any("ZERO_DRIVERS_AVAILABLE" in d for d in data["diagnostics"])
        assert any(link["url"] == "/manager/drivers" for link in data["management_links"])

    def test_scenario_4_unavailable_vehicle(self, manager_token):
        headers = {"Authorization": f"Bearer {manager_token}"}
        resp = requests.post(f"{BASE_URL}/schedule/generate", json={"time_limit_seconds": 15, "test_scenario": "UNAVAILABLE_VEHICLE"}, headers=headers)
        assert resp.status_code == 200
        data = resp.json()

        assert data["status"] == "INFEASIBLE"
        assert data["failure_type"] == "CONSTRAINT_INFEASIBLE"
        assert data["preserves_previous_schedule"] is True
        assert next(s for s in data["stages"] if s["stage_id"] == "CHECK_VEHICLES")["status"] == "FAILED"
        assert any("ZERO_VEHICLES_AVAILABLE" in d for d in data["diagnostics"])
        assert any(link["url"] == "/manager/vehicles" for link in data["management_links"])

    def test_scenario_5_impossible_time_window(self, manager_token):
        headers = {"Authorization": f"Bearer {manager_token}"}
        resp = requests.post(f"{BASE_URL}/schedule/generate", json={"time_limit_seconds": 15, "test_scenario": "IMPOSSIBLE_TIME_WINDOW"}, headers=headers)
        assert resp.status_code == 200
        data = resp.json()

        assert data["status"] == "INFEASIBLE"
        assert data["failure_type"] == "CONSTRAINT_INFEASIBLE"
        assert data["preserves_previous_schedule"] is True
        assert next(s for s in data["stages"] if s["stage_id"] == "VALIDATE_WINDOWS")["status"] == "FAILED"
        assert any("WINDOW_UNREACHABLE" in d for d in data["diagnostics"])
        assert any(link["url"] == "/manager/pharmacies" for link in data["management_links"])

    def test_scenario_6_missing_pharmacy_coordinates_is_error(self, manager_token):
        headers = {"Authorization": f"Bearer {manager_token}"}
        resp = requests.post(f"{BASE_URL}/schedule/generate", json={"time_limit_seconds": 15, "test_scenario": "MISSING_PHARMACY_COORDINATES"}, headers=headers)
        assert resp.status_code == 200
        data = resp.json()

        assert data["status"] == "ERROR"
        assert data["failure_type"] == "DATA_INTEGRITY_ERROR"
        assert data["preserves_previous_schedule"] is True
        assert next(s for s in data["stages"] if s["stage_id"] == "CHECK_COORDS")["status"] == "FAILED"
        assert any("COORDINATES_MISSING" in d for d in data["diagnostics"])
        assert any(link["url"] == "/manager/pharmacies" for link in data["management_links"])

    def test_scenario_7_routing_provider_failure_fallback(self, manager_token):
        headers = {"Authorization": f"Bearer {manager_token}"}
        resp = requests.post(f"{BASE_URL}/schedule/generate", json={"time_limit_seconds": 15, "test_scenario": "ROUTING_PROVIDER_FAILURE"}, headers=headers)
        assert resp.status_code == 200
        data = resp.json()

        stage_8 = next(s for s in data["stages"] if s["stage_id"] == "BUILD_MATRICES")
        assert stage_8["status"] == "WARNING"
        assert "fallback" in stage_8["message"].lower()
        assert data["status"] == "FEASIBLE"
        assert data["assigned_orders_count"] >= 18
        assert len(data["routes"]) >= 2
