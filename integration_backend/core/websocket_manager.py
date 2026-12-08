import json
import logging
from typing import Any, Dict, Set
from fastapi import WebSocket

logger = logging.getLogger("mediroute.websocket")


class ConnectionManager:
    def __init__(self):
        self.active_connections: Set[WebSocket] = set()
        self.user_connections: Dict[str, Set[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, user_id: str = "USR-MGR-01"):
        await websocket.accept()
        self.active_connections.add(websocket)
        self.user_connections.setdefault(user_id, set()).add(websocket)
        logger.info("WS connected (%s), active=%d", user_id, len(self.active_connections))

    def disconnect(self, websocket: WebSocket, user_id: str = "USR-MGR-01"):
        self.active_connections.discard(websocket)
        sockets = self.user_connections.get(user_id)
        if sockets:
            sockets.discard(websocket)
            if not sockets:
                del self.user_connections[user_id]
        logger.info("WS disconnected (%s), active=%d", user_id, len(self.active_connections))

    async def _send_to_pool(self, pool: Set[WebSocket], message: Dict[str, Any]):
        if not pool:
            return
        payload = json.dumps(message, default=str)
        dead = []
        for ws in list(pool):
            try:
                await ws.send_text(payload)
            except Exception as exc:
                logger.debug("Dead WS dropped: %s", exc)
                dead.append(ws)
        for ws in dead:
            pool.discard(ws)
            self.active_connections.discard(ws)

    async def broadcast(self, message: Dict[str, Any]):
        await self._send_to_pool(self.active_connections, message)

    async def broadcast_to_user(self, user_id: str, message: Dict[str, Any]):
        await self._send_to_pool(self.user_connections.get(user_id, set()), message)


ws_manager = ConnectionManager()
