from __future__ import annotations

from enum import Enum
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, field_validator, model_validator


class SchedulingStatus(str, Enum):
    FEASIBLE = "FEASIBLE"
    INFEASIBLE = "INFEASIBLE"
    ERROR = "ERROR"


class OrderPriority(str, Enum):
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    STANDARD = "STANDARD"


class VehicleType(str, Enum):
    CARGO_AUTO = "CARGO_AUTO"
    MINI_TEMPO = "MINI_TEMPO"
    DELIVERY_TRUCK = "DELIVERY_TRUCK"


class ConstraintRule(str, Enum):
    VEHICLE_CAPACITY = "VEHICLE_CAPACITY"
    DRIVER_AVAILABILITY = "DRIVER_AVAILABILITY"
    DRIVER_WORKING_HOURS = "DRIVER_WORKING_HOURS"
    PHARMACY_TIME_WINDOWS = "PHARMACY_TIME_WINDOWS"
    VEHICLE_AVAILABILITY = "VEHICLE_AVAILABILITY"
    ROUTE_FEASIBILITY = "ROUTE_FEASIBILITY"
    EXACTLY_ONCE_ASSIGNMENT = "EXACTLY_ONCE_ASSIGNMENT"
    ONE_DRIVER_ONE_VEHICLE = "ONE_DRIVER_ONE_VEHICLE"
    WAREHOUSE_START_INVARIANT = "WAREHOUSE_START_INVARIANT"
    WAREHOUSE_RETURN_INVARIANT = "WAREHOUSE_RETURN_INVARIANT"


class Coordinates(BaseModel):
    lat: float = Field(..., description="Latitude in decimal degrees", ge=-90.0, le=90.0)
    lng: float = Field(..., description="Longitude in decimal degrees", ge=-180.0, le=180.0)
    address: str = Field(..., description="Physical address string")
    verified: bool = Field(default=True, description="Whether coordinates have been geocoded and verified")
    geocoded_at: Optional[str] = Field(default=None, description="ISO timestamp of geocode verification")


class Warehouse(BaseModel):
    id: str = Field(default="WH-HUB-01", description="Unique warehouse identifier")
    name: str = Field(default="Hubballi Central Warehouse", description="Facility name")
    address: str = Field(default="APMC Commercial Yard, Amargol, Hubballi, Karnataka 580025")
    coordinates: Coordinates
    operating_start: str = Field(default="08:00", description="Warehouse operational opening time (HH:MM)")
    operating_end: str = Field(default="18:00", description="Warehouse operational closing time (HH:MM)")


class Pharmacy(BaseModel):
    id: str = Field(..., description="Unique pharmacy code (e.g. PHARM-01)")
    name: str = Field(..., description="Commercial pharmacy name")
    address: str = Field(..., description="Street address in Hubballi–Dharwad")
    city: str = Field(..., description="Hubballi or Dharwad")
    coordinates: Coordinates
    delivery_window_start: str = Field(default="09:00", description="Earliest delivery acceptance time (HH:MM)")
    delivery_window_end: str = Field(default="17:00", description="Latest delivery acceptance time (HH:MM)")
    service_time_mins: int = Field(default=20, ge=5, le=120, description="Unloading and inspection service time in minutes")
    contact_phone: Optional[str] = Field(default=None, description="Receiving contact phone number")


class OrderItem(BaseModel):
    medicine_name: str = Field(..., description="Generic or brand pharmaceutical name")
    quantity: int = Field(..., ge=1, description="Number of packaging units")
    unit_weight_kg: float = Field(..., gt=0.0, description="Weight per unit in kilograms")


class Order(BaseModel):
    id: str = Field(..., description="Unique order reference (e.g. ORD-001)")
    pharmacy_id: str = Field(..., description="Destination pharmacy ID")
    pharmacy_name: str = Field(..., description="Destination pharmacy name")
    items: List[OrderItem] = Field(default_factory=list, description="List of medicines in this consignment")
    total_weight_kg: float = Field(..., gt=0.0, description="Total aggregated demand weight in kg")
    priority: OrderPriority = Field(default=OrderPriority.STANDARD, description="Clinical priority level")
    delivery_window_start: str = Field(default="09:00", description="Order delivery window start (HH:MM)")
    delivery_window_end: str = Field(default="17:00", description="Order delivery window end (HH:MM)")
    created_at: Optional[str] = Field(default=None, description="ISO creation timestamp")
    status: str = Field(default="PENDING", description="Order status: PENDING | SCHEDULED | DELIVERED")

    @model_validator(mode="after")
    def compute_weight_if_items_present(self) -> Order:
        if self.items and (self.total_weight_kg is None or self.total_weight_kg <= 0):
            self.total_weight_kg = sum(item.quantity * item.unit_weight_kg for item in self.items)
        return self


class Vehicle(BaseModel):
    id: str = Field(..., description="Vehicle fleet ID (e.g. VEH-01)")
    name: str = Field(..., description="Vehicle descriptor (e.g. Cargo Auto)")
    registration: str = Field(..., description="Official registration plate (e.g. KA-25-EA-1001)")
    vehicle_type: VehicleType = Field(..., description="Fleet classification")
    capacity_kg: float = Field(..., gt=0.0, description="Max rated payload capacity in kg")
    is_available: bool = Field(default=True, description="Whether vehicle is active and ready for dispatch")
    max_speed_kmh: float = Field(default=40.0, description="Average operational speed in urban twin-cities")


class Driver(BaseModel):
    id: str = Field(..., description="Driver roster ID (e.g. DRV-01)")
    name: str = Field(..., description="Driver full name")
    license_number: str = Field(..., description="Commercial transport driving license number")
    is_available: bool = Field(default=True, description="Whether driver is on active duty")
    shift_start: str = Field(default="09:00", description="Shift start time (HH:MM)")
    shift_end: str = Field(default="17:00", description="Shift end time (HH:MM)")
    max_working_hours: float = Field(default=8.0, ge=1.0, le=12.0, description="Daily shift ceiling in hours")


class ConstraintCheckResult(BaseModel):
    rule: ConstraintRule
    constraint_name: str = Field(default="", description="Human-readable constraint title")
    status: str = Field(..., description="PASS | FAIL | WARNING | NOT_VERIFIED")
    message: str = Field(..., description="Descriptive status summary")
    explanation: str = Field(default="", description="Detailed operational rationale and context")
    diagnostic_metric: str = Field(default="", description="Numerical or operational metric details")
    affected_orders: List[str] = Field(default_factory=list, description="IDs of affected orders")
    affected_resource: Optional[str] = Field(default=None, description="Affected driver or vehicle")
    corrective_suggestion: Optional[str] = Field(default=None, description="Actionable suggestion for manager")


class TimetableStop(BaseModel):
    sequence: int = Field(..., description="Stop sequence number on route (0 = Warehouse Departure)")
    stop_type: str = Field(..., description="WAREHOUSE_DEPARTURE | PHARMACY_DELIVERY | WAREHOUSE_RETURN")
    node_id: str = Field(..., description="Warehouse ID or Pharmacy ID")
    name: str = Field(..., description="Location name")
    address: str = Field(..., description="Physical address")
    order_ids: List[str] = Field(default_factory=list, description="IDs of orders delivered at this stop")
    consignment_weight_kg: float = Field(default=0.0, description="Weight unloaded at this stop in kg")
    arrival_time: str = Field(..., description="Formatted arrival time (HH:MM AM/PM)")
    arrival_minutes: int = Field(..., description="Arrival in minutes from operational shift start")
    waiting_time_mins: int = Field(default=0, description="Time spent waiting if arrived before delivery window")
    service_time_mins: int = Field(default=0, description="Unloading / handover inspection time")
    departure_time: str = Field(..., description="Formatted departure time (HH:MM AM/PM)")
    departure_minutes: int = Field(..., description="Departure in minutes from operational shift start")
    time_window_start: Optional[str] = Field(default=None)
    time_window_end: Optional[str] = Field(default=None)
    status: str = Field(default="SCHEDULED", description="SCHEDULED | IN_TRANSIT | DELIVERED")


class RouteSolution(BaseModel):
    route_id: str = Field(..., description="Route code (e.g. RT-HUB-01)")
    driver_id: str = Field(..., description="Assigned driver ID")
    driver_name: str = Field(..., description="Assigned driver full name")
    vehicle_id: str = Field(..., description="Assigned vehicle ID")
    vehicle_name: str = Field(..., description="Vehicle name & registration")
    vehicle_type: str = Field(..., description="Vehicle class")
    vehicle_capacity_kg: float = Field(..., description="Max payload capacity in kg")
    total_weight_kg: float = Field(..., description="Total demand weight loaded on vehicle")
    capacity_utilization_pct: float = Field(..., description="Loaded weight / capacity as percentage")
    total_distance_km: float = Field(..., description="Total road distance traversed in km")
    total_travel_time_mins: float = Field(..., description="Total driving transit time in minutes")
    total_shift_duration_mins: float = Field(..., description="Total shift time (transit + service + waiting)")
    stops: List[TimetableStop] = Field(default_factory=list, description="Ordered stop sequence from and to warehouse")


class ProblemInput(BaseModel):
    warehouse: Warehouse
    pharmacies: List[Pharmacy]
    orders: List[Order]
    vehicles: List[Vehicle]
    drivers: List[Driver]
    road_distance_matrix_km: Optional[List[List[float]]] = Field(
        default=None, description="Precomputed road distance matrix in km (Node 0 is Warehouse)"
    )
    road_time_matrix_mins: Optional[List[List[float]]] = Field(
        default=None, description="Precomputed road travel time matrix in mins (Node 0 is Warehouse)"
    )
    time_limit_seconds: int = Field(default=30, ge=1, le=300, description="OR-Tools solver execution time limit")
    default_service_time_mins: int = Field(default=20, ge=5, le=60, description="Default stop service time")
    timezone: str = Field(default="Asia/Kolkata", description="Operating timezone")


class SolutionOutput(BaseModel):
    status: SchedulingStatus = Field(..., description="FEASIBLE | INFEASIBLE | ERROR")
    routes: List[RouteSolution] = Field(default_factory=list, description="Optimized vehicle routes")
    assigned_orders: List[str] = Field(default_factory=list, description="List of successfully assigned order IDs")
    unassigned_orders: List[str] = Field(default_factory=list, description="List of unassigned order IDs")
    constraint_checks: List[ConstraintCheckResult] = Field(
        default_factory=list, description="Validation results for all 10 hard constraints"
    )
    diagnostics: List[str] = Field(default_factory=list, description="Diagnostic explanations and bottleneck analysis")
    total_fleet_distance_km: float = Field(default=0.0, description="Aggregated fleet travel distance")
    total_fleet_time_mins: float = Field(default=0.0, description="Aggregated fleet transit time")
    solver_wall_time_ms: float = Field(default=0.0, description="OR-Tools solver computation time in ms")
    preserves_previous_schedule: bool = Field(
        default=False, description="True if fallback safety invariant was triggered to preserve previous schedule"
    )
    timestamp: str = Field(..., description="ISO generation timestamp")
