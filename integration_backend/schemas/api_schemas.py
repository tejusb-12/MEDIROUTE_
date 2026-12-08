from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    email: str
    password: str
    role: Optional[str] = None


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: Dict[str, Any]


class UserResponse(BaseModel):
    user_id: str
    name: str
    email: str
    role: str
    account_status: str


class DashboardSummaryResponse(BaseModel):
    total_orders: int
    pending_orders: int
    scheduled_orders: int
    delivered_orders: int
    available_drivers: int
    total_drivers: int
    available_vehicles: int
    total_vehicles: int
    total_fleet_capacity_kg: float
    total_pending_demand_kg: float
    active_routes_count: int
    warehouse_name: str
    warehouse_address: str


class ActivityItem(BaseModel):
    id: str
    type: str
    title: str
    description: str
    timestamp: str


class OrderItemCreate(BaseModel):
    medicine_name: str
    quantity: int = Field(..., ge=1)
    unit_weight_kg: float = Field(..., gt=0)


class OrderCreate(BaseModel):
    order_id: Optional[str] = None
    pharmacy_id: str
    priority: str = "STANDARD"
    delivery_window_start: str = "09:00:00"
    delivery_window_end: str = "17:00:00"
    notes: Optional[str] = None
    items: List[OrderItemCreate] = Field(default_factory=list)


class OrderUpdate(BaseModel):
    priority: Optional[str] = None
    delivery_window_start: Optional[str] = None
    delivery_window_end: Optional[str] = None
    notes: Optional[str] = None
    status: Optional[str] = None


class PharmacyCreate(BaseModel):
    pharmacy_id: Optional[str] = None
    name: str
    contact_phone: str
    contact_email: Optional[str] = None
    address: str
    area: str
    city: str = "Hubballi"
    latitude: float
    longitude: float
    delivery_window_start: str = "09:00:00"
    delivery_window_end: str = "17:00:00"
    service_time_mins: int = 20
    is_active: bool = True


class PharmacyUpdate(BaseModel):
    name: Optional[str] = None
    contact_phone: Optional[str] = None
    address: Optional[str] = None
    delivery_window_start: Optional[str] = None
    delivery_window_end: Optional[str] = None
    service_time_mins: Optional[int] = None
    is_active: Optional[bool] = None


class DriverCreate(BaseModel):
    name: str
    email: str
    password: str = "MediRoute2026!"
    contact_phone: str
    license_number: str
    shift_start: str = "09:00:00"
    shift_end: str = "17:00:00"
    max_daily_hours: float = 8.00


class DriverUpdate(BaseModel):
    name: Optional[str] = None
    contact_phone: Optional[str] = None
    is_available: Optional[bool] = None
    shift_start: Optional[str] = None
    shift_end: Optional[str] = None
    max_daily_hours: Optional[float] = None
    account_status: Optional[str] = None


class VehicleCreate(BaseModel):
    vehicle_id: Optional[str] = None
    name: str
    vehicle_type: str
    registration_number: str
    capacity_kg: float
    is_available: bool = True
    maintenance_notes: Optional[str] = None


class VehicleUpdate(BaseModel):
    name: Optional[str] = None
    capacity_kg: Optional[float] = None
    is_available: Optional[bool] = None
    current_status: Optional[str] = None
    maintenance_notes: Optional[str] = None


class ScheduleGenerateRequest(BaseModel):
    time_limit_seconds: int = Field(default=30, ge=1, le=120)
    force_replan: bool = False
    trigger: Optional[str] = "INITIAL_DISPATCH"
    reason: Optional[str] = "Initial daily delivery schedule generation."
    test_scenario: Optional[str] = None


class ScheduleReplanRequest(BaseModel):
    time_limit_seconds: int = Field(default=30, ge=1, le=120)
    trigger: str = "MANUAL_REPLAN"
    reason: Optional[str] = "Operational replanning requested by manager."
    test_scenario: Optional[str] = None
    affected_driver_id: Optional[str] = None
    affected_vehicle_id: Optional[str] = None
    affected_order_id: Optional[str] = None
    affected_pharmacy_id: Optional[str] = None


class DeliverStopRequest(BaseModel):
    recipient_name: str
    delivery_notes: Optional[str] = "Medicine delivered intact and verified"
    signature_proof: Optional[str] = None
