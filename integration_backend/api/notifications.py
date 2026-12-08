from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException, Query, status

from core.dependencies import get_current_user, get_db
from db_client import MediRouteDatabase

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("")
def list_notifications(
    unread_only: bool = Query(False),
    db: MediRouteDatabase = Depends(get_db),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    notifs = db.get_notifications(current_user["user_id"], unread_only=unread_only)
    return {
        "notifications": notifs,
        "unread_count": sum(1 for n in notifs if not n["is_read"]),
        "total_count": len(notifs),
    }


@router.patch("/mark-all-read")
def mark_all_notifications_read(
    db: MediRouteDatabase = Depends(get_db),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    with db.get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE notifications SET is_read = TRUE WHERE recipient_user_id = %s AND is_read = FALSE",
                (current_user["user_id"],),
            )
            return {"status": "success", "marked_count": cur.rowcount}


@router.patch("/{notification_id}/read")
def mark_notification_read(
    notification_id: str,
    db: MediRouteDatabase = Depends(get_db),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    if not db.mark_notification_as_read(notification_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found.")
    return {"status": "success", "notification_id": notification_id, "is_read": True}
