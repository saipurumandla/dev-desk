import asyncio
from collections import OrderedDict

_queues: dict[str, asyncio.Queue] = {}
# last event of finished runs, for late listeners
_finished: OrderedDict[str, dict] = OrderedDict()
_KEEP = 200


def open_queue(job_id: str) -> asyncio.Queue:
    q: asyncio.Queue = asyncio.Queue()
    _queues[job_id] = q
    return q


def get_progress_queue(job_id: str) -> asyncio.Queue | None:
    return _queues.get(job_id)


def close_queue(job_id: str, last: dict | None) -> None:
    _queues.pop(job_id, None)
    if last is not None:
        _finished[job_id] = last
        while len(_finished) > _KEEP:
            _finished.popitem(last=False)


def final_event(job_id: str) -> dict | None:
    return _finished.get(job_id)
