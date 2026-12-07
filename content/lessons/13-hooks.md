---
title: Hooks
module: Extend
order: 13
summary: Run your own code at fixed points in a session to block, check, format and add context, and know exactly what each event can and cannot decide.
time: 50 min
level: Intermediate
docs: https://code.claude.com/docs/en/hooks, https://code.claude.com/docs/en/hooks-guide, https://code.claude.com/docs/en/permissions
---

## The mental picture

Most of what you configure in Claude Code is advice to a model. A `CLAUDE.md` line that says "always format after editing" works most of the time. A hook works every time, because Claude is not involved: Claude Code itself runs your program when a named event happens.

```text
you type a prompt      -> UserPromptSubmit hooks
Claude picks a tool    -> PreToolUse hooks      (can stop the call)
the tool runs
the tool finished      -> PostToolUse hooks     (can tell Claude what went wrong)
Claude finishes a turn -> Stop hooks            (can send Claude back to work)
```

Think of hooks as tripwires across the path of a session. Each is tied to an event, receives a JSON description of what is happening, and answers with an exit code and optional JSON.

## What it is

A hook is an entry in a settings file. The structure has three levels: the event, a matcher group that filters when it applies, and one or more handlers to run.

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Edit|Write",
        "hooks": [
          { "type": "command", "command": "python3", "args": ["${CLAUDE_PROJECT_DIR}/.claude/hooks/protect_files.py"] }
        ]
      }
    ]
  }
}
```

**The input.** A command hook receives one JSON object on stdin. Every event includes `session_id`, `transcript_path`, `cwd`, `permission_mode` and `hook_event_name`. Tool events add `tool_name`, `tool_input` and `tool_use_id`; `PostToolUse` also adds `tool_response`.

```json
{
  "hook_event_name": "PreToolUse",
  "tool_name": "Edit",
  "tool_input": { "file_path": "/work/app/.env", "old_string": "A=1", "new_string": "A=2" },
  "cwd": "/work/app",
  "permission_mode": "default"
}
```

**The answer.** There are two ways to answer, and you pick one per hook:

- **Exit code only.** `0` means "fine". `2` means "block", and whatever you wrote to stderr is the reason given to Claude. Any other code is a non-blocking error: a notice appears and the action goes ahead.
- **Exit 0 plus JSON on stdout.** This gives finer control, such as `ask` instead of `deny`, rewriting the tool input, or adding context. Stdout counts as JSON only if it is exactly one JSON object. Exit 0 is the code meant for JSON: on exit 2 the call stays blocked even if the JSON says `allow`.

**The matcher** filters by a field that depends on the event: the tool name for tool events, the start reason for `SessionStart`, and so on. `"Edit|Write"` is a list of exact names. Leave it out, or use `"*"`, to match everything.

**Handler types.** There are five: `command` runs a program, `http` posts the input to a URL, `mcp_tool` calls a tool on a connected MCP server, `prompt` asks a model a yes or no question, and the experimental `agent` gives that question to a subagent. This lesson uses `command`.

**Where hooks live.** User settings (`~/.claude/settings.json`), project settings (`.claude/settings.json`), local settings (`.claude/settings.local.json`), managed policy, a plugin's `hooks/hooks.json`, and the frontmatter of a skill or subagent. Hooks from all of these are merged, not overridden. `/hooks` is a read-only browser of the merged result; you change hooks by editing the files, and edits are picked up without a restart.

## When to use it

| You want | Use | Why |
| --- | --- | --- |
| Claude to prefer a style or follow a convention | `CLAUDE.md` | Guidance. Cheap, flexible, not guaranteed |
| A tool or path to be off limits, always | A permission `deny` rule | Enforced by Claude Code, no code to maintain |
| A decision that needs logic: inspect the command, check a file, call a script | A hook | Deterministic, and it can explain itself to Claude |
| Something to happen after an action: format, lint, log, notify | A hook | Nothing else runs code on an event |
| A multi-step procedure Claude should carry out | A skill | A hook reacts to events; it does not do the work |

A test: if 95% of the time is not good enough, it belongs in a hook or a permission rule, not in a prompt.

## Worked example

You will write two hooks and test both without starting Claude Code: a guard that blocks edits to protected files and a tidy-up step that runs after every edit.

Work in a scratch project folder and make the hooks folder:

```bash
mkdir -p .claude/hooks
```

Create the guard as `.claude/hooks/protect_files.py`:

```python
#!/usr/bin/env python3
"""PreToolUse: refuse edits to files nobody should hand-edit."""
import json
import sys

PROTECTED = (".env", "package-lock.json", ".git/")

payload = json.load(sys.stdin)
path = (payload.get("tool_input") or {}).get("file_path", "").replace("\\", "/")

for pattern in PROTECTED:
    if pattern in path:
        print(f"Blocked: {path} matches protected pattern '{pattern}'. "
              "Ask the user to change it by hand.", file=sys.stderr)
        sys.exit(2)
sys.exit(0)
```

Pipe a sample input into it, exactly as Claude Code would:

```bash
echo '{"hook_event_name":"PreToolUse","tool_name":"Edit","tool_input":{"file_path":"/work/app/.env"}}' | python3 .claude/hooks/protect_files.py
```

```text
Blocked: /work/app/.env matches protected pattern '.env'. Ask the user to change it by hand.
```

```bash
echo $?
```

```text
2
```

A harmless path prints nothing and exits `0`. Then try `/work/app/.env.example`: it is blocked too, because the script does a plain substring match. Piping samples finds that kind of surprise before a session does.

Now the tidy-up step, `.claude/hooks/tidy.py`. A real project would call its formatter here; this version needs nothing installed.

```python
#!/usr/bin/env python3
"""PostToolUse: strip trailing spaces and end the file with one newline."""
import json
import sys
from pathlib import Path

payload = json.load(sys.stdin)
path = Path((payload.get("tool_input") or {}).get("file_path", ""))

if path.suffix not in (".py", ".md") or not path.is_file():
    sys.exit(0)

before = path.read_text(encoding="utf-8")
after = "\n".join(line.rstrip() for line in before.splitlines()).rstrip("\n") + "\n"
if after != before:
    path.write_text(after, encoding="utf-8")
sys.exit(0)
```

Make a messy file and run the hook on it:

```bash
printf 'x = 1   \ny = 2\t\n\n\n' > demo.py
```

```bash
echo "{\"tool_name\":\"Write\",\"tool_input\":{\"file_path\":\"$PWD/demo.py\"}}" | python3 .claude/hooks/tidy.py
```

The file now holds two clean lines and one final newline. Wire both into `.claude/settings.json`:

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Edit|Write",
        "hooks": [
          { "type": "command", "command": "python3", "args": ["${CLAUDE_PROJECT_DIR}/.claude/hooks/protect_files.py"] }
        ]
      }
    ],
    "PostToolUse": [
      {
        "matcher": "Edit|Write",
        "hooks": [
          { "type": "command", "command": "python3", "args": ["${CLAUDE_PROJECT_DIR}/.claude/hooks/tidy.py"] }
        ]
      }
    ]
  }
}
```

With `args`, the command runs with no shell and `${CLAUDE_PROJECT_DIR}` is substituted as plain text, so a path with spaces is safe. Without `args`, the `command` string runs through a shell and you quote paths yourself.

Start a session, run `/hooks` to confirm both handlers are listed, and ask Claude to edit `.env`. The [Guardrails](../projects/guardrails.html) project builds a full suite this way, with tests.

## Going deeper

### What each event can decide

There are more than thirty events. These are the ones you will use most.

| Event | Matcher filters on | Exit 2 | JSON on exit 0 can |
| --- | --- | --- | --- |
| `PreToolUse` | tool name | blocks the call | `permissionDecision`: `allow`, `deny`, `ask`, `defer`; `updatedInput`; `additionalContext` |
| `PermissionRequest` | tool name | cannot block | `decision.behavior`: `allow` or `deny`, with `updatedInput` |
| `PostToolUse` | tool name | stderr shown to Claude; the tool already ran | `decision: "block"` with `reason`; `additionalContext`; `updatedToolOutput` |
| `UserPromptSubmit` | none | blocks the prompt | `decision: "block"`; `additionalContext` |
| `SessionStart` | `startup`, `resume`, `clear`, `compact`, `fork` | cannot block | `additionalContext`; plain stdout also becomes context |
| `Stop`, `SubagentStop` | none, agent type | Claude keeps working, stderr as the reason | `decision: "block"` with `reason` |
| `PreCompact` | `manual`, `auto` | blocks compaction | stdout becomes extra compaction instructions |
| `Notification` | notification type | cannot block | nothing: side effects only |
| `SessionEnd` | end reason | cannot block | nothing: side effects only |

Other events cover subagents, tasks, config and file changes, worktrees and model switches. `PreToolUse` and `PostToolUse` use different JSON shapes: the first nests its decision under `hookSpecificOutput`, the second uses a top-level `decision`. The older top-level `decision` for `PreToolUse` is deprecated.

### Precedence

- When several `PreToolUse` hooks answer, the strictest wins: `deny`, then `defer`, then `ask`, then `allow`. `defer` only works in non-interactive mode.
- Exit 2 beats JSON. A hook that prints an `allow` decision and exits 2 has blocked the call.
- A hook's `allow` skips the prompt but does not override permission rules. A matching `deny` rule still blocks, and a matching `ask` rule still prompts.
- A hook's `deny` holds in every permission mode, `bypassPermissions` included.
- `continue: false` in any hook's JSON stops Claude entirely. That is different from blocking one call.
- All matching hooks for an event run in parallel. Do not rely on order. The same handler defined in two settings files runs once.
- If two hooks return `updatedInput`, the rewrites are not merged.

### Matchers and the if field

A matcher made only of letters, digits, `_`, `-`, spaces, commas and `|` is read as an exact name or a list of names. Anything else is an unanchored, case-sensitive regular expression. So `Edit.*` also matches `NotebookEdit`, and `mcp__memory` matches nothing, because it is an exact name no tool has: write `mcp__memory__.*` for a server's tools.

Events without a matcher field, such as `UserPromptSubmit` and `Stop`, silently ignore one.

For a narrower filter, tool events accept an `if` field that holds one permission rule, such as `Bash(git *)` or `Edit(*.ts)`. The hook process only starts when the rule matches. It is documented as best-effort: use it to save work, not as a security boundary.

### Timeouts and failure

A command hook gets 600 seconds by default, a `prompt` hook 30, an `agent` hook 60. `UserPromptSubmit` hooks get 30. All `SessionEnd` hooks together share 1.5 seconds unless you raise `timeout`. On a timeout the output is discarded and no decision is made, so a `PreToolUse` guard that hangs does not block. Neither does one that crashes with exit 1. To fail closed, set `"onFailure": "block"` on the handler.

`"async": true` runs a command hook in the background. It cannot block, and its output reaches Claude on the next turn.

A `Stop` hook that always blocks would loop. Claude Code stops honouring it after 8 consecutive continuations, and the input carries `stop_hook_active` so your script can step aside sooner.

Context added by a hook is capped at 10,000 characters. Longer text is saved to a file and Claude sees a preview.

### What hooks do not see

- A file pulled in with an `@` mention is not a `Read` tool call, so a `PreToolUse` guard on `Read` does not fire. Use a `Read` deny rule for files that must stay private.
- `PostToolUse` with matcher `Edit|Write` does not fire when a shell command rewrites a file. The `FileChanged` event covers that.
- Hooks from settings, managed policy and plugins also run inside subagents. The input then carries `agent_id` and `agent_type`.
- Hooks have no terminal. A script that waits for input hangs until its timeout.

### Security and control

A command hook runs with your full user permissions. A project's `.claude/settings.json` can therefore carry code that runs on your machine, which is why an interactive session holds back hooks from every settings file until you accept the trust dialog for the folder. Non-interactive runs treat the folder as trusted, so read a repository's hooks before using `claude -p` in it. Administrators can set `allowManagedHooksOnly` to ignore all other hooks; `disableAllHooks` turns hooks off, but cannot switch off managed ones from a lower-level file.

### Debugging

Start with `claude --debug-file hooks.log`. The log records which hooks matched, their exit codes and output; it goes to the file, not the terminal. Search for `Hook output does not start with {`, which means stdout was not pure JSON, and `Hook JSON output had unrecognized keys`, which means a misspelled field.

## Common mistakes

- **Exiting 1 to block.** Only exit 2 blocks. Exit 1 shows a notice and lets the action through.
- **Mixing exit 2 with JSON.** Exit 2 blocks whatever the JSON says, so an `allow` or `ask` in it has no effect. Use stderr for the reason, or exit 0 with a JSON decision.
- **Printing debug text on stdout.** One stray line makes the JSON unreadable. Log to stderr or to a file.
- **Expecting PostToolUse to undo something.** The tool has already run. You can only tell Claude about it.
- **Blocking without a useful reason.** Claude reads your reason and adapts. Say what to do instead.
- **Using a hook where a deny rule would do.** A script's substring check is easier to get around than a permission rule.
- **Hardcoding absolute paths.** Use `${CLAUDE_PROJECT_DIR}` so the settings file works for every teammate.

## Self-check

```quiz
[
  {
    "q": "A `PreToolUse` command hook writes a reason to stderr and exits with code 1. What happens to the tool call?",
    "options": ["It is blocked and Claude sees the reason", "It proceeds, and a hook failure notice is shown", "Claude Code asks you to decide", "The session stops"],
    "answer": 1,
    "why": "Only exit code 2 blocks. Any other non-zero code is a non-blocking error unless the handler sets `onFailure` to `block`."
  },
  {
    "q": "Which matcher runs a hook for every tool of an MCP server named `memory`?",
    "options": ["`mcp__memory`", "`memory`", "`mcp__memory__.*`", "`mcp:memory:*`"],
    "answer": 2,
    "why": "A matcher made only of word characters is an exact tool name, and no tool is called `mcp__memory`. The `.*` turns it into a regular expression that matches the server's tools."
  },
  {
    "q": "Two `PreToolUse` hooks match the same call. One returns `allow`, the other `ask`. What does Claude Code do?",
    "options": ["Runs the tool, because allow was returned first", "Prompts you, because ask is stricter than allow", "Blocks the call", "Uses whichever hook finished last"],
    "answer": 1,
    "why": "Hooks run in parallel and the strictest decision wins: deny, then defer, then ask, then allow."
  },
  {
    "q": "Your `PostToolUse` hook on `Edit|Write` returns `decision: block` after a bad edit. What is the effect?",
    "options": ["The edit is reverted", "The edit stays and Claude is shown your reason", "The edit stays and nothing is shown", "The session ends"],
    "answer": 1,
    "why": "The tool has already run. Blocking at this point means putting your reason in front of Claude so it can fix the problem."
  },
  {
    "q": "A hook returns `permissionDecision: allow` for a Bash command that also matches a permission `deny` rule. What happens?",
    "options": ["The command runs, because hooks run first", "The command is blocked by the deny rule", "You are prompted", "The hook is reported as an error"],
    "answer": 1,
    "why": "A hook's allow skips the prompt but does not override permission rules. Deny and ask rules are still evaluated."
  },
  {
    "q": "A guard hook must stop the tool call even when the guard script itself crashes. What do you add?",
    "options": ["`\"async\": true`", "A longer `timeout`", "`\"onFailure\": \"block\"`", "A second copy of the hook"],
    "answer": 2,
    "why": "A crash or a timeout produces no decision, so the call proceeds. `onFailure` set to `block` makes the handler fail closed."
  }
]
```

## What was verified

- Checked on 2026-12-06 against the hooks reference (`/en/hooks`), the hooks guide (`/en/hooks-guide`) and the permissions page (`/en/permissions`): configuration shape, handler types, input fields, exit codes, decision fields and precedence, matcher rules, `if`, timeouts, `onFailure`, the 10,000 character cap, the `Stop` limit and the debug messages.
- Run locally with Python 3: both scripts in the worked example were created and fed JSON on stdin. The guard printed the message shown and exited 2 for `.env`, exited 0 for a source file, and also blocked `.env.example`. The tidy script rewrote the sample file as described.
- Not run: the hooks were exercised by piping JSON, not from a live Claude Code session. `/hooks`, the debug log and the behaviour of `prompt`, `agent`, `http` and `mcp_tool` handlers are described from the documentation. Claude Code 2.1.332 was installed; `onFailure` is documented as needing 2.1.295 or later.
