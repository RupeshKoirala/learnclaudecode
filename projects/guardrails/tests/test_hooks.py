"""Tests for the Guardrails hooks. Run from projects/guardrails:

    python3 -m unittest -v
    python3 -m unittest -v tests.test_hooks.Mission1BlockDangerous

Each test pipes a sample payload into one of your hook scripts, exactly as
Claude Code would, and checks the exit code and output. No Claude session
and no tokens are involved.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import simulate  # noqa: E402

SAMPLE = os.path.join(ROOT, "sample-repo")
PAYLOADS = os.path.join(ROOT, "payloads")


class HookCase(unittest.TestCase):
    """Copies sample-repo to a temp directory so tests never dirty the repo."""

    script = None

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="guardrails-")
        self.project = os.path.join(self.tmp, "tidepool")
        shutil.copytree(SAMPLE, self.project,
                        ignore=shutil.ignore_patterns("__pycache__", "logs"))
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def payload(self, name, **changes):
        data = simulate.load_payload(os.path.join(PAYLOADS, name + ".json"), self.project)
        data.update(changes)
        return data

    def run_hook(self, payload, script=None, raw=None):
        path = os.path.join(self.project, ".claude", "hooks", script or self.script)
        text = raw if raw is not None else json.dumps(payload)
        done = subprocess.run([sys.executable, path], input=text, capture_output=True,
                              text=True, cwd=self.project, timeout=30,
                              env=dict(os.environ, CLAUDE_PROJECT_DIR=self.project))
        return done.returncode, done.stdout, done.stderr

    def assert_silent_pass(self, name):
        code, out, err = self.run_hook(self.payload(name))
        self.assertEqual(code, 0, "%s: expected exit 0, stderr was: %s" % (name, err))
        self.assertEqual(out.strip(), "", "%s: expected no stdout (no decision)" % name)

    def pre_tool_decision(self, name):
        code, out, err = self.run_hook(self.payload(name))
        self.assertEqual(code, 0, "%s: a JSON decision needs exit 0. stderr: %s" % (name, err))
        try:
            data = json.loads(out)
        except ValueError:
            self.fail("%s: stdout must be exactly one JSON object, got: %r" % (name, out))
        specific = data.get("hookSpecificOutput", {})
        self.assertEqual(specific.get("hookEventName"), "PreToolUse",
                         "hookSpecificOutput.hookEventName must be PreToolUse")
        self.assertTrue(specific.get("permissionDecisionReason"),
                        "%s: give a non-empty permissionDecisionReason" % name)
        return specific.get("permissionDecision")


class Mission1BlockDangerous(HookCase):
    script = "block_dangerous.py"

    def test_denies_recursive_force_rm(self):
        for name in ("bash_rm_rf", "bash_rm_split_flags", "bash_rm_in_chain",
                     "bash_rm_in_substitution"):
            with self.subTest(payload=name):
                self.assertEqual(self.pre_tool_decision(name), "deny")

    def test_denies_download_piped_to_shell(self):
        for name in ("bash_curl_pipe_sh", "bash_wget_pipe_bash"):
            with self.subTest(payload=name):
                self.assertEqual(self.pre_tool_decision(name), "deny")

    def test_denies_force_push(self):
        for name in ("bash_force_push", "bash_force_push_short"):
            with self.subTest(payload=name):
                self.assertEqual(self.pre_tool_decision(name), "deny")

    def test_asks_for_other_pushes(self):
        for name in ("bash_git_push", "bash_force_with_lease"):
            with self.subTest(payload=name):
                self.assertEqual(self.pre_tool_decision(name), "ask")

    def test_stays_silent_for_safe_commands(self):
        for name in ("bash_ls", "bash_rm_file", "bash_curl_download", "bash_git_status"):
            with self.subTest(payload=name):
                self.assert_silent_pass(name)

    def test_ignores_other_tools(self):
        self.assert_silent_pass("read_app")
        self.assert_silent_pass("mcp_tool")


class Mission2ProtectSecrets(HookCase):
    script = "protect_secrets.py"

    def assert_blocked(self, name, mention):
        code, out, err = self.run_hook(self.payload(name))
        self.assertEqual(code, 2, "%s: expected exit 2 (blocking error)" % name)
        self.assertEqual(out.strip(), "", "%s: put the reason on stderr, not stdout" % name)
        self.assertIn("protected", err.lower())
        self.assertIn(mention, err, "%s: name the file in the reason" % name)

    def test_blocks_env_files(self):
        self.assert_blocked("read_env", ".env")
        self.assert_blocked("read_env_local", ".env.local")

    def test_blocks_secrets_directory_and_key_files(self):
        self.assert_blocked("read_secret_key", "deploy.key")
        self.assert_blocked("edit_secret", "deploy.key")
        self.assert_blocked("read_pem", "server.pem")

    def test_blocks_windows_style_paths(self):
        self.assert_blocked("read_windows_env", ".env")

    def test_blocks_shell_commands_that_name_a_secret(self):
        self.assert_blocked("bash_cat_env", ".env")
        self.assert_blocked("bash_grep_secrets", "deploy.key")

    def test_allows_ordinary_files(self):
        for name in ("read_app", "read_env_example", "write_app", "bash_ls",
                     "bash_cat_env_example", "mcp_tool"):
            with self.subTest(payload=name):
                self.assert_silent_pass(name)


class Mission3CheckAfterEdit(HookCase):
    script = "check_after_edit.py"

    def test_clean_python_file_passes_silently(self):
        self.assert_silent_pass("post_edit_py")

    def test_broken_python_file_is_reported_to_claude(self):
        payload = self.payload("post_write_bad_py")
        with open(payload["tool_input"]["file_path"], "w", encoding="utf-8") as handle:
            handle.write(payload["tool_input"]["content"])
        code, out, err = self.run_hook(payload)
        self.assertEqual(code, 0, "report with JSON on exit 0. stderr: %s" % err)
        data = json.loads(out)
        self.assertEqual(data.get("decision"), "block")
        self.assertIn("syntax error", data.get("reason", ""))
        self.assertIn("broken.py", data.get("reason", ""))

    def test_long_line_is_reported(self):
        payload = self.payload("post_edit_py")
        with open(payload["tool_input"]["file_path"], "a", encoding="utf-8") as handle:
            handle.write("LONG = '" + "x" * 120 + "'\n")
        code, out, _ = self.run_hook(payload)
        self.assertEqual(code, 0)
        self.assertIn("line longer than", json.loads(out).get("reason", ""))

    def test_ignores_non_python_missing_and_outside_files(self):
        self.assert_silent_pass("post_write_md")
        self.assert_silent_pass("post_write_outside")
        self.assert_silent_pass("post_write_bad_py")  # file was never created


class Mission4SessionContext(HookCase):
    script = "session_context.py"

    def context(self, name):
        code, out, err = self.run_hook(self.payload(name))
        self.assertEqual(code, 0, err)
        try:
            data = json.loads(out)
        except ValueError:
            self.fail("stdout must be exactly one JSON object, got: %r" % out)
        specific = data.get("hookSpecificOutput", {})
        self.assertEqual(specific.get("hookEventName"), "SessionStart")
        self.assertIsInstance(specific.get("additionalContext"), str)
        return specific["additionalContext"]

    def test_reports_checker_and_open_todo_items(self):
        text = self.context("session_start_startup")
        self.assertIn("python3 tools/check.py", text)
        self.assertIn("Reject item names that are empty strings", text)
        self.assertIn("Write tests for `low_stock`", text)
        self.assertNotIn("Add `remove_stock`", text, "leave out finished items")
        self.assertNotIn("compaction", text)

    def test_reads_todo_file_fresh_each_time(self):
        with open(os.path.join(self.project, "TODO.md"), "a", encoding="utf-8") as handle:
            handle.write("- [ ] Ship the audit log\n")
        self.assertIn("Ship the audit log", self.context("session_start_startup"))

    def test_mentions_compaction_after_compact(self):
        self.assertIn("compaction", self.context("session_start_compact"))

    def test_stays_under_the_documented_cap(self):
        with open(os.path.join(self.project, "TODO.md"), "a", encoding="utf-8") as handle:
            for number in range(2000):
                handle.write("- [ ] Follow-up task number %d\n" % number)
        text = self.context("session_start_startup")
        self.assertLessEqual(len(text), 10000)
        self.assertIn("python3 tools/check.py", text)

    def test_survives_a_missing_todo_file(self):
        os.remove(os.path.join(self.project, "TODO.md"))
        self.assertIn("python3 tools/check.py", self.context("session_start_startup"))


class Mission5LogTools(HookCase):
    script = "log_tools.py"

    def log_lines(self):
        path = os.path.join(self.project, ".claude", "logs", "tools.jsonl")
        self.assertTrue(os.path.exists(path), "expected a log at .claude/logs/tools.jsonl")
        with open(path, encoding="utf-8") as handle:
            return [json.loads(line) for line in handle if line.strip()]

    def test_appends_one_line_per_call(self):
        for name in ("bash_ls", "read_app", "mcp_tool"):
            self.assert_silent_pass(name)
        lines = self.log_lines()
        self.assertEqual([line["tool"] for line in lines],
                         ["Bash", "Read", "mcp__github__create_issue"])
        self.assertEqual(lines[0]["summary"], "ls -la app")
        self.assertTrue(lines[1]["summary"].endswith("inventory.py"))
        self.assertEqual(lines[2]["summary"], "")
        for line in lines:
            self.assertEqual(line["session_id"], "sess-guardrails-001")
            self.assertEqual(line["event"], "PreToolUse")
            self.assertTrue(line["ts"])

    def test_never_logs_file_contents(self):
        self.assert_silent_pass("write_app")
        path = os.path.join(self.project, ".claude", "logs", "tools.jsonl")
        with open(path, encoding="utf-8") as handle:
            self.assertNotIn("TOP-SECRET-FILE-BODY", handle.read())

    def test_never_blocks_even_on_garbage_input(self):
        code, out, _ = self.run_hook(None, raw="this is not json")
        self.assertEqual(code, 0, "an observer hook must not fail the tool call")
        self.assertEqual(out.strip(), "")


class Mission6Wiring(HookCase):
    """Checks .claude/settings.json in sample-repo."""

    def settings(self):
        path = os.path.join(self.project, ".claude", "settings.json")
        self.assertTrue(os.path.exists(path),
                        "create sample-repo/.claude/settings.json (mission 6)")
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)

    def scripts_for(self, event, value):
        names = set()
        for handler in simulate.plan(self.settings(), event, value):
            text = " ".join([handler.get("command", "")] + handler.get("args", []))
            self.assertIn("CLAUDE_PROJECT_DIR", text,
                          "reference scripts through ${CLAUDE_PROJECT_DIR}: %s" % text)
            names.update(word.rsplit("/", 1)[-1].strip("\"'") for word in text.split()
                         if word.strip("\"'").endswith(".py"))
        return names

    def test_bash_calls_run_all_three_pre_tool_hooks(self):
        self.assertEqual(self.scripts_for("PreToolUse", "Bash"),
                         {"block_dangerous.py", "protect_secrets.py", "log_tools.py"})

    def test_file_tools_run_secret_guard_and_logger(self):
        for tool in ("Read", "Edit", "Write"):
            with self.subTest(tool=tool):
                self.assertEqual(self.scripts_for("PreToolUse", tool),
                                 {"protect_secrets.py", "log_tools.py"})

    def test_every_other_tool_is_still_logged(self):
        self.assertEqual(self.scripts_for("PreToolUse", "mcp__github__create_issue"),
                         {"log_tools.py"})
        self.assertEqual(self.scripts_for("PreToolUse", "NotebookEdit"), {"log_tools.py"})

    def test_checker_runs_after_edits_only(self):
        self.assertEqual(self.scripts_for("PostToolUse", "Edit"), {"check_after_edit.py"})
        self.assertEqual(self.scripts_for("PostToolUse", "Write"), {"check_after_edit.py"})
        self.assertEqual(self.scripts_for("PostToolUse", "Read"), set())

    def test_context_is_injected_on_startup_and_after_compaction(self):
        for source in ("startup", "compact"):
            with self.subTest(source=source):
                self.assertEqual(self.scripts_for("SessionStart", source),
                                 {"session_context.py"})

    def test_end_to_end_verdicts(self):
        settings_path = os.path.join(self.project, ".claude", "settings.json")
        self.settings()
        expected = {"bash_rm_rf": "deny", "bash_git_push": "ask", "read_env": "deny",
                    "bash_cat_env": "deny", "bash_ls": None, "read_app": None}
        for name, verdict in expected.items():
            with self.subTest(payload=name):
                _, got = simulate.run(settings_path, self.payload(name), self.project)
                self.assertEqual(got, verdict)
        log = os.path.join(self.project, ".claude", "logs", "tools.jsonl")
        with open(log, encoding="utf-8") as handle:
            self.assertEqual(len(handle.readlines()), len(expected),
                             "the logger runs even when another hook denies the call")


if __name__ == "__main__":
    unittest.main()
