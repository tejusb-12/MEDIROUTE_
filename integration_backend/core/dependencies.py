import os
import sys
from typing import Any, Dict, Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

sys.path.extend([
    os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "engine3_dbms")),
    os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "engine2_daa")),
])

from config import settings
from db_client import MediRouteDatabase
from .security import decode_access_token

security_scheme = HTTPBearer(auto_error=False)


def get_db() -> MediRouteDatabase:
    return MediRouteDatabase({
        "host": settings.DB_HOST,
        "port": settings.DB_PORT,
        "user": settings.DB_USER,
        "password": settings.DB_PASSWORD,
        "database": settings.DB_NAME,
        "charset": "utf8mb4",
        "autocommit": False,
        "ssl": settings.DB_SSL,
    })


def get_current_user(
    auth: Optional[HTTPAuthorizationCredentials] = Depends(security_scheme),
    db: MediRouteDatabase = Depends(get_db),
) -> Dict[str, Any]:
    if not auth:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization token header missing.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_id = decode_access_token(auth.credentials).get("sub")
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token payload missing subject user ID.")

    with db.get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT user_id, name, email, role, account_status FROM users WHERE user_id = %s", (user_id,))
            user = cur.fetchone()
            if not user:
                raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User account not found.")
            if user["account_status"] != "ACTIVE":
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User account is deactivated.")
            return user


def require_manager(user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    if user.get("role") != "MANAGER":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access restricted: Manager role required.")
    return user


def require_driver(
    user: Dict[str, Any] = Depends(get_current_user),
    db: MediRouteDatabase = Depends(get_db),
) -> Dict[str, Any]:
    if user.get("role") != "DRIVER":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access restricted: Driver role required.")

    with db.get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM drivers WHERE user_id = %s", (user["user_id"],))
            driver = cur.fetchone()
            if not driver:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Driver roster record not found.")
            return {**user, "driver_profile": driver}
