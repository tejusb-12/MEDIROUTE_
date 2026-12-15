import os
import sys
import pytest
import requests

sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))
from core.dependencies import get_db

BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000/api")


@pytest.fixture(autouse=True)
def reset_db_state():
    db = get_db()
    with db.get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM active_order_assignments")
            cur.execute("DELETE FROM route_stops")
            cur.execute("DELETE FROM routes")
            cur.execute("UPDATE orders SET status = 'PENDING'")
    yield


class TestDriverOperationsWorkflow:
    def test_driver_delivery_and_notifications_flow(self):
        mgr_login = requests.post(
            f"{BASE_URL}/auth/login",
            json={"email": "manager@mediroute.io", "password": "MediRoute2026!", "role": "MANAGER"},
        )
        assert mgr_login.status_code == 200, mgr_login.text
        mgr_headers = {"Authorization": f"Bearer {mgr_login.json()['access_token']}"}

        sched_res = requests.post(f"{BASE_URL}/schedule/generate", json={"time_limit_seconds": 15}, headers=mgr_headers)
        assert sched_res.status_code == 200
        sched_data = sched_res.json()
        assert sched_data["status"] == "FEASIBLE" and len(sched_data["routes"]) >= 1

        db = get_db()
        with db.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT COUNT(*) AS c FROM routes WHERE route_status = 'PLANNED'")
                assert cur.fetchone()["c"] >= 1

                cur.execute("SELECT COUNT(*) AS c FROM route_stops WHERE delivery_status = 'SCHEDULED'")
                assert cur.fetchone()["c"] >= 1

                cur.execute("""
                    SELECT r.driver_id, d.name, u.email
                    FROM routes r
                    JOIN drivers d ON d.driver_id = r.driver_id
                    JOIN users u ON u.user_id = d.user_id
                    WHERE r.route_status = 'PLANNED'
                    LIMIT 1
                """)
                assigned_drv = cur.fetchone()

        active_email = assigned_drv["email"]
        active_driver_id = assigned_drv["driver_id"]
        active_driver_name = assigned_drv["name"]

        drv1_login = requests.post(
            f"{BASE_URL}/auth/login",
            json={"email": active_email, "password": "MediRoute2026!", "role": "DRIVER"},
        )
        assert drv1_login.status_code == 200
        drv1_headers = {"Authorization": f"Bearer {drv1_login.json()['access_token']}"}

        me_res = requests.get(f"{BASE_URL}/auth/me", headers=drv1_headers)
        assert me_res.status_code == 200
        assert me_res.json()["name"] == active_driver_name and me_res.json()["role"] == "DRIVER"

        prof_res = requests.get(f"{BASE_URL}/driver/my-profile", headers=drv1_headers)
        assert prof_res.status_code == 200
        assert prof_res.json()["driver_id"] == active_driver_id and prof_res.json()["assigned_vehicle"] is not None

        route_res = requests.get(f"{BASE_URL}/driver/my-route", headers=drv1_headers)
        assert route_res.status_code == 200
        route_data = route_res.json()
        assert route_data["has_active_route"] is True
        assert route_data["route"]["driver_id"] == active_driver_id
        assert len(route_data["stops"]) >= 1

        initial_completed = route_data["completed_stops"]
        initial_remaining = route_data["remaining_stops"]
        assert initial_remaining > 0

        target_stop = route_data["stops"][0]
        target_stop_id = target_stop["stop_id"]
        target_order_id = target_stop["order_id"]

        # Ensure another driver gets 403 when trying to close this stop.
        other_email = "anand@mediroute.io" if active_driver_id != "DRV-02" else "suresh@mediroute.io"
        drv2_login = requests.post(
            f"{BASE_URL}/auth/login",
            json={"email": other_email, "password": "MediRoute2026!", "role": "DRIVER"},
        )
        assert drv2_login.status_code == 200
        drv2_headers = {"Authorization": f"Bearer {drv2_login.json()['access_token']}"}

        unauth_res = requests.patch(
            f"{BASE_URL}/driver/stops/{target_stop_id}/deliver",
            json={"recipient_name": "Unauthorized User", "delivery_notes": "Test"},
            headers=drv2_headers,
        )
        assert unauth_res.status_code == 403

        deliver_payload = {
            "recipient_name": "Dr. Basavaraj K. (Chief Pharmacist)",
            "delivery_notes": "All medicine consignments verified intact. Cold-chain seal checked at 4°C.",
        }
        deliv_res = requests.patch(f"{BASE_URL}/driver/stops/{target_stop_id}/deliver", json=deliver_payload, headers=drv1_headers)
        assert deliv_res.status_code == 200
        assert deliv_res.json()["status"] == "success" and deliv_res.json()["stop_id"] == target_stop_id

        dup_res = requests.patch(f"{BASE_URL}/driver/stops/{target_stop_id}/deliver", json=deliver_payload, headers=drv1_headers)
        assert dup_res.status_code == 200 and dup_res.json()["status"] == "already_delivered"

        with db.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT delivery_status, recipient_name, completion_timestamp FROM route_stops WHERE stop_id = %s", (target_stop_id,))
                stop_row = cur.fetchone()
                assert stop_row["delivery_status"] == "DELIVERED"
                assert "Basavaraj" in stop_row["recipient_name"]
                assert stop_row["completion_timestamp"] is not None

                cur.execute("SELECT status FROM orders WHERE order_id = %s", (target_order_id,))
                assert cur.fetchone()["status"] == "DELIVERED"

                cur.execute("SELECT * FROM delivery_history WHERE order_id = %s", (target_order_id,))
                hist_row = cur.fetchone()
                assert hist_row is not None
                assert hist_row["driver_id"] == active_driver_id
                assert hist_row["recipient_name"] == deliver_payload["recipient_name"]

        up_data = requests.get(f"{BASE_URL}/driver/my-route", headers=drv1_headers).json()
        assert up_data["completed_stops"] == initial_completed + 1
        assert up_data["remaining_stops"] == initial_remaining - 1
        assert up_data["progress_percent"] > 0.0

        drv_hist_res = requests.get(f"{BASE_URL}/driver/my-history", headers=drv1_headers)
        assert drv_hist_res.status_code == 200 and drv_hist_res.json()["count"] >= 1

        notif_res = requests.get(f"{BASE_URL}/notifications", headers=mgr_headers)
        assert notif_res.status_code == 200
        notifs = notif_res.json()["notifications"]
        assert any(target_order_id in (n.get("related_order_id") or "") or "Delivered" in n["title"] for n in notifs)

        assert requests.patch(f"{BASE_URL}/notifications/mark-all-read", headers=mgr_headers).status_code == 200

        mon_res = requests.get(f"{BASE_URL}/dashboard/monitoring", headers=mgr_headers)
        assert mon_res.status_code == 200
        mon_data = mon_res.json()
        assert mon_data["completed_deliveries"] >= 1 and len(mon_data["latest_activity"]) >= 1

        act_res = requests.get(f"{BASE_URL}/dashboard/activity", headers=mgr_headers)
        assert act_res.status_code == 200
        deliv_act = next((a for a in act_res.json() if a["type"] == "DELIVERY"), None)
        assert deliv_act is not None and active_driver_name in deliv_act["description"]
