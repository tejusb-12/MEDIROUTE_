"""
MEDIROUTE — Engine 2: Data Structures and Algorithms (DAA)
tests/fixtures.py: Controlled, verified test fixtures for Hubballi–Dharwad.
Provides standard problem inputs for all DAA unit and constraint tests.
"""

from typing import List
from mediroute_daa.schemas import (
    Warehouse,
    Pharmacy,
    Order,
    OrderItem,
    OrderPriority,
    Vehicle,
    VehicleType,
    Driver,
    Coordinates,
    ProblemInput,
)
from mediroute_daa.distance_matrix import (
    VERIFIED_ROAD_DISTANCES_KM,
    VERIFIED_ROAD_TIMES_MINS,
)


def get_standard_warehouse() -> Warehouse:
    """Returns Hubballi Central Warehouse with verified coordinates."""
    return Warehouse(
        id="WH-HUB-01",
        name="Hubballi Central Warehouse",
        address="APMC Commercial Yard, Amargol, Hubballi, Karnataka 580025",
        coordinates=Coordinates(
            lat=15.3920,
            lng=75.0980,
            address="APMC Commercial Yard, Amargol, Hubballi",
            verified=True,
        ),
        operating_start="09:00",
        operating_end="18:00",
    )


def get_standard_pharmacies() -> List[Pharmacy]:
    """Returns 5 partner pharmacies in Hubballi–Dharwad."""
    return [
        Pharmacy(
            id="PHARM-01",
            name="KIMS LifeCare Pharmacy",
            address="KIMS Hospital Campus, Vidyanagar, Hubballi",
            city="Hubballi",
            coordinates=Coordinates(
                lat=15.3534,
                lng=75.1328,
                address="KIMS Hospital Campus, Vidyanagar, Hubballi",
                verified=True,
            ),
            delivery_window_start="09:00",
            delivery_window_end="12:30",
            service_time_mins=25,
            contact_phone="+91 836 222 5555",
        ),
        Pharmacy(
            id="PHARM-02",
            name="Lifeline Medicos",
            address="Court Circle, Lamington Road, Hubballi",
            city="Hubballi",
            coordinates=Coordinates(
                lat=15.3647,
                lng=75.1240,
                address="Court Circle, Lamington Road, Hubballi",
                verified=True,
            ),
            delivery_window_start="10:00",
            delivery_window_end="13:30",
            service_time_mins=20,
            contact_phone="+91 836 237 1200",
        ),
        Pharmacy(
            id="PHARM-03",
            name="City Health Pharma",
            address="CBT Bus Terminal Road, Durgad Bail, Hubballi",
            city="Hubballi",
            coordinates=Coordinates(
                lat=15.3480,
                lng=75.1415,
                address="CBT Bus Terminal Road, Durgad Bail, Hubballi",
                verified=True,
            ),
            delivery_window_start="10:30",
            delivery_window_end="14:30",
            service_time_mins=20,
            contact_phone="+91 836 244 8899",
        ),
        Pharmacy(
            id="PHARM-04",
            name="Dharwad Central MedStore",
            address="Subhas Road, Near CBT, Dharwad",
            city="Dharwad",
            coordinates=Coordinates(
                lat=15.4589,
                lng=75.0078,
                address="Subhas Road, Near CBT, Dharwad",
                verified=True,
            ),
            delivery_window_start="11:30",
            delivery_window_end="16:00",
            service_time_mins=35,
            contact_phone="+91 836 244 1122",
        ),
        Pharmacy(
            id="PHARM-05",
            name="Jubilee Circle Pharma",
            address="Jubilee Circle, Station Road, Dharwad",
            city="Dharwad",
            coordinates=Coordinates(
                lat=15.4542,
                lng=75.0125,
                address="Jubilee Circle, Station Road, Dharwad",
                verified=True,
            ),
            delivery_window_start="12:00",
            delivery_window_end="17:00",
            service_time_mins=30,
            contact_phone="+91 836 244 3344",
        ),
    ]


def get_standard_vehicles() -> List[Vehicle]:
    """Returns 3 fleet vehicles across 3 capacity classes."""
    return [
        Vehicle(
            id="VEH-01",
            name="Cargo Auto",
            registration="KA-25-EA-1001",
            vehicle_type=VehicleType.CARGO_AUTO,
            capacity_kg=400.0,
            is_available=True,
            max_speed_kmh=35.0,
        ),
        Vehicle(
            id="VEH-02",
            name="Mini Tempo",
            registration="KA-25-TB-2002",
            vehicle_type=VehicleType.MINI_TEMPO,
            capacity_kg=1000.0,
            is_available=True,
            max_speed_kmh=45.0,
        ),
        Vehicle(
            id="VEH-03",
            name="Delivery Truck",
            registration="KA-25-TC-3003",
            vehicle_type=VehicleType.DELIVERY_TRUCK,
            capacity_kg=2500.0,
            is_available=True,
            max_speed_kmh=50.0,
        ),
    ]


def get_standard_drivers() -> List[Driver]:
    """Returns 3 active drivers within 8-hour shift limits."""
    return [
        Driver(
            id="DRV-01",
            name="Rajesh Kumar",
            license_number="KA-25-2018-00452",
            is_available=True,
            shift_start="09:00",
            shift_end="17:00",
            max_working_hours=8.0,
        ),
        Driver(
            id="DRV-02",
            name="Anand Patil",
            license_number="KA-25-2016-00912",
            is_available=True,
            shift_start="09:00",
            shift_end="17:00",
            max_working_hours=8.0,
        ),
        Driver(
            id="DRV-03",
            name="Suresh Shettar",
            license_number="KA-25-2012-00188",
            is_available=True,
            shift_start="09:00",
            shift_end="17:00",
            max_working_hours=8.0,
        ),
    ]


def get_standard_orders() -> List[Order]:
    """Returns 18 sample medicine orders distributed across the 5 pharmacies."""
    return [
        # KIMS LifeCare (PHARM-01) - Orders
        Order(
            id="ORD-001",
            pharmacy_id="PHARM-01",
            pharmacy_name="KIMS LifeCare Pharmacy",
            items=[OrderItem(medicine_name="Insulin Glargine 100IU/ml", quantity=50, unit_weight_kg=0.7)],
            total_weight_kg=35.0,
            priority=OrderPriority.CRITICAL,
            delivery_window_start="09:00",
            delivery_window_end="11:30",
        ),
        Order(
            id="ORD-002",
            pharmacy_id="PHARM-01",
            pharmacy_name="KIMS LifeCare Pharmacy",
            items=[OrderItem(medicine_name="Amoxicillin 500mg Capsules", quantity=60, unit_weight_kg=0.3)],
            total_weight_kg=18.0,
            priority=OrderPriority.HIGH,
            delivery_window_start="09:30",
            delivery_window_end="12:00",
        ),
        Order(
            id="ORD-003",
            pharmacy_id="PHARM-01",
            pharmacy_name="KIMS LifeCare Pharmacy",
            items=[OrderItem(medicine_name="IV Normal Saline 500ml", quantity=80, unit_weight_kg=0.6)],
            total_weight_kg=48.0,
            priority=OrderPriority.STANDARD,
            delivery_window_start="10:00",
            delivery_window_end="12:30",
        ),
        Order(
            id="ORD-004",
            pharmacy_id="PHARM-01",
            pharmacy_name="KIMS LifeCare Pharmacy",
            items=[OrderItem(medicine_name="Metoprolol 50mg Tablets", quantity=40, unit_weight_kg=0.25)],
            total_weight_kg=10.0,
            priority=OrderPriority.STANDARD,
            delivery_window_start="09:30",
            delivery_window_end="12:30",
        ),

        # Lifeline Medicos (PHARM-02) - Orders
        Order(
            id="ORD-005",
            pharmacy_id="PHARM-02",
            pharmacy_name="Lifeline Medicos",
            items=[OrderItem(medicine_name="Rotavirus & MMR Vaccines", quantity=30, unit_weight_kg=2.0)],
            total_weight_kg=60.0,
            priority=OrderPriority.CRITICAL,
            delivery_window_start="10:00",
            delivery_window_end="13:00",
        ),
        Order(
            id="ORD-006",
            pharmacy_id="PHARM-02",
            pharmacy_name="Lifeline Medicos",
            items=[OrderItem(medicine_name="Paracetamol 650mg Blister", quantity=100, unit_weight_kg=0.2)],
            total_weight_kg=20.0,
            priority=OrderPriority.HIGH,
            delivery_window_start="10:30",
            delivery_window_end="13:30",
        ),
        Order(
            id="ORD-007",
            pharmacy_id="PHARM-02",
            pharmacy_name="Lifeline Medicos",
            items=[OrderItem(medicine_name="Pediatric Cough Syrups 100ml", quantity=50, unit_weight_kg=0.4)],
            total_weight_kg=20.0,
            priority=OrderPriority.STANDARD,
            delivery_window_start="11:00",
            delivery_window_end="13:30",
        ),

        # City Health Pharma (PHARM-03) - Orders
        Order(
            id="ORD-008",
            pharmacy_id="PHARM-03",
            pharmacy_name="City Health Pharma",
            items=[OrderItem(medicine_name="ORS Sachet Packs (Carton of 500)", quantity=5, unit_weight_kg=3.0)],
            total_weight_kg=15.0,
            priority=OrderPriority.HIGH,
            delivery_window_start="10:30",
            delivery_window_end="14:00",
        ),
        Order(
            id="ORD-009",
            pharmacy_id="PHARM-03",
            pharmacy_name="City Health Pharma",
            items=[OrderItem(medicine_name="Cetirizine 10mg Tablets", quantity=30, unit_weight_kg=0.2)],
            total_weight_kg=6.0,
            priority=OrderPriority.STANDARD,
            delivery_window_start="11:00",
            delivery_window_end="14:30",
        ),
        Order(
            id="ORD-010",
            pharmacy_id="PHARM-03",
            pharmacy_name="City Health Pharma",
            items=[OrderItem(medicine_name="Pantoprazole 40mg Strip", quantity=40, unit_weight_kg=0.35)],
            total_weight_kg=14.0,
            priority=OrderPriority.STANDARD,
            delivery_window_start="11:00",
            delivery_window_end="14:30",
        ),

        # Dharwad Central MedStore (PHARM-04) - Orders
        Order(
            id="ORD-011",
            pharmacy_id="PHARM-04",
            pharmacy_name="Dharwad Central MedStore",
            items=[OrderItem(medicine_name="Ceftriaxone 1g Injections", quantity=200, unit_weight_kg=1.1)],
            total_weight_kg=220.0,
            priority=OrderPriority.CRITICAL,
            delivery_window_start="12:00",
            delivery_window_end="15:30",
        ),
        Order(
            id="ORD-012",
            pharmacy_id="PHARM-04",
            pharmacy_name="Dharwad Central MedStore",
            items=[OrderItem(medicine_name="Metformin 500mg (Bulk Box)", quantity=80, unit_weight_kg=1.0)],
            total_weight_kg=80.0,
            priority=OrderPriority.HIGH,
            delivery_window_start="12:00",
            delivery_window_end="16:00",
        ),
        Order(
            id="ORD-013",
            pharmacy_id="PHARM-04",
            pharmacy_name="Dharwad Central MedStore",
            items=[OrderItem(medicine_name="Atorvastatin 20mg Tablets", quantity=50, unit_weight_kg=0.6)],
            total_weight_kg=30.0,
            priority=OrderPriority.STANDARD,
            delivery_window_start="12:30",
            delivery_window_end="16:00",
        ),
        Order(
            id="ORD-014",
            pharmacy_id="PHARM-04",
            pharmacy_name="Dharwad Central MedStore",
            items=[OrderItem(medicine_name="Surgical Sutures & Scalpels", quantity=40, unit_weight_kg=0.75)],
            total_weight_kg=30.0,
            priority=OrderPriority.HIGH,
            delivery_window_start="12:30",
            delivery_window_end="16:00",
        ),

        # Jubilee Circle Pharma (PHARM-05) - Orders
        Order(
            id="ORD-015",
            pharmacy_id="PHARM-05",
            pharmacy_name="Jubilee Circle Pharma",
            items=[OrderItem(medicine_name="Sterile Surgical Gloves (Cases)", quantity=50, unit_weight_kg=2.0)],
            total_weight_kg=100.0,
            priority=OrderPriority.HIGH,
            delivery_window_start="12:30",
            delivery_window_end="16:30",
        ),
        Order(
            id="ORD-016",
            pharmacy_id="PHARM-05",
            pharmacy_name="Jubilee Circle Pharma",
            items=[OrderItem(medicine_name="Hospital Grade Disinfectants 5L", quantity=10, unit_weight_kg=6.0)],
            total_weight_kg=60.0,
            priority=OrderPriority.HIGH,
            delivery_window_start="13:00",
            delivery_window_end="17:00",
        ),
        Order(
            id="ORD-017",
            pharmacy_id="PHARM-05",
            pharmacy_name="Jubilee Circle Pharma",
            items=[OrderItem(medicine_name="Bandages & Cotton Rolls (Bulk)", quantity=30, unit_weight_kg=1.0)],
            total_weight_kg=30.0,
            priority=OrderPriority.STANDARD,
            delivery_window_start="13:00",
            delivery_window_end="17:00",
        ),
        Order(
            id="ORD-018",
            pharmacy_id="PHARM-05",
            pharmacy_name="Jubilee Circle Pharma",
            items=[OrderItem(medicine_name="Eye Drops & Ointments Box", quantity=20, unit_weight_kg=0.5)],
            total_weight_kg=10.0,
            priority=OrderPriority.STANDARD,
            delivery_window_start="13:30",
            delivery_window_end="17:00",
        ),
    ]


def create_standard_problem_input() -> ProblemInput:
    """Builds a complete, verified ProblemInput matching the twin-city demonstration."""
    return ProblemInput(
        warehouse=get_standard_warehouse(),
        pharmacies=get_standard_pharmacies(),
        orders=get_standard_orders(),
        vehicles=get_standard_vehicles(),
        drivers=get_standard_drivers(),
        road_distance_matrix_km=VERIFIED_ROAD_DISTANCES_KM,
        road_time_matrix_mins=VERIFIED_ROAD_TIMES_MINS,
        time_limit_seconds=15,
        default_service_time_mins=20,
        timezone="Asia/Kolkata",
    )
