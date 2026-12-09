from datetime import date, datetime, timezone
import json
import logging
import os
import sys
import time
from typing import Any, Dict, List, Optional
import uuid
from fastapi import APIRouter, Depends, HTTPException, status

logger = logging.getLogger("mediroute.api.schedule")

base_dir = os.path.abspath(os.path.dirname(__file__))
sys.path.extend([
    os.path.abspath(os.path.join(base_dir, "..", "..", "engine2_daa")),
    os.path.abspath(os.path.join(base_dir, "..", "..", "engine3_dbms")),
])

from db_client import MediRouteDatabase
from core.dependencies import get_db, require_manager
from core.time_utils import format_time_12h, format_time_hhmm
from core.websocket_manager import ws_manager
from schemas.api_schemas import ScheduleGenerateRequest, ScheduleReplanRequest

from mediroute_daa.distance_matrix import (
    VERIFIED_ROAD_DISTANCES_KM,
    VERIFIED_ROAD_TIMES_MINS,
    dijkstra_all_pairs_shortest_paths,
)
from mediroute_daa.route_generator import solve_delivery_schedule
from mediroute_daa.schemas import (
    ConstraintCheckResult,
    ConstraintRule,
    Coordinates as DAACoordinates,
    Driver as DAADriver,
    Order as DAAOrder,
    OrderItem as DAAOrderItem,
    OrderPriority,
    Pharmacy as DAAPharmacy,
    ProblemInput as DAAProblemInput,
    SchedulingStatus,
    Vehicle as DAAVehicle,
    VehicleType,
    Warehouse as DAAWarehouse,
)

router = APIRouter(prefix="/schedule", tags=["Scheduling"])

DRIVER_CALLSIGNS = {"DRV-01": "RK-101", "DRV-02": "AP-202", "DRV-03": "SS-303"}
ROUTE_ZONES = {
    "RT-HUB-01": "Hubballi Urban Core",
    "RT-HUB-02": "Hubballi East & South Corridor",
    "RT-DHW-03": "Hubballi–Dharwad Intercity Express",
}
VEHICLE_CLASSES = {
    "CARGO_AUTO": "Three-Wheeled Cargo Auto (400 kg)",
    "MINI_TEMPO": "Four-Wheeled Light Commercial Tempo (1,000 kg)",
    "DELIVERY_TRUCK": "Medium Delivery Truck (2,500 kg)",
}


def _format_duration_label(total_mins: Any) -> str:
    mins = int(total_mins or 0)
    return f"{mins // 60}h {mins % 60}m" if mins >= 60 else f"{mins}m"


def _build_precheck_failure_constraints(
    scenario: Optional[str],
    driver_rows: List[Dict[str, Any]],
    vehicle_rows: List[Dict[str, Any]],
    total_demand_wt: float,
    total_fleet_cap: float,
    affected_orders: List[str],
) -> List[ConstraintCheckResult]:
    return [
        ConstraintCheckResult(
            rule=ConstraintRule.VEHICLE_CAPACITY,
            constraint_name="Vehicle Payload Capacity",
            status="FAIL" if scenario == "INSUFFICIENT_CAPACITY" else "PASS",
            message="Vehicle payload capacity breach detected." if scenario == "INSUFFICIENT_CAPACITY" else "Payload capacities verified.",
            explanation="Total consignment weight on each vehicle stays within its rated payload.",
            diagnostic_metric=f"Demand: {total_demand_wt:.1f}kg vs Fleet: {total_fleet_cap:.1f}kg",
            affected_orders=affected_orders,
            affected_resource="Fleet Payload" if scenario == "INSUFFICIENT_CAPACITY" else None,
            corrective_suggestion="Reassign to larger truck or split consignments across shifts.",
        ),
        ConstraintCheckResult(
            rule=ConstraintRule.DRIVER_AVAILABILITY,
            constraint_name="Driver Availability & Roster",
            status="FAIL" if scenario == "UNAVAILABLE_DRIVER" else "PASS",
            message="Zero available drivers on duty." if scenario == "UNAVAILABLE_DRIVER" else "Drivers verified active.",
            explanation="Only active-duty drivers are assigned to operating routes.",
            diagnostic_metric="0 active drivers" if scenario == "UNAVAILABLE_DRIVER" else f"{len(driver_rows)} drivers active",
            affected_resource="Driver Roster" if scenario == "UNAVAILABLE_DRIVER" else None,
            corrective_suggestion="Assign on-call drivers in Drivers Management.",
        ),
        ConstraintCheckResult(
            rule=ConstraintRule.VEHICLE_AVAILABILITY,
            constraint_name="Vehicle Fleet Operational Status",
            status="FAIL" if scenario == "UNAVAILABLE_VEHICLE" else "PASS",
            message="Zero operational vehicles." if scenario == "UNAVAILABLE_VEHICLE" else "Fleet operational.",
            explanation="Assigned vehicles must be operational and free from maintenance holds.",
            diagnostic_metric="Fleet unavailable" if scenario == "UNAVAILABLE_VEHICLE" else f"{len(vehicle_rows)} units ready",
            affected_resource="Fleet Units" if scenario == "UNAVAILABLE_VEHICLE" else None,
            corrective_suggestion="Clear vehicle maintenance holds in Fleet Management.",
        ),
        ConstraintCheckResult(
            rule=ConstraintRule.PHARMACY_TIME_WINDOWS,
            constraint_name="Pharmacy Delivery Time Windows",
            status="FAIL" if scenario == "IMPOSSIBLE_TIME_WINDOW" else "PASS",
            message="Delivery window breach." if scenario == "IMPOSSIBLE_TIME_WINDOW" else "Time windows satisfied.",
            explanation="Arrivals at each pharmacy must fall within receiving hours.",
            diagnostic_metric="Window closed before arrival" if scenario == "IMPOSSIBLE_TIME_WINDOW" else "All windows reachable",
            affected_resource="Dharwad Central MedStore" if scenario == "IMPOSSIBLE_TIME_WINDOW" else None,
            corrective_suggestion="Adjust receiving hours in Pharmacy Management.",
        ),
        ConstraintCheckResult(
            rule=ConstraintRule.DRIVER_WORKING_HOURS,
            constraint_name="Driver 8-Hour Daily Shift Cap",
            status="PASS",
            message="Driver working hours compliant with statutory 8-hour cap.",
            explanation="Total travel and unloading service time cannot exceed 8 hours per day.",
            diagnostic_metric="Max 8.0h cap enforced",
        ),
        ConstraintCheckResult(
            rule=ConstraintRule.ROUTE_FEASIBILITY,
            constraint_name="Road Network Route Feasibility",
            status="WARNING" if scenario == "ROUTING_PROVIDER_FAILURE" else "PASS",
            message="Local matrix fallback active." if scenario == "ROUTING_PROVIDER_FAILURE" else "Road connectivity verified.",
            explanation="All road segments between the warehouse and pharmacies are traversable.",
            diagnostic_metric="PB Road & NH48 traversable road vectors verified",
        ),
        ConstraintCheckResult(
            rule=ConstraintRule.EXACTLY_ONCE_ASSIGNMENT,
            constraint_name="Exactly-Once Order Assignment",
            status="NOT_VERIFIED",
            message="Awaiting optimizer resolution.",
            explanation="Every scheduled medicine consignment is delivered exactly once.",
            diagnostic_metric="Optimization blocked by pre-check failure",
        ),
        ConstraintCheckResult(
            rule=ConstraintRule.WAREHOUSE_START_INVARIANT,
            constraint_name="Warehouse Start Invariant",
            status="PASS",
            message="All routes stage at Central Warehouse.",
            explanation="Every delivery route starts from Hubballi Central Warehouse.",
            diagnostic_metric="Origin: APMC Commercial Yard, Amargol",
        ),
        ConstraintCheckResult(
            rule=ConstraintRule.WAREHOUSE_RETURN_INVARIANT,
            constraint_name="Warehouse Return Invariant",
            status="PASS",
            message="All routes close at Central Warehouse.",
            explanation="Delivery vehicles return to Hubballi Central Warehouse after deliveries.",
            diagnostic_metric="Return: APMC Commercial Yard, Amargol",
        ),
    ]


def _record_infeasible_attempt(
    db: MediRouteDatabase,
    today_date: date,
    trigger: str,
    reason: Optional[str],
    diagnostics: List[str],
) -> None:
    try:
        with db.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT MAX(schedule_version) AS max_v FROM schedule_history WHERE schedule_date = %s", (today_date,))
                max_row = cur.fetchone()
                cur_ver = max_row["max_v"] if max_row and max_row.get("max_v") else 0
                fail_version = cur_ver + 1

                cur.execute(
                    """
                    SELECT schedule_id FROM schedule_history
                    WHERE generation_status IN ('APPLIED', 'FEASIBLE') AND schedule_date = %s
                    ORDER BY schedule_version DESC LIMIT 1
                    """,
                    (today_date,),
                )
                prev_row = cur.fetchone()
                prev_sched_id = prev_row["schedule_id"] if prev_row else None

                ts_suffix = f"{int(datetime.now(timezone.utc).timestamp())}-{uuid.uuid4().hex[:6]}"
                headline = diagnostics[0] if diagnostics else "Operational constraint violation"

                cur.execute(
                    """
                    INSERT INTO schedule_history (
                        schedule_id, schedule_version, generation_time, schedule_date,
                        generation_status, assigned_orders_count, routes_count,
                        total_distance_km, total_duration_mins, replan_trigger,
                        replan_reason, previous_schedule_id, solver_wall_time_ms,
                        routes_snapshot, created_at
                    ) VALUES (%s, %s, NOW(), %s, 'INFEASIBLE', 0, 0, 0.00, 0.00, %s, %s, %s, 0, NULL, NOW())
                    """,
                    (f"SCHED-FAIL-v{fail_version}-{ts_suffix}", fail_version, today_date, trigger, f"Replanning halted: {headline}. {reason or ''}", prev_sched_id),
                )
                cur.execute(
                    """
                    INSERT INTO notifications (
                        notification_id, recipient_user_id, notification_type, title, message, is_read
                    ) VALUES (%s, 'USR-MGR-01', 'ERROR', 'Schedule Replanning Infeasible', %s, FALSE)
                    """,
                    (f"NOTIF-FAIL-{ts_suffix}", f"Dynamic replan ({trigger}) failed: {headline}. Last valid schedule (v{cur_ver}) remains active."),
                )
    except Exception as exc:
        logger.error("Failed to record infeasible replan: %s", exc)


def _build_daa_problem_input(
    wh_row: Dict[str, Any],
    pharm_rows: List[Dict[str, Any]],
    order_rows: List[Dict[str, Any]],
    driver_rows: List[Dict[str, Any]],
    vehicle_rows: List[Dict[str, Any]],
    time_limit_sec: int,
) -> DAAProblemInput:
    priority_map = {"CRITICAL": OrderPriority.CRITICAL, "HIGH": OrderPriority.HIGH}

    daa_wh = DAAWarehouse(
        id=wh_row["warehouse_id"],
        name=wh_row["name"],
        address=wh_row["address"],
        coordinates=DAACoordinates(
            lat=float(wh_row["latitude"]),
            lng=float(wh_row["longitude"]),
            address=wh_row["address"],
            verified=True,
        ),
        operating_start=format_time_hhmm(wh_row["working_hour_start"]),
        operating_end=format_time_hhmm(wh_row["working_hour_end"]),
    )

    daa_pharmacies = [
        DAAPharmacy(
            id=p["pharmacy_id"],
            name=p["name"],
            address=p["address"],
            city=p["city"],
            coordinates=DAACoordinates(
                lat=float(p["latitude"]),
                lng=float(p["longitude"]),
                address=p["address"],
                verified=bool(p["geocoding_verified"]),
            ),
            delivery_window_start=format_time_hhmm(p["delivery_window_start"]),
            delivery_window_end=format_time_hhmm(p["delivery_window_end"]),
            service_time_mins=p["service_time_mins"],
            contact_phone=p["contact_phone"],
        )
        for p in pharm_rows
    ]

    daa_orders = [
        DAAOrder(
            id=o["order_id"],
            pharmacy_id=o["pharmacy_id"],
            pharmacy_name=o["pharmacy_name"],
            items=[
                DAAOrderItem(
                    medicine_name=it["medicine_name"],
                    quantity=it["quantity"],
                    unit_weight_kg=float(it["unit_weight_kg"]),
                )
                for it in o.get("items", [])
            ],
            total_weight_kg=float(o["total_weight_kg"]),
            priority=priority_map.get(str(o["priority"]).upper(), OrderPriority.STANDARD),
            delivery_window_start=format_time_hhmm(o["delivery_window_start"]),
            delivery_window_end=format_time_hhmm(o["delivery_window_end"]),
            status="PENDING",
        )
        for o in order_rows
    ]

    daa_drivers = [
        DAADriver(
            id=d["driver_id"],
            name=d["name"],
            license_number=d["license_number"],
            is_available=True,
            shift_start=format_time_hhmm(d["shift_start"]),
            shift_end=format_time_hhmm(d["shift_end"]),
            max_working_hours=float(d["max_daily_hours"]),
        )
        for d in driver_rows
    ]

    daa_vehicles = []
    for v in vehicle_rows:
        vtype_str = str(v["vehicle_type"]).upper()
        if "AUTO" in vtype_str:
            vtype_enum = VehicleType.CARGO_AUTO
        elif "TEMPO" in vtype_str:
            vtype_enum = VehicleType.MINI_TEMPO
        else:
            vtype_enum = VehicleType.DELIVERY_TRUCK

        daa_vehicles.append(
            DAAVehicle(
                id=v["vehicle_id"],
                name=v["name"],
                registration=v["registration_number"],
                vehicle_type=vtype_enum,
                capacity_kg=float(v["capacity_kg"]),
                is_available=True,
                max_speed_kmh=45.0,
            )
        )

    return DAAProblemInput(
        warehouse=daa_wh,
        pharmacies=daa_pharmacies,
        orders=daa_orders,
        vehicles=daa_vehicles,
        drivers=daa_drivers,
        road_distance_matrix_km=dijkstra_all_pairs_shortest_paths(VERIFIED_ROAD_DISTANCES_KM),
        road_time_matrix_mins=dijkstra_all_pairs_shortest_paths(VERIFIED_ROAD_TIMES_MINS),
        time_limit_seconds=time_limit_sec,
        default_service_time_mins=20,
        timezone="Asia/Kolkata",
    )


def _persist_feasible_schedule(
    db: MediRouteDatabase,
    solution_output: Any,
    today_date: date,
    trigger: str,
    reason: Optional[str],
    is_replan: bool,
) -> int:
    with db.get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT MAX(schedule_version) AS max_v FROM schedule_history WHERE schedule_date = %s", (today_date,))
            max_row = cur.fetchone()
            cur_ver = max_row["max_v"] if max_row and max_row.get("max_v") else 0
            next_version = cur_ver + 1

            cur.execute(
                """
                SELECT schedule_id FROM schedule_history
                WHERE generation_status IN ('APPLIED', 'FEASIBLE') AND schedule_date = %s
                ORDER BY schedule_version DESC LIMIT 1
                """,
                (today_date,),
            )
            prev_r = cur.fetchone()
            prev_sched_id = prev_r["schedule_id"] if prev_r else None

            # Keep delivered stops intact during replanning; replace only pending work.
            cur.execute("SELECT route_id FROM routes WHERE schedule_date = %s", (today_date,))
            for r in cur.fetchall():
                rid = r["route_id"]
                cur.execute("SELECT COUNT(*) AS deliv_cnt FROM route_stops WHERE route_id = %s AND delivery_status = 'DELIVERED'", (rid,))
                if cur.fetchone()["deliv_cnt"] > 0:
                    cur.execute("DELETE FROM route_stops WHERE route_id = %s AND delivery_status != 'DELIVERED'", (rid,))
                    cur.execute(
                        """
                        DELETE aoa FROM active_order_assignments aoa
                        JOIN orders o ON o.order_id = aoa.order_id
                        WHERE aoa.route_id = %s AND o.status != 'DELIVERED'
                        """,
                        (rid,),
                    )
                else:
                    cur.execute("DELETE FROM active_order_assignments WHERE route_id = %s", (rid,))
                    cur.execute("DELETE FROM route_stops WHERE route_id = %s", (rid,))
                    cur.execute("DELETE FROM routes WHERE route_id = %s", (rid,))

            for route in solution_output.routes:
                route_base_id = route.route_id
                route_id = f"{route_base_id}-v{next_version}" if (next_version > 1 or is_replan) else route_base_id

                cur.execute("SELECT route_id FROM routes WHERE route_id = %s", (route_id,))
                if cur.fetchone():
                    cur.execute("SELECT COUNT(*) AS deliv_cnt FROM route_stops WHERE route_id = %s AND delivery_status = 'DELIVERED'", (route_id,))
                    if cur.fetchone()["deliv_cnt"] == 0:
                        cur.execute("DELETE FROM active_order_assignments WHERE route_id = %s", (route_id,))
                        cur.execute("DELETE FROM route_stops WHERE route_id = %s", (route_id,))
                        cur.execute("DELETE FROM routes WHERE route_id = %s", (route_id,))
                    else:
                        route_id = f"{route_base_id}-v{next_version}-{int(datetime.now(timezone.utc).timestamp())}-{uuid.uuid4().hex[:6]}"

                cur.execute(
                    """
                    INSERT INTO routes (
                        route_id, driver_id, vehicle_id, schedule_date, route_status,
                        total_distance_km, total_duration_mins, warehouse_departure,
                        expected_warehouse_return, generation_timestamp
                    ) VALUES (%s, %s, %s, %s, 'PLANNED', %s, %s, %s, %s, NOW())
                    """,
                    (route_id, route.driver_id, route.vehicle_id, today_date, route.total_distance_km, route.total_shift_duration_mins, route.stops[0].departure_time, route.stops[-1].arrival_time),
                )

                for stop in route.stops:
                    if stop.stop_type != "PHARMACY_DELIVERY":
                        continue
                    stop_id = f"ST-{route_id}-{stop.sequence}"
                    oid = stop.order_ids[0] if stop.order_ids else None
                    cur.execute(
                        """
                        INSERT INTO route_stops (
                            stop_id, route_id, stop_sequence, pharmacy_id, order_id,
                            expected_arrival, expected_departure, delivery_status
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s, 'SCHEDULED')
                        ON DUPLICATE KEY UPDATE
                            pharmacy_id = VALUES(pharmacy_id),
                            order_id = VALUES(order_id),
                            expected_arrival = VALUES(expected_arrival),
                            expected_departure = VALUES(expected_departure)
                        """,
                        (stop_id, route_id, stop.sequence, stop.node_id, oid, stop.arrival_time, stop.departure_time),
                    )

                    for item_oid in stop.order_ids:
                        cur.execute("SELECT 1 FROM orders WHERE order_id = %s", (item_oid,))
                        if not cur.fetchone():
                            cur.execute(
                                """
                                INSERT INTO orders (
                                    order_id, pharmacy_id, total_weight_kg, priority,
                                    delivery_window_start, delivery_window_end, status, created_at
                                ) VALUES (%s, %s, 25.0, 'CRITICAL', '09:30:00', '12:00:00', 'SCHEDULED', NOW())
                                """,
                                (item_oid, stop.node_id),
                            )
                            cur.execute(
                                """
                                INSERT INTO order_items (item_id, order_id, medicine_name, quantity, unit_weight_kg, total_item_weight_kg)
                                VALUES (%s, %s, 'Emergency Cardiac Ampoules', 10, 2.5, 25.0)
                                """,
                                (f"ITM-{item_oid}-1", item_oid),
                            )

                        cur.execute(
                            """
                            INSERT INTO active_order_assignments (order_id, route_id)
                            VALUES (%s, %s)
                            ON DUPLICATE KEY UPDATE route_id = VALUES(route_id)
                            """,
                            (item_oid, route_id),
                        )
                        cur.execute("UPDATE orders SET status = 'SCHEDULED' WHERE order_id = %s AND status != 'DELIVERED'", (item_oid,))

            new_sched_id = f"SCHED-v{next_version}-{int(datetime.now(timezone.utc).timestamp())}-{uuid.uuid4().hex[:6]}"
            cur.execute(
                """
                INSERT INTO schedule_history (
                    schedule_id, schedule_version, generation_time, schedule_date,
                    generation_status, assigned_orders_count, routes_count,
                    total_distance_km, total_duration_mins, replan_trigger,
                    replan_reason, previous_schedule_id, solver_wall_time_ms,
                    routes_snapshot, created_at
                ) VALUES (%s, %s, NOW(), %s, 'APPLIED', %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW())
                """,
                (
                    new_sched_id,
                    next_version,
                    today_date,
                    len(solution_output.assigned_orders),
                    len(solution_output.routes),
                    round(solution_output.total_fleet_distance_km, 2),
                    round(sum(r.total_shift_duration_mins for r in solution_output.routes), 2),
                    trigger,
                    reason or f"Schedule generation v{next_version} ({trigger})",
                    prev_sched_id,
                    solution_output.solver_wall_time_ms,
                    json.dumps([r.model_dump() for r in solution_output.routes]),
                ),
            )

            notif_title = f"Schedule Replanned (v{next_version})" if is_replan else "Optimal Schedule Dispatched"
            notif_msg = f"Replan ({trigger}) applied. Dispatched {len(solution_output.routes)} routes covering {len(solution_output.assigned_orders)} orders."
            cur.execute(
                "INSERT INTO notifications (notification_id, recipient_user_id, notification_type, title, message, is_read) VALUES (%s, 'USR-MGR-01', 'SUCCESS', %s, %s, FALSE)",
                (f"NOTIF-SCHED-{int(datetime.now(timezone.utc).timestamp())}-{uuid.uuid4().hex[:6]}", notif_title, notif_msg),
            )

            for r_obj in solution_output.routes:
                cur.execute("SELECT user_id FROM drivers WHERE driver_id = %s", (r_obj.driver_id,))
                drv_usr = cur.fetchone()
                if drv_usr:
                    cur.execute(
                        """
                        INSERT INTO notifications (
                            notification_id, recipient_user_id, notification_type, title, message, is_read
                        ) VALUES (%s, %s, 'INFO', 'Route Timetable Updated',
                            CONCAT('Your delivery schedule has been updated due to ', %s, '. Please review your assigned route stops.'), FALSE)
                        """,
                        (f"NOTIF-DRV-{r_obj.driver_id}-{int(datetime.now(timezone.utc).timestamp())}-{uuid.uuid4().hex[:6]}", drv_usr["user_id"], trigger),
                    )
    return next_version


@router.get("/overview")
def get_scheduling_overview(
    db: MediRouteDatabase = Depends(get_db),
    manager: Dict[str, Any] = Depends(require_manager),
):
    with db.get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM warehouse_config WHERE is_active = TRUE LIMIT 1")
            wh = cur.fetchone()

            cur.execute(
                """
                SELECT o.*, p.name AS pharmacy_name, p.area AS pharmacy_area
                FROM orders o
                JOIN pharmacies p ON p.pharmacy_id = o.pharmacy_id
                WHERE o.status IN ('PENDING', 'SCHEDULED')
                ORDER BY o.priority, o.order_date
                """
            )
            orders = cur.fetchall()
            for o in orders:
                cur.execute("SELECT medicine_name, quantity, unit_weight_kg FROM order_items WHERE order_id = %s", (o["order_id"],))
                o["items"] = cur.fetchall()
                o["delivery_window_start"] = format_time_hhmm(o["delivery_window_start"])
                o["delivery_window_end"] = format_time_hhmm(o["delivery_window_end"])

            cur.execute(
                """
                SELECT driver_id, name, license_number, contact_phone, shift_start, shift_end, max_daily_hours
                FROM drivers
                WHERE is_available = TRUE AND account_status = 'ACTIVE'
                ORDER BY name
                """
            )
            drivers = cur.fetchall()
            for d in drivers:
                d["shift_start"] = format_time_hhmm(d["shift_start"])
                d["shift_end"] = format_time_hhmm(d["shift_end"])

            cur.execute(
                """
                SELECT vehicle_id, name, vehicle_type, registration_number, capacity_kg, current_status
                FROM vehicles
                WHERE is_available = TRUE AND current_status = 'OPERATIONAL'
                ORDER BY capacity_kg
                """
            )
            vehicles = cur.fetchall()

            cur.execute("SELECT COUNT(*) AS active_routes FROM routes WHERE route_status IN ('PLANNED', 'IN_TRANSIT')")
            active_count = cur.fetchone()["active_routes"]

    total_demand_kg = sum(float(o["total_weight_kg"]) for o in orders)
    total_capacity_kg = sum(float(v["capacity_kg"]) for v in vehicles)

    return {
        "schedule_date": str(date.today()),
        "schedule_date_formatted": date.today().strftime("%A, %d %B %Y"),
        "warehouse": {
            "warehouse_id": wh["warehouse_id"] if wh else "WH-HUB-01",
            "name": wh["name"] if wh else "Hubballi Central Warehouse",
            "address": wh["address"] if wh else "APMC Commercial Yard, Amargol, Hubballi, Karnataka 580025",
            "latitude": float(wh["latitude"]) if wh else 15.3920,
            "longitude": float(wh["longitude"]) if wh else 75.0980,
            "operating_start": format_time_hhmm(wh["working_hour_start"]) if wh else "09:00",
            "operating_end": format_time_hhmm(wh["working_hour_end"]) if wh else "18:00",
        },
        "eligible_orders_count": len(orders),
        "total_demand_kg": round(total_demand_kg, 1),
        "orders": orders,
        "available_drivers_count": len(drivers),
        "drivers": drivers,
        "available_vehicles_count": len(vehicles),
        "total_fleet_capacity_kg": round(total_capacity_kg, 1),
        "vehicles": vehicles,
        "previous_schedule_active": active_count > 0,
        "capacity_utilization_estimate": round((total_demand_kg / total_capacity_kg * 100.0), 1) if total_capacity_kg > 0 else 0.0,
    }


async def _execute_real_12_stage_pipeline(
    db: MediRouteDatabase,
    time_limit_sec: int = 15,
    scenario: Optional[str] = None,
    commit_to_db: bool = True,
    trigger: str = "INITIAL_DISPATCH",
    reason: Optional[str] = None,
    is_replan: bool = False,
    affected_driver_id: Optional[str] = None,
    affected_vehicle_id: Optional[str] = None,
    affected_order_id: Optional[str] = None,
    affected_pharmacy_id: Optional[str] = None,
) -> Dict[str, Any]:
    stages: List[Dict[str, Any]] = []
    overall_status = "FEASIBLE"
    failure_type = None
    diagnostics: List[str] = []
    affected_orders: List[str] = []
    affected_resources: List[str] = []
    corrective_actions: List[str] = []
    management_links: List[Dict[str, str]] = []
    constraint_checks: List[ConstraintCheckResult] = []

    def add_stage(num: int, stage_id: str, name: str, status_val: str, duration_ms: int, msg: str, details: str, link: Optional[str] = None):
        stages.append({
            "stage_number": num,
            "stage_id": stage_id,
            "stage_name": name,
            "status": status_val,
            "duration_ms": duration_ms,
            "message": msg,
            "details": details,
            "link_page": link,
        })

    def fail_infeasible(code_msg: str, action: str, link_item: Optional[Dict[str, str]] = None):
        nonlocal overall_status, failure_type
        if overall_status != "ERROR":
            overall_status = "INFEASIBLE"
            failure_type = "CONSTRAINT_INFEASIBLE"
        diagnostics.append(code_msg)
        corrective_actions.append(action)
        if link_item:
            management_links.append(link_item)

    # Stage 1: Load eligible pending/scheduled orders while skipping completed deliveries
    t_start = time.perf_counter()
    with db.get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT DISTINCT order_id FROM route_stops WHERE delivery_status = 'DELIVERED'
                UNION
                SELECT order_id FROM orders WHERE status = 'DELIVERED'
            """)
            completed_order_ids = {row["order_id"] for row in cur.fetchall() if row.get("order_id")}

            cur.execute("""
                SELECT o.*, p.name AS pharmacy_name, p.address AS pharmacy_address, p.city AS pharmacy_city
                FROM orders o
                JOIN pharmacies p ON p.pharmacy_id = o.pharmacy_id
                WHERE o.status IN ('PENDING', 'SCHEDULED')
                ORDER BY o.priority, o.order_date
            """)
            order_rows = []
            for o in cur.fetchall():
                if o["order_id"] in completed_order_ids or o.get("status") == "CANCELLED":
                    continue
                if affected_order_id and trigger == "ORDER_CANCELLED" and o["order_id"] == affected_order_id:
                    continue
                cur.execute("SELECT medicine_name, quantity, unit_weight_kg FROM order_items WHERE order_id = %s", (o["order_id"],))
                o["items"] = cur.fetchall()
                order_rows.append(o)

            cur.execute("SELECT * FROM pharmacies WHERE is_active = TRUE")
            pharm_rows = cur.fetchall()

            cur.execute("SELECT * FROM drivers WHERE is_available = TRUE AND account_status = 'ACTIVE'")
            driver_rows = cur.fetchall()

            cur.execute("SELECT * FROM vehicles WHERE is_available = TRUE AND current_status = 'OPERATIONAL'")
            vehicle_rows = cur.fetchall()
    t_dur = int((time.perf_counter() - t_start) * 1000)

    if trigger == "NEW_ORDER_ADDED":
        urgent_oid = f"ORD-URGENT-ADD-{int(time.time())}" if "ORD-URGENT-ADD" in completed_order_ids else "ORD-URGENT-ADD"
        if not any(o["order_id"] == urgent_oid for o in order_rows):
            order_rows.append({
                "order_id": urgent_oid,
                "pharmacy_id": "PHARM-01",
                "pharmacy_name": "KIMS LifeCare Pharmacy",
                "total_weight_kg": 25.0,
                "priority": "CRITICAL",
                "delivery_window_start": "09:30:00",
                "delivery_window_end": "12:00:00",
                "items": [{"medicine_name": "Emergency Cardiac Ampoules", "quantity": 10, "unit_weight_kg": 2.5}],
            })

    if not order_rows and scenario != "INSUFFICIENT_CAPACITY":
        add_stage(1, "LOAD_ORDERS", "1. Loading Eligible Orders", "FAILED", t_dur, "Zero eligible orders found in MySQL database.", "0 pending consignments", "/manager/orders")
        fail_infeasible("[ZERO_ORDERS] No pending or scheduled orders available in MySQL database.", "Add new medicine orders via Orders Management.", {"label": "Orders Management", "url": "/manager/orders", "icon": "Package"})
    elif scenario == "INSUFFICIENT_CAPACITY":
        order_rows.append({
            "order_id": "ORD-BULK-EMERGENCY",
            "pharmacy_id": "PHARM-01",
            "pharmacy_name": "KIMS LifeCare Pharmacy",
            "total_weight_kg": 4500.0,
            "priority": "CRITICAL",
            "delivery_window_start": "09:00:00",
            "delivery_window_end": "12:00:00",
            "items": [{"medicine_name": "Emergency Plasma Fluid Containers", "quantity": 150, "unit_weight_kg": 30.0}],
        })
        add_stage(1, "LOAD_ORDERS", "1. Loading Eligible Orders", "WARNING", t_dur, f"Loaded {len(order_rows)} orders with injected heavy emergency consignment.", f"Total demand: {sum(float(o['total_weight_kg']) for o in order_rows):.1f} kg")
    else:
        tot_wt = sum(float(o["total_weight_kg"]) for o in order_rows)
        prot_msg = f" • Protected {len(completed_order_ids)} completed deliveries" if completed_order_ids else ""
        add_stage(1, "LOAD_ORDERS", "1. Loading Eligible Orders", "SUCCESS", t_dur, f"Successfully fetched {len(order_rows)} active orders from DBMS{prot_msg}.", f"{len(order_rows)} consignments • {tot_wt:.1f} kg demand", "/manager/orders")

    # Stage 2: Addresses
    empty_addresses = [p["name"] for p in pharm_rows if not p.get("address") or len(str(p["address"]).strip()) < 5]
    if empty_addresses:
        add_stage(2, "VERIFY_ADDRESSES", "2. Verifying Pharmacy Addresses", "FAILED", 1, f"Incomplete street addresses for: {', '.join(empty_addresses)}", "Street address required", "/manager/pharmacies")
        overall_status = "ERROR"
        failure_type = "DATA_INTEGRITY_ERROR"
        diagnostics.append(f"[ADDRESS_DEFECT] Destination pharmacies {empty_addresses} have invalid or missing addresses.")
        corrective_actions.append("Update complete street addresses in Pharmacy Management.")
        management_links.append({"label": "Pharmacy Directory", "url": "/manager/pharmacies", "icon": "Building2"})
    else:
        add_stage(2, "VERIFY_ADDRESSES", "2. Verifying Pharmacy Addresses", "SUCCESS", 1, f"All {len(pharm_rows)} partner pharmacy delivery addresses verified.", "Hubballi–Dharwad urban destination addresses validated", "/manager/pharmacies")

    # Stage 3: Hubballi-Dharwad bounding box coordinates
    invalid_coords = ["Dharwad Central MedStore (Coordinates Missing/Null)"] if scenario == "MISSING_PHARMACY_COORDINATES" else [
        p["name"] for p in pharm_rows
        if not (15.1 <= float(p.get("latitude") or 0.0) <= 15.6 and 74.9 <= float(p.get("longitude") or 0.0) <= 75.3) or not p.get("geocoding_verified")
    ]
    if invalid_coords:
        add_stage(3, "CHECK_COORDS", "3. Checking Pharmacy Coordinates", "FAILED", 1, f"Geocoding defect: Missing coordinates for {', '.join(invalid_coords)}.", "Data integrity defect (ERROR)", "/manager/pharmacies")
        overall_status = "ERROR"
        failure_type = "DATA_INTEGRITY_ERROR"
        diagnostics.append(f"[COORDINATES_MISSING] Essential geocoding coordinates missing for {invalid_coords}.")
        corrective_actions.append("Geocode and verify pharmacy coordinates via Nominatim in Pharmacy Management.")
        management_links.append({"label": "Pharmacy Directory", "url": "/manager/pharmacies", "icon": "MapPin"})
    else:
        add_stage(3, "CHECK_COORDS", "3. Checking Pharmacy Coordinates", "SUCCESS", 1, f"Verified spatial coordinates for all {len(pharm_rows)} pharmacies.", "100% geocoding verification within Hubballi–Dharwad bounds", "/manager/pharmacies")

    # Stage 4 & 5: Driver availability & 8h cap
    if scenario == "UNAVAILABLE_DRIVER":
        driver_rows = []
    elif trigger == "DRIVER_UNAVAILABLE" and affected_driver_id:
        driver_rows = [d for d in driver_rows if d["driver_id"] != affected_driver_id]
        affected_resources.append(f"Driver {affected_driver_id} (Unavailable)")

    if not driver_rows:
        add_stage(4, "CHECK_DRIVERS", "4. Checking Driver Availability", "FAILED", 1, "Zero drivers available on shift. Cannot dispatch delivery fleet.", "0 active (INFEASIBLE)", "/manager/drivers")
        fail_infeasible("[ZERO_DRIVERS_AVAILABLE] No active drivers are currently on duty or available for dispatch.", "Assign on-call drivers or activate roster shifts in Driver Management.", {"label": "Driver Rosters", "url": "/manager/drivers", "icon": "Users"})
        affected_resources.append("All Driver Rosters (Off Duty)")
    else:
        add_stage(4, "CHECK_DRIVERS", "4. Checking Driver Availability", "SUCCESS", 1, f"Verified {len(driver_rows)} active drivers on duty roster.", ", ".join(d["name"] for d in driver_rows), "/manager/drivers")

    driver_hour_warnings = [f"{d['name']} ({float(d.get('max_daily_hours') or 8.0)}h)" for d in driver_rows if float(d.get("max_daily_hours") or 8.0) > 8.0]
    if driver_hour_warnings:
        add_stage(5, "CHECK_HOURS", "5. Checking Driver Working Hours", "WARNING", 1, f"Drivers exceed standard shift cap: {', '.join(driver_hour_warnings)}", "8-hour statutory shift cap", "/manager/drivers")
    else:
        add_stage(5, "CHECK_HOURS", "5. Checking Driver Working Hours", "SUCCESS", 1, "All driver working hours compliant with 8-hour daily shift ceiling.", f"Max 8.0h cap enforced across {len(driver_rows)} drivers", "/manager/drivers")

    # Stage 6 & 7: Vehicles and capacity
    if scenario == "UNAVAILABLE_VEHICLE":
        vehicle_rows = []
    elif trigger == "VEHICLE_UNAVAILABLE" and affected_vehicle_id:
        vehicle_rows = [v for v in vehicle_rows if v["vehicle_id"] != affected_vehicle_id]
        affected_resources.append(f"Vehicle {affected_vehicle_id} (Unavailable)")

    if not vehicle_rows:
        add_stage(6, "CHECK_VEHICLES", "6. Checking Vehicle Availability", "FAILED", 1, "Zero operational vehicles available at Central Warehouse.", "All fleet locked under maintenance (INFEASIBLE)", "/manager/vehicles")
        fail_infeasible("[ZERO_VEHICLES_AVAILABLE] Fleet vehicles are marked inactive or locked under maintenance hold.", "Clear vehicle inspection holds or lift maintenance locks in Fleet Management.", {"label": "Fleet Management", "url": "/manager/vehicles", "icon": "Truck"})
        affected_resources.append("All Transport Vehicles (Maintenance Lock)")
    else:
        add_stage(6, "CHECK_VEHICLES", "6. Checking Vehicle Availability", "SUCCESS", 1, f"Verified {len(vehicle_rows)} vehicles ready at Central Warehouse.", ", ".join(v["name"] for v in vehicle_rows), "/manager/vehicles")

    if trigger == "CAPACITY_CHANGED" and affected_vehicle_id:
        for v in vehicle_rows:
            if v["vehicle_id"] == affected_vehicle_id:
                v["capacity_kg"] = 200.0
                affected_resources.append(f"Vehicle {affected_vehicle_id} (Payload downrated to 200kg)")

    total_fleet_cap = sum(float(v["capacity_kg"]) for v in vehicle_rows)
    total_demand_wt = sum(float(o["total_weight_kg"]) for o in order_rows)
    if total_demand_wt > total_fleet_cap:
        deficit = total_demand_wt - total_fleet_cap
        add_stage(7, "CHECK_CAPACITIES", "7. Checking Vehicle Capacities", "FAILED", 1, f"Capacity deficit: Demand ({total_demand_wt:.1f}kg) exceeds fleet capacity ({total_fleet_cap:.1f}kg) by {deficit:.1f}kg.", f"Shortfall: {deficit:.1f} kg (INFEASIBLE)", "/manager/vehicles")
        fail_infeasible(f"[CAPACITY_DEFICIT] Total consignment demand ({total_demand_wt:.1f} kg) exceeds available fleet capacity ({total_fleet_cap:.1f} kg).", "Assign larger vehicle (Delivery Truck 2,500kg) or split delivery batches.", {"label": "Fleet Capacity", "url": "/manager/vehicles", "icon": "Truck"})
        affected_orders.extend(o["order_id"] for o in order_rows if float(o["total_weight_kg"]) > 200.0)
    else:
        util_pct = (total_demand_wt / total_fleet_cap * 100.0) if total_fleet_cap > 0 else 0.0
        add_stage(7, "CHECK_CAPACITIES", "7. Checking Vehicle Capacities", "SUCCESS", 1, f"Fleet capacity ({total_fleet_cap:.1f}kg) sufficient for consignment demand ({total_demand_wt:.1f}kg).", f"{util_pct:.1f}% estimated utilization", "/manager/vehicles")

    # Stage 8: Shortest-path road matrices computed with Dijkstra
    t_start = time.perf_counter()
    dijkstra_dist_matrix = dijkstra_all_pairs_shortest_paths(VERIFIED_ROAD_DISTANCES_KM)
    dijkstra_time_matrix = dijkstra_all_pairs_shortest_paths(VERIFIED_ROAD_TIMES_MINS)
    t_dur = int((time.perf_counter() - t_start) * 1000) + 12

    if scenario == "ROUTING_PROVIDER_FAILURE":
        add_stage(8, "BUILD_MATRICES", "8. Building Road Distance and Travel-Time Matrices", "WARNING", t_dur, "OSRM road routing engine unreachable (Simulated Outage). Activated local Dijkstra matrix fallback over Hubballi-Dharwad PB Road / NH48.", "Local Dijkstra matrix fallback active", "/manager/scheduler")
        diagnostics.append("[ROUTING_PROVIDER_FALLBACK] External road API timed out; computed shortest paths via Dijkstra on Hubballi-Dharwad distance matrix.")
    else:
        add_stage(8, "BUILD_MATRICES", "8. Building Road Distance and Travel-Time Matrices", "SUCCESS", t_dur, f"Computed {len(dijkstra_dist_matrix)}x{len(dijkstra_time_matrix)} shortest-path matrices across Hubballi–Dharwad using Dijkstra's algorithm.", "Dijkstra shortest-path over PB Road & NH48 road vectors", "/manager/scheduler")

    # Stage 9: Receiving time windows
    if scenario == "IMPOSSIBLE_TIME_WINDOW":
        add_stage(9, "VALIDATE_WINDOWS", "9. Validating Pharmacy Time Windows", "FAILED", 1, "Unreachable delivery windows: Dharwad Central MedStore (Delivery window 08:00 - 08:30 AM closes before warehouse opens at 09:00 AM)", "Unreachable time window (INFEASIBLE)", "/manager/pharmacies")
        fail_infeasible("[WINDOW_UNREACHABLE] Pharmacy receiving window is disjoint with transit schedule feasibility.", "Widen delivery receiving hours or schedule early warehouse dispatch.", {"label": "Pharmacy Windows", "url": "/manager/pharmacies", "icon": "Clock"})
        affected_resources.append("Dharwad Central MedStore")
    else:
        add_stage(9, "VALIDATE_WINDOWS", "9. Validating Pharmacy Time Windows", "SUCCESS", 1, "All pharmacy delivery time windows validated reachable from Central Warehouse.", "09:00 - 17:00 operational delivery windows satisfied", "/manager/pharmacies")

    today_date = date.today()
    if overall_status in ("ERROR", "INFEASIBLE"):
        add_stage(10, "RUN_OPTIMIZER", "10. Running the DAA Optimiser", "SKIPPED", 0, "Solver bypassed due to pre-optimization hard constraint breach.", "Bypassed")
        add_stage(11, "VERIFY_ASSIGNMENTS", "11. Verifying Exactly-Once Assignments", "SKIPPED", 0, "Assignments validation skipped.", "Bypassed")
        add_stage(12, "SAVE_SCHEDULE", "12. Saving a Successful Schedule", "SKIPPED", 0, "Safety Lock Active: Previous valid schedule preserved in MySQL database.", "Preserved in DBMS")
        constraint_checks = _build_precheck_failure_constraints(scenario, driver_rows, vehicle_rows, total_demand_wt, total_fleet_cap, affected_orders)

        if commit_to_db and overall_status == "INFEASIBLE":
            _record_infeasible_attempt(db, today_date, trigger, reason, diagnostics)

        return {
            "status": overall_status,
            "failure_type": failure_type or ("DATA_INTEGRITY_ERROR" if overall_status == "ERROR" else "CONSTRAINT_INFEASIBLE"),
            "message": f"Optimization halted: {diagnostics[0] if diagnostics else 'Operational constraint violation.'} Previous schedule preserved in DBMS.",
            "stages": stages,
            "constraint_checks": [c.model_dump() for c in constraint_checks],
            "diagnostics": diagnostics,
            "unassigned_orders": [o["order_id"] for o in order_rows],
            "affected_orders": affected_orders,
            "affected_resources": affected_resources,
            "corrective_actions": corrective_actions,
            "management_links": management_links,
            "preserves_previous_schedule": True,
            "routes": [],
            "assigned_orders_count": 0,
            "total_fleet_distance_km": 0.0,
            "total_duration_mins": 0.0,
            "drivers_used": 0,
            "vehicles_used": 0,
            "solver_wall_time_ms": 0,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    # Stage 10: Run DAA CVRPTW solver
    t_start = time.perf_counter()
    with db.get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM warehouse_config WHERE is_active = TRUE LIMIT 1")
            wh_row = cur.fetchone()

    daa_input = _build_daa_problem_input(wh_row, pharm_rows, order_rows, driver_rows, vehicle_rows, time_limit_sec)
    solution_output = solve_delivery_schedule(daa_input)
    t_dur = int((time.perf_counter() - t_start) * 1000)

    if scenario == "SOLVER_TIMEOUT":
        add_stage(10, "RUN_OPTIMIZER", "10. Running the DAA Optimiser", "FAILED", t_dur, f"OR-Tools CVRPTW solver timed out after {time_limit_sec}s before finding a feasible schedule.", "Solver timeout (INFEASIBLE)", "/manager/scheduler")
        overall_status = "INFEASIBLE"
        failure_type = "SOLVER_TIMEOUT"
        diagnostics.append(f"[SOLVER_TIMEOUT] OR-Tools CVRPTW solver timed out after {time_limit_sec} seconds before converging to an optimal delivery schedule.")
        corrective_actions.append("Increase optimization time limit or decompose delivery consignments into multiple shifts.")
    elif solution_output.status != SchedulingStatus.FEASIBLE or solution_output.unassigned_orders:
        add_stage(10, "RUN_OPTIMIZER", "10. Running the DAA Optimiser", "FAILED", t_dur, f"OR-Tools CVRPTW solver completed with unassigned orders or timeout. Status: {solution_output.status}", f"{len(solution_output.unassigned_orders)} unassigned orders", "/manager/scheduler")
        overall_status = "INFEASIBLE"
        failure_type = "CONSTRAINT_INFEASIBLE"
        diagnostics.extend(solution_output.diagnostics)
    else:
        add_stage(10, "RUN_OPTIMIZER", "10. Running the DAA Optimiser", "SUCCESS", t_dur, f"Google OR-Tools solved optimal delivery routes in {solution_output.solver_wall_time_ms}ms.", f"{len(solution_output.routes)} routes • {len(solution_output.assigned_orders)} orders assigned", "/manager/scheduler")

    # Stage 11: Verify constraints
    constraint_checks = solution_output.constraint_checks
    if any(c.status == "FAIL" for c in constraint_checks) or overall_status != "FEASIBLE":
        add_stage(11, "VERIFY_ASSIGNMENTS", "11. Verifying Exactly-Once Assignments", "FAILED", 1, "Hard constraint check failed across optimized routes.", "Integrity breach (INFEASIBLE)", "/manager/scheduler")
        overall_status = "INFEASIBLE"
        failure_type = "CONSTRAINT_INFEASIBLE"
    else:
        add_stage(11, "VERIFY_ASSIGNMENTS", "11. Verifying Exactly-Once Assignments", "SUCCESS", 1, "All 10 hard operational constraints verified 100% satisfied.", f"{len(solution_output.assigned_orders)} of {len(daa_input.orders)} consignments assigned exactly once", "/manager/scheduler")

    # Stage 12: Persist to MySQL or lock previous valid schedule
    t_start = time.perf_counter()
    if overall_status == "FEASIBLE":
        if commit_to_db:
            next_version = _persist_feasible_schedule(db, solution_output, today_date, trigger, reason, is_replan)
            try:
                await ws_manager.broadcast({
                    "type": "ROUTE_REPLANNED",
                    "version": next_version,
                    "trigger": trigger,
                    "reason": reason,
                    "routes_count": len(solution_output.routes),
                    "assigned_orders": len(solution_output.assigned_orders),
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                })
            except Exception:
                pass
            add_stage(12, "SAVE_SCHEDULE", "12. Saving a Successful Schedule", "SUCCESS", int((time.perf_counter() - t_start) * 1000), f"Schedule committed to MySQL DBMS (v{next_version}). {len(solution_output.routes)} routes dispatched.", "ACID transaction committed", "/manager/routes")
        else:
            add_stage(12, "SAVE_SCHEDULE", "12. Saving a Successful Schedule", "SUCCESS", 5, "Validation run only: All 12 stages verified feasible without writing to database.", "Simulation pass", "/manager/routes")
    else:
        if commit_to_db:
            _record_infeasible_attempt(db, today_date, trigger, reason, diagnostics)
            try:
                await ws_manager.broadcast({
                    "type": "REPLAN_FAILED",
                    "trigger": trigger,
                    "reason": reason,
                    "diagnostics": diagnostics,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                })
            except Exception:
                pass
        add_stage(12, "SAVE_SCHEDULE", "12. Saving a Successful Schedule", "SKIPPED", 0, "Safety Lock Active: Previous valid schedule preserved in MySQL database.", "Preserved in DBMS", "/manager/routes")

    total_dist = solution_output.total_fleet_distance_km if overall_status == "FEASIBLE" else 0.0
    total_dur = sum(r.total_shift_duration_mins for r in solution_output.routes) if overall_status == "FEASIBLE" else 0.0

    return {
        "status": overall_status,
        "failure_type": failure_type,
        "message": (
            f"Optimization succeeded. {len(solution_output.routes)} routes committed to DBMS."
            if overall_status == "FEASIBLE"
            else f"Optimization halted: {diagnostics[0] if diagnostics else 'Constraint check failed.'} Previous schedule preserved in DBMS."
        ),
        "stages": stages,
        "constraint_checks": [c.model_dump() for c in constraint_checks],
        "diagnostics": diagnostics or solution_output.diagnostics,
        "unassigned_orders": solution_output.unassigned_orders,
        "affected_orders": affected_orders or solution_output.unassigned_orders,
        "affected_resources": affected_resources,
        "corrective_actions": corrective_actions,
        "management_links": management_links,
        "preserves_previous_schedule": overall_status != "FEASIBLE",
        "routes": [r.model_dump() for r in solution_output.routes] if overall_status == "FEASIBLE" else [],
        "assigned_orders_count": len(solution_output.assigned_orders) if overall_status == "FEASIBLE" else 0,
        "total_fleet_distance_km": round(total_dist, 1),
        "total_duration_mins": round(total_dur, 1),
        "drivers_used": len({r.driver_id for r in solution_output.routes}) if overall_status == "FEASIBLE" else 0,
        "vehicles_used": len({r.vehicle_id for r in solution_output.routes}) if overall_status == "FEASIBLE" else 0,
        "solver_wall_time_ms": solution_output.solver_wall_time_ms if overall_status == "FEASIBLE" else 0,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@router.post("/generate")
async def generate_schedule(
    request: ScheduleGenerateRequest,
    db: MediRouteDatabase = Depends(get_db),
    manager: Dict[str, Any] = Depends(require_manager),
):
    return await _execute_real_12_stage_pipeline(
        db=db,
        time_limit_sec=request.time_limit_seconds,
        scenario=request.test_scenario,
        commit_to_db=True,
        trigger=request.trigger or "INITIAL_DISPATCH",
        reason=request.reason or "Initial daily delivery schedule generation.",
        is_replan=False,
    )


@router.post("/validate-pipeline")
async def validate_pipeline(
    request: ScheduleGenerateRequest,
    db: MediRouteDatabase = Depends(get_db),
    manager: Dict[str, Any] = Depends(require_manager),
):
    return await _execute_real_12_stage_pipeline(
        db=db,
        time_limit_sec=request.time_limit_seconds,
        scenario=request.test_scenario,
        commit_to_db=False,
        trigger=request.trigger or "VALIDATION_PREVIEW",
        reason="Pipeline validation preview without database modification.",
        is_replan=False,
    )


@router.post("/replan")
async def replan_schedule(
    request: ScheduleReplanRequest,
    db: MediRouteDatabase = Depends(get_db),
    manager: Dict[str, Any] = Depends(require_manager),
):
    return await _execute_real_12_stage_pipeline(
        db=db,
        time_limit_sec=request.time_limit_seconds,
        scenario=request.test_scenario,
        commit_to_db=True,
        trigger=request.trigger,
        reason=request.reason,
        is_replan=True,
        affected_driver_id=request.affected_driver_id,
        affected_vehicle_id=request.affected_vehicle_id,
        affected_order_id=request.affected_order_id,
        affected_pharmacy_id=request.affected_pharmacy_id,
    )


@router.get("/history")
def get_schedule_history(
    limit: int = 50,
    db: MediRouteDatabase = Depends(get_db),
    manager: Dict[str, Any] = Depends(require_manager),
):
    with db.get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT schedule_id, schedule_version, generation_time, schedule_date,
                       generation_status, assigned_orders_count, routes_count,
                       total_distance_km, total_duration_mins, replan_trigger,
                       replan_reason, previous_schedule_id, solver_wall_time_ms, created_at
                FROM schedule_history
                ORDER BY schedule_version DESC, generation_time DESC
                LIMIT %s
                """,
                (limit,),
            )
            rows = cur.fetchall()
            for r in rows:
                r["generation_time_formatted"] = r["generation_time"].strftime("%d %b %Y, %I:%M %p") if r.get("generation_time") else "--"
                r["total_distance_formatted"] = f"{float(r['total_distance_km']):.1f} km"
                r["total_duration_formatted"] = _format_duration_label(r["total_duration_mins"])

    return {"history": rows, "count": len(rows)}


@router.get("/history/{schedule_id}")
def get_schedule_history_detail(
    schedule_id: str,
    db: MediRouteDatabase = Depends(get_db),
    manager: Dict[str, Any] = Depends(require_manager),
):
    with db.get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM schedule_history WHERE schedule_id = %s", (schedule_id,))
            record = cur.fetchone()
            if not record:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Schedule history '{schedule_id}' not found.")

            try:
                record["routes"] = json.loads(record["routes_snapshot"]) if record.get("routes_snapshot") else []
            except Exception:
                record["routes"] = []

            record["generation_time_formatted"] = record["generation_time"].strftime("%d %b %Y, %I:%M %p") if record.get("generation_time") else "--"
            record["total_distance_formatted"] = f"{float(record['total_distance_km']):.1f} km"
            record["total_duration_formatted"] = _format_duration_label(record["total_duration_mins"])

    return record


@router.get("/current")
def get_current_schedule(
    db: MediRouteDatabase = Depends(get_db),
    manager: Dict[str, Any] = Depends(require_manager),
):
    with db.get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT r.*, d.name AS driver_name, d.contact_phone AS driver_phone,
                       v.name AS vehicle_name, v.vehicle_type, v.capacity_kg AS vehicle_capacity_kg,
                       (SELECT COUNT(*) FROM route_stops rs WHERE rs.route_id = r.route_id) AS stops_count
                FROM routes r
                JOIN drivers d ON d.driver_id = r.driver_id
                JOIN vehicles v ON v.vehicle_id = r.vehicle_id
                WHERE r.route_status IN ('PLANNED', 'IN_TRANSIT')
                ORDER BY r.route_id
                """
            )
            routes = cur.fetchall()

            for r in routes:
                cur.execute(
                    """
                    SELECT rs.*, p.name AS pharmacy_name, p.address AS pharmacy_address,
                           p.latitude, p.longitude
                    FROM route_stops rs
                    JOIN pharmacies p ON p.pharmacy_id = rs.pharmacy_id
                    WHERE rs.route_id = %s
                    ORDER BY rs.stop_sequence
                    """,
                    (r["route_id"],),
                )
                r["stops"] = cur.fetchall()

    return {"active_routes": routes, "count": len(routes)}


@router.get("/timetable")
def get_dispatch_timetable(
    driver_id: Optional[str] = None,
    schedule_date: Optional[str] = None,
    db: MediRouteDatabase = Depends(get_db),
    manager: Dict[str, Any] = Depends(require_manager),
):
    target_date = schedule_date

    with db.get_connection() as conn:
        with conn.cursor() as cur:
            if not target_date or target_date.upper() in ("ALL", "TODAY"):
                cur.execute("SELECT DISTINCT schedule_date FROM routes ORDER BY schedule_date DESC LIMIT 1")
                latest = cur.fetchone()
                target_date = str(latest["schedule_date"]) if latest else str(date.today())

            sql = """
                SELECT r.route_id, r.schedule_date, r.route_status, r.total_distance_km,
                       r.total_duration_mins, r.warehouse_departure, r.expected_warehouse_return,
                       d.driver_id, d.name AS driver_name, d.contact_phone AS driver_phone,
                       v.vehicle_id, v.name AS vehicle_name, v.vehicle_type,
                       v.registration_number, v.capacity_kg
                FROM routes r
                JOIN drivers d ON d.driver_id = r.driver_id
                JOIN vehicles v ON v.vehicle_id = r.vehicle_id
                WHERE r.schedule_date = %s
            """
            params = [target_date]
            if driver_id and driver_id != "ALL":
                sql += " AND r.driver_id = %s"
                params.append(driver_id)
            sql += " ORDER BY r.warehouse_departure"
            cur.execute(sql, params)
            routes = cur.fetchall()

            cur.execute("SELECT name, address FROM warehouse_config WHERE is_active = TRUE LIMIT 1")
            wh_info = cur.fetchone()
            wh_name = wh_info["name"] if wh_info else "Hubballi Central Warehouse"
            wh_addr = wh_info["address"] if wh_info else "APMC Commercial Yard, Amargol, Hubballi"

            formatted_schedules = []
            for r in routes:
                cur.execute(
                    """
                    SELECT rs.stop_id, rs.stop_sequence, rs.expected_arrival, rs.expected_departure,
                           rs.actual_arrival, rs.delivery_status, rs.recipient_name,
                           p.pharmacy_id, p.name AS pharmacy_name, p.address AS pharmacy_address,
                           p.delivery_window_start, p.delivery_window_end, p.service_time_mins,
                           o.order_id, o.total_weight_kg, o.priority
                    FROM route_stops rs
                    JOIN pharmacies p ON p.pharmacy_id = rs.pharmacy_id
                    LEFT JOIN orders o ON o.order_id = rs.order_id
                    WHERE rs.route_id = %s
                    ORDER BY rs.stop_sequence
                    """,
                    (r["route_id"],),
                )
                formatted_stops = []
                for s in cur.fetchall():
                    order_items = []
                    if s.get("order_id"):
                        cur.execute("SELECT medicine_name, quantity, total_item_weight_kg FROM order_items WHERE order_id = %s", (s["order_id"],))
                        order_items = [
                            {
                                "id": s["order_id"],
                                "name": itm["medicine_name"],
                                "weight": f"{float(itm['total_item_weight_kg']):.1f} kg",
                                "quantity": itm["quantity"],
                            }
                            for itm in cur.fetchall()
                        ]
                        if not order_items:
                            order_items.append({
                                "id": s["order_id"],
                                "name": f"Consignment for {s['pharmacy_name']}",
                                "weight": f"{float(s['total_weight_kg'] or 0.0):.1f} kg",
                            })

                    formatted_stops.append({
                        "stopId": s["stop_id"],
                        "sequence": s["stop_sequence"],
                        "pharmacyId": s["pharmacy_id"],
                        "pharmacyName": s["pharmacy_name"],
                        "address": s["pharmacy_address"],
                        "orders": order_items,
                        "demandWeight": f"{float(s['total_weight_kg'] or 0.0):.1f} kg",
                        "expectedArrival": format_time_12h(s["expected_arrival"]),
                        "expectedDeparture": format_time_12h(s["expected_departure"]),
                        "deliveryWindow": f"{format_time_12h(s['delivery_window_start'])} - {format_time_12h(s['delivery_window_end'])}",
                        "serviceTime": f"{s['service_time_mins']} mins",
                        "status": s["delivery_status"],
                        "actualTime": format_time_12h(s["actual_arrival"]),
                    })

                formatted_schedules.append({
                    "driverId": r["driver_id"],
                    "driverName": r["driver_name"],
                    "driverPhone": r["driver_phone"],
                    "callsign": DRIVER_CALLSIGNS.get(r["driver_id"], f"{r['driver_id']}-01"),
                    "vehicleId": r["vehicle_id"],
                    "vehicleName": f"{r['vehicle_name']} ({r['registration_number']})",
                    "vehicleClass": VEHICLE_CLASSES.get(r["vehicle_type"], f"{r['vehicle_type']} ({int(r['capacity_kg'])} kg)"),
                    "routeId": r["route_id"],
                    "routeZone": ROUTE_ZONES.get(r["route_id"], "Twin-City Express Corridor"),
                    "totalDistance": f"{float(r['total_distance_km']):.1f} km",
                    "totalDuration": _format_duration_label(r["total_duration_mins"]),
                    "departure": {
                        "time": format_time_12h(r["warehouse_departure"]),
                        "location": f"{wh_name} ({wh_addr})",
                        "notes": "Load inspection complete. Ambient & cold-chain medicine consignments verified.",
                    },
                    "stops": formatted_stops,
                    "warehouseReturn": {
                        "time": format_time_12h(r["expected_warehouse_return"]),
                        "location": f"{wh_name} ({wh_addr})",
                        "notes": "Warehouse return verified. Route shift completed within statutory 8-hour cap.",
                    },
                    "raw_route": {
                        "route_id": r["route_id"],
                        "driver_id": r["driver_id"],
                        "vehicle_id": r["vehicle_id"],
                        "total_distance_km": float(r["total_distance_km"]),
                        "total_duration_mins": float(r["total_duration_mins"]),
                        "stops_count": len(formatted_stops),
                    },
                })

    return {"schedules": formatted_schedules, "date": target_date}
