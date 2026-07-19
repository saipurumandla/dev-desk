import hashlib
from dataclasses import dataclass
from functools import cache

import structlog
import tree_sitter_go
import tree_sitter_python
import tree_sitter_typescript
from tree_sitter import Language, Node, Parser

from app.ingest.chunker import chunk_lines
from app.models.chunk import Chunk

log = structlog.get_logger(__name__)
MAX_LINES = 120

_LANGS = {
    ".py": tree_sitter_python.language,
    ".ts": tree_sitter_typescript.language_typescript,
    ".tsx": tree_sitter_typescript.language_tsx,
    ".go": tree_sitter_go.language,
}
# node type -> kind, per grammar the names differ a little
_DEFS = {
    "function_definition": "function", "class_definition": "class",
    "function_declaration": "function", "class_declaration": "class",
    "method_definition": "method", "method_declaration": "method",
    "interface_declaration": "type", "type_alias_declaration": "type", "type_declaration": "type",
    "enum_declaration": "type",
}
_WRAPPERS = {"decorated_definition", "export_statement"}
_BODIES = {"block", "class_body", "declaration_list"}


@dataclass
class Span:
    start: int  # 0 based rows, end inclusive
    end: int
    symbol: str
    kind: str
    defs: str = ""


@cache
def _parser(suffix: str) -> Parser:
    return Parser(Language(_LANGS[suffix]()))


def _name(node: Node) -> str:
    n = node.child_by_field_name("name")
    if n is None and node.type == "type_declaration":
        spec = next((c for c in node.named_children if c.type == "type_spec"), None)
        n = spec.child_by_field_name("name") if spec else None
    if n is None and node.type == "lexical_declaration":
        d = next((c for c in node.named_children if c.type == "variable_declarator"), None)
        n = d.child_by_field_name("name") if d else None
    name = n.text.decode() if n is not None else ""
    receiver = node.child_by_field_name("receiver") if node.type == "method_declaration" else None
    if receiver is not None:
        # go: func (s *Server) Start() -> Server.Start
        kind = receiver.text.decode().strip("()").split()[-1].lstrip("*")
        name = f"{kind}.{name}"
    return name


def _is_arrow(node: Node) -> bool:
    for d in node.named_children:
        value = d.child_by_field_name("value") if d.type == "variable_declarator" else None
        if value is not None and value.type in ("arrow_function", "function_expression", "function"):
            return True
    return False


def _definition(node: Node) -> tuple[Node, str] | None:
    inner = node
    if node.type in _WRAPPERS:
        inner = next((c for c in node.named_children if c.type in _DEFS or c.type == "lexical_declaration"), None)
        if inner is None:
            return None
    if inner.type in _DEFS:
        return inner, _DEFS[inner.type]
    # const handler = () => {...}
    if inner.type == "lexical_declaration" and _is_arrow(inner):
        return inner, "function"
    return None


def _spans(parent: Node, prefix: str = "") -> list[Span]:
    out: list[Span] = []
    kids = parent.named_children
    for i, node in enumerate(kids):
        found = _definition(node)
        if not found:
            continue
        inner, kind = found
        start = node.start_point[0]
        # keep the comments right above it
        j = i - 1
        while j >= 0 and kids[j].type == "comment" and kids[j].end_point[0] >= start - 1:
            start = kids[j].start_point[0]
            j -= 1
        symbol = prefix + _name(inner)
        end = node.end_point[0]
        body = next((c for c in inner.named_children if c.type in _BODIES), None) if kind == "class" else None
        methods = _spans(body, symbol + ".") if body else []
        if kind == "class" and end - start + 1 > MAX_LINES:
            if methods:
                # class line, docstring and fields keep the class name
                out.append(Span(start, methods[0].start - 1, symbol, "class"))
                out.extend(methods)
                continue
        # methods inside a small class, so symbol search finds them
        defs = ";".join(f"{m.symbol}:{m.start + 1}-{m.end + 1}" for m in methods)
        out.append(Span(start, end, symbol, kind, defs))
    return out


def chunk_code(text: str, source: str, path: str) -> list[Chunk]:
    suffix = "." + path.rsplit(".", 1)[-1].lower() if "." in path else ""
    if suffix not in _LANGS:
        return chunk_lines(text, source)
    try:
        tree = _parser(suffix).parse(text.encode())
    except Exception as exc:
        log.warning("parse failed, using line windows", path=path, error=str(exc))
        return chunk_lines(text, source)
    lines = text.split("\n")
    spans = _spans(tree.root_node)
    pieces: list[Span] = []
    for s in spans:
        for a in range(s.start, s.end + 1, MAX_LINES):
            pieces.append(Span(a, min(a + MAX_LINES - 1, s.end), s.symbol, s.kind, s.defs if a == s.start else ""))
    # lines outside any definition: imports, constants, main code
    covered = {r for s in spans for r in range(s.start, s.end + 1)}
    run: list[int] = []
    for row in [*range(len(lines)), -1]:
        if row >= 0 and row not in covered:
            run.append(row)
            continue
        used = [r for r in run if lines[r].strip()]
        if used:
            for a in range(used[0], used[-1] + 1, MAX_LINES):
                pieces.append(Span(a, min(a + MAX_LINES - 1, used[-1]), "", "module"))
        run = []
    chunks = []
    for idx, p in enumerate(sorted(pieces, key=lambda s: s.start)):
        body = "\n".join(lines[p.start:p.end + 1]).strip("\n")
        meta = {"start_line": str(p.start + 1), "end_line": str(p.end + 1), "kind": p.kind}
        if p.symbol:
            meta["symbol"] = p.symbol
        if p.defs:
            meta["defs"] = p.defs
        chunk_id = hashlib.sha256(f"{source}{idx}".encode()).hexdigest()
        chunks.append(Chunk(id=chunk_id, text=body, source=source, chunk_idx=idx, metadata=meta))
    return chunks
