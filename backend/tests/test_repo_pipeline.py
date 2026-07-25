import asyncio
import hashlib
import json

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient



def fake_embed(texts):
    # same text, same vector; good enough to store and read back
    return [[b / 255 for b in hashlib.sha256(t.encode()).digest()[:16]] for t in texts]


@pytest.fixture
async def env(tmp_path, monkeypatch):
    from app.store import vector_store
    for name, value in {"db_path": tmp_path / "t.db", "chroma_path": tmp_path / "chroma", "repos_path": tmp_path / "repos"}.items():
        monkeypatch.setattr(f"app.config.settings.{name}", value)
    monkeypatch.setattr(vector_store, "_client", None)
    monkeypatch.setattr("app.connectors.runner.embed_texts", fake_embed)
    monkeypatch.setattr("app.retrieve.retriever.embed_query", lambda q: fake_embed([q])[0])
    from app.connectors.commit_links import init_commit_links_db
    from app.connectors.models import init_connectors_db
    from app.ingest.hash_tracker import init_hash_db
    from app.jobs.store import init_jobs_db
    from app.store.project_store import create_project, init_db
    for init in (init_db, init_jobs_db, init_connectors_db, init_hash_db, init_commit_links_db):
        await init()
    project = await create_project("ledger")
    yield project, tmp_path / "ledger"


async def sync(project, origin):
    from app.connectors.models import ConnectorType, create_connector, get_connector, list_connectors
    from app.connectors.progress import final_event
    from app.connectors.runner import run_connector
    existing = await list_connectors(project.id)
    config = existing[0] if existing else await create_connector(
        project.id, ConnectorType.git_repo, json.dumps({"url": str(origin)}), 15, None)
    job = await run_connector(await get_connector(config.id))
    for _ in range(200):
        await asyncio.sleep(0.05)
        if final_event(job):
            return config.id, final_event(job)
    raise AssertionError("sync did not finish")


async def api(path):
    from app.api.code import router as code
    from app.api.related import router as related
    from app.api.symbols import router as symbols
    app = FastAPI()
    for r in (code, related, symbols):
        app.include_router(r)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        return (await c.get(path)).json()


async def test_fixture_repo_end_to_end(env, repo_builder):
    build_repo = repo_builder
    from app.store.vector_store import source_metadata
    project, origin = env
    shas = build_repo(origin, upto=2)
    connector, done = await sync(project, origin)
    assert done["event"] == "done"

    # every language is split by definition
    metas = source_metadata(project.collection_name, ["ledger/ledger/store.py", "ledger/web/client.ts", "ledger/cmd/server/main.go"])
    symbols = {m.get("symbol") for m in metas}
    assert {"Ledger", "Balance", "fetchBalance", "Server", "Server.Start", "main"} <= symbols

    hits = await api(f"/symbols/{project.id}?q=post")
    assert (hits[0]["symbol"], hits[0]["match"], hits[0]["path"]) == ("Ledger.post", "exact", "ledger/store.py")

    code = await api(f"/code/{project.id}/{connector}?path=ledger/store.py&start={hits[0]['start_line']}&end={hits[0]['end_line']}&context=0")
    assert any("quantize" in line for line in code["lines"])

    [fix] = await api(f"/related/{project.id}/issues/3")
    assert fix["kind"] == "fixes" and fix["sha"] == shas[1]
    assert [f["path"] for f in fix["files"]] == ["ledger/store.py"]
    assert "Ledger.post" not in [s["symbol"] for s in fix["files"][0]["symbols"]]  # small class: one chunk
    assert [s["symbol"] for s in fix["files"][0]["symbols"]] == ["Ledger"]

    # third commit deletes client.ts and adds api.ts
    build_repo(origin, upto=3)
    _, done = await sync(project, origin)
    assert done["data"]["total"] == 2  # api.ts and the commit
    assert source_metadata(project.collection_name, ["ledger/web/client.ts"]) == []
    hits = await api(f"/symbols/{project.id}?q=balance")
    assert ("LedgerApi.balance", "exact") in [(h["symbol"], h["match"]) for h in hits]
    [mention] = await api(f"/related/{project.id}/issues/5")
    assert mention["kind"] == "mentions" and mention["author"] == "Tom Berg"
