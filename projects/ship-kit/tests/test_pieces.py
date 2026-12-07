"""The loose pieces work before you package them. These pass from the start.

    python3 -m unittest -v
"""
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOOK = ROOT / "pieces" / "hook" / "no_direct_tag.py"
SERVER = ROOT / "pieces" / "server" / "changes_server.py"


def run(script, stdin_text, **env):
    return subprocess.run([sys.executable, str(script)], input=stdin_text, capture_output=True,
                          text=True, timeout=10, env={**os.environ, **env})


class HookPiece(unittest.TestCase):
    def decide(self, command, tool="Bash"):
        done = run(HOOK, json.dumps({"tool_name": tool, "tool_input": {"command": command}}))
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout)["hookSpecificOutput"]["permissionDecision"] if done.stdout.strip() else None

    def test_denies_creating_a_tag(self):
        for command in ("git tag v1.2.0", "git tag -a v1.2.0 -m release", "make build && git tag -f latest"):
            self.assertEqual(self.decide(command), "deny", command)

    def test_stays_silent_for_reading_tags_and_other_commands(self):
        for command in ("git tag", "git tag -l", "git tag --list 'v1.*'", "git status", "echo git tagging"):
            self.assertIsNone(self.decide(command), command)

    def test_ignores_other_tools_and_garbage(self):
        self.assertIsNone(self.decide("git tag v1", tool="Read"))
        self.assertEqual(run(HOOK, "not json").returncode, 0)


class ServerPiece(unittest.TestCase):
    def talk(self, *messages, project=ROOT / "demo-project"):
        done = run(SERVER, "".join(json.dumps(m) + "\n" for m in messages), CLAUDE_PROJECT_DIR=str(project))
        self.assertEqual(done.returncode, 0, done.stderr)
        return [json.loads(line) for line in done.stdout.splitlines()]

    def test_handshake_then_list_and_call(self):
        replies = self.talk(
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-11-25"}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
            {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "list_changes", "arguments": {}}},
        )
        self.assertEqual([r["id"] for r in replies], [1, 2, 3])
        self.assertEqual(replies[1]["result"]["tools"][0]["name"], "list_changes")
        text = replies[2]["result"]["content"][0]["text"]
        self.assertIn("103-remove-v1-reports.md: breaking:", text)
        self.assertEqual(len(text.splitlines()), 4)

    def test_missing_folder_is_a_tool_error(self):
        reply = self.talk({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                           "params": {"name": "list_changes"}}, project=ROOT / "tests")[0]
        self.assertIs(reply["result"]["isError"], True)

    def test_newer_probe_gets_method_not_found(self):
        reply = self.talk({"jsonrpc": "2.0", "id": 1, "method": "server/discover"})[0]
        self.assertEqual(reply["error"]["code"], -32601)


class ChecklistOnEmptyStart(unittest.TestCase):
    def test_checklist_fails_until_dist_exists(self):
        done = subprocess.run([sys.executable, str(ROOT / "checklist.py"), str(ROOT / "tests" / "no-such-dist")],
                              capture_output=True, text=True, timeout=10)
        self.assertEqual(done.returncode, 1)
        self.assertIn("FAIL", done.stdout)


if __name__ == "__main__":
    unittest.main()
