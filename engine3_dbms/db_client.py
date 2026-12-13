from __future__ import annotations

import os
from contextlib import contextmanager
from datetime import datetime
import logging
from typing import Any, Dict, List, Optional, Sequence
import uuid

import pymysql
from pymysql.cursors import DictCursor

logger = logging.getLogger("mediroute.dbms.client")

DEFAULT_DB_CONFIG: Dict[str, Any] = {
    "host": os.getenv("DB_HOST", "127.0.0.1"),
    "port": int(os.getenv("DB_PORT", "3306")),
    "user": os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD", ""),
    "database": os.getenv("DB_NAME", "mediroute_db"),
    "charset": "utf8mb4",
    "autocommit": False,
    "ssl": os.getenv("DB_SSL", "false").lower() in ("1", "true", "yes", "required"),
}

# Restrict dynamic UPDATE columns so unvalidated request keys cannot alter SQL identifiers.
ALLOWED_ORDER_UPDATE_FIELDS = frozenset({
    "pharmacy_id",
    "order_date",
    "priority",
    "status",
    "delivery_window_start",
    "delivery_window_end",
    "total_weight_kg",
    "notes",
})


class DatabaseError(Exception):
    """Base exception for MediRoute DBMS operations."""


class OrderAssignmentError(DatabaseError):
    """Raised when an order is already linked to another active route."""


def _next_record_id(prefix: str, tag: Optional[str] = None) -> str:
    """Builds a readable primary key with a random suffix to prevent sub-second collisions."""
    ts = int(datetime.now().timestamp())
    rand_hex = uuid.uuid4().hex[:6]
    if tag:
        return f"{prefix}-{tag}-{ts}-{rand_hex}"
    return f"{prefix}-{ts}-{rand_hex}"


class MediRouteDatabase:
    """Manages connections and ACID transactions against MySQL (mediroute_db)."""

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = dict(config or DEFAULT_DB_CONFIG)

    @contextmanager
    def get_connection(self):
        """
        Opens a MySQL connection with autocommit disabled so multi-statement
        workflows either commit together or roll back cleanly on any failure.
        """
        connect_kwargs: Dict[str, Any] = {
            "host": self.config["host"],
            "port": int(self.config["port"]),
            "user": self.config["user"],
            "password": self.config["password"],
            "database": self.config["database"],
            "charset": self.config.get("charset", "utf8mb4"),
            "cursorclass": DictCursor,
            "autocommit": False,
        }
        if self.config.get("ssl"):
            connect_kwargs["ssl"] = {"ssl": True}
        conn = pymysql.connect(**connect_kwargs)
        try:
            yield conn
            conn.commit()
        except Exception as exc:
            conn.rollback()
            logger.error("Transaction rolled back due to error: %s", exc)
            raise
        finally:
            conn.close()

    def _fetch_one(self, sql: str, params: Sequence[Any] | Dict[str, Any] = ()) -> Optional[Dict[str, Any]]:
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, params)
                return cur.fetchone()

    def _fetch_all(self, sql: str, params: Sequence[Any] | Dict[str, Any] = ()) -> List[Dict[str, Any]]:
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, params)
                return list(cur.fetchall())

    def _execute(self, sql: str, params: Sequence[Any] | Dict[str, Any] = ()) -> int:
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, params)
                return cur.rowcount

    def add_pharmacy(self, pharmacy_data: Dict[str, Any]) -> str:
        """Inserts a verified partner pharmacy node into the twin-city network."""
        sql = """
        INSERT INTO pharmacies (
            pharmacy_id, name, contact_phone, contact_email, address, area, city,
            latitude, longitude, delivery_window_start, delivery_window_end, service_time_mins,
            is_active, geocoding_verified
        ) VALUES (
            %(pharmacy_id)s, %(name)s, %(contact_phone)s, %(contact_email)s, %(address)s,
            %(area)s, %(city)s, %(latitude)s, %(longitude)s, %(delivery_window_start)s,
            %(delivery_window_end)s, %(service_time_mins)s, %(is_active)s, %(geocoding_verified)s
        )
        """
        self._execute(sql, pharmacy_data)
        return pharmacy_data["pharmacy_id"]

    def get_pharmacy(self, pharmacy_id: str) -> Optional[Dict[str, Any]]:
        """Retrieves a single pharmacy record by primary key."""
        return self._fetch_one("SELECT * FROM pharmacies WHERE pharmacy_id = %s", (pharmacy_id,))

    def add_vehicle(self, vehicle_data: Dict[str, Any]) -> str:
        """Registers a delivery vehicle unit and its payload limit."""
        sql = """
        INSERT INTO vehicles (
            vehicle_id, name, vehicle_type, registration_number, capacity_kg,
            is_available, current_status, maintenance_notes
        ) VALUES (
            %(vehicle_id)s, %(name)s, %(vehicle_type)s, %(registration_number)s,
            %(capacity_kg)s, %(is_available)s, %(current_status)s, %(maintenance_notes)s
        )
        """
        self._execute(sql, vehicle_data)
        return vehicle_data["vehicle_id"]

    def add_driver(self, driver_data: Dict[str, Any], user_data: Optional[Dict[str, Any]] = None) -> str:
        """
        Onboards a driver and (when provided) their linked login user in one transaction,
        avoiding orphaned user rows if the driver insert fails on license uniqueness.
        """
        user_sql = """
        INSERT INTO users (user_id, name, email, password_hash, role, account_status)
        VALUES (%(user_id)s, %(name)s, %(email)s, %(password_hash)s, 'DRIVER', 'ACTIVE')
        """
        driver_sql = """
        INSERT INTO drivers (
            driver_id, user_id, name, contact_phone, license_number,
            is_available, shift_start, shift_end, max_daily_hours, account_status
        ) VALUES (
            %(driver_id)s, %(user_id)s, %(name)s, %(contact_phone)s, %(license_number)s,
            %(is_available)s, %(shift_start)s, %(shift_end)s, %(max_daily_hours)s, %(account_status)s
        )
        """
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                if user_data:
                    cur.execute(user_sql, user_data)
                cur.execute(driver_sql, driver_data)
        return driver_data["driver_id"]

    def create_order(self, order_data: Dict[str, Any], items: List[Dict[str, Any]]) -> str:
        """Creates an order header and all medicine line items atomically."""
        order_sql = """
        INSERT INTO orders (
            order_id, pharmacy_id, order_date, priority, status,
            delivery_window_start, delivery_window_end, total_weight_kg, notes
        ) VALUES (
            %(order_id)s, %(pharmacy_id)s, %(order_date)s, %(priority)s, %(status)s,
            %(delivery_window_start)s, %(delivery_window_end)s, %(total_weight_kg)s, %(notes)s
        )
        """
        item_sql = """
        INSERT INTO order_items (
            item_id, order_id, medicine_name, quantity, unit_weight_kg, total_item_weight_kg
        ) VALUES (
            %(item_id)s, %(order_id)s, %(medicine_name)s, %(quantity)s, %(unit_weight_kg)s, %(total_item_weight_kg)s
        )
        """
        order_id = order_data["order_id"]
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(order_sql, order_data)
                for item in items:
                    row = {**item, "order_id": order_id}
                    cur.execute(item_sql, row)
        return order_id

    def get_order(self, order_id: str) -> Optional[Dict[str, Any]]:
        """Retrieves an order along with its line items, or None if missing."""
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT * FROM orders WHERE order_id = %s", (order_id,))
                order = cur.fetchone()
                if not order:
                    return None
                cur.execute("SELECT * FROM order_items WHERE order_id = %s", (order_id,))
                order["items"] = list(cur.fetchall())
                return order

    def update_order(self, order_id: str, updates: Dict[str, Any]) -> bool:
        """Updates allowlisted order fields and returns whether a row matched."""
        if not updates:
            return False

        invalid_fields = set(updates.keys()) - ALLOWED_ORDER_UPDATE_FIELDS
        if invalid_fields:
            raise DatabaseError(f"Unsupported order field(s) for update: {', '.join(sorted(invalid_fields))}")

        assignments = [f"`{col}` = %s" for col in updates]
        params: List[Any] = list(updates.values()) + [order_id]
        sql = f"UPDATE orders SET {', '.join(assignments)} WHERE order_id = %s"
        return self._execute(sql, params) > 0

    def cancel_order(self, order_id: str, reason: str = "Cancelled by Manager") -> bool:
        """Cancels an order, frees any active route lock, and skips pending stops."""
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE orders
                    SET status = 'CANCELLED',
                        notes = CONCAT(IFNULL(notes, ''), ' [CANCELLED: ', %s, ']')
                    WHERE order_id = %s
                    """,
                    (reason, order_id),
                )
                # Release the assignment lock so replanning does not carry a dead consignment.
                cur.execute("DELETE FROM active_order_assignments WHERE order_id = %s", (order_id,))
                cur.execute("UPDATE route_stops SET delivery_status = 'SKIPPED' WHERE order_id = %s", (order_id,))
                return True

    def _ensure_order_unassigned(self, cur, order_id: str) -> None:
        """Fails fast if an order is already locked to another active route."""
        cur.execute("SELECT route_id FROM active_order_assignments WHERE order_id = %s", (order_id,))
        existing = cur.fetchone()
        if existing:
            raise OrderAssignmentError(
                f"Integrity Breach: Order '{order_id}' is already assigned to active route '{existing['route_id']}'!"
            )

    def create_route_with_stops(self, route_data: Dict[str, Any], stops: List[Dict[str, Any]]) -> str:
        """
        Persists a route and its stop sequence while enforcing the exactly-once
        assignment invariant via `active_order_assignments`.
        """
        route_sql = """
        INSERT INTO routes (
            route_id, driver_id, vehicle_id, schedule_date, route_status,
            total_distance_km, total_duration_mins, warehouse_departure, expected_warehouse_return
        ) VALUES (
            %(route_id)s, %(driver_id)s, %(vehicle_id)s, %(schedule_date)s, %(route_status)s,
            %(total_distance_km)s, %(total_duration_mins)s, %(warehouse_departure)s, %(expected_warehouse_return)s
        )
        """
        stop_sql = """
        INSERT INTO route_stops (
            stop_id, route_id, stop_sequence, pharmacy_id, order_id,
            expected_arrival, expected_departure, delivery_status
        ) VALUES (
            %(stop_id)s, %(route_id)s, %(stop_sequence)s, %(pharmacy_id)s, %(order_id)s,
            %(expected_arrival)s, %(expected_departure)s, %(delivery_status)s
        )
        """
        route_id = route_data["route_id"]

        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(route_sql, route_data)

                for stop in stops:
                    stop_row = {**stop, "route_id": route_id}
                    cur.execute(stop_sql, stop_row)

                    order_id = stop_row.get("order_id")
                    if not order_id:
                        continue

                    self._ensure_order_unassigned(cur, order_id)
                    cur.execute(
                        "INSERT INTO active_order_assignments (order_id, route_id) VALUES (%s, %s)",
                        (order_id, route_id),
                    )
                    cur.execute("UPDATE orders SET status = 'SCHEDULED' WHERE order_id = %s", (order_id,))

        return route_id

    def _load_delivery_context(self, cur, order_id: str, route_id: str) -> Dict[str, Any]:
        """Fetches order weight and dispatched fleet/driver IDs needed for the immutable audit log."""
        cur.execute(
            """
            SELECT o.total_weight_kg, o.pharmacy_id, r.driver_id, r.vehicle_id
            FROM orders o
            JOIN routes r ON r.route_id = %s
            WHERE o.order_id = %s
            """,
            (route_id, order_id),
        )
        row = cur.fetchone()
        if not row:
            raise DatabaseError(f"Cannot complete delivery: Order '{order_id}' or Route '{route_id}' not found.")
        return row

    def mark_delivery_completed(
        self,
        order_id: str,
        route_id: str,
        recipient_name: str,
        delivery_notes: str = "Medicine delivered intact",
    ) -> bool:
        """
        Completes a delivery inside a single transaction:
        marks stop and order DELIVERED, clears the active assignment lock,
        writes a snapshot into `delivery_history`, and notifies the manager.
        """
        hist_id = _next_record_id("HIST", order_id)
        notif_id = _next_record_id("NOTIF")

        with self.get_connection() as conn:
            with conn.cursor() as cur:
                ctx = self._load_delivery_context(cur, order_id, route_id)

                cur.execute(
                    """
                    UPDATE route_stops
                    SET delivery_status = 'DELIVERED',
                        actual_arrival = CURTIME(),
                        completion_timestamp = NOW(),
                        recipient_name = %s,
                        delivery_notes = %s
                    WHERE order_id = %s AND route_id = %s
                    """,
                    (recipient_name, delivery_notes, order_id, route_id),
                )
                cur.execute("UPDATE orders SET status = 'DELIVERED' WHERE order_id = %s", (order_id,))
                cur.execute("DELETE FROM active_order_assignments WHERE order_id = %s", (order_id,))

                # Snapshot weight and driver/vehicle into delivery_history so later replans cannot alter audit records.
                cur.execute(
                    """
                    INSERT INTO delivery_history (
                        history_id, order_id, route_id, driver_id, vehicle_id,
                        pharmacy_id, delivered_at, recipient_name, delivery_notes, consignment_weight_kg
                    ) VALUES (
                        %s, %s, %s, %s, %s, %s, NOW(), %s, %s, %s
                    )
                    """,
                    (
                        hist_id,
                        order_id,
                        route_id,
                        ctx["driver_id"],
                        ctx["vehicle_id"],
                        ctx["pharmacy_id"],
                        recipient_name,
                        delivery_notes,
                        ctx["total_weight_kg"],
                    ),
                )

                cur.execute(
                    """
                    INSERT INTO notifications (
                        notification_id, recipient_user_id, notification_type, title, message,
                        related_route_id, related_order_id, is_read
                    ) VALUES (
                        %s, 'USR-MGR-01', 'SUCCESS', 'Medicine Delivered',
                        CONCAT('Order ', %s, ' delivered at ', %s, '. Signed by: ', %s),
                        %s, %s, FALSE
                    )
                    """,
                    (notif_id, order_id, ctx["pharmacy_id"], recipient_name, route_id, order_id),
                )

        return True

    def create_notification(self, notif_data: Dict[str, Any]) -> str:
        """Persists an operational alert for a manager or driver account."""
        sql = """
        INSERT INTO notifications (
            notification_id, recipient_user_id, notification_type, title, message,
            related_route_id, related_order_id, is_read
        ) VALUES (
            %(notification_id)s, %(recipient_user_id)s, %(notification_type)s, %(title)s,
            %(message)s, %(related_route_id)s, %(related_order_id)s, %(is_read)s
        )
        """
        self._execute(sql, notif_data)
        return notif_data["notification_id"]

    def get_notifications(self, user_id: str, unread_only: bool = False) -> List[Dict[str, Any]]:
        """Fetches newest-first alerts for a user, optionally filtering to unread items."""
        sql = "SELECT * FROM notifications WHERE recipient_user_id = %s"
        if unread_only:
            sql += " AND is_read = FALSE"
        sql += " ORDER BY created_at DESC"
        return self._fetch_all(sql, (user_id,))

    def mark_notification_as_read(self, notification_id: str) -> bool:
        """Marks an operational alert as acknowledged."""
        return self._execute("UPDATE notifications SET is_read = TRUE WHERE notification_id = %s", (notification_id,)) > 0
