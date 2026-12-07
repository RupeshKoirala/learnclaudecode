#!/usr/bin/env python3
"""bookshelf: a small MCP server over stdio, standard library only.

The transport rule is short: one JSON-RPC message per line on stdin, one per
line on stdout, and nothing else on stdout. Logs go to stderr.

This file is a skeleton. The data helpers work; every protocol piece is a
TODO that the missions on the project page walk you through.
"""
import json
import os
import sys
from pathlib import Path

SERVER_INFO = {"name": "bookshelf", "version": "0.1.0"}
LEGACY_VERSIONS = ("2025-11-25",)   # handshake era: the client sends initialize first
MODERN_VERSIONS = ("2026-07-28",)   # stateless era: the version rides on every request
STATUSES = ("unread", "reading", "finished")

# Keys a modern client puts in params._meta, and one the server puts in result._meta.
META_VERSION = "io.modelcontextprotocol/protocolVersion"
META_CLIENT_CAPS = "io.modelcontextprotocol/clientCapabilities"
META_SERVER_INFO = "io.modelcontextprotocol/serverInfo"

# The tests point BOOKSHELF_DB at a temporary copy so they never touch your data.
DB_PATH = Path(os.environ.get("BOOKSHELF_DB") or Path(__file__).parent / "data" / "books.json")

# Mission 3: describe search_books here. Mission 4: add set_status.
TOOLS = []


def log(text):
    """Write a diagnostic line where it cannot corrupt the protocol stream."""
    print(f"[bookshelf] {text}", file=sys.stderr, flush=True)


def load_books():
    return json.loads(DB_PATH.read_text(encoding="utf-8"))


def save_books(books):
    """Write the whole list back through a temp file so a crash cannot truncate it."""
    tmp = DB_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(books, indent=2) + "\n", encoding="utf-8")
    tmp.replace(DB_PATH)


def describe(book):
    return (f"{book['id']} | {book['title']} by {book['author']} ({book['year']}) "
            f"[{book['status']}] tags: {', '.join(book['tags'])}")


def search_books(args):
    """Mission 3. Return the matching books as text, one describe() line each.

    - args["query"]: required, non-empty string. Split it into words; a book
      matches when every word appears (ignoring case) in its title, author or tags.
    - args["status"]: optional; when given, keep only books with that status.
    - No match is not a failure: return a sentence saying nothing matched.
    - Bad arguments are a tool failure: the caller must get isError true.
    """
    raise NotImplementedError("TODO mission 3")


def set_status(args):
    """Mission 4. Change one book's status and save the file.

    - args["book_id"] must exist, args["status"] must be one of STATUSES;
      otherwise it is a tool failure and the file must not change.
    - Build a new list rather than editing the loaded one, then save_books().
    - Return the describe() line of the updated book.
    """
    raise NotImplementedError("TODO mission 4")


def handle_line(line):
    """Turn one line of input into the response dict, or None when no reply is due.

    Mission 1: parse, answer ping, error codes -32700 / -32600 / -32601,
               stay silent for notifications (messages without an id).
    Mission 2: initialize.
    Mission 3: tools/list and tools/call.
    Mission 6: server/discover and per-request _meta.
    """
    raise NotImplementedError("TODO mission 1")


def main():
    # TODO mission 1: read sys.stdin line by line until it closes, skip blank
    # lines, pass each to handle_line(), and write every non-None reply as one
    # line of JSON followed by a flush.
    log("not implemented yet: see mission 1")


if __name__ == "__main__":
    main()
