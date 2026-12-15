import os
import requests

BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000/api")


def run_e2e_verification():
    h_resp = requests.get(f"{BASE_URL}/health")
    assert h_resp.status_code == 200, h_resp.text
    print(f"Health OK: {list(h_resp.json().get('engines', {}).keys())}")

    login_resp = requests.post(f"{BASE_URL}/auth/login", json={
        "email": "manager@mediroute.io",
        "password": "MediRoute2026!",
        "role": "MANAGER",
    })
    assert login_resp.status_code == 200, login_resp.text
    mgr_headers = {
        "Authorization": f"Bearer {login_resp.json()['access_token']}",
        "Content-Type": "application/json",
    }

    dash_resp = requests.get(f"{BASE_URL}/dashboard/summary", headers=mgr_headers)
    assert dash_resp.status_code == 200, dash_resp.text
    d_data = dash_resp.json()
    print(f"Dashboard: orders={d_data['total_orders']}, vehicles={d_data['total_vehicles']}, warehouse={d_data['warehouse_name']}")

    pharm_resp = requests.get(f"{BASE_URL}/pharmacies", headers=mgr_headers)
    assert pharm_resp.status_code == 200 and len(pharm_resp.json()) >= 5

    ord_resp = requests.post(
        f"{BASE_URL}/orders",
        json={
            "pharmacy_id": "PHARM-01",
            "total_weight_kg": 15.0,
            "priority": "HIGH",
            "delivery_window_start": "10:00:00",
            "delivery_window_end": "13:00:00",
            "notes": "Emergency insulin supplies for ICU",
            "items": [{"medicine_name": "Human Insulin 100IU", "quantity": 30, "unit_weight_kg": 0.5}],
        },
        headers=mgr_headers,
    )
    assert ord_resp.status_code in (200, 201), ord_resp.text

    assert requests.get(f"{BASE_URL}/drivers", headers=mgr_headers).status_code == 200
    assert requests.get(f"{BASE_URL}/vehicles", headers=mgr_headers).status_code == 200

    sched_resp = requests.post(
        f"{BASE_URL}/schedule/generate",
        json={
            "time_limit_seconds": 15,
            "force_replan": True,
            "trigger": "INITIAL_DISPATCH",
            "reason": "E2E daily dispatch run",
        },
        headers=mgr_headers,
    )
    assert sched_resp.status_code == 200, sched_resp.text
    sched_data = sched_resp.json()
    assert sched_data["status"] == "FEASIBLE"

    c_checks = sched_data.get("constraint_checks", [])
    assert len(c_checks) >= 8 and all(c["status"] == "PASS" for c in c_checks)

    routes = sched_data.get("routes", [])
    assert len(routes) >= 1
    r0 = routes[0]
    print(f"Dispatch ready: {len(routes)} routes, sample={r0['route_id']} ({r0['total_distance_km']}km)")

    tt_resp = requests.get(f"{BASE_URL}/schedule/timetable", headers=mgr_headers)
    assert tt_resp.status_code == 200, tt_resp.text

    driver_email_map = {"DRV-01": "rajesh@mediroute.io", "DRV-02": "anand@mediroute.io", "DRV-03": "suresh@mediroute.io"}
    drv_email = driver_email_map.get(r0["driver_id"], "suresh@mediroute.io")
    drv_login = requests.post(
        f"{BASE_URL}/auth/login",
        json={"email": drv_email, "password": "MediRoute2026!", "role": "DRIVER"},
    )
    assert drv_login.status_code == 200, drv_login.text
    drv_headers = {"Authorization": f"Bearer {drv_login.json()['access_token']}", "Content-Type": "application/json"}

    my_route_resp = requests.get(f"{BASE_URL}/driver/my-route", headers=drv_headers)
    assert my_route_resp.status_code == 200
    my_route = my_route_resp.json()
    assert my_route["has_active_route"] is True
    first_stop = my_route["stops"][0]

    deliv_resp = requests.patch(
        f"{BASE_URL}/driver/stops/{first_stop['stop_id']}/deliver",
        json={"recipient_name": "Dr. Manjunath (Chief Pharmacist)", "delivery_notes": "E2E verified handover"},
        headers=drv_headers,
    )
    assert deliv_resp.status_code in (200, 409), deliv_resp.text

    updated_route = requests.get(f"{BASE_URL}/driver/my-route", headers=drv_headers).json()
    completed_stops = [s for s in updated_route["stops"] if s["delivery_status"] == "DELIVERED"]
    assert len(completed_stops) >= 1

    notif_resp = requests.get(f"{BASE_URL}/notifications", headers=mgr_headers)
    assert notif_resp.status_code == 200 and len(notif_resp.json().get("notifications", [])) >= 1

    fail_replan_resp = requests.post(
        f"{BASE_URL}/schedule/replan",
        json={
            "time_limit_seconds": 15,
            "trigger": "CAPACITY_CHANGED",
            "reason": "Massive emergency payload exceeding all fleet capacity.",
            "test_scenario": "INSUFFICIENT_CAPACITY",
        },
        headers=mgr_headers,
    )
    assert fail_replan_resp.status_code == 200
    fail_data = fail_replan_resp.json()
    assert fail_data["status"] == "INFEASIBLE" and fail_data["preserves_previous_schedule"] is True

    route_check_resp = requests.get(f"{BASE_URL}/driver/my-route", headers=drv_headers)
    assert route_check_resp.status_code == 200 and route_check_resp.json()["has_active_route"] is True

    replan_resp = requests.post(
        f"{BASE_URL}/schedule/replan",
        json={
            "time_limit_seconds": 15,
            "trigger": "NEW_ORDER_ADDED",
            "reason": "Urgent neonatal medicine order added to Hubballi dispatch.",
        },
        headers=mgr_headers,
    )
    assert replan_resp.status_code == 200
    assert replan_resp.json()["status"] == "FEASIBLE"
    print("E2E workflow checks passed.")


if __name__ == "__main__":
    run_e2e_verification()
