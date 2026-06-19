from app.ingest import code_chunker
from app.ingest.code_chunker import chunk_code


def spans(chunks):
    return [(c.metadata.get("symbol", ""), c.metadata["kind"], int(c.metadata["start_line"]), int(c.metadata["end_line"])) for c in chunks]


PY = '''import time

LIMIT = 60


# checks one client
@cached
def allow(client: str) -> bool:
    return True


class Worker:
    """Runs jobs."""

    def run(self, job):
        return job
'''


def test_python_functions_and_classes_with_comments_and_decorators():
    chunks = chunk_code(PY, source="repo/app/limits.py", path="app/limits.py")
    assert spans(chunks) == [
        ("", "module", 1, 3),
        ("allow", "function", 6, 9),
        ("Worker", "class", 12, 16),
    ]
    assert chunks[1].text.startswith("# checks one client\n@cached\ndef allow")
    assert "    def run(self, job):" in chunks[2].text


def test_long_class_is_split_into_methods(monkeypatch):
    monkeypatch.setattr(code_chunker, "MAX_LINES", 6)
    code = "class Store:\n" + "".join(f"    def m{i}(self):\n        a = {i}\n        return a\n\n" for i in range(3))
    got = spans(chunk_code(code, source="s", path="store.py"))
    assert [s[0] for s in got] == ["Store", "Store.m0", "Store.m1", "Store.m2"]
    assert got[0][2:] == (1, 1) and got[1][2:] == (2, 4)


def test_typescript_arrow_functions_types_and_tsx():
    ts = 'import { x } from "y";\n\nexport interface Health { ok: boolean }\n\nexport const check = async () => {\n  return x;\n};\n'
    assert spans(chunk_code(ts, source="s", path="web/health.ts"))[1:] == [("Health", "type", 3, 3), ("check", "function", 5, 7)]
    tsx = "export default function App() {\n  return <div>hi</div>;\n}\n"
    assert spans(chunk_code(tsx, source="s", path="web/App.tsx")) == [("App", "function", 1, 3)]


def test_go_methods_are_named_by_receiver():
    go = "package main\n\ntype Server struct{}\n\nfunc (s *Server) Start() error {\n\treturn nil\n}\n"
    assert [s[0] for s in spans(chunk_code(go, source="s", path="main.go"))] == ["", "Server", "Server.Start"]


def test_other_languages_and_broken_code_still_chunk():
    rust = "fn main() {\n    println!(\"hi\");\n}\n"
    [c] = chunk_code(rust, source="s", path="src/main.rs")
    assert c.text == rust.rstrip("\n") and c.metadata["start_line"] == "1"
    broken = "def ok():\n    return 1\n\ndef broken(:\n    pass\n"
    chunks = chunk_code(broken, source="s", path="x.py")
    assert chunks and "def ok():" in chunks[0].text


def test_ids_are_stable_and_text_is_exact():
    a = chunk_code(PY, source="repo/app/limits.py", path="app/limits.py")
    b = chunk_code(PY, source="repo/app/limits.py", path="app/limits.py")
    assert [c.id for c in a] == [c.id for c in b]
    assert "\n".join(c.text for c in a).count("    return") == 2
