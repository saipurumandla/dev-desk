import pytest
from pydantic import ValidationError
from app.retrieve.filters import MetadataFilter, TimeRange


def test_time_range_valid():
    tr = TimeRange(start="2025-01-01T00:00:00", end="2025-01-02T00:00:00")
    assert tr.start < tr.end


def test_time_range_end_before_start_raises():
    with pytest.raises(ValidationError):
        TimeRange(start="2025-01-05T00:00:00", end="2025-01-01T00:00:00")


def test_time_range_only_start():
    tr = TimeRange(start="2025-01-01T00:00:00")
    assert tr.end is None


def test_time_range_only_end():
    tr = TimeRange(end="2025-01-01T00:00:00")
    assert tr.start is None


def test_metadata_filter_empty():
    f = MetadataFilter()
    assert f.source_type is None
    assert f.service is None
    assert f.level is None
    assert f.time_range is None


def test_metadata_filter_valid_source_type():
    f = MetadataFilter(source_type="log")
    assert f.source_type == "log"


def test_metadata_filter_invalid_source_type():
    with pytest.raises(ValidationError):
        MetadataFilter(source_type="unknown_type")


def test_metadata_filter_valid_service():
    f = MetadataFilter(service="auth-service")
    assert f.service == "auth-service"


def test_metadata_filter_invalid_service():
    with pytest.raises(ValidationError):
        MetadataFilter(service="auth service!")


def test_metadata_filter_valid_level():
    for level in ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"):
        f = MetadataFilter(level=level)
        assert f.level == level


def test_metadata_filter_invalid_level():
    with pytest.raises(ValidationError):
        MetadataFilter(level="VERBOSE")


def test_metadata_filter_extra_field_rejected():
    with pytest.raises(ValidationError):
        MetadataFilter(unknown_field="value")


def test_metadata_filter_with_time_range():
    f = MetadataFilter(
        source_type="document",
        time_range={"start": "2025-01-01T00:00:00", "end": "2025-01-31T00:00:00"},
    )
    assert f.time_range is not None
    assert f.time_range.start == "2025-01-01T00:00:00"
