import pytest
from httpx import AsyncClient, ASGITransport
from fastapi import FastAPI
from app.middleware.auth import APIKeyMiddleware


def _app(api_key: str) -> FastAPI:
    app = FastAPI()
    app.add_middleware(APIKeyMiddleware, api_key=api_key)

    @app.get("/data")
    async def data():
        return {"ok": True}

    @app.get("/health")
    async def health():
        return {"status": "ok"}

    return app


async def _client(api_key: str):
    return AsyncClient(transport=ASGITransport(app=_app(api_key)), base_url="http://test")


async def test_no_key_configured_allows_all():
    async with await _client("") as client:
        resp = await client.get("/data")
    assert resp.status_code == 200


async def test_valid_key_allowed():
    async with await _client("secret") as client:
        resp = await client.get("/data", headers={"X-API-Key": "secret"})
    assert resp.status_code == 200


async def test_missing_key_returns_401():
    async with await _client("secret") as client:
        resp = await client.get("/data")
    assert resp.status_code == 401


async def test_wrong_key_returns_401():
    async with await _client("secret") as client:
        resp = await client.get("/data", headers={"X-API-Key": "wrong"})
    assert resp.status_code == 401


async def test_health_bypasses_auth():
    async with await _client("secret") as client:
        resp = await client.get("/health")
    assert resp.status_code == 200
