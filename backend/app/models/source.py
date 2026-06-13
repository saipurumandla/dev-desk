from typing import Literal

SourceType = Literal["document", "log", "ticket", "note", "code"]

VALID_SOURCE_TYPES: tuple[str, ...] = ("document", "log", "ticket", "note", "code")
