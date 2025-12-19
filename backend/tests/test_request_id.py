import pytest
from httpx import AsyncClient, ASGITransport
from fastapi import FastAPI
from app.middleware.request_id import RequestIDMiddleware, get_request_id


def _app() -> FastAPI:
    app = FastAPI()
    app.add_middleware(RequestIDMiddleware)

    @app.get("/echo-id")
    async def echo():
        return {"request_id": get_request_id()}

    return app


async def test_generates_request_id_when_absent():
    async with AsyncClient(transport=ASGITransport(app=_app()), base_url="http://test") as client:
        resp = await client.get("/echo-id")
    assert resp.status_code == 200
    assert "X-Request-ID" in resp.headers
    assert len(resp.headers["X-Request-ID"]) == 36  # UUID length


async def test_echoes_client_provided_id():
    async with AsyncClient(transport=ASGITransport(app=_app()), base_url="http://test") as client:
        resp = await client.get("/echo-id", headers={"X-Request-ID": "my-trace-id"})
    assert resp.headers["X-Request-ID"] == "my-trace-id"
    assert resp.json()["request_id"] == "my-trace-id"


async def test_request_id_in_response_body():
    async with AsyncClient(transport=ASGITransport(app=_app()), base_url="http://test") as client:
        resp = await client.get("/echo-id")
    assert resp.json()["request_id"] == resp.headers["X-Request-ID"]


async def test_unique_id_per_request():
    async with AsyncClient(transport=ASGITransport(app=_app()), base_url="http://test") as client:
        r1 = await client.get("/echo-id")
        r2 = await client.get("/echo-id")
    assert r1.headers["X-Request-ID"] != r2.headers["X-Request-ID"]
