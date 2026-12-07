---
title: MCP
module: Extend
order: 14
summary: Connect Claude Code to outside systems through Model Context Protocol servers, choose the right transport and scope, control what each tool may do, and understand the messages on the wire.
time: 50 min
level: Intermediate
docs: https://code.claude.com/docs/en/mcp, https://code.claude.com/docs/en/managed-mcp, https://code.claude.com/docs/en/permissions, https://modelcontextprotocol.io/specification/2026-07-28
---

## The mental picture

Out of the box, Claude Code can read files, edit them and run shell commands. Your issue tracker, database and monitoring system are out of reach unless a command-line tool exists for them.

The Model Context Protocol, MCP, is a standard socket for that gap. An MCP server is a small adapter that sits in front of one system and describes what it offers in a fixed format. Claude Code is an MCP client: it connects, asks "what tools do you have?", and shows those tools to Claude next to the built-in ones.

```text
Claude  <->  Claude Code (client)  <->  MCP server  <->  the real system
             asks: tools/list           answers with names, descriptions, schemas
             sends: tools/call          runs the action, returns text
```

Only the server knows how to talk to the real system. Claude sees a tool name, a description and a schema for the arguments.

## What it is

**What a server can offer.** Three kinds of thing:

- **Tools**: actions Claude can call, such as "search issues" or "run this query". Each has a name, a description and a JSON Schema for its input.
- **Resources**: data you can pull into a prompt by reference, typed as `@server:protocol://path`.
- **Prompts**: ready-made prompts that show up as commands of the form `/server:prompt`.

Most servers offer only tools.

**Transports.** How client and server exchange messages:

| Transport | The server is | Use for |
| --- | --- | --- |
| `stdio` | A local program Claude Code starts and talks to over stdin and stdout | Local tools, scripts, anything needing your machine |
| `http` | A remote URL | Hosted services. The recommended way to connect to a remote server |
| `sse` | A remote URL, older streaming style | Legacy servers only; it is deprecated |

**Adding a server.** The general form is `claude mcp add [options] <name> <command or URL>`. For a local program, everything after `--` is the server's own command line:

```bash
claude mcp add --transport http tracker https://mcp.example.com/mcp
```

```bash
claude mcp add --env API_KEY=YOUR_API_KEY --transport stdio files -- npx -y some-mcp-server
```

`--env` takes several `KEY=value` pairs, so a server name placed right after it is read as another pair and rejected. Put another option, here `--transport stdio`, between them.

**Scopes.** Where the entry is stored, and who gets it:

| Scope | Stored in | Who has it |
| --- | --- | --- |
| `local` (default) | `~/.claude.json`, under this project's path | You, in this project |
| `project` | `.mcp.json` at the project root | Everyone who clones the repository |
| `user` | `~/.claude.json` | You, in every project |

A `.mcp.json` file can be committed. To keep secrets out of it, it expands `${VAR}` and `${VAR:-default}` in `command`, `args`, `env`, `url` and `headers`.

**Using it.** Inside a session, `/mcp` lists servers with their status and handles sign-in for remote servers that use OAuth. A tool's full name is `mcp__<server>__<tool>`. You will see that name in permission prompts, and it is what you write in permission rules and hook matchers.

## When to use it

| Situation | Reach for |
| --- | --- |
| A good command-line tool already exists (`gh`, `aws`, `psql`) | Let Claude run it with Bash. No server to install, run or trust |
| The system has an API but no CLI, or needs sign-in handled for you | An MCP server |
| You want typed inputs and a narrow set of allowed actions | An MCP server, with permission rules per tool |
| You want to teach Claude a procedure | A skill. A skill can use MCP tools, but it is instructions, not a connection |
| You want the same connection for a whole team | A project-scoped server in `.mcp.json`, or a plugin |

Add servers for systems you actually use in the project. Each one is another program you are trusting.

## Worked example

You will write a local stdio server with one tool, test it without Claude Code, register it and call it. The tool answers something Claude cannot know alone: the current time somewhere.

Save this as `clock_server.py`. It is the whole server, standard library only.

```python
#!/usr/bin/env python3
"""clock: a minimal MCP stdio server with one tool."""
import json
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

TOOL = {
    "name": "now",
    "description": "Current date and time in an IANA time zone such as Asia/Kathmandu.",
    "inputSchema": {
        "type": "object",
        "properties": {"tz": {"type": "string", "description": "IANA zone name"}},
        "required": ["tz"],
    },
}


def now(args):
    try:
        return datetime.now(ZoneInfo(args["tz"])).strftime("%Y-%m-%d %H:%M %Z"), False
    except Exception as exc:
        return f"Could not use that time zone: {exc}", True


def answer(method, params):
    if method == "initialize":
        return {"protocolVersion": "2025-11-25", "capabilities": {"tools": {}},
                "serverInfo": {"name": "clock", "version": "0.1.0"}}
    if method == "tools/list":
        return {"tools": [TOOL]}
    if method == "tools/call" and params.get("name") == "now":
        text, failed = now(params.get("arguments") or {})
        return {"content": [{"type": "text", "text": text}], "isError": failed}
    return None


for line in sys.stdin:
    msg = json.loads(line)
    if "id" not in msg:
        continue  # a notification: no reply
    result = answer(msg.get("method"), msg.get("params") or {})
    reply = {"jsonrpc": "2.0", "id": msg["id"]}
    if result is None:
        reply["error"] = {"code": -32601, "message": "Method not found"}
    else:
        reply["result"] = result
    print(json.dumps(reply), flush=True)
```

Before involving Claude Code, be the client yourself. Send the three messages a client sends at startup, then a tool call:

```bash
printf '%s\n' '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"hand","version":"0"}}}' '{"jsonrpc":"2.0","method":"notifications/initialized"}' '{"jsonrpc":"2.0","id":2,"method":"tools/list"}' '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"now","arguments":{"tz":"Asia/Kathmandu"}}}' | python3 clock_server.py
```

Three lines come back, one per request that had an `id`. The last one is the tool result:

```json
{"jsonrpc": "2.0", "id": 3, "result": {"content": [{"type": "text", "text": "2026-12-07 08:57 +0545"}], "isError": false}}
```

Change the zone to `Mars/Olympus` and the reply is still a normal result, with `"isError": true` and a sentence explaining the problem. Claude reads that text and tries again with better arguments.

Now register it. Use the full path to the file so the server starts from any folder.

```bash
claude mcp add clock -- python3 /full/path/to/clock_server.py
```

Check that Claude Code can start it and connect:

```bash
claude mcp get clock
```

Start a session, run `/mcp` to see `clock` listed as connected, and ask "What time is it in Kathmandu?". Claude asks permission to use `mcp__clock__now`, calls it, and answers with the time the server returned. Remove the server when you are done:

```bash
claude mcp remove clock
```

The [MCP Bookshelf](../projects/mcp-bookshelf.html) project builds a fuller server step by step, with tests for every message.

## Going deeper

### Which definition wins

When one server name is defined in several places, Claude Code uses one whole entry and merges nothing. From strongest to weakest: local scope, project scope, user scope, a plugin's server, then connectors from your claude.ai account. Servers set by an administrator in managed settings sit above all of these.

Project-scoped servers are not trusted automatically. In an interactive session Claude Code asks you to approve each server from `.mcp.json` once, and `claude mcp list` shows unapproved ones as pending. `claude mcp reset-project-choices` clears those answers. Non-interactive runs (`claude -p`) load them without asking, so read `.mcp.json` in a repository you did not write.

### Variable expansion edge cases

- An unset variable with no default produces a warning and the literal `${VAR}` text is kept, so the server usually fails in a confusing way.
- An empty string counts as set, so `${VAR:-fallback}` does not fall back for it.
- Claude Code sets `CLAUDE_PROJECT_DIR` in the environment of every stdio server it starts. The variable exists in the server's environment, not in Claude Code's own, so inside `.mcp.json` write `${CLAUDE_PROJECT_DIR:-.}`.

### Permission rules for MCP tools

| Rule | Matches |
| --- | --- |
| `mcp__github` | Every tool of the `github` server |
| `mcp__github__*` | The same |
| `mcp__github__get_issue` | That one tool |
| `mcp__plugin_my-plugin_db__query` | A tool of the `db` server that comes from the plugin `my-plugin` |

Rules for MCP tools take no parentheses. A rule such as `mcp__github__get_issue(repo:foo)` in a settings file is skipped when the file loads and reported as invalid, so it allows nothing. In allow rules a wildcard is only accepted after a literal server name; `deny` and `ask` rules also accept `mcp__*` for "every MCP tool". Characters such as `.` and spaces in a server name become `_` in tool names.

A common setup allows a server's read-only tools by name and puts writing tools under `ask`. Allowing the whole server allows whatever it adds tomorrow.

### Output size and context cost

A tool result lands in the conversation. Claude Code warns when one passes 10,000 tokens; the default ceiling is 25,000, set by `MAX_MCP_OUTPUT_TOKENS`. A result over the limit is saved to a file and Claude gets a reference to it.

Tool definitions cost context too, before any call. Tool search, on by default, limits that: full definitions of MCP tools are held back and loaded when a search finds them relevant. A server entry can set `"alwaysLoad": true` to keep its tools loaded up front, and `ENABLE_TOOL_SEARCH` changes the behaviour globally.

### Timeouts and shutdown

`MCP_TIMEOUT` sets how long a server may take to start. `MCP_TOOL_TIMEOUT` limits one tool call, and a server entry can carry its own `timeout` in milliseconds. At session end a stdio server gets an interrupt signal, then a terminate signal, then is killed, all within about half a second. Save state per request, not at exit.

### The protocol changed in 2026

The wire format is JSON-RPC 2.0. For stdio, each message is one line of JSON, the server's stdout carries nothing else, and logs go to stderr.

Up to protocol revision `2025-11-25`, a session opens with a handshake: the client sends `initialize`, the server replies with its version and capabilities, and the client sends a `notifications/initialized` notification. The example server above speaks this form.

Revision `2026-07-28` removes that handshake. Every request carries the protocol version and the client's capabilities in `params._meta`, servers must implement a `server/discover` method, and results carry a `resultType`. A client that knows both forms probes a stdio server with `server/discover` first and falls back to `initialize` when the reply is any error that is not a modern one, such as "method not found", or when nothing arrives in time. So a handshake-only server keeps working.

Two kinds of failure exist at every revision. A protocol error, such as calling a tool that does not exist, is a JSON-RPC `error`. A tool that ran and failed returns a normal result with `isError: true`.

### Managed environments

Administrators have three levers. A `managed-mcp.json` file in the system configuration folder fixes the complete set of servers. `allowedMcpServers` and `deniedMcpServers` in managed settings filter what users may add, by URL, by command or by name, and a denylist entry always wins. `allowManagedMcpServersOnly` restricts users to the managed allowlist. Matching by server name is a convenience and not a security control, because users choose names.

### Claude Code as a server

`claude mcp serve` does the reverse: it exposes Claude Code's own tools over stdio to another MCP client, which is then responsible for asking the user before running them.

### Trust

A stdio server runs with your permissions, and a remote server sees whatever Claude sends it. Tool results are a path for prompt injection: text from the web or from tickets is text someone else wrote. Install servers only from sources you would install software from.

## Common mistakes

- **Forgetting `--` before a stdio command.** Without it, the server's own flags are read as flags for `claude mcp add`.
- **Printing to stdout in a stdio server.** Any line that is not a protocol message breaks the connection. Log to stderr.
- **Adding in local scope and expecting teammates to have it.** Local is the default and it is private. Use `--scope project` or edit `.mcp.json`.
- **Putting secrets in `.mcp.json`.** Reference them as `${VAR}` and set the variable outside the repository.
- **Allowing `mcp__server` when you meant one tool.** The bare server name allows everything the server offers.
- **A relative path to the server script.** It breaks when Claude Code starts in another folder. Use a full path or `${CLAUDE_PROJECT_DIR:-.}`.

## Self-check

```quiz
[
  {
    "q": "You run `claude mcp add tracker -- node server.js` with no scope flag. Who gets the server?",
    "options": ["Everyone who clones the repository", "You, in every project", "You, in this project only", "Nobody until you approve it in `/mcp`"],
    "answer": 2,
    "why": "The default scope is `local`: stored in your own configuration under this project's path. Use `--scope project` to share it through `.mcp.json`."
  },
  {
    "q": "Which permission rule allows only the `get_issue` tool of the `github` server?",
    "options": ["`mcp__github`", "`mcp__github__get_issue`", "`mcp__github(get_issue)`", "`github:get_issue`"],
    "answer": 1,
    "why": "A tool's full name is `mcp__<server>__<tool>`. The bare server name allows every tool, and MCP rules take no parentheses."
  },
  {
    "q": "A stdio server writes a debug line with `print()` while handling a request. What is the likely result?",
    "options": ["Nothing, stdout is ignored", "The line appears in the Claude Code transcript", "The connection breaks, because stdout must carry only protocol messages", "Claude treats the line as the tool result"],
    "answer": 2,
    "why": "On the stdio transport every stdout line must be one JSON-RPC message. Diagnostics belong on stderr."
  },
  {
    "q": "The same server name is defined in `.mcp.json` and in your local scope with different commands. What does Claude Code use?",
    "options": ["A merge of both entries", "The local entry, whole", "The project entry, whole", "Neither, and it reports a conflict"],
    "answer": 1,
    "why": "Local scope outranks project scope, and one entry is used whole. Fields are not merged across scopes."
  },
  {
    "q": "A tool is called with an argument it cannot use. How should the server report that?",
    "options": ["A JSON-RPC error with code -32601", "No reply at all", "A normal result with `isError` set to true and an explanation as text", "By exiting with code 2"],
    "answer": 2,
    "why": "Tool failures are normal results with `isError: true`, so Claude can read the explanation and correct the call. JSON-RPC errors are for protocol problems such as an unknown tool or method."
  },
  {
    "q": "Why does a server that only implements the `initialize` handshake still work with a client that prefers the 2026-07-28 revision?",
    "options": ["The handshake is still required in that revision", "The client probes with `server/discover` and falls back to `initialize` when that fails", "Claude Code rewrites the server's replies", "It does not work"],
    "answer": 1,
    "why": "A client that supports both forms probes a stdio server first and falls back to the handshake on a method-not-found error or a timeout."
  }
]
```

## What was verified

- Checked on 2026-12-06 against `code.claude.com/docs/en/mcp` (transports, commands, scopes, precedence, variable expansion, tool naming, output limits, tool search, timeouts), `/en/managed-mcp`, and `/en/permissions` for MCP rule syntax. The protocol section was checked against `modelcontextprotocol.io/specification`, revisions `2025-11-25` and `2026-07-28` (lifecycle, versioning, stdio transport, `server/discover`, tools).
- Run locally: `clock_server.py` was created and driven by piping JSON lines into it with Python 3. The replies quoted here, including the `isError` result for an unknown zone and the `-32601` error for `server/discover`, are from that run. `claude mcp --help` and `claude mcp add --help` on Claude Code 2.1.332 confirmed the subcommands and the `--scope`, `--transport` and `--env` options.
- Not run: `claude mcp add`, `claude mcp get` and `claude mcp remove` were not executed, because they change configuration, and no live session called the tool. The permission prompt, `/mcp` output and the protocol revision Claude Code negotiates with this server are described from the documentation, not observed.
