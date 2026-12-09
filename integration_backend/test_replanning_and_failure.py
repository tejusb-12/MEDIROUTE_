"""
MEDIROUTE — Phase 9 Test Suite
test_replanning_and_failure.py: Dynamic Replanning, Completed Delivery Protection,
Failed Replanning Safety Locks, and Operational Error Handling.
"""

import pytest
import requests
import time
import os
import sys
from datetime import date
from typing import Dict, Any

base_dir = os.path.abspath(os.path.dirname(__file__))
sys.path.extend([
    os.path.abspath(os.path.join(base_dir, "..", "engine3_dbms")),
    os.path.abspath(os.path.join(base_dir, "..", "engine2_daa")),
])
from db_client import MediRouteDatabase

BASE_URL = "http://127.0.0.1:8000/api"


@pytest.fixture(scope="module")
def db():
    return MediRouteDatabase()


@pytest.fixture(autouse=True, scope="module")
def reset_db_state(db):
    """Resets orders and routes to clean seeded state before running test suite."""
    with db.get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM order_items WHERE order_id LIKE 'ORD-TEST-%' OR order_id LIKE 'ORD-URGENT-%'")
            cur.execute("DELETE FROM orders WHERE order_id LIKE 'ORD-TEST-%' OR order_id LIKE 'ORD-URGENT-%'")
            cur.execute("UPDATE orders SET status = 'PENDING' WHERE order_id LIKE 'ORD-%'")
            cur.execute("DELETE FROM active_order_assignments")
            cur.execute("DELETE FROM route_stops")
            cur.execute("DELETE FROM routes")
            cur.execute("DELETE FROM schedule_history")
            cur.execute("DELETE FROM delivery_history WHERE recipient_name LIKE '%Manjunath%'")
    yield


@pytest.fixture(scope="module")
def manager_token():
    login_resp = requests.post(
        f"{BASE_URL}/auth/login",
        json={"email": "manager@mediroute.io", "password": "MediRoute2026!", "role": "MANAGER"},
    )
    assert login_resp.status_code == 200, f"Manager login failed: {login_resp.text}"
    return login_resp.json()["access_token"]


@pytest.fixture(scope="module")
def mgr_headers(manager_token):
    return {"Authorization": f"Bearer {manager_token}", "Content-Type": "application/json"}


@pytest.fixture
def drv_headers(db):
    driver_email = "rajesh@mediroute.io"
    with db.get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT u.email FROM routes r
                JOIN drivers d ON d.driver_id = r.driver_id
                JOIN users u ON u.user_id = d.user_id
                WHERE r.route_status IN ('PLANNED', 'IN_TRANSIT')
                ORDER BY r.schedule_date DESC, r.generation_timestamp DESC
                LIMIT 1
            """)
            row = cur.fetchone()
            if row:
                driver_email = row["email"]
    login_resp = requests.post(
        f"{BASE_URL}/auth/login",
        json={"email": driver_email, "password": "MediRoute2026!", "role": "DRIVER"},
    )
    assert login_resp.status_code == 200, f"Driver login failed: {login_resp.text}"
    token = login_resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}


# -----------------------------------------------------------------------------
# 1. INITIAL SCHEDULE GENERATION & VERSION 1 PERSISTENCE
# -----------------------------------------------------------------------------
def test_initial_generation_and_history_persistence(mgr_headers, db):
    """
    Verifies that initial schedule generation creates Version 1 in schedule_history,
    commits routes to MySQL, and dispatches manager notifications.
    """
    resp = requests.post(
        f"{BASE_URL}/schedule/generate",
        json={
            "time_limit_seconds": 15,
            "force_replan": True,
            "trigger": "INITIAL_DISPATCH",
            "reason": "Initial daily morning dispatch.",
        },
        headers=mgr_headers,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "FEASIBLE"
    assert len(data["routes"]) >= 1
    assert data["assigned_orders_count"] >= 1

    # Verify database persistence in MySQL
    with db.get_connection() as conn:
        with conn.cursor() as cur:
            # Check routes table
            cur.execute("SELECT COUNT(*) AS cnt FROM routes WHERE schedule_date = %s", (date.today(),))
            r_cnt = cur.fetchone()["cnt"]
            assert r_cnt >= 1

            # Check schedule_history table
            cur.execute("""
                SELECT * FROM schedule_history
                WHERE schedule_date = %s AND generation_status = 'APPLIED'
                ORDER BY schedule_version DESC LIMIT 1
            """, (date.today(),))
            hist = cur.fetchone()
            assert hist is not None
            assert hist["schedule_version"] >= 1
            assert hist["routes_count"] == len(data["routes"])
            assert hist["assigned_orders_count"] == data["assigned_orders_count"]
            assert hist["replan_trigger"] == "INITIAL_DISPATCH"
            assert hist["routes_snapshot"] is not None


# -----------------------------------------------------------------------------
# 2. COMPLETED DELIVERY PROTECTION DURING REPLANNING
# -----------------------------------------------------------------------------
def test_completed_delivery_protection_during_replan(mgr_headers, drv_headers, db):
    """
    CRITICAL INVARIANT TEST:
    1. Mark a stop as DELIVERED by the driver.
    2. Confirm stop status is DELIVERED, order status is DELIVERED, delivery_history has permanent record.
    3. Trigger a dynamic replan (e.g. NEW_ORDER_ADDED).
    4. Verify that the completed delivery record, stop, and timestamp remain 100% INTACT.
    5. Verify only pending consignments were replanned.
    """
    # 1. Fetch driver route and first stop
    route_resp = requests.get(f"{BASE_URL}/driver/my-route", headers=drv_headers)
    assert route_resp.status_code == 200
    route_data = route_resp.json()
    assert route_data["has_active_route"] is True
    assert len(route_data["stops"]) >= 1

    target_stop = route_data["stops"][0]
    target_stop_id = target_stop["stop_id"]
    target_order_id = target_stop["order_id"]

    # 2. Mark this stop as DELIVERED
    deliv_resp = requests.patch(
        f"{BASE_URL}/driver/stops/{target_stop_id}/deliver",
        json={"recipient_name": "Dr. Manjunath (Chief Pharmacist)", "delivery_notes": "Insulin delivered intact at 4C."},
        headers=drv_headers,
    )
    assert deliv_resp.status_code in (200, 409)

    # Verify delivered state in DBMS
    with db.get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT delivery_status, completion_timestamp, recipient_name FROM route_stops WHERE stop_id = %s", (target_stop_id,))
            stop_row = cur.fetchone()
            assert stop_row["delivery_status"] == "DELIVERED"
            assert stop_row["completion_timestamp"] is not None
            saved_timestamp = str(stop_row["completion_timestamp"])

            # Verify order status
            if target_order_id:
                cur.execute("SELECT status FROM orders WHERE order_id = %s", (target_order_id,))
                ord_row = cur.fetchone()
                assert ord_row["status"] == "DELIVERED"

            # Verify delivery_history audit entry
            if target_order_id:
                cur.execute("SELECT * FROM delivery_history WHERE order_id = %s", (target_order_id,))
                hist_row = cur.fetchone()
                assert hist_row is not None
                assert "Manjunath" in hist_row["recipient_name"]

    # 3. TRIGGER DYNAMIC REPLAN
    replan_resp = requests.post(
        f"{BASE_URL}/schedule/replan",
        json={
            "time_limit_seconds": 15,
            "trigger": "NEW_ORDER_ADDED",
            "reason": "Emergency plasma box added to Hubballi dispatch.",
        },
        headers=mgr_headers,
    )
    assert replan_resp.status_code == 200
    replan_data = replan_resp.json()
    assert replan_data["status"] == "FEASIBLE"

    # 4. VERIFY COMPLETED DELIVERY PROTECTION INVARIANT
    with db.get_connection() as conn:
        with conn.cursor() as cur:
            # Completed stop MUST NOT be deleted or reverted to SCHEDULED
            cur.execute("SELECT delivery_status, completion_timestamp, recipient_name FROM route_stops WHERE stop_id = %s", (target_stop_id,))
            protected_stop = cur.fetchone()
            assert protected_stop is not None, "Violation: Delivered stop was silently deleted during replan!"
            assert protected_stop["delivery_status"] == "DELIVERED", "Violation: Delivered stop was reverted!"
            assert str(protected_stop["completion_timestamp"]) == saved_timestamp, "Violation: Timestamp altered!"

            # Order must remain DELIVERED
            if target_order_id:
                cur.execute("SELECT status FROM orders WHERE order_id = %s", (target_order_id,))
                assert cur.fetchone()["status"] == "DELIVERED"

                # Delivery history must remain intact
                cur.execute("SELECT COUNT(*) AS cnt FROM delivery_history WHERE order_id = %s", (target_order_id,))
                assert cur.fetchone()["cnt"] >= 1


# -----------------------------------------------------------------------------
# 3. ALL SEVEN REPLANNING TRIGGERS
# -----------------------------------------------------------------------------
@pytest.mark.parametrize("trigger_name,reason_text,extra_fields", [
    ("NEW_ORDER_ADDED", "Urgent neonatal medicine order added.", {}),
    ("ORDER_CANCELLED", "Order cancelled by clinic.", {"affected_order_id": "ORD-DHW-05"}),
    ("DRIVER_UNAVAILABLE", "Driver Suresh called in sick.", {"affected_driver_id": "DRV-03"}),
    ("VEHICLE_UNAVAILABLE", "Mini Tempo VEH-02 tyre puncture.", {"affected_vehicle_id": "VEH-02"}),
    ("CAPACITY_CHANGED", "Vehicle payload downrated due to weather.", {"affected_vehicle_id": "VEH-01"}),
    ("TIME_WINDOW_CHANGED", "Pharmacy requested afternoon delivery window.", {"affected_pharmacy_id": "PHARM-01"}),
    ("COORDINATES_CHANGED", "Pharmacy entrance relocated to PB Road.", {"affected_pharmacy_id": "PHARM-02"}),
    ("MANUAL_REPLAN", "Manual re-optimization requested by Command Centre.", {}),
])
def test_replanning_triggers(mgr_headers, trigger_name, reason_text, extra_fields):
    """Verifies that all 7 replanning triggers are accepted and handled by the pipeline."""
    payload = {
        "time_limit_seconds": 15,
        "trigger": trigger_name,
        "reason": reason_text,
        **extra_fields,
    }
    resp = requests.post(f"{BASE_URL}/schedule/replan", json=payload, headers=mgr_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] in ("FEASIBLE", "INFEASIBLE")
    assert len(data["stages"]) == 12


# -----------------------------------------------------------------------------
# 4. FAILED REPLANNING & SAFETY LOCK INVARIANT
# -----------------------------------------------------------------------------
def test_failed_replanning_preserves_valid_schedule(mgr_headers, drv_headers, db):
    """
    SAFETY LOCK TEST:
    1. Snapshot active routes and stops in MySQL.
    2. Attempt replan with an impossible constraint (INSUFFICIENT_CAPACITY: 4,500kg).
    3. Verify replan response is INFEASIBLE with preserves_previous_schedule = True.
    4. Verify schedule_history logs INFEASIBLE.
    5. Verify active MySQL routes and stops were NOT deleted or modified!
    6. Verify drivers still see their valid active route.
    """
    # 1. Snapshot valid routes count before failure
    with db.get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT route_id, total_distance_km FROM routes WHERE schedule_date = %s", (date.today(),))
            before_routes = cur.fetchall()
            assert len(before_routes) >= 1
            before_route_ids = [r["route_id"] for r in before_routes]

    # 2. Trigger failed replan with impossible constraint
    fail_resp = requests.post(
        f"{BASE_URL}/schedule/replan",
        json={
            "time_limit_seconds": 15,
            "trigger": "CAPACITY_CHANGED",
            "reason": "Massive emergency payload exceeding all fleet capacity.",
            "test_scenario": "INSUFFICIENT_CAPACITY",
        },
        headers=mgr_headers,
    )
    assert fail_resp.status_code == 200
    fail_data = fail_resp.json()
    assert fail_data["status"] == "INFEASIBLE"
    assert fail_data["preserves_previous_schedule"] is True
    assert len(fail_data["diagnostics"]) >= 1
    assert "CAPACITY_DEFICIT" in fail_data["diagnostics"][0]

    # 3. Verify schedule_history recorded the INFEASIBLE run
    with db.get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT * FROM schedule_history
                WHERE schedule_date = %s AND generation_status = 'INFEASIBLE'
                ORDER BY schedule_version DESC LIMIT 1
            """, (date.today(),))
            fail_hist = cur.fetchone()
            assert fail_hist is not None
            assert fail_hist["generation_status"] == "INFEASIBLE"
            assert fail_hist["replan_trigger"] == "CAPACITY_CHANGED"

            # 4. CRITICAL INVARIANT: Verify previous valid routes in MySQL remain 100% INTACT!
            cur.execute("SELECT route_id FROM routes WHERE schedule_date = %s", (date.today(),))
            after_routes = cur.fetchall()
            after_route_ids = [r["route_id"] for r in after_routes]
            assert set(after_route_ids) == set(before_route_ids), "Violation: Previous valid routes were overwritten on failure!"

    # 5. Verify driver still sees their valid committed route (zero uncommitted routes)
    drv_route = requests.get(f"{BASE_URL}/driver/my-route", headers=drv_headers)
    assert drv_route.status_code == 200
    assert drv_route.json()["has_active_route"] is True


# -----------------------------------------------------------------------------
# 5. OPERATIONAL ERROR STATES HANDLING
# -----------------------------------------------------------------------------
def test_missing_coordinates_data_integrity_error(mgr_headers):
    """Verifies that missing pharmacy coordinates halt with descriptive DATA_INTEGRITY_ERROR."""
    resp = requests.post(
        f"{BASE_URL}/schedule/validate-pipeline",
        json={"time_limit_seconds": 15, "test_scenario": "MISSING_PHARMACY_COORDINATES"},
        headers=mgr_headers,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ERROR"
    assert data["failure_type"] == "DATA_INTEGRITY_ERROR"
    assert any("COORDINATES_MISSING" in d for d in data["diagnostics"])


def test_routing_provider_fallback(mgr_headers):
    """Verifies that routing provider failure engages verified PB Road matrix fallback without crashing."""
    resp = requests.post(
        f"{BASE_URL}/schedule/validate-pipeline",
        json={"time_limit_seconds": 15, "test_scenario": "ROUTING_PROVIDER_FAILURE"},
        headers=mgr_headers,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "FEASIBLE"
    stage8 = next(s for s in data["stages"] if s["stage_id"] == "BUILD_MATRICES")
    assert stage8["status"] == "WARNING"
    assert "fallback" in stage8["message"].lower()


def test_impossible_time_windows(mgr_headers):
    """Verifies that unreachable pharmacy delivery windows are caught in Stage 9."""
    resp = requests.post(
        f"{BASE_URL}/schedule/validate-pipeline",
        json={"time_limit_seconds": 15, "test_scenario": "IMPOSSIBLE_TIME_WINDOW"},
        headers=mgr_headers,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "INFEASIBLE"
    assert any("WINDOW_UNREACHABLE" in d for d in data["diagnostics"])


def test_solver_timeout_handling(mgr_headers):
    """Verifies that solver timeout is diagnosed cleanly."""
    resp = requests.post(
        f"{BASE_URL}/schedule/validate-pipeline",
        json={"time_limit_seconds": 15, "test_scenario": "SOLVER_TIMEOUT"},
        headers=mgr_headers,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "INFEASIBLE"
    assert any("SOLVER_TIMEOUT" in d for d in data["diagnostics"])


def test_duplicate_delivery_handover_rejection(db):
    """Verifies duplicate delivery request handling."""
    with db.get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT rs.stop_id, u.email
                FROM route_stops rs
                JOIN routes r ON r.route_id = rs.route_id
                JOIN drivers d ON d.driver_id = r.driver_id
                JOIN users u ON u.user_id = d.user_id
                WHERE rs.delivery_status = 'DELIVERED'
                LIMIT 1
            """)
            row = cur.fetchone()
            if row:
                deliv_stop_id = row["stop_id"]
                drv_login = requests.post(f"{BASE_URL}/auth/login", json={"email": row["email"], "password": "MediRoute2026!", "role": "DRIVER"})
                if drv_login.status_code == 200:
                    headers = {"Authorization": f"Bearer {drv_login.json()['access_token']}"}
                    resp = requests.patch(
                        f"{BASE_URL}/driver/stops/{deliv_stop_id}/deliver",
                        json={"recipient_name": "Pharmacist", "delivery_notes": "Duplicate attempt"},
                        headers=headers,
                    )
                    assert resp.status_code in (200, 409)
                    if resp.status_code == 200:
                        assert resp.json()["status"] == "already_delivered"


def test_unauthenticated_access_rejection():
    """Verifies that authentication failure returns 401 without leaking internal secrets."""
    resp = requests.post(f"{BASE_URL}/schedule/replan", json={"trigger": "MANUAL_REPLAN"})
    assert resp.status_code in (401, 403)


# -----------------------------------------------------------------------------
# 6. SCHEDULE HISTORY INSPECTION ENDPOINTS
# -----------------------------------------------------------------------------
def test_schedule_history_endpoints(mgr_headers):
    """Verifies GET /schedule/history and GET /schedule/history/{id} allow manager inspection."""
    hist_resp = requests.get(f"{BASE_URL}/schedule/history?limit=20", headers=mgr_headers)
    assert hist_resp.status_code == 200
    hist_data = hist_resp.json()
    assert "history" in hist_data
    assert len(hist_data["history"]) >= 1

    first_item = hist_data["history"][0]
    assert "schedule_id" in first_item
    assert "schedule_version" in first_item
    assert "generation_status" in first_item
    assert "replan_trigger" in first_item

    # Detail inspection endpoint
    detail_resp = requests.get(f"{BASE_URL}/schedule/history/{first_item['schedule_id']}", headers=mgr_headers)
    assert detail_resp.status_code == 200
    detail_data = detail_resp.json()
    assert detail_data["schedule_id"] == first_item["schedule_id"]
    assert "routes" in detail_data
