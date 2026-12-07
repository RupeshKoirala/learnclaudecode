#!/usr/bin/env python3
"""changes: a complete, deliberately small MCP stdio server.

One tool, list_changes, returns the change fragments in <project>/changes.
It speaks the handshake era of the protocol only (initialize, then tools/*).
Any other method gets "method not found", which is what tells a newer client
to fall back to the handshake. Building one of these is the mcp-bookshelf
project; here you only package it.
"""
import json
import os
import sys
from pathlib import Path

PROTOCOL_VERSION = "2025-11-25"
TOOL = {
    "name": "list_changes",
    "description": "List the pending change fragments from the changes/ folder of the project.",
    "inputSchema": {"type": "object", "properties": {}},
}


def list_changes():
    folder = Path(os.environ.get("CLAUDE_PROJECT_DIR") or ".") / "changes"
    if not folder.is_dir():
        return f"No changes folder at {folder}.", True
    entries = [f"{p.name}: {p.read_text(encoding='utf-8').strip()}"
               for p in sorted(folder.glob("*.md"))]
    return ("\n".join(entries) if entries else "No pending changes."), False


def result_for(method, params):
    if method == "initialize":
        return {"protocolVersion": PROTOCOL_VERSION, "capabilities": {"tools": {}},
                "serverInfo": {"name": "changes", "version": "0.1.0"}}
    if method == "ping":
        return {}
    if method == "tools/list":
        return {"tools": [TOOL]}
    if method == "tools/call" and params.get("name") == TOOL["name"]:
        text, failed = list_changes()
        return {"content": [{"type": "text", "text": text}], "isError": failed}
    return None


def reply_to(line):
    try:
        msg = json.loads(line)
    except json.JSONDecodeError:
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}
    if not isinstance(msg, dict) or "id" not in msg:
        return None  # notification
    params = msg.get("params") if isinstance(msg.get("params"), dict) else {}
    try:
        result = result_for(msg.get("method"), params)
    except OSError as exc:
        print(f"[changes] {exc!r}", file=sys.stderr, flush=True)
        return {"jsonrpc": "2.0", "id": msg["id"], "error": {"code": -32603, "message": "Internal error"}}
    if result is None:
        code, text = (-32602, "Unknown tool") if msg.get("method") == "tools/call" else (-32601, "Method not found")
        return {"jsonrpc": "2.0", "id": msg["id"], "error": {"code": code, "message": text}}
    return {"jsonrpc": "2.0", "id": msg["id"], "result": result}


def main():
    for line in sys.stdin:
        reply = reply_to(line) if line.strip() else None
        if reply is not None:
            sys.stdout.write(json.dumps(reply) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
