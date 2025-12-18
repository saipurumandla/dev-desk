import pytest
from httpx import AsyncClient, ASGITransport
from fastapi import FastAPI
from app.middleware.rate_limit import RateLimitMiddleware


def _app(requests: int, window: int) -> FastAPI:
    app = FastAPI()
    app.add_middleware(RateLimitMiddleware, requests=requests, window_seconds=window)

    @app.get("/ping")
    async def ping():
        return {"ok": True}

    return app


async def test_under_limit_allowed():
    async with AsyncClient(transport=ASGITransport(app=_app(5, 60)), base_url="http://test") as client:
        for _ in range(5):
            resp = await client.get("/ping")
            assert resp.status_code == 200


async def test_over_limit_returns_429():
    async with AsyncClient(transport=ASGITransport(app=_app(3, 60)), base_url="http://test") as client:
        for _ in range(3):
            await client.get("/ping")
        resp = await client.get("/ping")
    assert resp.status_code == 429
    assert "Retry-After" in resp.headers


async def test_zero_limit_disables_rate_limiting():
    async with AsyncClient(transport=ASGITransport(app=_app(0, 60)), base_url="http://test") as client:
        for _ in range(20):
            resp = await client.get("/ping")
            assert resp.status_code == 200


async def test_429_response_body():
    async with AsyncClient(transport=ASGITransport(app=_app(1, 60)), base_url="http://test") as client:
        await client.get("/ping")
        resp = await client.get("/ping")
    assert resp.status_code == 429
    assert resp.json()["detail"] == "rate limit exceeded"
