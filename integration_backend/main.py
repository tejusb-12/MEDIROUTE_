import os
import sys

base_dir = os.path.abspath(os.path.dirname(__file__))
sys.path.extend([
    base_dir,
    os.path.abspath(os.path.join(base_dir, "..", "engine2_daa")),
    os.path.abspath(os.path.join(base_dir, "..", "engine3_dbms")),
])

from typing import Optional
import pymysql
from fastapi import Depends, FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from api.auth import router as auth_router
from api.dashboard import router as dashboard_router
from api.driver_portal import router as driver_portal_router
from api.drivers import router as drivers_router
from api.notifications import router as notifications_router
from api.orders import router as orders_router
from api.pharmacies import router as pharmacies_router
from api.schedule import router as schedule_router
from api.vehicles import router as vehicles_router
from config import settings
from core.dependencies import get_db
from core.security import decode_access_token
from core.websocket_manager import ws_manager
from db_client import MediRouteDatabase

app = FastAPI(
    title="MediRoute API Gateway",
    description="Pharmaceutical dispatch gateway coordinating Hubballi-Dharwad scheduling and deliveries.",
    version=settings.VERSION,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/api/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(pymysql.err.MySQLError)
async def mysql_exception_handler(request: Request, exc: pymysql.err.MySQLError):
    return JSONResponse(
        status_code=503,
        content={
            "detail": "Database service temporarily unavailable. Please retry shortly.",
            "error_code": "DB_CONNECTION_FAILURE",
        },
    )


ROUTERS = (
    auth_router,
    dashboard_router,
    orders_router,
    pharmacies_router,
    drivers_router,
    vehicles_router,
    schedule_router,
    driver_portal_router,
    notifications_router,
)

for prefix in (settings.API_PREFIX, f"{settings.API_PREFIX}/v1"):
    for router in ROUTERS:
        app.include_router(router, prefix=prefix)


@app.get("/", tags=["Root"])
def root_index():
    return {
        "service": "MediRoute API Gateway",
        "status": "ONLINE",
        "version": settings.VERSION,
        "docs_url": "http://localhost:8000/docs",
        "health_check": "http://localhost:8000/api/health",
        "frontend_ui": "http://localhost:5173",
        "message": "MediRoute backend is running. Open http://localhost:5173 for the app or http://localhost:8000/docs for Swagger.",
    }


@app.get("/api/health", tags=["Health"])
@app.get("/api/v1/health", tags=["Health"])
def health_check(db: MediRouteDatabase = Depends(get_db)):
    db_status = "HEALTHY"
    try:
        with db.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
    except Exception as exc:
        db_status = f"UNHEALTHY: {exc}"

    return {
        "status": "ONLINE",
        "service": "MediRoute Integration Gateway",
        "engines": {
            "engine1_wt": "CONNECTED",
            "engine2_daa": "READY (OR-Tools VRPTW + Dijkstra)",
            "engine3_dbms": f"CONNECTED ({db_status})",
        },
        "operating_area": "Hubballi-Dharwad, Karnataka",
        "central_warehouse": "APMC Commercial Yard, Amargol",
    }


@app.get("/api/timetable", tags=["Scheduling"])
def timetable_alias(
    driver_id: Optional[str] = None,
    schedule_date: Optional[str] = None,
    date: Optional[str] = None,
    db: MediRouteDatabase = Depends(get_db),
):
    from api.schedule import get_dispatch_timetable
    return get_dispatch_timetable(
        driver_id=driver_id,
        schedule_date=schedule_date or date,
        db=db,
        manager={"user_id": "USR-MGR-01", "role": "MANAGER"},
    )


@app.websocket("/ws/notifications")
@app.websocket("/api/ws/notifications")
async def websocket_notifications(websocket: WebSocket, token: Optional[str] = None):
    user_id = "USR-MGR-01"
    if token:
        try:
            user_id = decode_access_token(token).get("sub", user_id)
        except Exception:
            pass

    await ws_manager.connect(websocket, user_id)
    try:
        while True:
            if await websocket.receive_text() == "ping":
                await websocket.send_text('{"type":"PONG"}')
    except (WebSocketDisconnect, Exception):
        ws_manager.disconnect(websocket, user_id)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
