import uuid
from typing import Any, Dict

from fastapi import APIRouter, Depends, status

from core.dependencies import get_db, require_manager
from core.sql_utils import apply_partial_update, extract_updates
from db_client import MediRouteDatabase
from schemas.api_schemas import VehicleCreate, VehicleUpdate

router = APIRouter(prefix="/vehicles", tags=["Vehicles"])


@router.get("")
def list_vehicles(
    db: MediRouteDatabase = Depends(get_db),
    manager: Dict[str, Any] = Depends(require_manager),
):
    sql = """
    SELECT
        v.*,
        (SELECT COUNT(*) FROM routes r WHERE r.vehicle_id = v.vehicle_id AND r.route_status IN ('PLANNED', 'IN_TRANSIT')) AS active_routes
    FROM vehicles v
    ORDER BY v.capacity_kg
    """
    with db.get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
            return cur.fetchall()


@router.post("", status_code=status.HTTP_201_CREATED)
def create_vehicle(
    payload: VehicleCreate,
    db: MediRouteDatabase = Depends(get_db),
    manager: Dict[str, Any] = Depends(require_manager),
):
    veh_id = payload.vehicle_id or f"VEH-{uuid.uuid4().hex[:4].upper()}"
    db.add_vehicle({
        "vehicle_id": veh_id,
        "name": payload.name,
        "vehicle_type": payload.vehicle_type.upper(),
        "registration_number": payload.registration_number.strip().upper(),
        "capacity_kg": payload.capacity_kg,
        "is_available": payload.is_available,
        "current_status": "OPERATIONAL",
        "maintenance_notes": payload.maintenance_notes,
    })

    with db.get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM vehicles WHERE vehicle_id = %s", (veh_id,))
            return cur.fetchone()


@router.put("/{vehicle_id}")
def update_vehicle(
    vehicle_id: str,
    payload: VehicleUpdate,
    db: MediRouteDatabase = Depends(get_db),
    manager: Dict[str, Any] = Depends(require_manager),
):
    updates = extract_updates(
        payload,
        {
            "name": str,
            "capacity_kg": None,
            "is_available": None,
            "current_status": lambda s: s.upper(),
            "maintenance_notes": None,
        },
    )
    return apply_partial_update(db, "vehicles", "vehicle_id", vehicle_id, updates, "Vehicle")
