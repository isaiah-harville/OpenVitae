"""The MCP server only calls API routes that exist."""

import ast
from pathlib import Path

from app.main import app

MCP_SOURCE = Path(__file__).resolve().parents[2] / "mcp-server" / "src" / "openvitae_mcp"


def segments(path: str) -> list[str | None]:
    return [None if part.startswith("{") else part for part in path.strip("/").split("/")]


def path_template(node: ast.expr) -> str | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        return "".join(
            part.value if isinstance(part, ast.Constant) else "{}" for part in node.values
        )
    return None


def mcp_api_paths() -> set[str]:
    paths = set()
    for source in MCP_SOURCE.glob("*.py"):
        calls = (n for n in ast.walk(ast.parse(source.read_text())) if isinstance(n, ast.Call))
        for call in calls:
            for arg in call.args:
                template = path_template(arg)
                if template and template.startswith("/") and template != "/":
                    paths.add(template)
    return paths


def api_routes() -> list[list[str | None]]:
    return [segments(path.removeprefix("/api")) for path in app.openapi()["paths"]]


def matches(called: list[str | None], route: list[str | None]) -> bool:
    return len(called) == len(route) and all(
        a is None or b is None or a == b for a, b in zip(called, route, strict=True)
    )


def test_every_mcp_api_path_has_a_backend_route():
    called = mcp_api_paths()
    routes = api_routes()
    assert called, f"found no API paths in {MCP_SOURCE}"
    missing = sorted(p for p in called if not any(matches(segments(p), r) for r in routes))
    assert not missing, f"MCP server calls API paths with no backend route: {missing}"
