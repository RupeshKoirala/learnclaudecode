#!/usr/bin/env python3
"""PreToolUse hook for the Bash tool: refuse to create git tags directly.

Reads the hook input from stdin. For a command that creates or moves a tag it
prints a deny decision; for anything else it prints nothing. Always exits 0.
"""
import json
import re
import sys

# `git tag` followed by a name or a creating flag. Plain `git tag`, `-l` and
# `--list` only read, so they pass.
CREATES_TAG = re.compile(r"\bgit\s+tag\s+(?!-l\b|--list\b)\S")
REASON = ("ship-kit: do not tag by hand. Run the release-checker agent and the "
          "release-notes skill first, then ask the user to create the tag.")


def main():
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        return  # not ours to judge; let the call through
    command = (payload.get("tool_input") or {}).get("command")
    if payload.get("tool_name") != "Bash" or not isinstance(command, str):
        return
    if CREATES_TAG.search(command):
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": REASON,
        }}))


if __name__ == "__main__":
    main()
