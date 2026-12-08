from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException, status

from core.dependencies import get_current_user, get_db
from core.security import create_access_token, verify_password
from db_client import MediRouteDatabase
from schemas.api_schemas import LoginRequest, LoginResponse, UserResponse

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=LoginResponse)
def login(request: LoginRequest, db: MediRouteDatabase = Depends(get_db)):
    ident = request.email.strip().lower()

    with db.get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT u.user_id, u.name, u.email, u.password_hash, u.role, u.account_status
                FROM users u
                LEFT JOIN drivers d ON d.user_id = u.user_id
                WHERE LOWER(u.email) = %s
                   OR LOWER(u.user_id) = %s
                   OR LOWER(COALESCE(d.driver_id, '')) = %s
                   OR LOWER(u.email) = REPLACE(%s, '@mediroute.in', '@mediroute.io')
                LIMIT 1
                """,
                (ident, ident, ident, ident),
            )
            user = cur.fetchone()

    if not user or not verify_password(request.password, user["password_hash"]):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")

    if user["account_status"] != "ACTIVE":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is suspended or inactive.")

    if request.role and user["role"] != request.role.upper():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Access denied: this account does not have {request.role} privileges.",
        )

    token = create_access_token({
        "sub": user["user_id"],
        "name": user["name"],
        "email": user["email"],
        "role": user["role"],
    })
    return LoginResponse(
        access_token=token,
        token_type="bearer",
        user={
            "user_id": user["user_id"],
            "name": user["name"],
            "email": user["email"],
            "role": user["role"],
            "account_status": user["account_status"],
        },
    )


@router.post("/logout")
def logout(current_user: Dict[str, Any] = Depends(get_current_user)):
    return {"status": "success", "message": f"Successfully logged out {current_user['name']}."}


@router.get("/me", response_model=UserResponse)
def get_me(current_user: Dict[str, Any] = Depends(get_current_user)):
    return current_user
