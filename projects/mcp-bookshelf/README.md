# mcp-bookshelf

Starter for the "MCP Bookshelf" project. You write a Model Context Protocol
server by hand, in one Python file, with no packages. The missions are on the
course site under Projects.

## Layout

```text
server.py            skeleton: data helpers done, protocol left as TODOs
data/books.json      twelve invented books (the server's "database")
tests/test_server.py unittest suite that talks to server.py over a pipe
```

You create two more files during the missions: `.mcp.json` and
`.claude/settings.json`.

## Run the tests

```bash
python3 -m unittest -v
```

One mission at a time:

```bash
python3 -m unittest -v tests.test_server.Mission1Framing
```

Everything fails at the start. Each mission turns one test class green:
`Mission1Framing`, `Mission2Handshake`, `Mission3SearchTool`,
`Mission4SetStatus`, `Mission5Wiring`, `Mission6ModernEra`.

## Talk to the server by hand

```bash
echo '{"jsonrpc":"2.0","id":1,"method":"ping"}' | python3 server.py
```

The tests copy `data/books.json` to a temporary folder and set `BOOKSHELF_DB`,
so they never change your copy. Requires Python 3.8 or later.
