import random
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.incidents.buckets import init_buckets_db, init_rules_db, log_fields, record_logs
from app.incidents.spikes import SpikeRule, detect, fill


def at(minutes: int) -> str:
    return f"2026-09-05T{8 + minutes // 60:02d}:{minutes % 60:02d}"


def series(counts):
    return [(at(i * 5), c) for i, c in enumerate(counts)]


def test_fill_adds_zero_buckets():
    assert fill([("2026-09-05T08:05", 4)], "2026-09-05T08:00", "2026-09-05T08:15") == [
        ("2026-09-05T08:00", 0), ("2026-09-05T08:05", 4), ("2026-09-05T08:10", 0)]


def test_fill_snaps_an_odd_start_to_the_bucket():
    got = fill([("2026-09-05T08:05", 4)], "2026-09-05T08:03", "2026-09-05T08:12")
    assert got == [("2026-09-05T08:00", 0), ("2026-09-05T08:05", 4), ("2026-09-05T08:10", 0)]


def test_steady_noise_is_not_a_spike():
    rng = random.Random(7)
    counts = [20 + rng.randint(-4, 4) for _ in range(60)]
    assert detect("api", "error", series(counts), SpikeRule()) == []


def test_burst_is_one_spike_with_its_peak():
    counts = [10] * 24 + [60, 95, 70] + [10] * 6
    [s] = detect("worker", "error", series(counts), SpikeRule())
    assert (s.start, s.end, s.peak) == (at(24 * 5), at(27 * 5), 95)
    assert s.baseline == 10 and s.peak_z > 3


def test_quiet_series_and_small_counts():
    # 0 errors for an hour, then 3: not worth paging anyone
    assert detect("api", "error", series([0] * 20 + [3]), SpikeRule()) == []
    assert detect("api", "error", series([0] * 20 + [3]), SpikeRule(min_count=2))  # unless asked


@pytest.fixture
async def db(tmp_path, monkeypatch):
    monkeypatch.setattr("app.config.settings.db_path", tmp_path / "t.db")
    await init_buckets_db()
    await init_rules_db()


async def call(method, path, **kw):
    from app.api.incidents import router
    app = FastAPI()
    app.include_router(router)
    with patch("app.api.incidents.get_project", AsyncMock(return_value=SimpleNamespace(id="p1"))):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
            return await c.request(method, path, **kw)


async def test_api_finds_spikes_and_uses_rules_per_service(db):
    logs = []
    for i, n in enumerate([4] * 24 + [9]):
        for _ in range(n):
            logs.append(log_fields({"timestamp": at(i * 5) + ":30Z", "level": "error", "service": "worker"}))
    logs.append(log_fields({"timestamp": at(120) + ":00Z", "level": "info", "service": "worker"}))
    await record_logs("p1", logs)
    window = {"start": "2026-09-05T08:00", "end": "2026-09-05T10:30"}
    # 9 against 4: z is 2.5, under the default 3
    assert (await call("GET", "/incidents/p1/spikes", params=window)).json() == []
    assert (await call("PUT", "/incidents/p1/rules/worker", json={"window": 12, "z": 2.0, "min_count": 5})).status_code == 204
    [spike] = (await call("GET", "/incidents/p1/spikes", params=window)).json()
    assert (spike["service"], spike["level"], spike["start"], spike["peak"]) == ("worker", "error", at(120), 9)
    assert (await call("GET", "/incidents/p1/rules")).json() == {"worker": {"window": 12, "z": 2.0, "min_count": 5}}
    assert (await call("PUT", "/incidents/p1/rules/worker", json={"window": 1, "z": 2.0, "min_count": 5})).status_code == 422
