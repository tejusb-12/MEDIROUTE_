"""
MEDIROUTE — Phase 7: Scheduling Intelligence Validation Suite
test_scheduling_intelligence.py:
Tests all 7 validation scenarios required in Section 8 of Phase 7:
1. Normal feasible schedule.
2. Insufficient capacity.
3. Unavailable driver.
4. Unavailable vehicle.
5. Impossible time window.
6. Missing pharmacy coordinates.
7. Routing-provider failure.
Verifies that the system strictly distinguishes INFEASIBLE from ERROR.
"""

import pytest
import requests
import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "engine3_dbms")))
from db_client import MediRouteDatabase

BASE_URL = "http://127.0.0.1:8000/api"


@pytest.fixture(scope="module")
def manager_token():
    """Authenticates Manager and returns JWT access token."""
    resp = requests.post(f"{BASE_URL}/auth/login", json={
        "email": "manager@mediroute.io",
        "password": "MediRoute2026!",
        "role": "MANAGER",
    })
    assert resp.status_code == 200, f"Manager login failed: {resp.text}"
    return resp.json()["access_token"]


@pytest.fixture(autouse=True, scope="module")
def reset_db_state():
    """Ensures test database is clean before running the suite."""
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
    """Verifies the complete 12-stage validation pipeline, constraints, and failure recovery."""

    # Scenario 1: Normal Feasible Schedule
    def test_scenario_1_normal_feasible_schedule(self, manager_token):
        headers = {"Authorization": f"Bearer {manager_token}"}
        resp = requests.post(
            f"{BASE_URL}/schedule/generate",
            json={"time_limit_seconds": 15, "test_scenario": "NORMAL_FEASIBLE"},
            headers=headers,
        )
        assert resp.status_code == 200
        data = resp.json()

        # Status must be FEASIBLE
        assert data["status"] == "FEASIBLE"
        assert data["failure_type"] is None
        assert data["assigned_orders_count"] >= 18
        assert len(data["routes"]) >= 2
        assert data["preserves_previous_schedule"] is False

        # All 12 stages must be present and successful
        assert len(data["stages"]) == 12
        for stg in data["stages"]:
            assert stg["status"] in ("SUCCESS", "WARNING"), f"Stage {stg['stage_name']} failed: {stg['message']}"

        # Constraint results must contain all 10 hard constraints
        assert len(data["constraint_checks"]) == 10
        assert all(c["status"] in ("PASS", "WARNING") for c in data["constraint_checks"])

        # Check enriched constraint fields: name, explanation, suggestion
        for c in data["constraint_checks"]:
            assert c["constraint_name"] != ""
            assert c["explanation"] != ""

    # Scenario 2: Insufficient Capacity
    def test_scenario_2_insufficient_capacity(self, manager_token):
        headers = {"Authorization": f"Bearer {manager_token}"}
        resp = requests.post(
            f"{BASE_URL}/schedule/generate",
            json={"time_limit_seconds": 15, "test_scenario": "INSUFFICIENT_CAPACITY"},
            headers=headers,
        )
        assert resp.status_code == 200
        data = resp.json()

        # Must distinguish as INFEASIBLE (not ERROR)
        assert data["status"] == "INFEASIBLE"
        assert data["failure_type"] == "CONSTRAINT_INFEASIBLE"
        assert data["preserves_previous_schedule"] is True
        assert len(data["routes"]) == 0

        # Stage 7 (Checking Vehicle Capacities) must be FAILED
        stage_7 = next(s for s in data["stages"] if s["stage_id"] == "CHECK_CAPACITIES")
        assert stage_7["status"] == "FAILED"

        # Diagnostic explanation must identify capacity deficit
        assert any("CAPACITY_DEFICIT" in d for d in data["diagnostics"])
        assert len(data["corrective_actions"]) > 0
        assert any(link["url"] == "/manager/vehicles" for link in data["management_links"])

    # Scenario 3: Unavailable Driver
    def test_scenario_3_unavailable_driver(self, manager_token):
        headers = {"Authorization": f"Bearer {manager_token}"}
        resp = requests.post(
            f"{BASE_URL}/schedule/generate",
            json={"time_limit_seconds": 15, "test_scenario": "UNAVAILABLE_DRIVER"},
            headers=headers,
        )
        assert resp.status_code == 200
        data = resp.json()

        # Must distinguish as INFEASIBLE
        assert data["status"] == "INFEASIBLE"
        assert data["failure_type"] == "CONSTRAINT_INFEASIBLE"
        assert data["preserves_previous_schedule"] is True

        # Stage 4 (Checking Driver Availability) must be FAILED
        stage_4 = next(s for s in data["stages"] if s["stage_id"] == "CHECK_DRIVERS")
        assert stage_4["status"] == "FAILED"

        assert any("ZERO_DRIVERS_AVAILABLE" in d for d in data["diagnostics"])
        assert any(link["url"] == "/manager/drivers" for link in data["management_links"])

    # Scenario 4: Unavailable Vehicle
    def test_scenario_4_unavailable_vehicle(self, manager_token):
        headers = {"Authorization": f"Bearer {manager_token}"}
        resp = requests.post(
            f"{BASE_URL}/schedule/generate",
            json={"time_limit_seconds": 15, "test_scenario": "UNAVAILABLE_VEHICLE"},
            headers=headers,
        )
        assert resp.status_code == 200
        data = resp.json()

        # Must distinguish as INFEASIBLE
        assert data["status"] == "INFEASIBLE"
        assert data["failure_type"] == "CONSTRAINT_INFEASIBLE"
        assert data["preserves_previous_schedule"] is True

        # Stage 6 (Checking Vehicle Availability) must be FAILED
        stage_6 = next(s for s in data["stages"] if s["stage_id"] == "CHECK_VEHICLES")
        assert stage_6["status"] == "FAILED"

        assert any("ZERO_VEHICLES_AVAILABLE" in d for d in data["diagnostics"])
        assert any(link["url"] == "/manager/vehicles" for link in data["management_links"])

    # Scenario 5: Impossible Time Window
    def test_scenario_5_impossible_time_window(self, manager_token):
        headers = {"Authorization": f"Bearer {manager_token}"}
        resp = requests.post(
            f"{BASE_URL}/schedule/generate",
            json={"time_limit_seconds": 15, "test_scenario": "IMPOSSIBLE_TIME_WINDOW"},
            headers=headers,
        )
        assert resp.status_code == 200
        data = resp.json()

        # Must distinguish as INFEASIBLE
        assert data["status"] == "INFEASIBLE"
        assert data["failure_type"] == "CONSTRAINT_INFEASIBLE"
        assert data["preserves_previous_schedule"] is True

        # Stage 9 (Validating Pharmacy Time Windows) must be FAILED
        stage_9 = next(s for s in data["stages"] if s["stage_id"] == "VALIDATE_WINDOWS")
        assert stage_9["status"] == "FAILED"

        assert any("WINDOW_UNREACHABLE" in d for d in data["diagnostics"])
        assert any(link["url"] == "/manager/pharmacies" for link in data["management_links"])

    # Scenario 6: Missing Pharmacy Coordinates (DATA INTEGRITY ERROR)
    def test_scenario_6_missing_pharmacy_coordinates_is_error(self, manager_token):
        headers = {"Authorization": f"Bearer {manager_token}"}
        resp = requests.post(
            f"{BASE_URL}/schedule/generate",
            json={"time_limit_seconds": 15, "test_scenario": "MISSING_PHARMACY_COORDINATES"},
            headers=headers,
        )
        assert resp.status_code == 200
        data = resp.json()

        # Crucial requirement: Must strictly distinguish ERROR from INFEASIBLE!
        assert data["status"] == "ERROR", f"Expected status ERROR, but got {data['status']}"
        assert data["failure_type"] == "DATA_INTEGRITY_ERROR"
        assert data["preserves_previous_schedule"] is True

        # Stage 3 (Checking Pharmacy Coordinates) must be FAILED
        stage_3 = next(s for s in data["stages"] if s["stage_id"] == "CHECK_COORDS")
        assert stage_3["status"] == "FAILED"

        assert any("COORDINATES_MISSING" in d for d in data["diagnostics"])
        assert any(link["url"] == "/manager/pharmacies" for link in data["management_links"])

    # Scenario 7: Routing Provider Failure (Graceful Fallback Preservation)
    def test_scenario_7_routing_provider_failure_fallback(self, manager_token):
        headers = {"Authorization": f"Bearer {manager_token}"}
        resp = requests.post(
            f"{BASE_URL}/schedule/generate",
            json={"time_limit_seconds": 15, "test_scenario": "ROUTING_PROVIDER_FAILURE"},
            headers=headers,
        )
        assert resp.status_code == 200
        data = resp.json()

        # Stage 8 must reflect WARNING with clear fallback message
        stage_8 = next(s for s in data["stages"] if s["stage_id"] == "BUILD_MATRICES")
        assert stage_8["status"] == "WARNING"
        assert "fallback" in stage_8["message"].lower()

        # The system must successfully complete using verified ground-truth matrix
        assert data["status"] == "FEASIBLE"
        assert data["assigned_orders_count"] >= 18
        assert len(data["routes"]) >= 2
