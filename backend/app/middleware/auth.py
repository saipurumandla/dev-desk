import structlog
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

log = structlog.get_logger(__name__)

_SKIP_PATHS = {"/health", "/health/ready"}


class APIKeyMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, api_key: str) -> None:
        super().__init__(app)
        self._key = api_key

    async def dispatch(self, request: Request, call_next):
        if not self._key or request.url.path in _SKIP_PATHS:
            return await call_next(request)
        provided = request.headers.get("X-API-Key", "")
        if provided != self._key:
            log.warning("unauthorized request", path=request.url.path)
            return JSONResponse({"detail": "invalid or missing api key"}, status_code=401)
        return await call_next(request)
