import uuid
from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException, status

from core.dependencies import get_db, require_manager
from core.sql_utils import apply_partial_update, extract_updates
from db_client import MediRouteDatabase
from schemas.api_schemas import PharmacyCreate, PharmacyUpdate

router = APIRouter(prefix="/pharmacies", tags=["Pharmacies"])


@router.get("")
def list_pharmacies(
    db: MediRouteDatabase = Depends(get_db),
    manager: Dict[str, Any] = Depends(require_manager),
):
    sql = """
    SELECT
        p.*,
        (SELECT COUNT(*) FROM orders o WHERE o.pharmacy_id = p.pharmacy_id AND o.status = 'PENDING') AS pending_orders_count
    FROM pharmacies p
    ORDER BY p.city, p.name
    """
    with db.get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
            return cur.fetchall()


@router.post("", status_code=status.HTTP_201_CREATED)
def create_pharmacy(
    payload: PharmacyCreate,
    db: MediRouteDatabase = Depends(get_db),
    manager: Dict[str, Any] = Depends(require_manager),
):
    pharm_id = payload.pharmacy_id or f"PHARM-{uuid.uuid4().hex[:4].upper()}"
    db.add_pharmacy({
        "pharmacy_id": pharm_id,
        "name": payload.name,
        "contact_phone": payload.contact_phone,
        "contact_email": payload.contact_email,
        "address": payload.address,
        "area": payload.area,
        "city": payload.city,
        "latitude": payload.latitude,
        "longitude": payload.longitude,
        "delivery_window_start": payload.delivery_window_start,
        "delivery_window_end": payload.delivery_window_end,
        "service_time_mins": payload.service_time_mins,
        "is_active": payload.is_active,
        "geocoding_verified": True,
    })
    return db.get_pharmacy(pharm_id)


@router.put("/{pharmacy_id}")
def update_pharmacy(
    pharmacy_id: str,
    payload: PharmacyUpdate,
    db: MediRouteDatabase = Depends(get_db),
    manager: Dict[str, Any] = Depends(require_manager),
):
    if not db.get_pharmacy(pharmacy_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pharmacy not found.")

    updates = extract_updates(
        payload,
        {
            "name": str,
            "contact_phone": str,
            "address": str,
            "delivery_window_start": str,
            "delivery_window_end": str,
            "service_time_mins": None,
            "is_active": None,
        },
    )
    if not updates:
        return db.get_pharmacy(pharmacy_id)
    return apply_partial_update(db, "pharmacies", "pharmacy_id", pharmacy_id, updates, "Pharmacy")
