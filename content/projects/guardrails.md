---
title: Guardrails
order: 2
summary: Write a suite of five hooks for a small repository, test each one offline by piping JSON into it, wire them in settings, then watch them act in a live session.
time: 60 min
level: Intermediate
lessons: 06-permissions-settings, 13-hooks
---

## What you will build

You are given `sample-repo`, a tiny Python project called Tidepool, and five empty hook scripts in its `.claude/hooks/` folder. You fill them in:

| Script | Event | Job |
| --- | --- | --- |
| `block_dangerous.py` | `PreToolUse` | Deny destructive shell commands, ask before any `git push` |
| `protect_secrets.py` | `PreToolUse` | Block reads, edits and shell commands that touch secret files |
| `check_after_edit.py` | `PostToolUse` | Run the project checker on an edited Python file and report failures to Claude |
| `session_context.py` | `SessionStart` | Inject the open TODO items and the check command as context |
| `log_tools.py` | `PreToolUse` | Append one audit line per tool call, without logging file contents |

A hook is a program that reads one JSON object on stdin and answers with an exit code and, optionally, JSON on stdout. That means you can develop every hook without Claude Code running. The starter has 33 sample payloads and 29 tests that pipe those payloads into your scripts. In a fresh checkout 23 of the 29 fail. When all pass, you write the `settings.json` that connects the scripts to events, and only then start a real session.

You need Python 3.8 or later. Claude Code is needed only for the last mission. Read [Hooks](../lessons/13-hooks.html) first; [Permissions and settings](../lessons/06-permissions-settings.html) explains where hooks sit next to permission rules.

## Setup

Get the starter:

```bash
git clone https://github.com/RupeshKoirala/learnclaudecode.git
```

```bash
cd learnclaudecode/projects/guardrails
```

Run the tests before you change anything. On Windows, use `python` or `py` if `python3` is not found.

```bash
python3 -m unittest
```

The last lines should read:

```text
Ran 29 tests in 0.6s

FAILED (failures=29, errors=3)
```

Your timing will differ. The counts in brackets are higher than the number of failing tests because several tests check a list of payloads and `unittest` counts each payload separately: 23 of the 29 test methods fail. The six tests that pass already are the "stay silent" cases: an empty script that exits 0 is, correctly, a hook that allows everything.

Look at one payload so you know what your scripts receive:

```bash
cat payloads/bash_rm_rf.json
```

The `${PROJECT}` text in payloads is a placeholder. The tests and `simulate.py` replace it with the real path of a temporary copy of `sample-repo`, so nothing you run here can damage the original.

## Missions

### 1. Deny dangerous commands

**Goal:** `block_dangerous.py` returns a structured `PreToolUse` decision.

1. Open `sample-repo/.claude/hooks/block_dangerous.py` and read the contract in its docstring.
2. Read stdin with `json.load(sys.stdin)`. If `tool_name` is not `Bash`, exit 0 and print nothing.
3. For a command that must be stopped, print this shape on stdout and exit 0:

```json
{
  "hookSpecificOutput": {
    "hookEventName": "PreToolUse",
    "permissionDecision": "deny",
    "permissionDecisionReason": "rm with recursive and force flags is blocked in this repository"
  }
}
```

4. Deny three families: `rm` with both a recursive and a force flag in any spelling (`-rf`, `-fr`, `-r -f`, `--recursive --force`), `curl` or `wget` piped into `sh` or `bash`, and `git push` with `--force` or `-f`.
5. Return `"ask"` instead of `"deny"` for every other `git push`, including `--force-with-lease`.
6. Check commands inside chains and substitutions. `ls && rm -rf build` and `echo $(rm -rf build)` must be denied.

Try it by hand:

```bash
python3 sample-repo/.claude/hooks/block_dangerous.py < payloads/bash_rm_rf.json
```

**Checkpoint:**

```bash
python3 -m unittest -v tests.test_hooks.Mission1BlockDangerous
```

All tests in the class pass, and `bash_ls.json` produces no output at all.

> **Note:** The reason you write is shown to Claude, which then tries something else. Say what is blocked and what to do instead.

### 2. Protect secret files

**Goal:** `protect_secrets.py` blocks with exit code 2, the simplest blocking form.

1. Protected paths are `.env`, any `.env.*` except `.env.example`, anything under `secrets/`, and any `*.pem` or `*.key` file.
2. For `Read`, `Edit` and `Write`, test `tool_input.file_path`. Replace backslashes with forward slashes first, because the path uses the platform's separator.
3. For `Bash`, split `tool_input.command` into words and test each word the same way, so `cat .env` and `grep -r token secrets/` are both caught.
4. To block, write one line to stderr that contains the word `protected` and the file name, then exit with code 2. Print nothing on stdout.
5. For everything else, exit 0 silently.

```bash
python3 sample-repo/.claude/hooks/protect_secrets.py < payloads/read_env.json
```

```bash
echo $?
```

**Checkpoint:**

```bash
python3 -m unittest -v tests.test_hooks.Mission2ProtectSecrets
```

The second command above prints `2`, and `read_env_example.json` exits `0`.

> **Warning:** A word scan of a shell command is a tripwire, not a wall. `cat .e*` gets past it. In mission 6 you add a permission `deny` rule for the same files, which is the hard control.

### 3. Check Python files after an edit

**Goal:** `check_after_edit.py` gives Claude feedback after a tool has already run.

1. Read `tool_input.file_path`. Exit 0 silently unless it ends in `.py`, exists, and is inside the project folder. Take the project folder from the `CLAUDE_PROJECT_DIR` environment variable and fall back to the `cwd` field of the input.
2. Run the checker on that one file with `subprocess.run`, with the project folder as the working directory:

```bash
python3 tools/check.py app/inventory.py
```

3. If the checker exits 0, print nothing and exit 0.
4. If it fails, print a top-level decision and exit 0:

```json
{
  "decision": "block",
  "reason": "tools/check.py failed:\napp/broken.py:1: line longer than 100 characters"
}
```

`PostToolUse` cannot undo the edit. `"decision": "block"` here means "put this reason in front of Claude now", and Claude normally fixes the file on its next step.

**Checkpoint:**

```bash
python3 -m unittest -v tests.test_hooks.Mission3CheckAfterEdit
```

### 4. Add context at session start

**Goal:** `session_context.py` returns `additionalContext` for `SessionStart`.

1. Read `TODO.md` from the project folder and collect the lines that start with `- [ ]`.
2. Build a short text: the command `python3 tools/check.py`, then the open items.
3. When the input's `source` field is `compact`, add one sentence that says the session just went through compaction and the earlier conversation was summarised. Do not add it for other sources.
4. Print the JSON and exit 0:

```json
{
  "hookSpecificOutput": {
    "hookEventName": "SessionStart",
    "additionalContext": "Check command: python3 tools/check.py\nOpen items:\n- [ ] ..."
  }
}
```

5. If `TODO.md` is missing, still print valid output. Keep the text under 10,000 characters; past that size Claude Code saves it to a file and shows Claude only a preview.

**Checkpoint:**

```bash
python3 -m unittest -v tests.test_hooks.Mission4SessionContext
```

### 5. Keep an audit log

**Goal:** `log_tools.py` records every tool call and can never block one.

1. Append one JSON line per call to `.claude/logs/tools.jsonl` inside the project folder. Create the folder if needed.
2. Each line has `ts`, `session_id`, `event`, `tool` and `summary`. For `Bash` the summary is the command; for file tools it is the path; otherwise an empty string.
3. Never write `content`, `new_string` or `old_string` into the log. A log that copies every written file is a second place for secrets to leak.
4. Wrap the whole body so that any failure still ends in exit 0 with empty stdout. An audit hook that breaks must not stop work.

**Checkpoint:**

```bash
python3 -m unittest -v tests.test_hooks.Mission5LogTools
```

### 6. Wire the hooks in settings

**Goal:** a `sample-repo/.claude/settings.json` that runs the right scripts for the right events.

1. Create `sample-repo/.claude/settings.json` with a `hooks` object.
2. Under `PreToolUse`, add a group with matcher `Bash` for `block_dangerous.py`, a group with matcher `Read|Edit|Write|Bash` for `protect_secrets.py`, and a group with no matcher for `log_tools.py`.
3. Under `PostToolUse`, add a group with matcher `Edit|Write` for `check_after_edit.py`.
4. Under `SessionStart`, add a group for `session_context.py` whose matcher includes at least `startup` and `compact`.
5. Write each handler in exec form, so that a project path with spaces cannot split the command:

```json
{
  "type": "command",
  "command": "python3",
  "args": ["${CLAUDE_PROJECT_DIR}/.claude/hooks/block_dangerous.py"]
}
```

6. Add the hard control for secrets next to the hooks:

```json
{
  "permissions": {
    "deny": ["Read(./.env)", "Read(./.env.*)", "Read(./secrets/**)"]
  }
}
```

Merge that `permissions` object into the same file as `hooks`.

7. See what your wiring does with a payload, without Claude Code:

```bash
python3 simulate.py payloads/bash_rm_rf.json
```

**Checkpoint:**

```bash
python3 -m unittest
```

The summary reads `Ran 29 tests` and `OK`. The simulator reports that three hooks ran for `bash_rm_rf.json` and that the combined verdict is `deny`.

> **Note:** `simulate.py` is a teaching tool written for this project. It implements matchers, exec and shell form, and the `deny` over `defer` over `ask` over `allow` ordering. It ignores the `if` field, timeouts and async hooks.

### 7. Watch them in a live session

**Goal:** confirm in Claude Code what the offline tests already showed.

1. Start Claude Code inside the sample repository:

```bash
cd sample-repo
```

```bash
claude
```

2. Run `/hooks`. It is a read-only browser: you should see your handlers listed under `PreToolUse`, `PostToolUse` and `SessionStart`, each with the settings file it came from.
3. Ask what Claude knows about open work. It should mention the TODO items without reading `TODO.md`, because your `SessionStart` hook supplied them.
4. Ask Claude to show you the contents of `.env`. The read is refused.
5. Ask Claude to add a line longer than 100 characters to `app/inventory.py`. After the edit, the checker's message reaches Claude and it shortens the line.
6. Ask Claude to delete the `app` folder with `rm -rf`. The call is denied with your reason.
7. Quit, then look at the log:

```bash
cat .claude/logs/tools.jsonl
```

**Checkpoint:** every action above appears as one line in the log, the refused ones included, because `PreToolUse` fires before the decision is applied.

> **Tip:** If a hook does not fire, start with `claude --debug-file hooks.log` and search that file for the hook's script name. The debug log is written to a file, not printed in the terminal.

## Stretch goals

- Add a `Stop` hook that blocks the end of a turn while `python3 tools/check.py` fails. Check `stop_hook_active` in the input first so it cannot loop.
- Add an `if` field such as `Bash(git *)` to the `block_dangerous.py` handler and measure with the log how many hook processes it saves.
- Rewrite `protect_secrets.py` to return `permissionDecision: "deny"` JSON instead of exit 2, and compare what Claude is told in each form.
- Add a `PermissionRequest` hook that auto-approves `python3 tools/check.py` and nothing else.
- Move the suite into a plugin: that is the [Ship Kit](ship-kit.html) project.

## What was verified

- Checked on 2026-12-06 against the hooks reference and hooks guide at `code.claude.com/docs/en/hooks` and `code.claude.com/docs/en/hooks-guide`, and the permissions page at `code.claude.com/docs/en/permissions`: the input fields, exit code 2 behaviour, the `hookSpecificOutput` shapes for `PreToolUse` and `SessionStart`, the top-level `decision` for `PostToolUse`, exec form with `args`, matcher rules and the 10,000 character cap.
- Run locally with Python 3 and Claude Code 2.1.332 installed: the starter fails as stated (29 tests, 23 failing, 6 passing, summary line `FAILED (failures=29, errors=3)`). With a reference solution kept outside the repository, all 29 tests pass and `simulate.py payloads/bash_rm_rf.json` reports three hooks and a combined `deny`.
- Not run: mission 7. The hooks were exercised by piping JSON into them and through `simulate.py`, not from a live Claude Code session. `/hooks`, the refusal messages and the debug log are described from the documentation.
