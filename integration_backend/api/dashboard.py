from typing import Any, Dict, List

from fastapi import APIRouter, Depends

from core.dependencies import get_db, require_manager
from db_client import MediRouteDatabase
from schemas.api_schemas import ActivityItem, DashboardSummaryResponse

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/summary", response_model=DashboardSummaryResponse)
def get_dashboard_summary(
    db: MediRouteDatabase = Depends(get_db),
    manager: Dict[str, Any] = Depends(require_manager),
):
    with db.get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    COUNT(*) AS total,
                    SUM(CASE WHEN status = 'PENDING' THEN 1 ELSE 0 END) AS pending,
                    SUM(CASE WHEN status = 'SCHEDULED' THEN 1 ELSE 0 END) AS scheduled,
                    SUM(CASE WHEN status = 'DELIVERED' THEN 1 ELSE 0 END) AS delivered,
                    IFNULL(SUM(CASE WHEN status = 'PENDING' THEN total_weight_kg ELSE 0 END), 0) AS pending_weight
                FROM orders
            """)
            orders_stats = cur.fetchone()

            cur.execute("SELECT COUNT(*) AS total, SUM(CASE WHEN is_available = TRUE THEN 1 ELSE 0 END) AS available FROM drivers")
            driver_stats = cur.fetchone()

            cur.execute("""
                SELECT
                    COUNT(*) AS total,
                    SUM(CASE WHEN is_available = TRUE THEN 1 ELSE 0 END) AS available,
                    IFNULL(SUM(CASE WHEN is_available = TRUE THEN capacity_kg ELSE 0 END), 0) AS total_capacity
                FROM vehicles
            """)
            veh_stats = cur.fetchone()

            cur.execute("SELECT COUNT(*) AS active_routes FROM routes WHERE route_status IN ('PLANNED', 'IN_TRANSIT')")
            routes_row = cur.fetchone()

            cur.execute("SELECT name, address FROM warehouse_config WHERE is_active = TRUE LIMIT 1")
            wh_row = cur.fetchone()

    return DashboardSummaryResponse(
        total_orders=orders_stats["total"],
        pending_orders=orders_stats["pending"],
        scheduled_orders=orders_stats["scheduled"],
        delivered_orders=orders_stats["delivered"],
        available_drivers=driver_stats["available"],
        total_drivers=driver_stats["total"],
        available_vehicles=veh_stats["available"],
        total_vehicles=veh_stats["total"],
        total_fleet_capacity_kg=float(veh_stats["total_capacity"]),
        total_pending_demand_kg=float(orders_stats["pending_weight"]),
        active_routes_count=routes_row["active_routes"],
        warehouse_name=wh_row["name"] if wh_row else "Hubballi Central Warehouse",
        warehouse_address=wh_row["address"] if wh_row else "APMC Commercial Yard, Amargol, Hubballi",
    )


@router.get("/activity", response_model=List[ActivityItem])
def get_recent_activity(
    db: MediRouteDatabase = Depends(get_db),
    manager: Dict[str, Any] = Depends(require_manager),
):
    activity: List[ActivityItem] = []

    with db.get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT h.history_id, h.order_id, p.name AS pharmacy_name, d.name AS driver_name,
                       h.recipient_name, h.delivered_at
                FROM delivery_history h
                JOIN pharmacies p ON p.pharmacy_id = h.pharmacy_id
                JOIN drivers d ON d.driver_id = h.driver_id
                ORDER BY h.delivered_at DESC LIMIT 5
            """)
            for row in cur.fetchall():
                activity.append(ActivityItem(
                    id=row["history_id"],
                    type="DELIVERY",
                    title=f"Delivery Completed at {row['pharmacy_name']}",
                    description=f"{row['driver_name']} handed order {row['order_id']} to {row['recipient_name']}.",
                    timestamp=str(row["delivered_at"]),
                ))

            cur.execute("SELECT notification_id, title, message, created_at FROM notifications ORDER BY created_at DESC LIMIT 5")
            for n in cur.fetchall():
                activity.append(ActivityItem(
                    id=n["notification_id"],
                    type="ALERT",
                    title=n["title"],
                    description=n["message"],
                    timestamp=str(n["created_at"]),
                ))

    return activity[:10]


@router.get("/monitoring")
def get_delivery_monitoring_telemetry(
    db: MediRouteDatabase = Depends(get_db),
    manager: Dict[str, Any] = Depends(require_manager),
):
    with db.get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    SUM(CASE WHEN status = 'SCHEDULED' THEN 1 ELSE 0 END) AS assigned_count,
                    SUM(CASE WHEN status = 'DELIVERED' THEN 1 ELSE 0 END) AS completed_count,
                    SUM(CASE WHEN status = 'PENDING' THEN 1 ELSE 0 END) AS pending_count,
                    COUNT(*) AS total_orders
                FROM orders
            """)
            counts = cur.fetchone()

            cur.execute("""
                SELECT
                    r.route_id, r.driver_id, d.name AS driver_name, d.contact_phone AS driver_phone,
                    r.vehicle_id, v.name AS vehicle_name, v.registration_number, v.vehicle_type,
                    v.capacity_kg, r.route_status, r.total_distance_km, r.total_duration_mins,
                    (SELECT COUNT(*) FROM route_stops rs WHERE rs.route_id = r.route_id) AS total_stops,
                    (SELECT COUNT(*) FROM route_stops rs WHERE rs.route_id = r.route_id AND rs.delivery_status = 'DELIVERED') AS completed_stops
                FROM routes r
                JOIN drivers d ON d.driver_id = r.driver_id
                JOIN vehicles v ON v.vehicle_id = r.vehicle_id
                WHERE r.route_status IN ('PLANNED', 'IN_TRANSIT', 'COMPLETED')
                ORDER BY r.schedule_date DESC, r.route_id ASC
            """)
            routes_progress = cur.fetchall()

            for rp in routes_progress:
                total = rp["total_stops"] or 0
                completed = rp["completed_stops"] or 0
                rp["remaining_stops"] = total - completed
                rp["progress_percent"] = round((completed / total) * 100, 1) if total > 0 else 0.0

                cur.execute("""
                    SELECT rs.stop_id, rs.stop_sequence, p.name AS pharmacy_name, p.address
                    FROM route_stops rs
                    JOIN pharmacies p ON p.pharmacy_id = rs.pharmacy_id
                    WHERE rs.route_id = %s AND rs.delivery_status != 'DELIVERED'
                    ORDER BY rs.stop_sequence ASC LIMIT 1
                """, (rp["route_id"],))
                next_st = cur.fetchone()
                rp["next_pharmacy"] = next_st["pharmacy_name"] if next_st else "Route Complete"
                rp["next_stop_id"] = next_st["stop_id"] if next_st else None

            cur.execute("""
                SELECT dh.history_id, dh.order_id, dh.route_id, dh.driver_id,
                       d.name AS driver_name, p.name AS pharmacy_name,
                       dh.delivered_at, dh.recipient_name, dh.delivery_notes, dh.consignment_weight_kg
                FROM delivery_history dh
                JOIN drivers d ON d.driver_id = dh.driver_id
                JOIN pharmacies p ON p.pharmacy_id = dh.pharmacy_id
                ORDER BY dh.delivered_at DESC LIMIT 10
            """)
            latest_deliveries = cur.fetchall()
            for ld in latest_deliveries:
                ld["delivered_at_str"] = str(ld["delivered_at"])

    return {
        "assigned_deliveries": counts["assigned_count"] or 0,
        "completed_deliveries": counts["completed_count"] or 0,
        "pending_deliveries": counts["pending_count"] or 0,
        "total_orders": counts["total_orders"] or 0,
        "active_routes_progress": routes_progress,
        "latest_activity": latest_deliveries,
    }
