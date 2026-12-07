---
title: MCP Bookshelf
order: 3
summary: Write a Model Context Protocol server by hand in one standard-library Python file, register it with Claude Code, scope its permissions, add a writing tool and teach it the newer stateless protocol revision.
time: 75 min
level: Intermediate
lessons: 06-permissions-settings, 14-mcp
---

## What you will build

Most people meet MCP through an SDK that hides the protocol. Here you write the protocol yourself, about 150 lines of Python with no packages, so that nothing about a server is a mystery afterwards.

The server is called `bookshelf`. Its "database" is `data/books.json`, twelve invented books with an id, title, author, tags and a reading status. It offers two tools:

- `search_books` finds books by words in the title, author or tags, optionally filtered by status.
- `set_status` changes one book's status and writes the file.

A stdio MCP server is a program that Claude Code starts as a child process. The two sides exchange JSON-RPC messages, one per line: requests arrive on the server's stdin and replies leave on its stdout.

```text
Claude Code  --stdin-->   {"jsonrpc":"2.0","id":1,"method":"tools/list"}
Claude Code  <--stdout--  {"jsonrpc":"2.0","id":1,"result":{"tools":[...]}}
             (stderr is yours: logs go there)
```

The starter has a skeleton `server.py` whose data helpers work and whose protocol parts are TODOs, and 32 tests that start your server as a subprocess and talk to it over that same pipe. All 32 fail at the start. Each mission turns one test class green.

You need Python 3.8 or later. Claude Code is needed for mission 5 only. Read [MCP](../lessons/14-mcp.html) first.

## Setup

Get the starter:

```bash
git clone https://github.com/RupeshKoirala/learnclaudecode.git
```

```bash
cd learnclaudecode/projects/mcp-bookshelf
```

Run the tests once. On Windows, use `python` or `py` if `python3` is not found.

```bash
python3 -m unittest
```

The last lines should read:

```text
Ran 32 tests in 0.550s

FAILED (failures=32)
```

Open `server.py` and read it top to bottom before you start. Note three things: `DB_PATH` can be overridden with the `BOOKSHELF_DB` environment variable (the tests use that to work on a temporary copy), `log()` writes to stderr, and `save_books()` writes through a temporary file.

## Missions

### 1. Read lines, answer lines

**Goal:** a loop that speaks JSON-RPC 2.0 over stdin and stdout.

1. In `main()`, loop over `sys.stdin`. Skip blank lines. Pass each line to `handle_line()`. If it returns a dict, write `json.dumps(reply)` plus a newline to stdout and flush.
2. In `handle_line()`, parse the line. A request looks like this:

```json
{"jsonrpc": "2.0", "id": 1, "method": "ping"}
```

3. Answer `ping` with an empty result, echoing the `id` unchanged. Ids can be numbers or strings.

```json
{"jsonrpc": "2.0", "id": 1, "result": {}}
```

4. A message without an `id` is a notification. Never answer one, not even with an error.
5. Return errors in the JSON-RPC shape, with these codes: `-32700` when the line is not JSON (use `null` as the id), `-32600` when it is JSON but not a request object, `-32601` for a method you do not implement.

```json
{"jsonrpc": "2.0", "id": 4, "error": {"code": -32601, "message": "Method not found: books/teleport"}}
```

6. When stdin closes, the loop ends and the process exits with code 0. That is how a stdio server shuts down.

Try it by hand:

```bash
echo '{"jsonrpc":"2.0","id":1,"method":"ping"}' | python3 server.py
```

**Checkpoint:**

```bash
python3 -m unittest -v tests.test_server.Mission1Framing
```

Seven tests pass.

> **Warning:** A stray `print()` on stdout breaks the session, because the client tries to parse it as a message. Use `log()`. Flush after every reply, or the client waits forever for a line that is sitting in a buffer.

### 2. The handshake

**Goal:** answer `initialize`, the first request of the handshake era of the protocol.

1. The client sends its newest protocol version, its capabilities and its name:

```json
{"jsonrpc": "2.0", "id": 1, "method": "initialize",
 "params": {"protocolVersion": "2025-11-25", "capabilities": {},
            "clientInfo": {"name": "some-client", "version": "1.0"}}}
```

2. Reply with the version you will speak, what you can do, and who you are. If you support the version the client asked for, echo it. If not, answer with the newest one you do support, here `LEGACY_VERSIONS[0]`.

```json
{"protocolVersion": "2025-11-25",
 "capabilities": {"tools": {}},
 "serverInfo": {"name": "bookshelf", "version": "0.1.0"}}
```

3. The client then sends the notification `notifications/initialized`. Mission 1 already makes you ignore it.

**Checkpoint:**

```bash
python3 -m unittest -v tests.test_server.Mission2Handshake
```

### 3. One tool: search_books

**Goal:** list a tool and run it.

1. Add a tool description to `TOOLS`. Claude reads the `description` to decide when to call the tool and the `inputSchema` to build the arguments, so write both for a reader who cannot see your code.

```json
{
  "name": "search_books",
  "description": "Search the bookshelf by words in the title, author or tags. Optionally keep only books with one reading status.",
  "inputSchema": {
    "type": "object",
    "properties": {
      "query": {"type": "string", "description": "Words to look for"},
      "status": {"type": "string", "enum": ["unread", "reading", "finished"]}
    },
    "required": ["query"]
  }
}
```

2. Answer `tools/list` with `{"tools": TOOLS}`.
3. Implement `search_books(args)` as its docstring describes.
4. Answer `tools/call`. The params carry `name` and `arguments`. Wrap the function's text in a result:

```json
{"content": [{"type": "text", "text": "b11 | Bread, Mostly by Anselm Trevithick (2009) [unread] tags: cooking"}],
 "isError": false}
```

5. Keep two kinds of failure apart. A call to a tool that does not exist is a protocol error: reply with a JSON-RPC error, code `-32602`. A tool that ran and could not do its job, for example because `query` is missing, is a normal result with `"isError": true` and the explanation as text. Claude reads that text and corrects its next call. A no-match search is not a failure at all.

**Checkpoint:**

```bash
python3 -m unittest -v tests.test_server.Mission3SearchTool
```

Eight tests pass. Then run a whole conversation by hand:

```bash
printf '%s\n' '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"hand","version":"0"}}}' '{"jsonrpc":"2.0","method":"notifications/initialized"}' '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"search_books","arguments":{"query":"sea"}}}' | python3 server.py
```

You get exactly two lines back, for ids 1 and 2. The second lists books `b01` and `b08`.

### 4. A second tool that writes

**Goal:** add `set_status`, and feel the difference between a tool that reads and one that changes something.

1. Add its description to `TOOLS`. Both `book_id` and `status` are required, and `status` has the same `enum` as before. Say in the description that it writes the data file.
2. Implement `set_status(args)`. Validate before you touch anything: an unknown id or a status outside `STATUSES` is a tool failure and the file must stay byte-for-byte the same.
3. Build a new list with the one changed book and pass it to `save_books()`. Do not edit the loaded list in place.
4. Route the tool name to the right function in your `tools/call` handler.

**Checkpoint:**

```bash
python3 -m unittest -v tests.test_server.Mission4SetStatus
```

### 5. Register it with Claude Code and scope permissions

**Goal:** Claude Code starts your server, and may search freely but must ask before writing.

1. Create `.mcp.json` in the project folder. This is project scope: the file can be committed and shared.

```json
{
  "mcpServers": {
    "bookshelf": {
      "command": "python3",
      "args": ["${CLAUDE_PROJECT_DIR:-.}/server.py"]
    }
  }
}
```

`${CLAUDE_PROJECT_DIR:-.}` expands to the project folder, or to `.` when the variable is not set, so the file contains nobody's home folder.

2. Create `.claude/settings.json` with permission rules. An MCP tool's full name is `mcp__<server>__<tool>`.

```json
{
  "permissions": {
    "allow": ["mcp__bookshelf__search_books"],
    "ask": ["mcp__bookshelf__set_status"]
  }
}
```

Do not allow `mcp__bookshelf` or `mcp__bookshelf__*`. Both mean "every tool of this server", the writing one included.

3. Run the offline check for both files:

```bash
python3 -m unittest -v tests.test_server.Mission5Wiring
```

4. Start Claude Code in the project folder. Because the server comes from a project file, an interactive session asks you to approve it the first time.

```bash
claude
```

5. Run `/mcp`. The server should be listed as connected, with two tools.
6. Ask: "Which engineering books have I not read yet?" Claude calls `search_books` without a prompt.
7. Ask: "Mark Seventeen Bridges as reading." Claude finds the id, then you get a permission prompt for `set_status`. Approve it and check `data/books.json`.

**Checkpoint:** the two `Mission5Wiring` tests pass, `/mcp` shows `bookshelf` connected, the search ran without a prompt and the status change asked first.

> **Tip:** A similar registration from the command line is `claude mcp add --scope project bookshelf -- python3 server.py`. Everything after `--` is the server's own command. It stores the relative path `server.py`, which only works when Claude Code starts in this folder, so the `${CLAUDE_PROJECT_DIR:-.}` form above is safer. Without `--scope project` the server is stored for you alone, in local scope.

> **Note:** If the server fails to connect, run it by hand with the `printf` line from mission 3. A traceback on stderr or a non-JSON line on stdout explains nearly every failure.

### 6. Speak the stateless revision too

**Goal:** make the server dual-era, so it also works with clients that use protocol revision `2026-07-28`.

That revision removes the `initialize` handshake. Every request carries the protocol version and the client's capabilities in `params._meta`, and a client can ask `server/discover` what the server supports.

1. In your dispatch code, look for the version key in `params._meta`. If it is absent, the request is from the handshake era: keep doing what you do now.

```json
{"jsonrpc": "2.0", "id": 1, "method": "tools/list",
 "params": {"_meta": {
   "io.modelcontextprotocol/protocolVersion": "2026-07-28",
   "io.modelcontextprotocol/clientCapabilities": {}}}}
```

2. If the version is present but not in `MODERN_VERSIONS`, reply with error `-32022` and tell the client what you do support:

```json
{"code": -32022, "message": "Unsupported protocol version",
 "data": {"supported": ["2026-07-28"], "requested": "1900-01-01"}}
```

3. If the version is fine but the client capabilities key is missing, reply with `-32602`.
4. Implement `server/discover`:

```json
{"resultType": "complete",
 "supportedVersions": ["2026-07-28"],
 "capabilities": {"tools": {}},
 "ttlMs": 3600000,
 "cacheScope": "public",
 "_meta": {"io.modelcontextprotocol/serverInfo": {"name": "bookshelf", "version": "0.1.0"}}}
```

5. For modern requests, add `"resultType": "complete"` to every result and the server info under `_meta`. A modern `tools/list` result also needs `ttlMs`, how long the client may cache the list in milliseconds, and `cacheScope`, `public` or `private`.
6. Decide the era per request, not per process. The same running server must answer a modern request and a handshake-era request correctly, in any order.

**Checkpoint:**

```bash
python3 -m unittest
```

The summary reads `Ran 32 tests` and `OK`.

> **Note:** A client that knows both eras probes a stdio server by sending `server/discover` first. If the server answers with "method not found" or does not answer in time, the client falls back to `initialize`. That is why the server you had after mission 4 was already usable: its `-32601` reply is the fallback signal.

## Stretch goals

- Add an `add_book` tool. Decide which fields are required and how ids are assigned, and add tests for it.
- Give `search_books` a `limit` argument and say in the result text when more matches exist.
- Return a long result on purpose and watch Claude Code's output limits: it warns at 10,000 tokens and the default ceiling is 25,000.
- Register the server in user scope with `claude mcp add --scope user` and compare where each scope is stored.
- Swap the JSON file for `sqlite3` from the standard library without changing a single test.

## What was verified

- Checked on 2026-12-06 against the MCP specification at `modelcontextprotocol.io/specification`, revisions `2025-11-25` (lifecycle, stdio transport, tools) and `2026-07-28` (versioning, stdio backward compatibility, `server/discover`, caching, tools), and against `code.claude.com/docs/en/mcp` and `code.claude.com/docs/en/permissions` for `.mcp.json`, scopes, variable expansion, tool naming and MCP permission rules.
- Run locally with Python 3: the starter fails all 32 tests. With a reference solution kept outside the repository, all 32 pass, and the hand-typed `ping`, `initialize`, `tools/call` and `server/discover` lines return the replies shown on this page. `claude mcp add --help` on Claude Code 2.1.332 confirmed the `--scope` and `--transport` options.
- Not run: mission 5 steps 4 to 7. The server was driven over a pipe by the tests, not by a live Claude Code session, and `claude mcp add` was not executed. Which protocol revision Claude Code 2.1.332 actually negotiates with this server was not observed.
