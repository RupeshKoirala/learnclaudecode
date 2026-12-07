#!/usr/bin/env python3
"""Checks the marketplace you build in dist/ (or the folder you pass).

    python3 checklist.py            # checks ./dist
    python3 checklist.py some/dir

It reads files, runs your packaged hook once and your packaged MCP server
once, and prints one line per check. Exit code 0 means every check passed.
It complements `claude plugin validate`; it does not replace it.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

PLUGIN = "ship-kit"
RESERVED_MARKETPLACES = {"inline", "builtin", "skills-dir", "synced", "claude-plugins-official"}
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")
ROOT_VAR = "${CLAUDE_PLUGIN_ROOT}"
IGNORED_AGENT_FIELDS = ("permissionMode", "hooks", "mcpServers", "initialPrompt")
COMPONENT_NAMES = {"skills", "agents", "commands", "hooks", "scripts", "servers", ".mcp.json"}
RUN_TIMEOUT = 10


class Check(Exception):
    """Raised with a message that tells the reader what to fix."""


def need(condition, message):
    if not condition:
        raise Check(message)


def load_json(path):
    need(path.is_file(), f"{path} is missing")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise Check(f"{path} is not valid JSON: {exc}") from exc


def frontmatter(path):
    """Return the top-level `key: value` pairs between the leading --- lines."""
    need(path.is_file(), f"{path} is missing")
    lines = path.read_text(encoding="utf-8").splitlines()
    need(lines and lines[0].strip() == "---", f"{path} must start with a --- frontmatter line")
    try:
        end = lines.index("---", 1)
    except ValueError as exc:
        raise Check(f"{path} never closes its frontmatter with ---") from exc
    pairs = (line.split(":", 1) for line in lines[1:end] if ":" in line and not line.startswith(" "))
    return {key.strip(): value.strip() for key, value in pairs}


def expand(text, plugin_dir):
    return text.replace(ROOT_VAR, str(plugin_dir))


def check_marketplace(root):
    data = load_json(root / ".claude-plugin" / "marketplace.json")
    name = data.get("name", "")
    need(NAME_RE.match(name or ""), "marketplace name must be kebab-case")
    need(name not in RESERVED_MARKETPLACES and not name.startswith(("claude-", "anthropic-", "claudeai-")),
         f"marketplace name '{name}' is reserved or looks official; pick your own")
    need(isinstance(data.get("owner"), dict) and data["owner"].get("name"), "owner.name is required")
    entries = [e for e in data.get("plugins", []) if isinstance(e, dict) and e.get("name") == PLUGIN]
    need(len(entries) == 1, f"plugins must hold exactly one entry named '{PLUGIN}'")
    source = entries[0].get("source")
    need(isinstance(source, str) and source.startswith("./"), "the entry's source must be a relative path starting with ./")
    need(".." not in Path(source).parts, "the entry's source must not contain ..")
    plugin_dir = (root / source).resolve()
    need(plugin_dir.is_dir(), f"source points at {plugin_dir}, which does not exist")
    need("version" not in entries[0] or "version" not in load_json(plugin_dir / ".claude-plugin" / "plugin.json"),
         "set version in plugin.json or in the marketplace entry, not both")
    return plugin_dir


def check_manifest(plugin_dir):
    meta_dir = plugin_dir / ".claude-plugin"
    data = load_json(meta_dir / "plugin.json")
    need(data.get("name") == PLUGIN, f"plugin.json name must be '{PLUGIN}'")
    need(SEMVER_RE.match(str(data.get("version", ""))), "plugin.json needs a version such as 0.1.0")
    need(str(data.get("description", "")).strip(), "plugin.json needs a description")
    misplaced = sorted(p.name for p in meta_dir.iterdir() if p.name in COMPONENT_NAMES)
    need(not misplaced, f"components belong at the plugin root, not in .claude-plugin/; move out: {', '.join(misplaced)}")


def check_skill(plugin_dir):
    fields = frontmatter(plugin_dir / "skills" / "release-notes" / "SKILL.md")
    need(fields.get("description"), "the skill needs a description so Claude knows when to load it")


def check_agent(plugin_dir):
    fields = frontmatter(plugin_dir / "agents" / "release-checker.md")
    need(fields.get("name") == "release-checker" and fields.get("description"),
         "the agent needs name: release-checker and a description")
    used = [f for f in IGNORED_AGENT_FIELDS if f in fields]
    need(not used, f"plugin agents ignore these frontmatter fields, remove them: {', '.join(used)}")


def bash_handlers(plugin_dir):
    data = load_json(plugin_dir / "hooks" / "hooks.json")
    need(isinstance(data.get("hooks"), dict), 'hooks/hooks.json needs a top-level "hooks" object')
    groups = data["hooks"].get("PreToolUse", [])
    handlers = [h for g in groups if g.get("matcher") == "Bash" for h in g.get("hooks", [])]
    need(handlers, "hooks.json needs a PreToolUse group with matcher \"Bash\"")
    return handlers


def run(argv, stdin_text, **kwargs):
    try:
        return subprocess.run(argv, input=stdin_text, capture_output=True, text=True,
                              timeout=RUN_TIMEOUT, **kwargs)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise Check(f"could not run {argv}: {exc}") from exc


def check_hook(plugin_dir):
    handler = bash_handlers(plugin_dir)[0]
    need(handler.get("type") == "command", "the hook handler must have type \"command\"")
    text = json.dumps(handler)
    need(ROOT_VAR in text, f"the hook command must locate its script with {ROOT_VAR}")
    need(str(Path.home()) not in text, "the hook command must not contain your home folder")
    command = expand(handler.get("command", ""), plugin_dir)
    args = handler.get("args")
    argv = [command, *[expand(a, plugin_dir) for a in args]] if args is not None else command
    payload = {"hook_event_name": "PreToolUse", "tool_name": "Bash",
               "tool_input": {"command": "git tag v9.9.9"}}
    done = run(argv, json.dumps(payload), shell=args is None)
    need(done.returncode == 0, f"the hook exited {done.returncode}: {done.stderr.strip()}")
    try:
        decision = json.loads(done.stdout)["hookSpecificOutput"]["permissionDecision"]
    except (json.JSONDecodeError, KeyError, TypeError) as exc:
        raise Check(f"the hook did not print a PreToolUse decision for `git tag v9.9.9`: {done.stdout!r}") from exc
    need(decision == "deny", f"the hook answered '{decision}' to `git tag v9.9.9`, expected 'deny'")


def check_mcp(plugin_dir):
    data = load_json(plugin_dir / ".mcp.json")
    servers = data.get("mcpServers", data)
    need(isinstance(servers.get("changes"), dict), '.mcp.json needs a server named "changes"')
    entry = servers["changes"]
    need(ROOT_VAR in json.dumps(entry), f"the server must locate its script with {ROOT_VAR}")
    need(str(Path.home()) not in json.dumps(entry), "the server entry must not contain your home folder")
    argv = [entry.get("command", ""), *[expand(a, plugin_dir) for a in entry.get("args", [])]]
    requests = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize",
         "params": {"protocolVersion": "2025-11-25", "capabilities": {},
                    "clientInfo": {"name": "checklist", "version": "0"}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
    ]
    done = run(argv, "".join(json.dumps(r) + "\n" for r in requests))
    try:
        replies = [json.loads(line) for line in done.stdout.splitlines()]
        tools = [t["name"] for t in replies[1]["result"]["tools"]]
    except (json.JSONDecodeError, KeyError, IndexError, TypeError) as exc:
        raise Check(f"the packaged server did not answer initialize and tools/list: {done.stdout!r} {done.stderr!r}") from exc
    need("list_changes" in tools, "the packaged server does not offer list_changes")


PLUGIN_CHECKS = [
    ("plugin.json is complete and components sit at the plugin root", check_manifest),
    ("skill is at skills/release-notes/SKILL.md", check_skill),
    ("agent is at agents/release-checker.md", check_agent),
    ("hook is wired with ${CLAUDE_PLUGIN_ROOT} and denies a tag", check_hook),
    ("MCP server starts from .mcp.json and lists its tool", check_mcp),
]


def main(argv):
    root = Path(argv[1] if len(argv) > 1 else "dist").resolve()
    print(f"Checking {root}")
    failures = 0
    try:
        plugin_dir = check_marketplace(root)
        print("PASS  marketplace.json lists ship-kit with a relative source")
    except Check as exc:
        failures += 1
        print(f"FAIL  marketplace.json lists ship-kit with a relative source\n      {exc}")
        plugin_dir = root / "plugins" / PLUGIN   # where the missions put it
        if not plugin_dir.is_dir():
            print(f"      (no {plugin_dir} either, so the remaining checks did not run)")
            return 1
    for label, check in PLUGIN_CHECKS:
        try:
            check(plugin_dir)
            print(f"PASS  {label}")
        except Check as exc:
            failures += 1
            print(f"FAIL  {label}\n      {exc}")
    print("All checks passed." if not failures else f"{failures} check(s) failed.")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
