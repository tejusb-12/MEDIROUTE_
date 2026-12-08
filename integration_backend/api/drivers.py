import uuid
from typing import Any, Dict

from fastapi import APIRouter, Depends, status

from core.dependencies import get_db, require_manager
from core.security import hash_password
from core.sql_utils import apply_partial_update, extract_updates
from db_client import MediRouteDatabase
from schemas.api_schemas import DriverCreate, DriverUpdate

router = APIRouter(prefix="/drivers", tags=["Drivers"])


@router.get("")
def list_drivers(
    db: MediRouteDatabase = Depends(get_db),
    manager: Dict[str, Any] = Depends(require_manager),
):
    sql = """
    SELECT
        d.driver_id, d.user_id, d.name, d.contact_phone, d.license_number,
        d.is_available, d.shift_start, d.shift_end, d.max_daily_hours,
        d.account_status, u.email,
        (SELECT COUNT(*) FROM routes r WHERE r.driver_id = d.driver_id AND r.route_status IN ('PLANNED', 'IN_TRANSIT')) AS active_routes
    FROM drivers d
    JOIN users u ON u.user_id = d.user_id
    ORDER BY d.name
    """
    with db.get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
            return cur.fetchall()


@router.post("", status_code=status.HTTP_201_CREATED)
def create_driver(
    payload: DriverCreate,
    db: MediRouteDatabase = Depends(get_db),
    manager: Dict[str, Any] = Depends(require_manager),
):
    driver_id = f"DRV-{uuid.uuid4().hex[:4].upper()}"
    user_id = f"USR-{driver_id}"

    db.add_driver(
        {
            "driver_id": driver_id,
            "user_id": user_id,
            "name": payload.name,
            "contact_phone": payload.contact_phone,
            "license_number": payload.license_number,
            "is_available": True,
            "shift_start": payload.shift_start,
            "shift_end": payload.shift_end,
            "max_daily_hours": payload.max_daily_hours,
            "account_status": "ACTIVE",
        },
        {
            "user_id": user_id,
            "name": payload.name,
            "email": payload.email.strip().lower(),
            "password_hash": hash_password(payload.password),
        },
    )

    with db.get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM drivers WHERE driver_id = %s", (driver_id,))
            return cur.fetchone()


@router.put("/{driver_id}")
def update_driver(
    driver_id: str,
    payload: DriverUpdate,
    db: MediRouteDatabase = Depends(get_db),
    manager: Dict[str, Any] = Depends(require_manager),
):
    updates = extract_updates(
        payload,
        {
            "name": str,
            "contact_phone": str,
            "is_available": None,
            "shift_start": str,
            "shift_end": str,
            "max_daily_hours": None,
            "account_status": str,
        },
    )
    return apply_partial_update(db, "drivers", "driver_id", driver_id, updates, "Driver")
