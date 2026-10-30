import hashlib
import hmac
import json
import secrets
from dataclasses import dataclass
from pathlib import Path

from app.config import settings

SCOPES = ("search", "incidents")


@dataclass
class Grant:
    name: str
    projects: list[str]  # ["*"] is every project
    scopes: list[str]

    def allows(self, project_id: str, scope: str) -> bool:
        return scope in self.scopes and ("*" in self.projects or project_id in self.projects)

    def sees(self, project_id: str) -> bool:
        return "*" in self.projects or project_id in self.projects


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _load(path: Path) -> list[dict]:
    return json.loads(path.read_text())["tokens"] if path.exists() else []


def new_token(name: str, projects: list[str], scopes: list[str], path: Path | None = None) -> str:
    bad = [s for s in scopes if s not in SCOPES]
    if bad or not scopes or not projects:
        raise ValueError(f"scopes must be some of {SCOPES}, projects at least one id or *")
    path = path or settings.mcp_tokens_path
    token = "dd_" + secrets.token_urlsafe(32)
    rows = [r for r in _load(path) if r["name"] != name]
    # only the hash is kept, the token is shown once
    rows.append({"name": name, "hash": _hash(token), "projects": projects, "scopes": scopes})
    path.write_text(json.dumps({"tokens": rows}, indent=2))
    path.chmod(0o600)
    return token


def find(token: str | None, path: Path | None = None) -> Grant | None:
    if not token:
        return None
    digest = _hash(token)
    for r in _load(path or settings.mcp_tokens_path):
        if hmac.compare_digest(r["hash"], digest):
            return Grant(r["name"], r["projects"], r["scopes"])
    return None
