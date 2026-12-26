from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes import router
from app.api.ws import ws_router
from app.core.config import settings
from app.core.database import ensure_rls_applies
from app.core.i18n import ApiError, api_error_handler
from app.mcp_server import mcp


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    settings.signing_key()  # fail at startup, not on the first request
    await ensure_rls_applies()
    async with mcp.session_manager.run():
        yield


app = FastAPI(title=settings.app_name, version="0.1.0", lifespan=lifespan)
app.add_exception_handler(ApiError, api_error_handler)
app.include_router(router)
app.include_router(ws_router)
# The sub-app already serves exactly /mcp; mounting it under /mcp would give /mcp/mcp.
app.router.routes.extend(mcp.streamable_http_app().routes)
