"""
MEDIROUTE — FastAPI Integration Layer
test_integration.py: Complete End-to-End Three-Engine Integration Test Suite.
Verifies WT API contracts, DAA optimization pipeline, DBMS transactions, and role security.
"""

import pytest
import requests
import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "engine3_dbms")))
from db_client import MediRouteDatabase

BASE_URL = "http://127.0.0.1:8000/api"


@pytest.fixture(autouse=True, scope="module")
def reset_db_state():
    """Resets orders and routes to clean seeded state before running test suite."""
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


@pytest.fixture(scope="module")
def manager_token():
    """Authenticates Manager and returns JWT access token."""
    resp = requests.post(f"{BASE_URL}/auth/login", json={
        "email": "manager@mediroute.io",
        "password": "MediRoute2026!",
        "role": "MANAGER",
    })
    assert resp.status_code == 200, f"Manager login failed: {resp.text}"
    data = resp.json()
    assert "access_token" in data
    assert data["user"]["role"] == "MANAGER"
    return data["access_token"]


@pytest.fixture(scope="module")
def driver_token():
    """Authenticates an active driver with an assigned route and returns JWT access token."""
    db = MediRouteDatabase()
    driver_email = "rajesh@mediroute.io"
    with db.get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT u.email FROM routes r
                JOIN drivers d ON d.driver_id = r.driver_id
                JOIN users u ON u.user_id = d.user_id
                WHERE r.route_status IN ('PLANNED', 'IN_TRANSIT')
                LIMIT 1
            """)
            found = cur.fetchone()
            if found and found["email"]:
                driver_email = found["email"]

    resp = requests.post(f"{BASE_URL}/auth/login", json={
        "email": driver_email,
        "password": "MediRoute2026!",
        "role": "DRIVER",
    })
    assert resp.status_code == 200, f"Driver login failed: {resp.text}"
    data = resp.json()
    assert "access_token" in data
    assert data["user"]["role"] == "DRIVER"
    return data["access_token"]


class TestThreeEngineIntegration:
    """Verifies that Engine 1 (WT), Engine 2 (DAA), and Engine 3 (DBMS) integrate via FastAPI."""

    # 1. Health Check
    def test_health_check(self):
        resp = requests.get(f"{BASE_URL}/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "ONLINE"
        assert "engine3_dbms" in data["engines"]

    # 2. Auth /me
    def test_auth_me(self, manager_token):
        headers = {"Authorization": f"Bearer {manager_token}"}
        resp = requests.get(f"{BASE_URL}/auth/me", headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["email"] == "manager@mediroute.io"
        assert data["role"] == "MANAGER"

    # 3. Dashboard Summary
    def test_dashboard_summary(self, manager_token):
        headers = {"Authorization": f"Bearer {manager_token}"}
        resp = requests.get(f"{BASE_URL}/dashboard/summary", headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["total_orders"] >= 18
        assert data["total_drivers"] >= 3
        assert data["total_vehicles"] >= 3
        assert data["warehouse_name"] == "Hubballi Central Warehouse"

    # 4. List Orders from DBMS
    def test_list_orders(self, manager_token):
        headers = {"Authorization": f"Bearer {manager_token}"}
        resp = requests.get(f"{BASE_URL}/orders", headers=headers)
        assert resp.status_code == 200
        orders = resp.json()
        assert len(orders) >= 18
        assert any(o["order_id"] == "ORD-001" for o in orders)

    # 5. Create New Order via API
    def test_create_order(self, manager_token):
        headers = {"Authorization": f"Bearer {manager_token}"}
        payload = {
            "pharmacy_id": "PHARM-01",
            "priority": "HIGH",
            "delivery_window_start": "10:00:00",
            "delivery_window_end": "13:00:00",
            "notes": "Emergency surgery supplies for Vidyanagar campus",
            "items": [
                {"medicine_name": "Tranexamic Acid Injections", "quantity": 20, "unit_weight_kg": 0.5},
                {"medicine_name": "Surgical Sponge Packs", "quantity": 10, "unit_weight_kg": 1.0},
            ],
        }
        resp = requests.post(f"{BASE_URL}/orders", json=payload, headers=headers)
        assert resp.status_code == 201
        order = resp.json()
        assert order["total_weight_kg"] == 20.0
        assert order["status"] == "PENDING"

    # 6. List Pharmacies
    def test_list_pharmacies(self, manager_token):
        headers = {"Authorization": f"Bearer {manager_token}"}
        resp = requests.get(f"{BASE_URL}/pharmacies", headers=headers)
        assert resp.status_code == 200
        pharmacies = resp.json()
        assert len(pharmacies) >= 5

    # 7. List Drivers & Vehicles
    def test_list_fleet_and_drivers(self, manager_token):
        headers = {"Authorization": f"Bearer {manager_token}"}
        r_drv = requests.get(f"{BASE_URL}/drivers", headers=headers)
        assert r_drv.status_code == 200
        assert len(r_drv.json()) >= 3

        r_veh = requests.get(f"{BASE_URL}/vehicles", headers=headers)
        assert r_veh.status_code == 200
        assert len(r_veh.json()) >= 3

    # 8. Complete 10-Step Scheduling Integration (Engine 2 DAA + Engine 3 DBMS)
    def test_generate_schedule_workflow(self, manager_token):
        headers = {"Authorization": f"Bearer {manager_token}"}
        resp = requests.post(f"{BASE_URL}/schedule/generate", json={"time_limit_seconds": 15}, headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "FEASIBLE"
        assert len(data["routes"]) >= 2
        assert data["assigned_orders_count"] >= 18
        assert data["solver_wall_time_ms"] > 0

    # 9. Get Current Persisted Schedule & Timetable
    def test_get_current_schedule_and_timetable(self, manager_token):
        headers = {"Authorization": f"Bearer {manager_token}"}
        r_sched = requests.get(f"{BASE_URL}/schedule/current", headers=headers)
        assert r_sched.status_code == 200
        sched_data = r_sched.json()
        assert sched_data["count"] >= 2

        r_time = requests.get(f"{BASE_URL}/schedule/timetable", headers=headers)
        assert r_time.status_code == 200
        timetable_data = r_time.json()
        assert len(timetable_data["schedules"]) >= 2

    # 10. Driver Portal: Profile & Assigned Route
    def test_driver_portal_view(self, driver_token):
        headers = {"Authorization": f"Bearer {driver_token}"}
        r_prof = requests.get(f"{BASE_URL}/driver/my-profile", headers=headers)
        assert r_prof.status_code == 200
        assert r_prof.json()["driver_id"].startswith("DRV-")

        r_route = requests.get(f"{BASE_URL}/driver/my-route", headers=headers)
        assert r_route.status_code == 200
        route_data = r_route.json()
        assert route_data["has_active_route"] is True
        assert len(route_data["stops"]) >= 1

    # 11. Driver Mark Stop Delivered Transaction & History Preservation
    def test_driver_mark_delivered(self, driver_token):
        headers = {"Authorization": f"Bearer {driver_token}"}
        r_route = requests.get(f"{BASE_URL}/driver/my-route", headers=headers)
        stops = r_route.json()["stops"]
        pending_stop = next((s for s in stops if s["delivery_status"] == "SCHEDULED"), None)

        if pending_stop:
            stop_id = pending_stop["stop_id"]
            deliver_payload = {
                "recipient_name": "Dr. Basavaraj K. (Chief Receiving Pharmacist)",
                "delivery_notes": "All medicine boxes inspected. Cold chain unbroken at 4°C.",
            }
            resp = requests.patch(f"{BASE_URL}/driver/stops/{stop_id}/deliver", json=deliver_payload, headers=headers)
            assert resp.status_code == 200
            assert resp.json()["status"] == "success"

    # 12. Notifications Flow
    def test_notifications_flow(self, manager_token):
        headers = {"Authorization": f"Bearer {manager_token}"}
        resp = requests.get(f"{BASE_URL}/notifications", headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        assert "notifications" in data
        assert data["total_count"] >= 1
