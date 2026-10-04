from collections.abc import AsyncIterator

from app.llm.whole_doc import ANSWER_ROOM, _stream, estimate_tokens

_SYSTEM = (
    "You write a short incident summary for engineers, from the numbered events only. "
    "Sections: Summary, Impact, Likely cause, Timeline. Cite events as [N] after each claim. "
    "Say 'not clear from the data' where the events do not show something. "
    "Do not invent numbers, people or fixes."
)


def describe(n: int, e: dict, lines: list[str]) -> str:
    head = f"[{n}] {e['time']} {e['kind']}: {e['title']} ({e['detail']})"
    if e["kind"] == "commit" and e.get("files"):
        head += "\nfiles: " + ", ".join(e["files"][:20])
    if lines:
        head += "\nsample log lines:\n" + "\n".join(f"  {line}" for line in lines[:5])
    return head


async def draft_summary(start: str, end: str, events: list[dict], logs: dict[int, list[str]]) -> AsyncIterator[str]:
    body = "\n\n".join(describe(i, e, logs.get(i, [])) for i, e in enumerate(events, start=1))
    user = f"Window {start} to {end} UTC.\n\nEvents:\n{body}\n\nWrite the summary."
    async for token in _stream([{"role": "system", "content": _SYSTEM}, {"role": "user", "content": user}],
                               estimate_tokens(_SYSTEM + user) + ANSWER_ROOM):
        yield token
