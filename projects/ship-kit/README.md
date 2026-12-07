# ship-kit

Starter for the "Ship Kit" capstone. You are given four working pieces and
turn them into one installable plugin with its own local marketplace. The
missions are on the course site under Projects.

## Layout

```text
pieces/skill/SKILL.md              a release-notes skill
pieces/agent/release-checker.md    a read-only subagent
pieces/hook/no_direct_tag.py       a PreToolUse hook script
pieces/server/changes_server.py    a complete MCP stdio server (one tool)
demo-project/                      a tiny project to try the plugin in
checklist.py                       checks the marketplace you build in dist/
tests/test_pieces.py               proves the pieces work before packaging
```

## What you build

```text
dist/
  .claude-plugin/marketplace.json
  plugins/ship-kit/
    .claude-plugin/plugin.json
    skills/release-notes/SKILL.md
    agents/release-checker.md
    hooks/hooks.json
    scripts/no_direct_tag.py
    servers/changes_server.py
    .mcp.json
```

## Commands

The pieces pass their tests from the start:

```bash
python3 -m unittest -v
```

The checklist fails until `dist/` is complete:

```bash
python3 checklist.py
```

Requires Python 3.8 or later. No packages to install.
