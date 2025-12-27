import logging
import structlog
from app.logging_config import configure_logging


def test_configure_sets_log_level():
    configure_logging(log_level="WARNING")
    assert logging.getLogger().level == logging.WARNING


def test_configure_stdout_only(tmp_path):
    configure_logging(log_level="INFO", log_file=None)
    root = logging.getLogger()
    file_handlers = [h for h in root.handlers if isinstance(h, logging.handlers.RotatingFileHandler)]
    assert len(file_handlers) == 0


def test_configure_with_log_file(tmp_path):
    import logging.handlers
    log_path = str(tmp_path / "app.log")
    configure_logging(log_level="INFO", log_file=log_path, max_bytes=1024, backup_count=2)
    root = logging.getLogger()
    file_handlers = [h for h in root.handlers if isinstance(h, logging.handlers.RotatingFileHandler)]
    assert len(file_handlers) >= 1
    assert any(h.baseFilename == log_path for h in file_handlers)


def test_structlog_json_renderer_configured():
    import json
    configure_logging(log_level="DEBUG")
    config = structlog.get_config()
    processor_types = [type(p).__name__ for p in config["processors"]]
    assert "JSONRenderer" in processor_types
    assert "TimeStamper" in processor_types

    renderer = structlog.processors.JSONRenderer()
    result = renderer(None, "info", {"event": "hello", "key": "value"})
    parsed = json.loads(result)
    assert parsed["event"] == "hello"
    assert parsed["key"] == "value"
