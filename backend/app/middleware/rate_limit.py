import time
import structlog
from collections import deque
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

log = structlog.get_logger(__name__)


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, requests: int, window_seconds: int) -> None:
        super().__init__(app)
        self._max = requests
        self._window = window_seconds
        self._clients: dict[str, deque[float]] = {}

    def _client_ip(self, request: Request) -> str:
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            return forwarded.split(",")[0].strip()
        return request.client.host if request.client else "unknown"

    async def dispatch(self, request: Request, call_next):
        if self._max <= 0:
            return await call_next(request)

        ip = self._client_ip(request)
        now = time.monotonic()
        window_start = now - self._window

        if ip not in self._clients:
            self._clients[ip] = deque()
        timestamps = self._clients[ip]

        while timestamps and timestamps[0] < window_start:
            timestamps.popleft()

        if len(timestamps) >= self._max:
            log.warning("rate limit exceeded", ip=ip, path=request.url.path)
            return JSONResponse(
                {"detail": "rate limit exceeded"},
                status_code=429,
                headers={"Retry-After": str(self._window)},
            )

        timestamps.append(now)
        return await call_next(request)
