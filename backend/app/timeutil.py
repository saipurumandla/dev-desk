from datetime import datetime, timezone


def utc_now_iso() -> str:
    # naive utc string, stored rows already use this format
    return datetime.now(timezone.utc).replace(tzinfo=None).isoformat()


def utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)
