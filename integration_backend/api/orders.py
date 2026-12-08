from datetime import date
from typing import Any, Dict, Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status

from core.dependencies import get_db, require_manager
from core.sql_utils import extract_updates
from db_client import MediRouteDatabase
from schemas.api_schemas import OrderCreate, OrderUpdate

router = APIRouter(prefix="/orders", tags=["Orders"])


@router.get("")
def list_orders(
    status_filter: Optional[str] = Query(None, alias="status"),
    pharmacy_id: Optional[str] = None,
    priority: Optional[str] = None,
    search: Optional[str] = None,
    db: MediRouteDatabase = Depends(get_db),
    manager: Dict[str, Any] = Depends(require_manager),
):
    sql = """
    SELECT
        o.order_id, o.pharmacy_id, p.name AS pharmacy_name, p.city,
        p.address AS pharmacy_address, o.order_date, o.priority, o.status,
        o.delivery_window_start, o.delivery_window_end, o.total_weight_kg,
        o.notes, o.created_at, o.updated_at,
        (SELECT COUNT(*) FROM order_items oi WHERE oi.order_id = o.order_id) AS item_count
    FROM orders o
    JOIN pharmacies p ON p.pharmacy_id = o.pharmacy_id
    WHERE 1=1
    """
    params = []

    if status_filter:
        sql += " AND o.status = %s"
        params.append(status_filter.upper())
    if pharmacy_id:
        sql += " AND o.pharmacy_id = %s"
        params.append(pharmacy_id)
    if priority:
        sql += " AND o.priority = %s"
        params.append(priority.upper())
    if search:
        sql += " AND (o.order_id LIKE %s OR p.name LIKE %s OR o.notes LIKE %s)"
        term = f"%{search}%"
        params.extend([term, term, term])

    sql += " ORDER BY o.created_at DESC"
    with db.get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchall()


@router.post("", status_code=status.HTTP_201_CREATED)
def create_order(
    payload: OrderCreate,
    db: MediRouteDatabase = Depends(get_db),
    manager: Dict[str, Any] = Depends(require_manager),
):
    if payload.order_id and db.get_order(payload.order_id):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Duplicate delivery request: Order with ID '{payload.order_id}' already exists in the system.",
        )

    if not db.get_pharmacy(payload.pharmacy_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Pharmacy '{payload.pharmacy_id}' does not exist.",
        )

    computed_weight = sum(item.quantity * item.unit_weight_kg for item in payload.items) or 10.0
    order_id = payload.order_id or f"ORD-{uuid.uuid4().hex[:6].upper()}"

    item_dicts = [
        {
            "item_id": f"ITM-{order_id}-{idx + 1}",
            "order_id": order_id,
            "medicine_name": item.medicine_name,
            "quantity": item.quantity,
            "unit_weight_kg": item.unit_weight_kg,
            "total_item_weight_kg": round(item.quantity * item.unit_weight_kg, 2),
        }
        for idx, item in enumerate(payload.items)
    ]

    db.create_order(
        {
            "order_id": order_id,
            "pharmacy_id": payload.pharmacy_id,
            "order_date": date.today(),
            "priority": payload.priority.upper(),
            "status": "PENDING",
            "delivery_window_start": payload.delivery_window_start,
            "delivery_window_end": payload.delivery_window_end,
            "total_weight_kg": round(computed_weight, 2),
            "notes": payload.notes,
        },
        item_dicts,
    )
    return db.get_order(order_id)


@router.get("/{order_id}")
def get_order(
    order_id: str,
    db: MediRouteDatabase = Depends(get_db),
    manager: Dict[str, Any] = Depends(require_manager),
):
    order = db.get_order(order_id)
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Order '{order_id}' not found.")
    return order


@router.put("/{order_id}")
def update_order(
    order_id: str,
    payload: OrderUpdate,
    db: MediRouteDatabase = Depends(get_db),
    manager: Dict[str, Any] = Depends(require_manager),
):
    if not db.get_order(order_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found.")

    updates = extract_updates(
        payload,
        {
            "priority": lambda s: s.upper(),
            "delivery_window_start": str,
            "delivery_window_end": str,
            "notes": None,
            "status": lambda s: s.upper(),
        },
    )
    if updates:
        db.update_order(order_id, updates)
    return db.get_order(order_id)


@router.delete("/{order_id}")
def cancel_order(
    order_id: str,
    reason: str = Query("Cancelled by Manager via Command Centre"),
    db: MediRouteDatabase = Depends(get_db),
    manager: Dict[str, Any] = Depends(require_manager),
):
    if not db.get_order(order_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found.")

    db.cancel_order(order_id, reason=reason)
    return {"status": "success", "message": f"Order '{order_id}' cancelled.", "order_id": order_id}
