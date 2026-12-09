from datetime import datetime, timezone
from typing import Any, Dict
from fastapi import APIRouter, Depends, HTTPException, status

from db_client import MediRouteDatabase
from core.dependencies import get_db, require_driver
from core.time_utils import format_time_12h
from core.websocket_manager import ws_manager
from schemas.api_schemas import DeliverStopRequest

router = APIRouter(prefix="/driver", tags=["Driver Portal"])

DEFAULT_VEHICLE_BY_DRIVER = {"DRV-01": "VEH-01", "DRV-02": "VEH-02", "DRV-03": "VEH-03"}


@router.get("/my-profile")
def get_driver_profile(
    current_driver_user: Dict[str, Any] = Depends(require_driver),
    db: MediRouteDatabase = Depends(get_db),
):
    driver = current_driver_user["driver_profile"]

    with db.get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT v.*, r.route_id
                FROM routes r
                JOIN vehicles v ON v.vehicle_id = r.vehicle_id
                WHERE r.driver_id = %s AND r.route_status IN ('PLANNED', 'IN_TRANSIT')
                ORDER BY r.schedule_date DESC, r.generation_timestamp DESC
                LIMIT 1
                """,
                (driver["driver_id"],),
            )
            veh_row = cur.fetchone()

            if not veh_row:
                veh_id = DEFAULT_VEHICLE_BY_DRIVER.get(driver["driver_id"], "VEH-01")
                cur.execute("SELECT * FROM vehicles WHERE vehicle_id = %s", (veh_id,))
                veh_row = cur.fetchone()

    return {
        "driver_id": driver["driver_id"],
        "name": driver["name"],
        "email": current_driver_user["email"],
        "contact_phone": driver["contact_phone"],
        "license_number": driver["license_number"],
        "shift_start": format_time_12h(driver["shift_start"]),
        "shift_end": format_time_12h(driver["shift_end"]),
        "max_daily_hours": float(driver["max_daily_hours"]),
        "account_status": driver["account_status"],
        "assigned_vehicle": veh_row,
    }


@router.get("/my-route")
def get_driver_assigned_route(
    current_driver_user: Dict[str, Any] = Depends(require_driver),
    db: MediRouteDatabase = Depends(get_db),
):
    driver_id = current_driver_user["driver_profile"]["driver_id"]

    with db.get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT r.*, v.name AS vehicle_name, v.vehicle_type,
                       v.registration_number, v.capacity_kg
                FROM routes r
                JOIN vehicles v ON v.vehicle_id = r.vehicle_id
                WHERE r.driver_id = %s AND r.route_status IN ('PLANNED', 'IN_TRANSIT')
                ORDER BY r.schedule_date DESC, r.generation_timestamp DESC
                LIMIT 1
                """,
                (driver_id,),
            )
            route = cur.fetchone()

            if not route:
                return {
                    "has_active_route": False,
                    "route": None,
                    "warehouse": None,
                    "stops": [],
                    "total_stops": 0,
                    "completed_stops": 0,
                    "remaining_stops": 0,
                    "progress_percent": 0.0,
                    "next_stop": None,
                }

            cur.execute("SELECT name, address, latitude, longitude FROM warehouse_config WHERE is_active = TRUE LIMIT 1")
            wh = cur.fetchone()
            if wh:
                wh["latitude"] = float(wh["latitude"])
                wh["longitude"] = float(wh["longitude"])

            cur.execute(
                """
                SELECT rs.stop_id, rs.stop_sequence, rs.expected_arrival, rs.expected_departure,
                       rs.actual_arrival, rs.delivery_status, rs.completion_timestamp,
                       rs.recipient_name, rs.delivery_notes, p.pharmacy_id,
                       p.name AS pharmacy_name, p.address AS pharmacy_address,
                       p.contact_phone AS pharmacy_phone, p.latitude, p.longitude,
                       p.delivery_window_start, p.delivery_window_end, p.service_time_mins,
                       o.order_id, o.total_weight_kg, o.priority
                FROM route_stops rs
                JOIN pharmacies p ON p.pharmacy_id = rs.pharmacy_id
                LEFT JOIN orders o ON o.order_id = rs.order_id
                WHERE rs.route_id = %s
                ORDER BY rs.stop_sequence
                """,
                (route["route_id"],),
            )
            stops = cur.fetchall()

            for s in stops:
                s["latitude"] = float(s["latitude"]) if s["latitude"] else 15.3647
                s["longitude"] = float(s["longitude"]) if s["longitude"] else 75.1240
                s["expected_arrival_formatted"] = format_time_12h(s["expected_arrival"])
                s["expected_departure_formatted"] = format_time_12h(s["expected_departure"])
                s["delivery_window_formatted"] = (
                    f"{format_time_12h(s['delivery_window_start'])} - {format_time_12h(s['delivery_window_end'])}"
                )
                s["demand_weight_formatted"] = f"{float(s['total_weight_kg'] or 0.0):.1f} kg"

                if s["order_id"]:
                    cur.execute(
                        "SELECT medicine_name, quantity, total_item_weight_kg FROM order_items WHERE order_id = %s",
                        (s["order_id"],),
                    )
                    s["items"] = cur.fetchall()
                    preview = ", ".join(f"{itm['quantity']}x {itm['medicine_name']}" for itm in s["items"][:2])
                    s["orders_summary"] = f"{s['order_id']} ({preview})"
                else:
                    s["items"] = []
                    s["orders_summary"] = "No order consignments"

            completed_count = sum(1 for s in stops if s["delivery_status"] == "DELIVERED")
            remaining_count = len(stops) - completed_count
            progress_pct = round((completed_count / len(stops)) * 100, 1) if stops else 0.0
            next_stop = next((s for s in stops if s["delivery_status"] != "DELIVERED"), None)

            route["warehouse_departure_formatted"] = format_time_12h(route["warehouse_departure"])
            route["expected_warehouse_return_formatted"] = format_time_12h(route["expected_warehouse_return"])
            route["total_distance_formatted"] = f"{float(route['total_distance_km']):.1f} km"
            dur_mins = int(route["total_duration_mins"] or 0)
            route["total_duration_formatted"] = f"{dur_mins // 60}h {dur_mins % 60}m" if dur_mins >= 60 else f"{dur_mins}m"

    return {
        "has_active_route": True,
        "route": route,
        "warehouse": wh,
        "stops": stops,
        "total_stops": len(stops),
        "completed_stops": completed_count,
        "remaining_stops": remaining_count,
        "progress_percent": progress_pct,
        "next_stop": next_stop,
    }


@router.get("/my-history")
def get_driver_delivery_history(
    current_driver_user: Dict[str, Any] = Depends(require_driver),
    db: MediRouteDatabase = Depends(get_db),
):
    driver_id = current_driver_user["driver_profile"]["driver_id"]
    with db.get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT dh.history_id, dh.order_id, dh.route_id, dh.pharmacy_id,
                       p.name AS pharmacy_name, p.address AS pharmacy_address,
                       dh.delivered_at, dh.recipient_name, dh.delivery_notes,
                       dh.consignment_weight_kg
                FROM delivery_history dh
                JOIN pharmacies p ON p.pharmacy_id = dh.pharmacy_id
                WHERE dh.driver_id = %s
                ORDER BY dh.delivered_at DESC
                LIMIT 50
                """,
                (driver_id,),
            )
            records = cur.fetchall()
            for r in records:
                r["delivered_at_formatted"] = str(r["delivered_at"])
                r["consignment_weight_formatted"] = f"{float(r['consignment_weight_kg']):.1f} kg"

    return {"history": records, "count": len(records)}


@router.patch("/stops/{stop_id}/deliver")
async def mark_stop_delivered(
    stop_id: str,
    payload: DeliverStopRequest,
    current_driver_user: Dict[str, Any] = Depends(require_driver),
    db: MediRouteDatabase = Depends(get_db),
):
    driver_id = current_driver_user["driver_profile"]["driver_id"]
    driver_name = current_driver_user["driver_profile"]["name"]

    with db.get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT rs.stop_id, rs.route_id, rs.order_id, rs.pharmacy_id,
                       p.name AS pharmacy_name, r.driver_id, rs.delivery_status
                FROM route_stops rs
                JOIN routes r ON r.route_id = rs.route_id
                JOIN pharmacies p ON p.pharmacy_id = rs.pharmacy_id
                WHERE rs.stop_id = %s
                """,
                (stop_id,),
            )
            stop_record = cur.fetchone()

            if not stop_record:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stop record not found.")

            # Drivers may only confirm handovers on stops belonging to their own assigned route.
            if stop_record["driver_id"] != driver_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Security Violation: You are not authorized to mark another driver's stop as delivered.",
                )

            if stop_record["delivery_status"] == "DELIVERED":
                return {
                    "status": "already_delivered",
                    "message": "Duplicate delivery request: This delivery has already been marked completed.",
                    "stop_id": stop_id,
                }

            order_id = stop_record["order_id"]
            route_id = stop_record["route_id"]
            pharmacy_name = stop_record["pharmacy_name"]

            if not order_id:
                cur.execute(
                    """
                    SELECT aoa.order_id
                    FROM active_order_assignments aoa
                    JOIN orders o ON o.order_id = aoa.order_id
                    JOIN route_stops rs ON rs.route_id = aoa.route_id AND rs.pharmacy_id = o.pharmacy_id
                    WHERE rs.stop_id = %s
                    LIMIT 1
                    """,
                    (stop_id,),
                )
                found = cur.fetchone()
                if found:
                    order_id = found["order_id"]

    recipient = payload.recipient_name or "Chief Receiving Pharmacist"
    notes = payload.delivery_notes or "Handover completed intact and temperature verified."

    if order_id:
        db.mark_delivery_completed(
            order_id=order_id,
            route_id=route_id,
            recipient_name=recipient,
            delivery_notes=notes,
        )
    else:
        with db.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE route_stops
                    SET delivery_status = 'DELIVERED',
                        actual_arrival = CURTIME(),
                        recipient_name = %s,
                        delivery_notes = %s,
                        completion_timestamp = NOW()
                    WHERE stop_id = %s
                    """,
                    (recipient, notes, stop_id),
                )

    updated_route_data = get_driver_assigned_route(current_driver_user=current_driver_user, db=db)

    if updated_route_data["remaining_stops"] == 0:
        with db.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("UPDATE routes SET route_status = 'COMPLETED' WHERE route_id = %s", (route_id,))
                cur.execute(
                    """
                    INSERT INTO notifications (
                        notification_id, recipient_user_id, notification_type,
                        title, message, related_route_id, is_read
                    ) VALUES (
                        %s, 'USR-MGR-01', 'SUCCESS', 'Route Fully Completed',
                        CONCAT('Driver ', %s, ' has completed all stops on route ', %s, ' and returned to warehouse.'),
                        %s, FALSE
                    )
                    """,
                    (f"NOTIF-COMP-{int(datetime.now(timezone.utc).timestamp())}", driver_name, route_id, route_id),
                )

    await ws_manager.broadcast({
        "type": "DELIVERY_COMPLETED",
        "title": f"Delivery Completed: {pharmacy_name}",
        "message": f"{driver_name} completed delivery at {pharmacy_name}. Handed to {recipient}.",
        "stop_id": stop_id,
        "order_id": order_id,
        "route_id": route_id,
        "driver_id": driver_id,
        "driver_name": driver_name,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    })

    return {
        "status": "success",
        "message": f"Delivery completed for stop '{stop_id}' at {pharmacy_name}. Handover signed by {recipient}.",
        "stop_id": stop_id,
        "order_id": order_id,
        "delivered_at": datetime.now().strftime("%I:%M %p"),
        "total_stops": updated_route_data["total_stops"],
        "completed_stops": updated_route_data["completed_stops"],
        "remaining_stops": updated_route_data["remaining_stops"],
        "progress_percent": updated_route_data["progress_percent"],
        "next_stop": updated_route_data["next_stop"],
        "updated_stops": updated_route_data["stops"],
    }
