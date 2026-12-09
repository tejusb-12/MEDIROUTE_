"""
MEDIROUTE — Phase 8: Driver Operations and Delivery Notifications Test Suite
Tests the complete 9-step end-to-end lifecycle:
1. Manager generates a schedule.
2. Route is saved in MySQL.
3. Driver logs in and retrieves identity from backend.
4. Driver sees their assigned route (isolation verified).
5. Driver completes a delivery (security check: forbidden on other drivers' stops).
6. Database is updated (route_stops, orders, delivery_history).
7. Route progress changes (completed count, remaining count, percent).
8. Manager receives a notification.
9. Manager sees the completed delivery in monitoring and activity feeds.
"""

import pytest
import requests
import sys
import os
from typing import Dict, Any

sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))
from core.dependencies import get_db

BASE_URL = "http://127.0.0.1:8000/api"


@pytest.fixture(autouse=True)
def reset_db_state():
    """Resets orders and routes to clean pending state for idempotent test runs."""
    db = get_db()
    with db.get_connection() as conn:
        with conn.cursor() as cur:
            # Clear test routes and assignments
            cur.execute("DELETE FROM active_order_assignments")
            cur.execute("DELETE FROM route_stops")
            cur.execute("DELETE FROM routes")
            # Reset seed orders to PENDING
            cur.execute("UPDATE orders SET status = 'PENDING'")
    yield


class TestPhase8DriverOperationsWorkflow:

    def test_complete_9_step_driver_delivery_workflow(self):
        # ---------------------------------------------------------------------
        # STEP 1: Manager Logs in & Generates Schedule
        # ---------------------------------------------------------------------
        mgr_login = requests.post(
            f"{BASE_URL}/auth/login",
            json={"email": "manager@mediroute.io", "password": "MediRoute2026!", "role": "MANAGER"},
        )
        assert mgr_login.status_code == 200, f"Manager login failed: {mgr_login.text}"
        mgr_token = mgr_login.json()["access_token"]
        mgr_headers = {"Authorization": f"Bearer {mgr_token}"}

        # Manager generates schedule via Engine 2 DAA solver
        sched_res = requests.post(
            f"{BASE_URL}/schedule/generate",
            json={"time_limit_seconds": 15},
            headers=mgr_headers,
        )
        assert sched_res.status_code == 200
        sched_data = sched_res.json()
        assert sched_data["status"] == "FEASIBLE"
        assert len(sched_data["routes"]) >= 1

        # ---------------------------------------------------------------------
        # STEP 2: Route is Saved in MySQL (Engine 3 DBMS)
        # ---------------------------------------------------------------------
        db = get_db()
        with db.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT COUNT(*) AS c FROM routes WHERE route_status = 'PLANNED'")
                routes_count = cur.fetchone()["c"]
                assert routes_count >= 1, "Routes were not saved in MySQL"

                cur.execute("SELECT COUNT(*) AS c FROM route_stops WHERE delivery_status = 'SCHEDULED'")
                stops_count = cur.fetchone()["c"]
                assert stops_count >= 1, "Route stops were not saved in MySQL"

        # ---------------------------------------------------------------------
        # STEP 3: Driver Logs In & Identity Retrieved from Backend
        # ---------------------------------------------------------------------
        # Dynamically determine the driver who was assigned an active route
        with db.get_connection() as conn:
            with conn.cursor() as cur:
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
        assert drv1_login.status_code == 200, f"Driver login failed: {drv1_login.text}"
        drv1_token = drv1_login.json()["access_token"]
        drv1_headers = {"Authorization": f"Bearer {drv1_token}"}

        # Identity check via /api/auth/me
        me_res = requests.get(f"{BASE_URL}/auth/me", headers=drv1_headers)
        assert me_res.status_code == 200
        assert me_res.json()["name"] == active_driver_name
        assert me_res.json()["role"] == "DRIVER"

        # Driver profile check via /api/driver/my-profile
        prof_res = requests.get(f"{BASE_URL}/driver/my-profile", headers=drv1_headers)
        assert prof_res.status_code == 200
        prof_data = prof_res.json()
        assert prof_data["driver_id"] == active_driver_id
        assert prof_data["assigned_vehicle"] is not None

        # ---------------------------------------------------------------------
        # STEP 4: Driver Sees Assigned Route (Strict Isolation Verified)
        # ---------------------------------------------------------------------
        route_res = requests.get(f"{BASE_URL}/driver/my-route", headers=drv1_headers)
        assert route_res.status_code == 200
        route_data = route_res.json()
        assert route_data["has_active_route"] is True
        assert route_data["route"]["driver_id"] == active_driver_id
        assert len(route_data["stops"]) >= 1

        initial_total_stops = route_data["total_stops"]
        initial_completed = route_data["completed_stops"]
        initial_remaining = route_data["remaining_stops"]
        assert initial_remaining > 0

        # Target first stop for delivery
        target_stop = route_data["stops"][0]
        target_stop_id = target_stop["stop_id"]
        target_order_id = target_stop["order_id"]
        target_pharmacy_name = target_stop["pharmacy_name"]

        # ---------------------------------------------------------------------
        # SECURITY CHECK: Unauthorized Driver Cannot Mark Target Stop (403 Forbidden)
        # ---------------------------------------------------------------------
        unauthorized_email = "anand@mediroute.io" if active_driver_id != "DRV-02" else "suresh@mediroute.io"
        drv2_login = requests.post(
            f"{BASE_URL}/auth/login",
            json={"email": unauthorized_email, "password": "MediRoute2026!", "role": "DRIVER"},
        )
        assert drv2_login.status_code == 200
        drv2_token = drv2_login.json()["access_token"]
        drv2_headers = {"Authorization": f"Bearer {drv2_token}"}

        unauthorized_res = requests.patch(
            f"{BASE_URL}/driver/stops/{target_stop_id}/deliver",
            json={"recipient_name": "Intruder Pharmacist", "delivery_notes": "Unauthorized attempt"},
            headers=drv2_headers,
        )
        assert unauthorized_res.status_code == 403, "Security flaw: unauthorized driver marked stop!"

        # ---------------------------------------------------------------------
        # STEP 5: Driver Completes Delivery
        # ---------------------------------------------------------------------
        deliver_payload = {
            "recipient_name": "Dr. Basavaraj K. (Chief Pharmacist)",
            "delivery_notes": "All medicine consignments verified intact. Cold-chain seal checked at 4°C.",
        }
        deliv_res = requests.patch(
            f"{BASE_URL}/driver/stops/{target_stop_id}/deliver",
            json=deliver_payload,
            headers=drv1_headers,
        )
        assert deliv_res.status_code == 200
        deliv_data = deliv_res.json()
        assert deliv_data["status"] == "success"
        assert deliv_data["stop_id"] == target_stop_id

        # Duplicate delivery prevention check
        dup_res = requests.patch(
            f"{BASE_URL}/driver/stops/{target_stop_id}/deliver",
            json=deliver_payload,
            headers=drv1_headers,
        )
        assert dup_res.status_code == 200
        assert dup_res.json()["status"] == "already_delivered"

        # ---------------------------------------------------------------------
        # STEP 6: Database is Updated in MySQL
        # ---------------------------------------------------------------------
        with db.get_connection() as conn:
            with conn.cursor() as cur:
                # Stop is DELIVERED
                cur.execute("SELECT delivery_status, recipient_name, completion_timestamp FROM route_stops WHERE stop_id = %s", (target_stop_id,))
                stop_row = cur.fetchone()
                assert stop_row["delivery_status"] == "DELIVERED"
                assert "Basavaraj" in stop_row["recipient_name"]
                assert stop_row["completion_timestamp"] is not None

                # Order is DELIVERED
                cur.execute("SELECT status FROM orders WHERE order_id = %s", (target_order_id,))
                ord_row = cur.fetchone()
                assert ord_row["status"] == "DELIVERED"

                # Permanent delivery_history audit entry created
                cur.execute("SELECT * FROM delivery_history WHERE order_id = %s", (target_order_id,))
                hist_row = cur.fetchone()
                assert hist_row is not None
                assert hist_row["driver_id"] == active_driver_id
                assert hist_row["recipient_name"] == deliver_payload["recipient_name"]

        # ---------------------------------------------------------------------
        # STEP 7: Route Progress Changes
        # ---------------------------------------------------------------------
        updated_route_res = requests.get(f"{BASE_URL}/driver/my-route", headers=drv1_headers)
        assert updated_route_res.status_code == 200
        up_data = updated_route_res.json()
        assert up_data["completed_stops"] == initial_completed + 1
        assert up_data["remaining_stops"] == initial_remaining - 1
        assert up_data["progress_percent"] > 0.0

        # Check delivery history endpoint for driver
        drv_hist_res = requests.get(f"{BASE_URL}/driver/my-history", headers=drv1_headers)
        assert drv_hist_res.status_code == 200
        assert drv_hist_res.json()["count"] >= 1

        # ---------------------------------------------------------------------
        # STEP 8: Manager Receives Notification
        # ---------------------------------------------------------------------
        notif_res = requests.get(f"{BASE_URL}/notifications", headers=mgr_headers)
        assert notif_res.status_code == 200
        notifs = notif_res.json()["notifications"]
        delivery_notif = next(
            (n for n in notifs if target_order_id in (n.get("related_order_id") or "") or "Delivered" in n["title"]),
            None,
        )
        assert delivery_notif is not None, "Manager did not receive delivery completed notification!"

        # Mark all read test
        mark_res = requests.patch(f"{BASE_URL}/notifications/mark-all-read", headers=mgr_headers)
        assert mark_res.status_code == 200

        # ---------------------------------------------------------------------
        # STEP 9: Manager Sees Completed Delivery in Monitoring & Activity
        # ---------------------------------------------------------------------
        mon_res = requests.get(f"{BASE_URL}/dashboard/monitoring", headers=mgr_headers)
        assert mon_res.status_code == 200
        mon_data = mon_res.json()
        assert mon_data["completed_deliveries"] >= 1
        assert len(mon_data["latest_activity"]) >= 1

        # Verify activity feed contains the handover
        act_res = requests.get(f"{BASE_URL}/dashboard/activity", headers=mgr_headers)
        assert act_res.status_code == 200
        activities = act_res.json()
        deliv_act = next((a for a in activities if a["type"] == "DELIVERY"), None)
        assert deliv_act is not None
        assert active_driver_name in deliv_act["description"]
