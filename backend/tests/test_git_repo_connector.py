import asyncio
import json
import subprocess
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.connectors.git_repo import check_url, fetch_repo, repo_name


def git(cwd: Path, *args: str) -> str:
    env = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t",
           "GIT_COMMITTER_EMAIL": "t@example.com", "PATH": "/usr/bin:/bin"}
    return subprocess.run(["git", *args], cwd=cwd, env=env, check=True, capture_output=True, text=True).stdout


@pytest.fixture
def origin(tmp_path) -> Path:
    repo = tmp_path / "billing"
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    (repo / "app").mkdir()
    (repo / "app" / "worker.py").write_text("def charge(card):\n    return retry(card, times=3)\n")
    (repo / "README.md").write_text("# Billing\n\nRuns the payment worker.\n")
    (repo / "logo.png").write_bytes(b"\x89PNG\0\0binary")
    git(repo, "add", ".")
    git(repo, "commit", "-q", "-m", "first")
    return repo


def test_url_rules():
    assert check_url("https://github.com/acme/billing.git")
    assert check_url("/srv/mirrors/billing")
    for bad in ["git@github.com:acme/billing.git", "ssh://host/repo", "ext::sh -c id", "-uhack", "relative/path"]:
        with pytest.raises(ValueError):
            check_url(bad)
    assert repo_name("https://github.com/acme/billing.git") == "acme/billing"
    assert repo_name("/srv/mirrors/billing") == "billing"


async def test_first_sync_reads_text_files_only(origin, tmp_path):
    items, removed, head, _ = await fetch_repo(tmp_path / "clone", {"url": str(origin)})
    by_key = {k: m for k, _, m in items if m.get("kind") != "commit"}
    assert set(by_key) == {"billing/app/worker.py", "billing/README.md"}
    assert by_key["billing/app/worker.py"]["source_type"] == "code"
    assert by_key["billing/app/worker.py"]["language"] == "python"
    assert by_key["billing/README.md"]["source_type"] == "document"
    assert removed == [] and head == git(origin, "rev-parse", "HEAD").strip()


async def test_next_sync_only_sees_what_changed(origin, tmp_path):
    clone = tmp_path / "clone"
    _, _, first, _ = await fetch_repo(clone, {"url": str(origin)})
    (origin / "app" / "worker.py").write_text("def charge(card):\n    return retry(card, times=5)\n")
    (origin / "README.md").unlink()
    (origin / "app" / "api.ts").write_text("export function health() { return 'ok' }\n")
    git(origin, "add", "-A")
    git(origin, "commit", "-q", "-m", "second")
    items, removed, head, _ = await fetch_repo(clone, {"url": str(origin), "last_sha": first})
    assert sorted(k for k, _, m in items if m.get("kind") != "commit") == ["billing/app/api.ts", "billing/app/worker.py"]
    assert [m["kind"] for _, _, m in items if m.get("kind") == "commit"] == ["commit"]
    assert removed == ["billing/README.md"]
    assert head != first


async def test_unknown_last_sha_indexes_everything(origin, tmp_path):
    items, _, _, _ = await fetch_repo(tmp_path / "clone", {"url": str(origin), "last_sha": "0" * 40})
    assert len([m for _, _, m in items if m.get("kind") != "commit"]) == 2


async def test_bad_branch_is_a_clear_error(origin, tmp_path):
    with pytest.raises(RuntimeError, match="git clone failed"):
        await fetch_repo(tmp_path / "clone", {"url": str(origin), "branch": "nope"})


async def test_runner_indexes_code_and_drops_deleted_files(origin, tmp_path, monkeypatch):
    from app.connectors.commit_links import init_commit_links_db, links_for_issue
    from app.connectors.models import ConnectorType, create_connector, get_connector, init_connectors_db
    from app.connectors.progress import final_event
    from app.connectors.runner import run_connector
    from app.ingest.hash_tracker import init_hash_db
    from app.jobs.store import init_jobs_db
    from app.models.project import Project

    monkeypatch.setattr("app.config.settings.db_path", tmp_path / "t.db")
    monkeypatch.setattr("app.config.settings.repos_path", tmp_path / "repos")
    for init in (init_jobs_db, init_connectors_db, init_hash_db, init_commit_links_db):
        await init()
    project = Project(id="p1", name="billing", collection_name="billing-1234abcd", created_at="2026-06-01T00:00:00")
    config = await create_connector("p1", ConnectorType.git_repo, json.dumps({"url": str(origin)}), 15, None)
    upsert, delete = MagicMock(), MagicMock()

    async def sync():
        with patch("app.connectors.runner.get_project", AsyncMock(return_value=project)), \
             patch("app.connectors.runner.embed_texts", side_effect=lambda t: [[0.1]] * len(t)), \
             patch("app.connectors.runner.upsert_chunks", upsert), \
             patch("app.connectors.runner.delete_source", delete):
            job = await run_connector(await get_connector(config.id))
            for _ in range(50):
                await asyncio.sleep(0.05)
                if final_event(job):
                    return final_event(job)

    # two files and the first commit
    assert (await sync())["data"]["total"] == 3
    code = [c for call in upsert.call_args_list for c in call.args[1] if c.source == "billing/app/worker.py"]
    assert code and code[0].source_type == "code"
    assert "    return retry(card, times=3)" in code[0].text
    assert json.loads((await get_connector(config.id)).config_json)["last_sha"]

    (origin / "README.md").unlink()
    git(origin, "commit", "-q", "-am", "drop readme, fixes #12 and see #9")
    delete.reset_mock()
    # only the new commit is new
    assert (await sync())["data"]["total"] == 1
    delete.assert_any_call("billing-1234abcd", "billing/README.md")
    [link] = await links_for_issue("p1", 12)
    assert (link["kind"], link["repo"], link["files"]) == ("fixes", "billing", ["README.md"])
    assert (await links_for_issue("p1", 9))[0]["kind"] == "mentions"
    assert await links_for_issue("p2", 12) == []


async def test_sweeper_never_archives_code():
    from app.archive import sweeper
    from app.connectors.models import ConnectorConfig, ConnectorType
    from app.models.project import Project

    git_conn = ConnectorConfig(id="g1", project_id="p1", connector_type=ConnectorType.git_repo,
                               config_json="{}", poll_interval=15, retention_days=1, created_at="2026-01-01")
    project = Project(id="p1", name="b", collection_name="b-1234abcd", created_at="2026-01-01T00:00:00")
    get_chunks = MagicMock(return_value=[])
    with patch.object(sweeper, "list_projects", AsyncMock(return_value=[project])), \
         patch.object(sweeper, "list_connectors", AsyncMock(return_value=[git_conn])), \
         patch.object(sweeper, "get_chunks_by_connector", get_chunks):
        await sweeper.sweep_expired_chunks()
    get_chunks.assert_not_called()


def test_issue_refs():
    from app.connectors.git_repo import issue_refs
    assert issue_refs("load collection on startup, fixes #12") == [(12, "fixes")]
    assert issue_refs("Closes #17. Related to #3 and #17") == [(17, "fixes"), (3, "mentions")]
    assert issue_refs("Resolved: #5\n\nsee #8, not acme/x#9 or a#1") == [(5, "fixes"), (8, "mentions")]
    assert issue_refs("bump version to 2.0") == []


async def test_commit_items_carry_issue_numbers(origin, tmp_path):
    (origin / "app" / "worker.py").write_text("def charge(card):\n    return None\n")
    git(origin, "commit", "-q", "-am", "stop retrying, closes #17")
    items, _, _, commits = await fetch_repo(tmp_path / "clone", {"url": str(origin)})
    by_sha = {m["commit"]: (k, t, m) for k, t, m in items if m.get("kind") == "commit"}
    assert len(by_sha) == 2 and [c["message"] for c in commits][0] == "stop retrying, closes #17"
    key, text, meta = by_sha[commits[0]["sha"]]
    assert key == f"billing@{commits[0]['sha'][:12]}"
    assert meta["issues"] == "17" and meta["source_type"] == "code"
    assert "stop retrying, closes #17" in text and "app/worker.py" in text
