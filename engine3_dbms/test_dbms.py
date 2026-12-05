"""
MEDIROUTE — Engine 3: Database Management Systems (DBMS)
test_dbms.py: Comprehensive test suite executing against LIVE MySQL / MariaDB (mediroute_db).
Never uses SQLite as a silent replacement.
Validates: CRUD, ACID transactions, referential integrity, duplicate assignment prevention,
delivery history preservation, and notification management.
Fully idempotent and cleanly repeatable.
"""

import pytest
import pymysql
from datetime import date, datetime

from db_client import (
    MediRouteDatabase,
    DatabaseError,
    OrderAssignmentError,
    DEFAULT_DB_CONFIG,
)


@pytest.fixture(scope="session")
def db():
    """Initializes and returns the live MySQL MediRoute database client."""
    database = MediRouteDatabase(DEFAULT_DB_CONFIG)
    with database.get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT VERSION(), DATABASE();")
            ver = cur.fetchone()
            assert ver is not None, "Failed to connect to MySQL database."
            assert ver["DATABASE()"] == "mediroute_db", f"Connected to wrong database: {ver['DATABASE()']}"
    return database


@pytest.fixture(autouse=True)
def clean_test_state(db: MediRouteDatabase):
    """
    Cleans up any ephemeral test rows before and after each test run.
    Ensures 100% test isolation and idempotency.
    """
    def _do_clean():
        with db.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM notifications WHERE notification_id LIKE '%TEST%' OR notification_id LIKE '%UNIT%'")
                cur.execute("DELETE FROM delivery_history WHERE order_id LIKE '%TEST%' OR order_id = 'ORD-001'")
                cur.execute("DELETE FROM active_order_assignments WHERE route_id LIKE '%TEST%' OR order_id = 'ORD-001'")
                cur.execute("DELETE FROM route_stops WHERE route_id LIKE '%TEST%'")
                cur.execute("DELETE FROM routes WHERE route_id LIKE '%TEST%'")
                cur.execute("DELETE FROM order_items WHERE order_id LIKE '%TEST%'")
                cur.execute("DELETE FROM orders WHERE order_id LIKE '%TEST%'")
                cur.execute("DELETE FROM drivers WHERE driver_id LIKE '%TEST%'")
                cur.execute("DELETE FROM users WHERE user_id LIKE '%TEST%'")
                cur.execute("DELETE FROM vehicles WHERE vehicle_id LIKE '%TEST%'")
                cur.execute("DELETE FROM pharmacies WHERE pharmacy_id LIKE '%TEST%'")
                cur.execute("UPDATE orders SET status = 'PENDING' WHERE order_id = 'ORD-001'")

    _do_clean()
    yield
    _do_clean()


class TestDBMS:
    """Test suite testing actual MySQL operations on mediroute_db."""

    # 1. Add Pharmacy Test
    def test_add_pharmacy(self, db: MediRouteDatabase):
        """Tests adding a verified pharmacy facility."""
        test_pharm = {
            "pharmacy_id": "PHARM-TEST-99",
            "name": "SDM Hospital Pharmacy",
            "contact_phone": "+91 836 246 7788",
            "contact_email": "sdmpharma@sdm.edu",
            "address": "Manjushree Nagar, Sattur, Dharwad",
            "area": "Sattur",
            "city": "Dharwad",
            "latitude": 15.4212000,
            "longitude": 75.0534000,
            "delivery_window_start": "09:00:00",
            "delivery_window_end": "16:00:00",
            "service_time_mins": 25,
            "is_active": True,
            "geocoding_verified": True,
        }
        pharm_id = db.add_pharmacy(test_pharm)
        assert pharm_id == "PHARM-TEST-99"

        retrieved = db.get_pharmacy("PHARM-TEST-99")
        assert retrieved is not None
        assert retrieved["name"] == "SDM Hospital Pharmacy"
        assert retrieved["city"] == "Dharwad"
        assert float(retrieved["latitude"]) == pytest.approx(15.4212, rel=1e-4)

    # 2. Add Vehicle Test
    def test_add_vehicle(self, db: MediRouteDatabase):
        """Tests registering a new vehicle in fleet table."""
        test_veh = {
            "vehicle_id": "VEH-TEST-99",
            "name": "Electric Mini Cargo",
            "vehicle_type": "CARGO_AUTO",
            "registration_number": "KA-25-EV-9999",
            "capacity_kg": 450.00,
            "is_available": True,
            "current_status": "OPERATIONAL",
            "maintenance_notes": "Zero-emission trial unit",
        }
        veh_id = db.add_vehicle(test_veh)
        assert veh_id == "VEH-TEST-99"

        with db.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT * FROM vehicles WHERE vehicle_id = %s", ("VEH-TEST-99",))
                row = cur.fetchone()
                assert row is not None
                assert row["registration_number"] == "KA-25-EV-9999"
                assert float(row["capacity_kg"]) == 450.00

    # 3. Add Driver and User Account Test
    def test_add_driver(self, db: MediRouteDatabase):
        """Tests onboarding a driver with linked user login account."""
        user_data = {
            "user_id": "USR-DRV-TEST",
            "name": "Basappa Hadagali",
            "email": "basappa@mediroute.io",
            "password_hash": "$pbkdf2-sha256$29000$test$hashedpasswordhere",
        }
        driver_data = {
            "driver_id": "DRV-TEST-99",
            "user_id": "USR-DRV-TEST",
            "name": "Basappa Hadagali",
            "contact_phone": "+91 94489 99999",
            "license_number": "KA-25-2021-99881",
            "is_available": True,
            "shift_start": "09:00:00",
            "shift_end": "17:00:00",
            "max_daily_hours": 8.00,
            "account_status": "ACTIVE",
        }
        drv_id = db.add_driver(driver_data, user_data)
        assert drv_id == "DRV-TEST-99"

        with db.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT * FROM drivers WHERE driver_id = %s", ("DRV-TEST-99",))
                d = cur.fetchone()
                assert d is not None
                assert d["license_number"] == "KA-25-2021-99881"

                cur.execute("SELECT * FROM users WHERE user_id = %s", ("USR-DRV-TEST",))
                u = cur.fetchone()
                assert u is not None
                assert u["role"] == "DRIVER"

    # 4. Create Multi-Item Order Test
    def test_create_order_with_items(self, db: MediRouteDatabase):
        """Tests creating an order with multiple line items in single ACID transaction."""
        order_data = {
            "order_id": "ORD-TEST-901",
            "pharmacy_id": "PHARM-01",
            "order_date": date.today(),
            "priority": "HIGH",
            "status": "PENDING",
            "delivery_window_start": "10:00:00",
            "delivery_window_end": "13:00:00",
            "total_weight_kg": 45.00,
            "notes": "Emergency surgery supplies",
        }
        items = [
            {
                "item_id": "ITM-901-A",
                "medicine_name": "Tranexamic Acid Injections",
                "quantity": 30,
                "unit_weight_kg": 0.500,
                "total_item_weight_kg": 15.00,
            },
            {
                "item_id": "ITM-901-B",
                "medicine_name": "Ringer Lactate 500ml",
                "quantity": 50,
                "unit_weight_kg": 0.600,
                "total_item_weight_kg": 30.00,
            },
        ]
        ord_id = db.create_order(order_data, items)
        assert ord_id == "ORD-TEST-901"

        order = db.get_order("ORD-TEST-901")
        assert order is not None
        assert order["priority"] == "HIGH"
        assert len(order["items"]) == 2
        assert float(order["total_weight_kg"]) == 45.00

    # 5. Update Order Test
    def test_update_order(self, db: MediRouteDatabase):
        """Tests updating an order priority and delivery window."""
        # Ensure base order exists
        order_data = {
            "order_id": "ORD-TEST-902",
            "pharmacy_id": "PHARM-01",
            "order_date": date.today(),
            "priority": "STANDARD",
            "status": "PENDING",
            "delivery_window_start": "09:00:00",
            "delivery_window_end": "17:00:00",
            "total_weight_kg": 20.00,
            "notes": "Routine update test",
        }
        db.create_order(order_data, [])

        success = db.update_order(
            "ORD-TEST-902",
            {
                "priority": "CRITICAL",
                "delivery_window_end": "12:00:00",
                "notes": "Escalated to critical emergency dispatch",
            },
        )
        assert success is True

        order = db.get_order("ORD-TEST-902")
        assert order["priority"] == "CRITICAL"
        assert str(order["delivery_window_end"]) == "12:00:00"

    # 6. Cancel Order Test
    def test_cancel_order(self, db: MediRouteDatabase):
        """Tests cancelling an order and removing active assignments."""
        order_data = {
            "order_id": "ORD-TEST-903",
            "pharmacy_id": "PHARM-02",
            "order_date": date.today(),
            "priority": "STANDARD",
            "status": "PENDING",
            "delivery_window_start": "10:00:00",
            "delivery_window_end": "14:00:00",
            "total_weight_kg": 15.00,
            "notes": "Cancellation test",
        }
        db.create_order(order_data, [])

        success = db.cancel_order("ORD-TEST-903", reason="Prescription revised by physician")
        assert success is True

        order = db.get_order("ORD-TEST-903")
        assert order["status"] == "CANCELLED"
        assert "Prescription revised" in order["notes"]

    # 7. Create Route and Route Stops Test
    def test_create_route_and_stops(self, db: MediRouteDatabase):
        """Tests creating an optimized route with sequential stops."""
        route_data = {
            "route_id": "RT-TEST-01",
            "driver_id": "DRV-01",
            "vehicle_id": "VEH-01",
            "schedule_date": date.today(),
            "route_status": "PLANNED",
            "total_distance_km": 16.40,
            "total_duration_mins": 65.00,
            "warehouse_departure": "09:00:00",
            "expected_warehouse_return": "11:55:00",
        }
        stops = [
            {
                "stop_id": "ST-TEST-01",
                "stop_sequence": 1,
                "pharmacy_id": "PHARM-01",
                "order_id": "ORD-001",
                "expected_arrival": "09:35:00",
                "expected_departure": "10:00:00",
                "delivery_status": "SCHEDULED",
            },
        ]
        r_id = db.create_route_with_stops(route_data, stops)
        assert r_id == "RT-TEST-01"

        # Verify order status became SCHEDULED
        o1 = db.get_order("ORD-001")
        assert o1["status"] == "SCHEDULED"

    # 8. Prevent Duplicate Active Order Assignment Test
    def test_prevent_duplicate_active_order_assignment(self, db: MediRouteDatabase):
        """
        Tests DBMS enforcement that an order CANNOT be assigned to multiple active routes.
        First assigns ORD-001 to RT-TEST-01. Attempting to assign ORD-001 to RT-TEST-02 must fail!
        """
        route1 = {
            "route_id": "RT-TEST-01",
            "driver_id": "DRV-01",
            "vehicle_id": "VEH-01",
            "schedule_date": date.today(),
            "route_status": "PLANNED",
            "total_distance_km": 16.40,
            "total_duration_mins": 65.00,
            "warehouse_departure": "09:00:00",
            "expected_warehouse_return": "11:55:00",
        }
        stops1 = [
            {
                "stop_id": "ST-TEST-01",
                "stop_sequence": 1,
                "pharmacy_id": "PHARM-01",
                "order_id": "ORD-001",
                "expected_arrival": "09:35:00",
                "expected_departure": "10:00:00",
                "delivery_status": "SCHEDULED",
            }
        ]
        db.create_route_with_stops(route1, stops1)

        conflicting_route = {
            "route_id": "RT-TEST-02",
            "driver_id": "DRV-02",
            "vehicle_id": "VEH-02",
            "schedule_date": date.today(),
            "route_status": "PLANNED",
            "total_distance_km": 14.00,
            "total_duration_mins": 50.00,
            "warehouse_departure": "10:00:00",
            "expected_warehouse_return": "12:00:00",
        }
        duplicate_stops = [
            {
                "stop_id": "ST-TEST-02",
                "stop_sequence": 1,
                "pharmacy_id": "PHARM-01",
                "order_id": "ORD-001",  # Duplicate assignment!
                "expected_arrival": "10:30:00",
                "expected_departure": "11:00:00",
                "delivery_status": "SCHEDULED",
            }
        ]

        with pytest.raises(OrderAssignmentError) as exc_info:
            db.create_route_with_stops(conflicting_route, duplicate_stops)

        assert "already assigned" in str(exc_info.value)

    # 9. Mark Delivery Completed & Preserve History Test
    def test_mark_delivery_completed_and_preserve_history(self, db: MediRouteDatabase):
        """
        Tests completing delivery in single transaction:
        - Updates stop status to DELIVERED
        - Updates order status to DELIVERED
        - Deletes active assignment
        - Writes permanent audit row to delivery_history
        - Emits Manager notification
        """
        route1 = {
            "route_id": "RT-TEST-01",
            "driver_id": "DRV-01",
            "vehicle_id": "VEH-01",
            "schedule_date": date.today(),
            "route_status": "PLANNED",
            "total_distance_km": 16.40,
            "total_duration_mins": 65.00,
            "warehouse_departure": "09:00:00",
            "expected_warehouse_return": "11:55:00",
        }
        stops1 = [
            {
                "stop_id": "ST-TEST-01",
                "stop_sequence": 1,
                "pharmacy_id": "PHARM-01",
                "order_id": "ORD-001",
                "expected_arrival": "09:35:00",
                "expected_departure": "10:00:00",
                "delivery_status": "SCHEDULED",
            }
        ]
        db.create_route_with_stops(route1, stops1)

        success = db.mark_delivery_completed(
            order_id="ORD-001",
            route_id="RT-TEST-01",
            recipient_name="Dr. Basavaraj K. (Chief Pharmacist)",
            delivery_notes="Insulin boxes intact, cold chain verified at 4°C",
        )
        assert success is True

        # 1. Verify order status is DELIVERED
        order = db.get_order("ORD-001")
        assert order["status"] == "DELIVERED"

        # 2. Verify active assignment was cleanly removed
        with db.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT * FROM active_order_assignments WHERE order_id = %s", ("ORD-001",))
                assert cur.fetchone() is None, "Active assignment should be deleted upon completion."

                # 3. Verify permanent delivery history record
                cur.execute("SELECT * FROM delivery_history WHERE order_id = %s", ("ORD-001",))
                hist = cur.fetchone()
                assert hist is not None, "Delivery history record must be preserved!"
                assert hist["recipient_name"] == "Dr. Basavaraj K. (Chief Pharmacist)"
                assert hist["route_id"] == "RT-TEST-01"
                assert float(hist["consignment_weight_kg"]) == 35.00

                # 4. Verify stop record updated
                cur.execute("SELECT * FROM route_stops WHERE order_id = %s AND route_id = 'RT-TEST-01'", ("ORD-001",))
                stop = cur.fetchone()
                assert stop["delivery_status"] == "DELIVERED"
                assert stop["completion_timestamp"] is not None

    # 10. Notifications CRUD Test
    def test_create_and_read_notifications(self, db: MediRouteDatabase):
        """Tests creating, fetching, and acknowledging operational notifications."""
        notif_id = f"NOTIF-UNIT-{int(datetime.now().timestamp() * 1000)}"
        created_id = db.create_notification({
            "notification_id": notif_id,
            "recipient_user_id": "USR-MGR-01",
            "notification_type": "WARNING",
            "title": "Weather Alert",
            "message": "Heavy monsoon showers reported on PB Road near Vidyanagar.",
            "related_route_id": None,
            "related_order_id": None,
            "is_read": False,
        })
        assert created_id == notif_id

        # Read unread notifications
        unread = db.get_notifications("USR-MGR-01", unread_only=True)
        assert any(n["notification_id"] == notif_id for n in unread)

        # Mark as read
        ok = db.mark_notification_as_read(notif_id)
        assert ok is True

        # Verify not in unread anymore
        unread_after = db.get_notifications("USR-MGR-01", unread_only=True)
        assert not any(n["notification_id"] == notif_id for n in unread_after)

    # 11. Foreign Key Referential Integrity Test
    def test_referential_integrity_foreign_key(self, db: MediRouteDatabase):
        """Tests MySQL rejects orders with invalid pharmacy foreign key."""
        bad_order = {
            "order_id": "ORD-BAD-FK",
            "pharmacy_id": "PHARM-NON-EXISTENT",
            "order_date": date.today(),
            "priority": "STANDARD",
            "status": "PENDING",
            "delivery_window_start": "09:00:00",
            "delivery_window_end": "17:00:00",
            "total_weight_kg": 10.00,
            "notes": "Should fail foreign key",
        }
        with pytest.raises(pymysql.err.IntegrityError):
            db.create_order(bad_order, [])
