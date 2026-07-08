import asyncio
import os
import re
import subprocess
from pathlib import Path
from urllib.parse import urlparse

LANGUAGES = {
    ".py": "python", ".ts": "typescript", ".tsx": "typescript", ".js": "javascript",
    ".jsx": "javascript", ".mjs": "javascript", ".go": "go", ".rs": "rust", ".java": "java",
    ".rb": "ruby", ".c": "c", ".h": "c", ".cpp": "cpp", ".cs": "csharp", ".sh": "shell",
    ".sql": "sql", ".css": "css", ".html": "html", ".yaml": "yaml", ".yml": "yaml",
    ".toml": "toml", ".json": "json", ".md": "markdown", ".rst": "text", ".txt": "text",
}
DOC_LANGUAGES = {"markdown", "text"}
MAX_BYTES = 512 * 1024
# no prompts, no hooks, no ext:: helper; repo code never runs
_ENV = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_CONFIG_NOSYSTEM": "1"}
_SAFE = ["-c", "core.hooksPath=/dev/null", "-c", "protocol.ext.allow=never"]


def check_url(url: str) -> str:
    url = url.strip()
    if url.startswith("-"):
        raise ValueError("repo url can not start with '-'")
    if urlparse(url).scheme == "https" or Path(url).is_absolute():
        return url
    raise ValueError("repo url must be https:// or an absolute local path")


def repo_name(url: str) -> str:
    path = urlparse(url).path if "://" in url else url
    parts = [p for p in path.removesuffix(".git").split("/") if p]
    return "/".join(parts[-2:]) if "://" in url else parts[-1]


def _git(args: list[str], cwd: Path | None = None, timeout: int = 600) -> str:
    done = subprocess.run(["git", *_SAFE, *args], cwd=cwd, env=_ENV, capture_output=True,
                          text=True, timeout=timeout, check=False)
    if done.returncode != 0:
        raise RuntimeError(f"git {args[0]} failed: {done.stderr.strip()[:300]}")
    return done.stdout


def checkout(url: str, branch: str | None, dest: Path) -> str:
    if not (dest / ".git").exists():
        dest.parent.mkdir(parents=True, exist_ok=True)
        pick = ["--branch", branch] if branch else []
        _git(["clone", "--no-tags", "--single-branch", *pick, "--", url, str(dest)])
    else:
        _git(["fetch", "--no-tags", "origin", branch or "HEAD"], cwd=dest)
        _git(["reset", "--hard", "FETCH_HEAD"], cwd=dest)
    return _git(["rev-parse", "HEAD"], cwd=dest).strip()


def changed_paths(dest: Path, old: str | None, new: str) -> tuple[list[str], list[str]]:
    if old:
        try:
            out = _git(["diff", "--name-status", "--no-renames", "-z", old, new], cwd=dest)
        except RuntimeError:
            old = None  # history was rewritten, index everything again
        else:
            fields = [f for f in out.split("\0") if f]
            pairs = list(zip(fields[::2], fields[1::2]))
            return [p for s, p in pairs if s != "D"], [p for s, p in pairs if s == "D"]
    return [p for p in _git(["ls-files", "-z"], cwd=dest).split("\0") if p], []


def read_source(dest: Path, path: str) -> str | None:
    full = dest / path
    if Path(path).suffix.lower() not in LANGUAGES or not full.is_file() or full.is_symlink():
        return None
    data = full.read_bytes()
    if len(data) > MAX_BYTES or b"\0" in data[:8192]:
        return None
    return data.decode("utf-8", errors="replace")


async def fetch_repo(dest: Path, cfg: dict) -> tuple[list[tuple[str, str, dict]], list[str], str, list[dict]]:
    url = check_url(cfg.get("url", ""))
    name = repo_name(url)
    head = await asyncio.to_thread(checkout, url, cfg.get("branch") or None, dest)
    changed, removed = await asyncio.to_thread(changed_paths, dest, cfg.get("last_sha"), head)
    items = []
    for path in changed:
        text = await asyncio.to_thread(read_source, dest, path)
        if text is None:
            continue
        lang = LANGUAGES[Path(path).suffix.lower()]
        meta = {"path": path, "repo": name, "commit": head, "language": lang,
                "source_type": "document" if lang in DOC_LANGUAGES else "code"}
        items.append((f"{name}/{path}", text, meta))
    new_commits = await asyncio.to_thread(commits, dest, cfg.get("last_sha"), head)
    items += [commit_item(name, c) for c in new_commits]
    return items, [f"{name}/{p}" for p in removed], head, new_commits


_FIXES = re.compile(r"\b(?:fix(?:e[sd])?|close[sd]?|resolve[sd]?)\s*:?\s+#(\d+)", re.I)
_MENTION = re.compile(r"(?<![\w/])#(\d+)\b")


def issue_refs(message: str) -> list[tuple[int, str]]:
    fixed = {int(n) for n in _FIXES.findall(message)}
    seen = {int(n) for n in _MENTION.findall(message)}
    return [(n, "fixes") for n in sorted(fixed)] + [(n, "mentions") for n in sorted(seen - fixed)]


def commits(dest: Path, old: str | None, new: str, limit: int = 500) -> list[dict]:
    span = [f"{old}..{new}"] if old else [new, f"--max-count={limit}"]
    try:
        out = _git(["log", "--no-merges", "--name-only", "--format=%x1e%H%x1f%an%x1f%aI%x1f%B%x1f", *span], cwd=dest)
    except RuntimeError:
        out = _git(["log", "--no-merges", "--name-only", "--format=%x1e%H%x1f%an%x1f%aI%x1f%B%x1f",
                    new, f"--max-count={limit}"], cwd=dest)
    found = []
    for record in out.split("\x1e")[1:]:
        sha, author, date, message, files = record.split("\x1f", 4)
        found.append({"sha": sha, "author": author, "date": date, "message": message.strip(),
                      "files": [f for f in files.split("\n") if f.strip()]})
    return found


def commit_item(name: str, c: dict) -> tuple[str, str, dict]:
    files = "\n".join(c["files"][:200])
    text = f"commit {c['sha'][:12]} by {c['author']} on {c['date'][:10]}\n\n{c['message']}\n\nchanged files:\n{files}"
    refs = issue_refs(c["message"])
    meta = {"source_type": "code", "kind": "commit", "repo": name, "commit": c["sha"],
            "author": c["author"], "committed_at": c["date"], "issues": ",".join(str(n) for n, _ in refs)}
    return f"{name}@{c['sha'][:12]}", text, meta
