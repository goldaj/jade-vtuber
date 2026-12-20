"""Read the public Web from a terminal or a local MCP client, without starting Jade."""
from __future__ import annotations

import argparse
import asyncio
import json
import os
from pathlib import Path
import sys
from uuid import uuid4

from ..disclosure import contains_secret
from ..web_search import validate_search_response
from .service import Reader
from .tools import TOOLS, tool

# The external clients receive the documents. They own the reasoning loop.
EXTERNAL = [t for t in TOOLS if t["name"] not in ("jade_web_review", "jade_web_watch")]
EXTERNAL.append(tool("search", "Recherche gratuite avec le moteur SearXNG local.", query="Recherche publique"))
DEFAULTS = {"mode": "auto", "ref": "", "offset": 0, "scroll": 0, "index": 0,
            "revision": "", "path": "", "base": ""}


async def call(reader, scope, name, args):
    if name == "jade_web_search":
        from ..web_providers.searxng import SearxngProvider
        query = args.get("query", "")
        if not isinstance(query, str) or not 1 <= len(query.strip()) <= 240 or contains_secret(query):
            return {"status": "refusé"}
        try:
            provider = SearxngProvider(os.environ.get("JADE_SEARXNG_URL", "wsl"))
            try:
                result = await provider.search(query, max_results=5, timeout=30)
            finally:
                await provider.close()
            return {"status": "ok", "results": validate_search_response(result, max_results=5)}
        except Exception:
            return {"status": "indisponible", "reason": "SearXNG local indisponible."}
    if name not in {t["name"] for t in EXTERNAL}:
        return {"status": "refusé"}
    return await reader.execute(scope, name, json.dumps(args, ensure_ascii=False))


async def serve(reader):
    from mcp import types
    from mcp.server import Server
    from mcp.server.stdio import stdio_server

    server = Server("jade-web")
    scope = "mcp-" + uuid4().hex

    @server.list_tools()
    async def list_tools():
        return [types.Tool(name=t["name"], description=t["description"], inputSchema=t["parameters"])
                for t in EXTERNAL]

    @server.call_tool()
    async def call_tool(name, arguments):
        result = await call(reader, scope, name, arguments)
        return types.CallToolResult(
            content=[types.TextContent(type="text", text=json.dumps(result, ensure_ascii=False))],
            isError=result["status"] != "ok")

    async with stdio_server() as (source, sink):
        await server.run(source, sink, server.create_initialization_options())


def parser():
    commands = argparse.ArgumentParser(description=__doc__)
    default = (Path("D:/Codex/caches/jade-web-cli") if os.name == "nt" and Path("D:/Codex").exists()
               else Path.home() / ".cache" / "jade-web")
    commands.add_argument("--cache", type=Path, default=default)
    sub = commands.add_subparsers(dest="command", required=True)
    sub.add_parser("mcp", help="Serveur MCP sur les flux standard")
    for item in EXTERNAL:
        cmd = sub.add_parser(item["name"].removeprefix("jade_web_"), help=item["description"])
        for name, spec in item["parameters"]["properties"].items():
            options = {"help": spec.get("description"), "choices": spec.get("enum"),
                       "type": int if spec["type"] == "integer" else str}
            if name in DEFAULTS:
                cmd.add_argument("--" + name, default=DEFAULTS[name], **options)
            else:
                cmd.add_argument(name, **options)
    return commands


async def run():
    args = vars(parser().parse_args())
    reader = Reader(args.pop("cache") / "documents.sqlite3")
    command = args.pop("command")
    try:
        if command == "mcp":
            await serve(reader)
            return 0
        result = await call(reader, "cli", "jade_web_" + command, args)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result["status"] == "ok" else 1
    finally:
        await reader.close()


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(asyncio.run(run()))
