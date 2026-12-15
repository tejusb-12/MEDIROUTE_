import os
import sys
import pytest
import requests

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "engine3_dbms")))
from db_client import MediRouteDatabase

BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000/api")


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


@pytest.fixture(scope="module")
def manager_token():
    resp = requests.post(f"{BASE_URL}/auth/login", json={
        "email": "manager@mediroute.io",
        "password": "MediRoute2026!",
        "role": "MANAGER",
    })
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert "access_token" in data and data["user"]["role"] == "MANAGER"
    return data["access_token"]


@pytest.fixture(scope="module")
def driver_token():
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
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert "access_token" in data and data["user"]["role"] == "DRIVER"
    return data["access_token"]


class TestThreeEngineIntegration:
    def test_health_check(self):
        resp = requests.get(f"{BASE_URL}/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "ONLINE"
        assert "engine3_dbms" in data["engines"]

    def test_auth_me(self, manager_token):
        headers = {"Authorization": f"Bearer {manager_token}"}
        resp = requests.get(f"{BASE_URL}/auth/me", headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["email"] == "manager@mediroute.io"
        assert data["role"] == "MANAGER"

    def test_dashboard_summary(self, manager_token):
        headers = {"Authorization": f"Bearer {manager_token}"}
        resp = requests.get(f"{BASE_URL}/dashboard/summary", headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["total_orders"] >= 18
        assert data["total_drivers"] >= 3
        assert data["total_vehicles"] >= 3
        assert data["warehouse_name"] == "Hubballi Central Warehouse"

    def test_list_orders(self, manager_token):
        headers = {"Authorization": f"Bearer {manager_token}"}
        resp = requests.get(f"{BASE_URL}/orders", headers=headers)
        assert resp.status_code == 200
        orders = resp.json()
        assert len(orders) >= 18
        assert any(o["order_id"] == "ORD-001" for o in orders)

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

    def test_list_pharmacies(self, manager_token):
        headers = {"Authorization": f"Bearer {manager_token}"}
        resp = requests.get(f"{BASE_URL}/pharmacies", headers=headers)
        assert resp.status_code == 200
        assert len(resp.json()) >= 5

    def test_list_fleet_and_drivers(self, manager_token):
        headers = {"Authorization": f"Bearer {manager_token}"}
        assert requests.get(f"{BASE_URL}/drivers", headers=headers).status_code == 200
        assert len(requests.get(f"{BASE_URL}/drivers", headers=headers).json()) >= 3
        r_veh = requests.get(f"{BASE_URL}/vehicles", headers=headers)
        assert r_veh.status_code == 200 and len(r_veh.json()) >= 3

    def test_generate_schedule_workflow(self, manager_token):
        headers = {"Authorization": f"Bearer {manager_token}"}
        resp = requests.post(f"{BASE_URL}/schedule/generate", json={"time_limit_seconds": 15}, headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "FEASIBLE"
        assert len(data["routes"]) >= 2
        assert data["assigned_orders_count"] >= 18
        assert data["solver_wall_time_ms"] > 0

    def test_get_current_schedule_and_timetable(self, manager_token):
        headers = {"Authorization": f"Bearer {manager_token}"}
        r_sched = requests.get(f"{BASE_URL}/schedule/current", headers=headers)
        assert r_sched.status_code == 200 and r_sched.json()["count"] >= 2

        r_time = requests.get(f"{BASE_URL}/schedule/timetable", headers=headers)
        assert r_time.status_code == 200 and len(r_time.json()["schedules"]) >= 2

    def test_driver_portal_view(self, driver_token):
        headers = {"Authorization": f"Bearer {driver_token}"}
        r_prof = requests.get(f"{BASE_URL}/driver/my-profile", headers=headers)
        assert r_prof.status_code == 200 and r_prof.json()["driver_id"].startswith("DRV-")

        r_route = requests.get(f"{BASE_URL}/driver/my-route", headers=headers)
        assert r_route.status_code == 200
        route_data = r_route.json()
        assert route_data["has_active_route"] is True and len(route_data["stops"]) >= 1

    def test_driver_mark_delivered(self, driver_token):
        headers = {"Authorization": f"Bearer {driver_token}"}
        r_route = requests.get(f"{BASE_URL}/driver/my-route", headers=headers)
        pending_stop = next((s for s in r_route.json()["stops"] if s["delivery_status"] == "SCHEDULED"), None)

        if pending_stop:
            resp = requests.patch(
                f"{BASE_URL}/driver/stops/{pending_stop['stop_id']}/deliver",
                json={
                    "recipient_name": "Dr. Basavaraj K. (Chief Receiving Pharmacist)",
                    "delivery_notes": "All medicine boxes inspected. Cold chain unbroken at 4°C.",
                },
                headers=headers,
            )
            assert resp.status_code == 200
            assert resp.json()["status"] == "success"

    def test_notifications_flow(self, manager_token):
        headers = {"Authorization": f"Bearer {manager_token}"}
        resp = requests.get(f"{BASE_URL}/notifications", headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        assert "notifications" in data and data["total_count"] >= 1
