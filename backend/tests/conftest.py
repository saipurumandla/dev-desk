import json
import shutil
import subprocess
from pathlib import Path

import pytest

HERE = Path(__file__).parent / "fixtures" / "repo"


def build_repo(dest: Path, upto: int | None = None) -> list[str]:
    """Replay fixtures/repo into a real git repo, return the commit shas."""
    steps = json.loads((HERE / "commits.json").read_text())[:upto]
    if not (dest / ".git").exists():
        dest.mkdir(parents=True, exist_ok=True)
        _git(dest, {}, "init", "-q", "-b", "main")
    done = int(_git(dest, {}, "rev-list", "--count", "--all").strip() or 0) if _has_commits(dest) else 0
    for step in steps[done:]:
        shutil.copytree(HERE / step["dir"], dest, dirs_exist_ok=True)
        for gone in step.get("delete", []):
            (dest / gone).unlink()
        env = {"GIT_AUTHOR_NAME": step["author"], "GIT_AUTHOR_EMAIL": "dev@example.com",
               "GIT_COMMITTER_NAME": step["author"], "GIT_COMMITTER_EMAIL": "dev@example.com",
               "GIT_AUTHOR_DATE": step["date"], "GIT_COMMITTER_DATE": step["date"]}
        _git(dest, env, "add", "-A")
        _git(dest, env, "commit", "-q", "-m", step["message"])
    return _git(dest, {}, "rev-list", "--reverse", "HEAD").split()


def _has_commits(dest: Path) -> bool:
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=dest, capture_output=True).returncode == 0


def _git(cwd: Path, env: dict, *args: str) -> str:
    full = {"PATH": "/usr/bin:/bin", "HOME": str(cwd), **env}
    return subprocess.run(["git", *args], cwd=cwd, env=full, check=True, capture_output=True, text=True).stdout


@pytest.fixture
def repo_builder():
    return build_repo


@pytest.fixture(autouse=True)
def own_chroma(tmp_path, monkeypatch):
    # no test touches ./chroma_data
    from app.retrieve import keyword
    from app.store import vector_store
    monkeypatch.setattr("app.config.settings.chroma_path", tmp_path / "chroma")
    monkeypatch.setattr(vector_store, "_client", None)
    monkeypatch.setattr(keyword, "_cache", {})
    # tests that want the reranker turn it on themselves
    monkeypatch.setattr("app.config.settings.reranker", "")
