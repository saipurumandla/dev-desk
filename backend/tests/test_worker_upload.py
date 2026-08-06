from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from app.jobs import worker


async def test_uploaded_log_chunks_are_typed_as_logs(tmp_path):
    path = tmp_path / "upload.tmp"
    path.write_text('{"level": "ERROR", "message": "payment worker crashed"}\n', encoding="utf-8")
    upsert = MagicMock()
    with patch.object(worker, "get_project", AsyncMock(return_value=SimpleNamespace(collection_name="billing-1234abcd"))), \
         patch.object(worker, "is_changed", AsyncMock(return_value=True)), \
         patch.object(worker, "update_job", AsyncMock()), \
         patch.object(worker, "record_hash", AsyncMock()), \
         patch.object(worker, "increment_document_count", AsyncMock()), \
         patch.object(worker, "embed_texts", side_effect=lambda t: [[0.1]] * len(t)), \
         patch.object(worker, "upsert_chunks", upsert):
        await worker._process("job-1", "proj-1", path, "payments.log")
    chunks = upsert.call_args.args[1]
    assert chunks and {c.source_type for c in chunks} == {"log"}
    assert all(c.source == "payments.log" for c in chunks)


async def test_same_file_name_in_two_projects_is_indexed_twice(tmp_path, monkeypatch):
    from app.ingest import hash_tracker
    monkeypatch.setattr("app.config.settings.db_path", tmp_path / "t.db")
    await hash_tracker.init_hash_db()
    upsert = MagicMock()
    with patch.object(worker, "get_project", AsyncMock(return_value=SimpleNamespace(collection_name="col-1234abcd"))), \
         patch.object(worker, "update_job", AsyncMock()), \
         patch.object(worker, "increment_document_count", AsyncMock()), \
         patch.object(worker, "embed_texts", side_effect=lambda t: [[0.1]] * len(t)), \
         patch.object(worker, "upsert_chunks", upsert):
        for project in ("proj-a", "proj-b", "proj-a"):
            path = tmp_path / "up.txt"
            path.write_text("restart the worker with systemctl", encoding="utf-8")
            await worker._process(f"job-{project}", project, path, "runbook.txt")
    assert upsert.call_count == 2


async def test_notes_get_sections_and_replace_old_versions(tmp_path):
    path = tmp_path / "up.md"
    path.write_text("# Runbook\n\n## Restart\n\nsystemctl restart worker\n", encoding="utf-8")
    upsert, delete = MagicMock(), MagicMock()
    with patch.object(worker, "get_project", AsyncMock(return_value=SimpleNamespace(collection_name="b-1234abcd"))), \
         patch.object(worker, "is_changed", AsyncMock(return_value=True)), \
         patch.object(worker, "update_job", AsyncMock()), \
         patch.object(worker, "record_hash", AsyncMock()), \
         patch.object(worker, "increment_document_count", AsyncMock()), \
         patch.object(worker, "embed_texts", side_effect=lambda t: [[0.1]] * len(t)), \
         patch.object(worker, "delete_source", delete), \
         patch.object(worker, "upsert_chunks", upsert):
        await worker._process("job-1", "proj-1", path, "runbook.md")
    chunks = upsert.call_args.args[1]
    assert [c.metadata.get("section") for c in chunks] == ["Runbook", "Runbook > Restart"]
    assert {c.source_type for c in chunks} == {"note"} and chunks[0].page is None
    delete.assert_called_once_with("b-1234abcd", "runbook.md")
