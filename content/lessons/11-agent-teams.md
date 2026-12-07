---
title: Agent teams
module: Extend
order: 11
summary: Turn on experimental agent teams, run a small team that debates and reports, and decide when a team is worth its token cost.
time: 35 min
level: Advanced
docs: https://code.claude.com/docs/en/agent-teams, https://code.claude.com/docs/en/hooks, https://code.claude.com/docs/en/costs
---

## The mental picture

Subagents are contractors who each report to you and never meet. An agent team is a project room: one lead, several teammates, a shared task board on the wall, and a mailbox for each person so they can talk to each other directly.

```text
Subagents                               Agent team

      main                                lead (your session)
     /  |  \                               |   shared task list
    A   B   C                              |   [pending] [in progress] [done]
    (each returns one report,              |
     none talks to another)            +---+-----------+
                                       |       |       |
                                       A <---> B <---> C
                                       (mailboxes: any teammate can
                                        message any other, or the lead)
```

The extra lines between A, B and C are what you pay for. If your task does not need them, you do not need a team.

## What it is

An **agent team** is several Claude Code instances coordinated from one session. It is experimental and off by default.

| Part | Role |
|------|------|
| Team lead | Your main session. Spawns teammates, creates tasks, synthesises results. Fixed for the life of the session. |
| Teammates | Separate Claude Code instances, each with its own context window. |
| Task list | Shared work items with three states: pending, in progress, completed. Tasks can depend on other tasks. |
| Mailbox | Per-agent message file. Messages are delivered automatically. |

**Enabling.** Set the environment variable `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS` to `1`, in your shell or in the `env` block of a settings file. Teammates are only spawned in interactive sessions; in `claude -p` and the Agent SDK a named subagent stays an ordinary subagent.

**Starting.** There is no command. You describe the team in plain language and Claude spawns it. A teammate loads the same project context as any session (`CLAUDE.md`, MCP servers, skills) plus the lead's spawn prompt. It does not get the lead's conversation history.

**Display modes.** The `teammateMode` setting (or the `--teammate-mode` flag for one session) controls where teammates appear.

| Value | Behaviour |
|-------|-----------|
| `in-process` (default) | All teammates run inside your terminal. Select one in the agent panel with the arrow keys, press Enter to view and message it. Works anywhere. |
| `auto` | Split panes when you are inside tmux or iTerm2, otherwise in-process. |
| `tmux` | Split panes in tmux, in a separate tmux session if you started outside tmux. |
| `iterm2` | iTerm2's own panes; needs the `it2` CLI. |

**How teams differ from the alternatives.**

| | Subagents | Agent team | Parallel sessions in worktrees |
|---|-----------|------------|-------------------------------|
| Who starts the workers | Claude, inside one session | The lead, inside one session | You, one terminal each |
| Workers talk to each other | No, they report to the caller | Yes, through mailboxes | No, unless you relay |
| Shared task list | No | Yes | No |
| File isolation | Shared checkout unless `isolation: worktree` | Shared checkout | Separate checkout per session |
| Token cost | Lower: only summaries return | Highest: every teammate is a full session | One full session each |
| Best for | Focused jobs where only the result matters | Work that needs discussion and challenge | Independent features you supervise yourself |

Worktree sessions are covered in [Worktrees and parallel sessions](16-worktrees-parallel.html).

## When to use it

| Situation | Use a team? | Why |
|-----------|-------------|-----|
| Review from several lenses whose findings should be cross-checked | Yes | Teammates can challenge each other |
| A bug with several plausible causes | Yes | Competing hypotheses avoid anchoring on the first theory |
| A design decision with real trade-offs | Yes | One advocate per option, then a decision |
| A feature split across files that do not overlap | Maybe | Works if each teammate owns different files |
| Sequential steps where each depends on the last | No | Nothing runs in parallel; coordination is pure overhead |
| Several workers editing the same file | No | Teammates overwrite each other |
| "Find all usages of X and summarise" | No, a [subagent](10-subagents.html) | Only the result matters |
| Routine work on a tight budget | No | Token use scales with team size |

## Worked example

You will run a three-teammate design debate and enforce a quality gate with a hook. It needs no codebase.

1. Create a folder with a brief that every teammate will read.

```bash
mkdir -p team-demo/.claude/hooks
```

```bash
cd team-demo
```

2. Create `CLAUDE.md` so each teammate loads the same context:

```markdown
# Tag storage decision

We run a small bookmark manager backed by SQLite. Each bookmark has zero or more tags.
We must choose how to store tags. Constraints: about 50,000 bookmarks, frequent
"all bookmarks with tag X" queries, rare tag renames, one maintainer.

Options on the table:
- json-column: a JSON array of tags in the bookmarks row
- join-table: a separate tags table with one row per bookmark and tag
- tag-string: a comma-separated string in the bookmarks row
```

3. Create the gate at `.claude/hooks/position_gate.py`. It stops a teammate from going idle until it has written its position file:

```python
#!/usr/bin/env python3
"""TeammateIdle hook: a teammate may not go idle until its position file exists."""
import json
import os
import sys

try:
    data = json.load(sys.stdin)
except ValueError:
    sys.exit(0)  # not hook input; never block on a malformed call

name = os.path.basename(data.get("teammate_name") or "")
if name and not os.path.exists(os.path.join(data.get("cwd") or ".", "positions", f"{name}.md")):
    print(f"Write your position to positions/{name}.md before you stop.", file=sys.stderr)
    sys.exit(2)
```

4. Test the hook by hand before trusting it.

```bash
echo '{"teammate_name": "join-table", "cwd": "."}' | python3 .claude/hooks/position_gate.py; echo "exit $?"
```

Expected: the "Write your position" message and `exit 2`. Exit code 2 is what sends the message back to the teammate and keeps it working.

5. Create `.claude/settings.local.json` to enable teams and register the hook for this folder only:

```json
{
  "env": {
    "CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS": "1"
  },
  "hooks": {
    "TeammateIdle": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "python3 \"${CLAUDE_PROJECT_DIR}/.claude/hooks/position_gate.py\""
          }
        ]
      }
    ]
  }
}
```

6. Start `claude` in `team-demo`, accept the workspace trust dialog, and send this prompt. The names are chosen to match the file names the hook expects:

```text
Create an agent team to settle the decision in CLAUDE.md. Spawn three teammates
named json-column, join-table and tag-string. Use Sonnet for each. Each teammate
argues for the option it is named after:
1. Write its strongest case to positions/<its name>.md (max 150 words, with one
   concrete query example).
2. Read the other two position files and message each of those teammates with the
   single weakest point in their case.
3. Answer the challenges it receives by appending a "Rebuttal" section to its file.
Wait for all three to finish. Do not write positions yourself. Then write
DECISION.md: the chosen option, the argument that decided it, and what we give up.
```

Look for three rows in the agent panel below the prompt. If the rows are plain subagents and no messages flow between them, ask again and say "agent team" explicitly.

7. Watch and steer. Select a teammate with the arrow keys and press Enter to read its transcript. Type a message to it directly, for example asking `tag-string` to address tag renames. Press Ctrl+T to toggle the task list.

8. When the lead reports that it is done, check the result from another terminal.

```bash
ls positions DECISION.md
```

Expected: three position files and `DECISION.md`.

9. Clean up. Ask the lead to shut the teammates down:

```text
Ask all three teammates to shut down.
```

Then exit. If you do not want teams in this folder any more, set the variable to `"0"` or delete the `env` entry.

## Going deeper

### Enabling teams changes ordinary delegation

While the flag is on, any subagent that Claude gives a `name` launches as a teammate, and Claude names subagents on its own so it can message them later. Teams can therefore form when you never asked for one. If delegation starts behaving differently after you enable the flag, this is why. Setting the variable to `0` in a settings file takes effect for the next spawn without a restart. For this reason, enable teams per project in `.claude/settings.local.json` rather than globally.

### Plan approval is mostly automatic

A teammate spawned while the lead is in plan mode also starts in plan mode. When it finishes planning it sends a plan approval request to the lead, and Claude Code approves it as soon as it arrives, without the lead reviewing it. The lead reviews a plan only if you put a running in-process teammate into plan mode yourself with Shift+Tab while viewing it. You are not asked either way. Do not treat teammate plan mode as a human checkpoint.

### Permissions

- A new teammate starts in the lead's permission mode, including `bypassPermissions`. You cannot choose a mode per teammate at spawn time.
- An in-process teammate keeps running in the lead's mode while the lead is in `acceptEdits`, auto or `bypassPermissions`, even if you switch that teammate to Manual.
- Teammate permission prompts appear in the lead session. Pre-approve common commands in your settings before spawning, or you will be interrupted constantly.
- `--allowedTools` is not passed to split-pane teammates. Put those rules under `permissions.allow` in `--settings` instead.
- A message from another agent can never answer a permission prompt for you.

### Reuse subagent definitions as roles

Say "spawn a teammate using the security-reviewer agent type" and Claude Code applies parts of that [subagent](10-subagents.html) definition: `tools` and `model` in both display modes. For an in-process teammate the body is appended to the default system prompt, and `disallowedTools` and `effort` apply; for a split-pane teammate the body replaces the system prompt. The definition's `skills` are not applied, and `mcpServers` apply only to split-pane teammates. There is no project-level team config file; a file such as `.claude/teams/teams.json` is ignored.

### Quality gates

| Hook event | Fires when | Exit code 2 does |
|------------|-----------|------------------|
| `TeammateIdle` | A teammate is about to go idle | Sends stderr as feedback; the teammate keeps working |
| `TaskCreated` | A task is being created | Blocks creation |
| `TaskCompleted` | A task is being marked complete | Keeps the task open |

None of the three supports matchers; they fire every time. See [Hooks](13-hooks.html).

### Where state lives

Teams are named `session-` plus the first eight characters of the session ID. The team config is at `~/.claude/teams/{team-name}/config.json` and is removed when the lead exits normally. The task list is at `~/.claude/tasks/{team-name}/` and stays on disk. Do not edit the config by hand; it is overwritten.

### Limitations to plan around

- `/resume` and `/rewind` do not restore in-process teammates. After resuming, tell the lead to spawn new ones.
- One team per session, no nested teams, and the lead cannot be changed.
- Task status can lag: a teammate may forget to mark a task complete, which blocks dependents. Nudge it or update the task.
- An in-process teammate's own subagents run in the foreground; background ones are refused.
- The lead sometimes starts doing the work itself or declares victory early. Tell it to wait for the teammates.
- Split panes need tmux or iTerm2. A team started outside tmux can leave a `claude-swarm` tmux session behind.

### Cost

Each teammate is a full session with its own context window, so token use grows roughly in line with team size. The docs suggest three to five teammates for most work, five or six tasks per teammate, and Sonnet for teammates. Shut teammates down when they finish, because an active teammate keeps consuming tokens. Keep spawn prompts focused: everything in them is in the teammate's context from the first request.

### Team prompts that work

Good team prompts name the teammates, give each a non-overlapping lens or set of files, say how they must interact, and define the lead's final deliverable.

```text
Create an agent team to review the diff on this branch. Three teammates:
"security" (input handling, secrets, file paths), "tests" (untested branches,
weak assertions), "perf" (loops, queries, allocations). Each writes findings to
review/<name>.md as file:line, severity, one-sentence fix. Then each reads the
other two files and flags any finding it believes is wrong, by messaging its
author. Lead: merge into REVIEW.md, drop findings that were refuted, and list
disagreements you could not settle.
```

```text
Checkout fails for some users with "session expired" right after login. Create an
agent team with four teammates, one hypothesis each: clock skew, cookie scope,
token refresh race, cache serving stale sessions. Each must find evidence for its
own theory AND try to disprove one other teammate's theory by messaging them.
Nobody edits code. Lead: keep a table in FINDINGS.md of hypothesis, evidence for,
evidence against, status. Stop when one hypothesis survives.
```

```text
Create an agent team to add CSV export. Teammates and the only files each may
edit: "api" owns src/export/, "ui" owns web/export/, "qa" owns tests/export/.
First agree the JSON contract by message and have "api" write it to
docs/export-contract.md; nobody writes code before that file exists. Lead: do not
implement anything; when all tasks are complete, run the test suite and report.
```

## Common mistakes

| Mistake | What happens | Fix |
|---------|--------------|-----|
| Enabling the flag globally and forgetting | Ordinary named subagents launch as teammates | Enable per project, or set it to `0` when done |
| Two teammates editing one file | Overwrites | Give each teammate its own files |
| Using a team for sequential work | High cost, no speed-up | One session or chained subagents |
| Unnamed teammates | You cannot refer to them later or match hook output | Name them in the spawn prompt |
| Assuming teammates know your conversation | They only have project context and the spawn prompt | Put specifics in the prompt or `CLAUDE.md` |
| Relying on plan mode as a human approval step | Plans are auto-approved | Review the plan file yourself, or gate with a hook |
| Resuming a session and messaging old teammates | The lead talks to teammates that no longer exist | Spawn new teammates after `/resume` |
| Leaving a team running unattended | Wasted tokens on a wrong approach | Check transcripts and redirect early |

## Self-check

```quiz
[
  {"q": "What can teammates in an agent team do that ordinary subagents spawned without names cannot?", "options": ["Use a different model from the main session", "Message each other directly and coordinate through a shared task list", "Run with a restricted tool list", "Keep their own context window"], "answer": 1, "why": "Subagents also have their own context, tools and model. The defining difference is direct teammate-to-teammate messaging plus the shared task list."},
  {"q": "You enabled agent teams last week. Today a simple request made Claude spawn something that shows up as a teammate, though you asked for no team. Why?", "options": ["A bug; teammates need an explicit command", "While teams are enabled, a subagent that Claude names launches as a teammate, and Claude names subagents on its own", "Your `teammateMode` is set to `auto`", "The lead was in plan mode"], "answer": 1, "why": "Enabling the flag changes ordinary delegation: named subagents become teammates. Turn the flag off, per project, when you do not want that."},
  {"q": "A teammate spawned while the lead is in plan mode finishes its plan. What happens next by default?", "options": ["You are prompted to approve the plan", "The lead reads and critiques the plan before approving", "Claude Code approves the plan as soon as the request arrives and the teammate starts implementing", "The teammate stays in plan mode until you press Shift+Tab"], "answer": 2, "why": "Unless you changed that teammate's permission mode yourself, the approval is automatic. Teammate plan mode is not a human checkpoint."},
  {"q": "Which task is the best fit for an agent team?", "options": ["Rename a variable across 40 files", "A three-step migration where each step needs the previous step's output", "Investigating an outage with four plausible causes that should be tested against each other", "Summarising one long log file"], "answer": 2, "why": "Competing hypotheses benefit from parallel work plus teammates challenging each other. The other tasks are sequential, mechanical or need only a result, so a single session or a subagent is cheaper."},
  {"q": "Your `TeammateIdle` hook script exits with code 2 and prints a message to stderr. What is the effect?", "options": ["The teammate is shut down", "The teammate receives the message as feedback and keeps working", "The lead is asked for permission", "Nothing; only exit code 1 blocks"], "answer": 1, "why": "For `TeammateIdle`, exit code 2 feeds stderr back to the teammate and keeps it working, which is how you enforce a quality gate before it stops."}
]
```

## What was verified

- Checked against the official docs on 2026-12-06: `agent-teams`, `hooks` (the `TeammateIdle`, `TaskCreated` and `TaskCompleted` sections), `costs` (agent team token costs), `cli-reference` (`--teammate-mode`), `settings-reference` (`teammateMode`) and `sub-agents` (subagent names).
- Run locally with Claude Code 2.1.332: `claude --version` and `claude --help`. As the docs say, `--teammate-mode` does not appear in `claude --help`.
- Tested: `position_gate.py` was run with sample JSON on stdin. It exited 2 with the message when the position file was missing, 0 when the file existed, and 0 on non-JSON input. The `settings.local.json` example was checked to parse as JSON.
- **Not run:** steps 6 to 9. No interactive session was started, so team creation, the agent panel, messaging, the hook firing inside a real team and shutdown were not observed live. No tmux or iTerm2 split-pane mode was tried.
- Not in the current docs, so not taught here: a "delegate mode" for the lead. The docs describe telling the lead in plain language to wait for teammates instead.
