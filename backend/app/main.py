from fastapi import FastAPI

from app.api.routes import router
from app.api.ws import ws_router
from app.core.config import settings
from app.mcp_server import mcp

app = FastAPI(title=settings.app_name, version="0.1.0")
app.include_router(router)
app.include_router(ws_router)
app.mount("/mcp", mcp.streamable_http_app())
