from collections import defaultdict
from uuid import UUID

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, status

from app.core.security import verify_bearer_token

ws_router = APIRouter()


class TenantEventHub:
    """In-process tenant-isolated WebSocket hub (swappable with Redis Pub/Sub)."""

    def __init__(self) -> None:
        self._connections: dict[tuple[UUID, UUID], list[WebSocket]] = defaultdict(list)

    async def connect(self, tenant_id: UUID, order_id: UUID, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections[(tenant_id, order_id)].append(websocket)

    def disconnect(self, tenant_id: UUID, order_id: UUID, websocket: WebSocket) -> None:
        conns = self._connections.get((tenant_id, order_id), [])
        if websocket in conns:
            conns.remove(websocket)

    async def broadcast(self, tenant_id: UUID, order_id: UUID, message: dict) -> None:
        for ws in list(self._connections.get((tenant_id, order_id), [])):
            await ws.send_json(message)


hub = TenantEventHub()


@ws_router.websocket("/ws/tenants/{tenant_id}/orders/{order_id}")
async def order_stream(websocket: WebSocket, tenant_id: UUID, order_id: UUID) -> None:
    """Stream live sandbox logs and Work Order timeline events for an authenticated tenant."""
    token = websocket.query_params.get("token")
    if not token:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    try:
        ctx = verify_bearer_token(token)
    except Exception:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    if ctx.tenant_id != tenant_id:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    await hub.connect(tenant_id, order_id, websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        hub.disconnect(tenant_id, order_id, websocket)
