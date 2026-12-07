---
title: Permission modes and plan mode
module: Core control
order: 7
summary: Pick the right permission mode for a task, switch between modes, and use plan mode to review an approach before any file changes.
time: 30 min
level: Intermediate
docs: https://code.claude.com/docs/en/permission-modes, https://code.claude.com/docs/en/permissions, https://code.claude.com/docs/en/model-config, https://code.claude.com/docs/en/sub-agents, https://code.claude.com/docs/en/auto-mode-config, https://code.claude.com/docs/en/settings-reference
---

## The mental picture

A permission mode is the answer to one question: who approves an action before it runs? Plan mode is the mode where the answer for edits is "nobody yet": Claude surveys the site and hands you a drawing, and building starts only when you sign it.

```text
who approves?         mode                what runs without asking
-------------------   -----------------   ------------------------------------------
you, every time       default (Manual)    reads in your working directories
you, for commands     acceptEdits         + file edits, mkdir/touch/mv/cp and similar
nobody edits yet      plan                reads and exploration; edits wait for a plan
a classifier model    auto                everything, after a background safety check
your allowlist only   dontAsk             pre-approved tools; the rest is denied
nobody                bypassPermissions   everything (isolated containers only)

Shift+Tab:  auto -> default -> acceptEdits -> plan -> (bypassPermissions) -> (auto)
```

## What it is

A **permission mode** sets which actions run without a prompt. [Permission rules](06-permissions-settings.html) layer on top: deny rules block in every mode, and ask rules prompt in every mode.

| Mode | Status bar | Best for |
|---|---|---|
| `default` (alias `manual`) | `⏸ manual mode on` | Sensitive work, unfamiliar code |
| `acceptEdits` | `⏵⏵ accept edits on` | Iterating on code you review afterwards with `git diff` |
| `plan` | `⏸ plan mode on` | Exploring before changing anything |
| `auto` | `⏵⏵ auto mode on` | Long tasks with fewer prompts |
| `dontAsk` | `⏵⏵ don't ask on` | CI with an exact allowlist |
| `bypassPermissions` | `⏵⏵ bypass permissions on` | Disposable containers and VMs only |

A new terminal session takes its mode from the first of these that applies:

1. `--permission-mode <mode>` (or `--dangerously-skip-permissions`, which equals `bypassPermissions`).
2. `permissions.defaultMode` in a settings file.
3. The built-in default. With Claude Code v2.1.283 or later that is `auto` for interactive terminal and VS Code sessions, and `default` for `claude -p` and the Agent SDK (v2.1.302 or later).

During a session, `Shift+Tab` cycles modes. `dontAsk` is never in the cycle. `bypassPermissions` appears only if you enabled it at launch.

**Plan mode** tells Claude to research and propose without making changes. Claude reads files, runs shell commands to explore, and writes a plan, but does not edit your source until you approve. Three ways in:

- Press `Shift+Tab` until the status bar shows `⏸ plan mode on`.
- Prefix one prompt with `/plan`, for example `/plan fix the auth bug`.
- Start with `claude --permission-mode plan`.

When the plan is ready, Claude shows it and asks how to proceed:

| Option | Result |
|---|---|
| **Yes, and use auto mode** | Approves and continues in auto mode. Reads **Yes, auto-accept edits** when auto mode is unavailable |
| **Yes, manually approve edits** | Approves; you then review each edit individually |
| **No, keep planning** | Stays in plan mode; tell Claude what to change |

Press `Ctrl+G` at that prompt to open the plan in your default text editor and change it before Claude proceeds. Approving exits plan mode. Plan files are stored in `~/.claude/plans` unless you set `plansDirectory`.

## When to use it

The docs recommend plan mode for complex tasks, to avoid expensive rework when the first direction is wrong. The "skip it" rows below are this course's judgement, not a documented rule.

| Situation | Use plan mode? | Why |
|---|---|---|
| A change across several files or modules | Yes | You review the approach before paying for the edits |
| Code you do not know yet | Yes | Exploration is the point; nothing changes |
| A change you want to see before it touches disk | Yes | Edits stay blocked until approval |
| A one-line fix, a rename, a typo | No | The diff is faster to review than a plan |
| You can already describe the exact change | No | The plan would repeat your prompt |
| An agent team, on a tight budget | Carefully | The docs put teams at about 7x the tokens of a standard session when teammates plan |
| A hard safety boundary | No | Plan mode is a workflow, not a sandbox; see below |

## Worked example

You will plan a small feature, edit the plan, approve it, and watch the mode change.

1. Create a project.

```bash
mkdir -p ~/cc-scratch/planner && cd ~/cc-scratch/planner && git init -q
```

2. Create `wordcount.py`:

```python
import sys


def count_words(text):
    counts = {}
    for word in text.split():
        counts[word] = counts.get(word, 0) + 1
    return counts


if __name__ == "__main__":
    for word, n in sorted(count_words(sys.stdin.read()).items()):
        print(n, word)
```

3. Create `test_wordcount.py`:

```python
import unittest
from wordcount import count_words


class CountTest(unittest.TestCase):
    def test_counts(self):
        self.assertEqual(count_words("a b a"), {"a": 2, "b": 1})


if __name__ == "__main__":
    unittest.main()
```

4. Check the starting point. Expect `Ran 1 test` and `OK`.

```bash
python3 -m unittest -q
```

5. Start in plan mode. The status bar should read `⏸ plan mode on`.

```bash
claude --permission-mode plan
```

6. Ask: `Plan a --top N option that prints only the N most common words, with tests.` Watch what Claude does: it reads the two files and may run read-only commands. It should not edit anything. In another terminal, `git status` should show no modified files.

7. When the plan and the approval options appear, press `Ctrl+G`. Your editor opens the plan. Add a line such as `Treat words case-insensitively.` Save and close.

8. Choose **Yes, manually approve edits**. The status bar no longer shows plan mode, and Claude now asks before each edit. Approve them, then check the result. Expect more tests than before, all passing.

```bash
python3 -m unittest -q
```

9. Press `Shift+Tab` a few times and read the status bar after each press. Stop when it shows `⏸ plan mode on`, then press `Shift+Tab` again to leave.

10. Try the one-prompt form: `/plan add a --json output flag`. At the approval prompt choose **No, keep planning** and ask for a smaller plan, to see the loop.

## Going deeper

### What plan mode does with shell commands

The first matching case applies:

| Session | Commands during planning |
|---|---|
| Interactive terminal with bypass permissions available | Can run with neither classifier nor prompt |
| Auto mode available and `useAutoModeDuringPlan` on (the default) | The classifier reviews them; approved ones run, rejected ones are blocked |
| Otherwise | Anything outside the built-in read-only set prompts you |

Set `"useAutoModeDuringPlan": false` if you want a prompt for every non-read-only command while planning.

### Plan mode is not a security boundary

- If you launched with `--dangerously-skip-permissions`, `--permission-mode bypassPermissions` or `--allow-dangerously-skip-permissions`, edits and commands Claude attempts in plan mode can run without a prompt in an interactive terminal. Plan mode keeps its blocks in `-p`, the Agent SDK and the VS Code chat panel.
- A PreToolUse hook that returns `"allow"` cannot approve an edit while planning. It can still block.
- The sandbox's auto-allow mode does not widen approvals during planning.

### Keys at the approval prompt

With no approval prompt open, `Shift+Tab` leaves plan mode. At the approval prompt, `Shift+Tab` approves the plan. Press `Esc` first if you meant to leave.

### Settings worth knowing

```json
{
  "permissions": {
    "defaultMode": "plan"
  },
  "plansDirectory": "./plans",
  "showClearContextOnPlanAccept": true
}
```

- `defaultMode: "plan"` in `.claude/settings.json` makes a project's terminal sessions start in plan mode. The VS Code extension does not read project settings for the starting mode; set `claudeCode.initialPermissionMode` there.
- `plansDirectory` is resolved relative to the project root. A path that escapes the root falls back to `~/.claude/plans`.
- `showClearContextOnPlanAccept` adds a first option that approves the plan and clears the planning conversation, so implementation starts from the plan alone. Useful when exploration used a lot of context.
- The plan survives compaction: it is re-injected from disk.

### A stronger model for planning

The `opusplan` model alias uses `opus` while plan mode is active and switches to `sonnet` for execution. Select it with `/model opusplan` or `--model opusplan`. One cost to know: each model has its own prompt cache, so with `opusplan` every entry to or exit from plan mode is a model switch, and the next request re-reads the conversation uncached. Other mode changes are cache-safe. The cloud command `/ultraplan` has been removed; the docs say to use plan mode instead.

### Subagents during planning

Claude delegates research to built-in subagents so that file contents stay out of your main context:

| Subagent | Role | Tools |
|---|---|---|
| Explore | Searching and understanding code | Bash and MCP tools; no Edit, Write or NotebookEdit |
| Plan | Research during plan mode | Same restriction |

Both normally run on the parent conversation's model and start without your CLAUDE.md files, so restate a critical constraint in your request. A project subagent named `Explore` overrides the built-in one and may set a cheaper `model`. A deny rule `Agent(Plan)` or `Agent(Explore)` stops Claude starting that subagent. See [Subagents](10-subagents.html).

### Auto mode and its classifier

In auto mode a separate classifier model reviews actions before they run. The decision order is fixed:

1. Your allow, ask and deny rules resolve first, with a few exceptions (for example, writes to protected paths such as `.git` and `.claude` still go to the classifier).
2. Read-only actions and file edits in the working directory are approved.
3. Everything else goes to the classifier.
4. If it blocks, Claude receives the reason.

Things experienced users rely on:

- Blocked by default: `curl | bash`, sending sensitive data out, production deploys and migrations, force pushes, `git reset --hard` and similar, and more. Run `claude auto-mode defaults` to print the full lists as JSON.
- On entering auto mode, broad allow rules are dropped until you leave: `Bash(*)`, wildcarded interpreters such as `Bash(python*)`, package-manager run commands, and `Agent` rules. Narrow rules such as `Bash(npm test)` stay.
- "Don't push until I review" in the conversation is treated as a block signal, but it lives in the transcript and can be lost at compaction. Use a deny or ask rule for anything that matters.
- After 3 blocks in a row or 20 in a session, auto mode pauses and prompts return. Blocked actions are listed under **Recently blocked** in `/permissions`.
- Teach it your environment with `autoMode.environment` and `autoMode.allow` in `~/.claude/settings.json`. Keep `"$defaults"` in every list you set. The classifier ignores `autoMode` in project settings.
- Availability depends on model and provider; older models such as Sonnet 4.5 and Haiku 4.5 are not supported. An organisation can remove it with `permissions.disableAutoMode` set to `"disable"`.
- Classifier requests count toward token usage on Enterprise plans and API or cloud-provider accounts.

### Non-interactive runs

`claude -p` starts in Manual mode and has nobody to prompt, so calls that need approval are denied. Either list tools or choose auto:

```bash
claude -p "run the test suite" --permission-mode dontAsk --allowedTools "Bash(python3 -m unittest *)" "Read"
```

```bash
claude -p "run the tests and fix any failures" --permission-mode auto
```

More in [Headless mode](17-headless.html).

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| Assuming a new session starts in Manual mode | On current versions interactive sessions start in auto | Read the status bar; set `defaultMode` or pass `--permission-mode manual` |
| Pressing `Shift+Tab` at the plan approval prompt to "go back" | The plan is approved | Press `Esc`, then `Shift+Tab` |
| Relying on plan mode while bypass permissions is enabled | Edits can run before approval | Do not enable bypass on a machine you care about |
| `"defaultMode": "auto"` in a project settings file | Ignored | Put it in `~/.claude/settings.json` |
| Planning a trivial change | Extra turns and tokens for no review value | Ask directly and read the diff |
| Using `opusplan` and toggling plan mode often | A cache miss on every toggle | Plan once, then execute |
| Typing "think harder" to get a better plan | It is ordinary prompt text | Raise effort with `/effort`, or include `ultrathink` for one turn |
| Trying to reach `bypassPermissions` mid-session | It is not in the cycle | It must be enabled at launch |

## Self-check

```quiz
[
  {"q": "You start `claude` with no flags and no `defaultMode` on v2.1.283 or later, in a terminal. Which mode are you in?", "options": ["Manual (`default`)", "Plan", "Auto, if auto mode is available to the session", "acceptEdits"], "answer": 2, "why": "Auto is the built-in starting mode for interactive terminal and VS Code sessions on current versions. If auto mode is unavailable the session starts in Manual instead."},
  {"q": "In plan mode with the default settings and auto mode available, Claude wants to run `npm test`. What happens?", "options": ["It is always refused", "You are always prompted", "The classifier reviews it; if approved it runs", "It runs with no check at all"], "answer": 2, "why": "`useAutoModeDuringPlan` is on by default, so the classifier reviews shell commands during planning instead of prompting you."},
  {"q": "The plan approval prompt is open and you want to change the plan's wording yourself. What do you press?", "options": ["`Shift+Tab`", "`Ctrl+G`", "`Esc` twice", "`Tab`"], "answer": 1, "why": "`Ctrl+G` opens the proposed plan in your default text editor. `Shift+Tab` at that prompt approves the plan."},
  {"q": "Why can `opusplan` make entering and leaving plan mode more expensive than with a single model?", "options": ["Plan mode disables prompt caching", "Each toggle switches model, and each model has its own prompt cache", "Opus cannot read files", "The plan file is re-uploaded"], "answer": 1, "why": "Mode changes are normally cache-safe, but `opusplan` swaps between Opus and Sonnet, and a model switch recomputes the whole request."},
  {"q": "You tell Claude in auto mode 'do not push until I review'. Why do the docs still recommend a rule for important cases?", "options": ["The classifier ignores conversation", "The boundary is re-read from the transcript and can be lost when the conversation compacts", "Rules are faster", "Auto mode cannot push"], "answer": 1, "why": "Stated boundaries are not stored as rules. A deny or ask rule is enforced by Claude Code regardless of what remains in context."},
  {"q": "A `claude -p` run with no permission flags needs to run a shell command that is not read-only. What happens?", "options": ["It prompts in the terminal", "The call is denied, because the run starts in Manual mode with nobody to answer", "It runs, because `-p` implies bypass", "The run starts in auto mode"], "answer": 1, "why": "Since v2.1.302 non-interactive runs start in Manual mode. Approve calls with `--allowedTools`, or pass `--permission-mode auto`."}
]
```

## What was verified

- **Docs checked on 2026-12-06:** `permission-modes`, `permissions` (hook approvals in plan mode, sandbox interaction), `model-config` (`opusplan`, effort), `prompt-caching` (changing permission mode), `sub-agents` (built-in subagents, what loads at startup), `auto-mode-config`, `settings-reference` (`plansDirectory`, `showClearContextOnPlanAccept`, `useAutoModeDuringPlan`, `permissions.defaultMode`), `commands` (`/plan`, `/ultraplan`), `costs` (agent team figure) and `cli-reference`.
- **Run locally** with `claude --version` 2.1.332: `claude --help` (confirmed `--permission-mode` with choices `acceptEdits`, `auto`, `bypassPermissions`, `manual`, `dontAsk`, `plan`, plus `--dangerously-skip-permissions` and `--allow-dangerously-skip-permissions`) and `claude auto-mode --help` (confirmed the `defaults`, `config`, `critique` and `reset` subcommands). The scratch project's test in step 4 passed, and the settings example was validated with `python3 -I -m json.tool`.
- **Not run:** every interactive step (5 to 10): the status bar text, the `Shift+Tab` cycle, the approval options, `Ctrl+G`, and `/plan`. Their wording is taken from the docs. `claude auto-mode defaults`, both `claude -p` examples, `opusplan` and auto mode itself were not run.
- **Not confirmed:** the docs do not state how plan files inside `~/.claude/plans` are named, and they give no explicit guidance on when planning is not worth it; that table row is labelled as judgement.
