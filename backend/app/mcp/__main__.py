import argparse

from app.mcp.grants import SCOPES, new_token
from app.mcp.server import build


def main() -> None:
    p = argparse.ArgumentParser(prog="python -m app.mcp", description="Read-only MCP server for DevDesk")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("stdio", help="for editors that start the server, reads MCP_TOKEN")
    http = sub.add_parser("http", help="streamable http with bearer tokens")
    http.add_argument("--host", default="127.0.0.1")
    http.add_argument("--port", type=int, default=8790)
    tok = sub.add_parser("new-token", help="make a token, it is shown once")
    tok.add_argument("--name", required=True)
    tok.add_argument("--projects", required=True, help="comma separated ids, or *")
    tok.add_argument("--scopes", default=",".join(SCOPES))
    a = p.parse_args()
    if a.cmd == "new-token":
        print(new_token(a.name, a.projects.split(","), a.scopes.split(",")))
    elif a.cmd == "stdio":
        build().run("stdio")
    else:
        import uvicorn
        uvicorn.run(build(f"http://{a.host}:{a.port}").streamable_http_app(host=a.host), host=a.host, port=a.port)


if __name__ == "__main__":
    main()
