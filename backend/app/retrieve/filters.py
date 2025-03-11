import re
from pydantic import BaseModel, ConfigDict, field_validator
from app.models.source import VALID_SOURCE_TYPES

_VALID_LEVELS = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
_SERVICE_RE = re.compile(r"^[a-zA-Z0-9\-]+$")


class TimeRange(BaseModel):
    model_config = ConfigDict(extra="forbid")
    start: str | None = None
    end: str | None = None

    @field_validator("end")
    @classmethod
    def end_after_start(cls, v: str | None, info) -> str | None:
        start = info.data.get("start")
        if v and start and v < start:
            raise ValueError("time_range.end must be after start")
        return v


class MetadataFilter(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_type: str | None = None
    service: str | None = None
    level: str | None = None
    time_range: TimeRange | None = None

    @field_validator("source_type")
    @classmethod
    def valid_source_type(cls, v: str | None) -> str | None:
        if v is not None and v not in VALID_SOURCE_TYPES:
            raise ValueError(f"source_type must be one of {VALID_SOURCE_TYPES}")
        return v

    @field_validator("service")
    @classmethod
    def valid_service(cls, v: str | None) -> str | None:
        if v is not None and not _SERVICE_RE.match(v):
            raise ValueError("service must be alphanumeric and hyphens only")
        return v

    @field_validator("level")
    @classmethod
    def valid_level(cls, v: str | None) -> str | None:
        if v is not None and v not in _VALID_LEVELS:
            raise ValueError(f"level must be one of {_VALID_LEVELS}")
        return v
