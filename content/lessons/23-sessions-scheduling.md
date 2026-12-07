---
title: Sessions and scheduled work
module: Scale and automate
order: 23
summary: Name, resume, branch and export sessions, then pick the right way to run a prompt on a schedule and keep it safe when nobody is watching.
time: 35 min
level: Intermediate
docs: https://code.claude.com/docs/en/sessions, https://code.claude.com/docs/en/scheduled-tasks, https://code.claude.com/docs/en/routines, https://code.claude.com/docs/en/desktop-scheduled-tasks, https://code.claude.com/docs/en/agent-view
---

## The mental picture

A session is a notebook. Claude Code writes every message and tool result into it as you work. You can label the notebook, put it down, pick it up later, or photocopy it and continue in the copy. A schedule is a sticky note on a notebook that says "do this again at 9".

```text
 notebook (session)          photocopy (branch)
 "parser-plan"  ------------> "regex-idea"
     |   resume later             |  goes its own way
     v                            v
  same history                 same history up to the copy point

 where the sticky note lives decides how long it survives:
   /loop            in this session        needs the session running
   Desktop task     in the desktop app     needs the app open, machine awake
   cloud task       in your claude.ai acct needs nothing of yours running
```

Both notebooks sit on the same desk. A branch copies the conversation, not your files.

## What it is

A **session** is a saved conversation tied to a project directory. The CLI stores each one as a JSONL transcript at `~/.claude/projects/<project>/<session-id>.jsonl`, where `<project>` is your working directory path with non-alphanumeric characters replaced by `-`. Transcripts are deleted after 30 days by default; the `cleanupPeriodDays` setting changes that. The file format is internal and changes between versions, so do not parse it in scripts.

| You want to | Use |
| --- | --- |
| Name a session at start | `claude -n parser-plan` (`--name`) |
| Name or rename mid-session | `/rename parser-plan` |
| Reopen the most recent session here | `claude --continue` (`-c`) |
| Pick from a list | `claude --resume` or `/resume` |
| Reopen a specific one | `claude --resume <name-or-id>` or `/resume <name>` |
| Copy the conversation and switch into the copy | `/branch [name]`, or `claude --continue --fork-session` from the shell |
| Copy the conversation into a background session and stay here | `/fork [prompt]` |
| Send this session to the background | `/background [prompt]` (alias `/bg`) |
| Ask about the session without adding to it | `/btw <question>` |
| Save a readable transcript | `/export [filename]` |

**Side questions.** `/btw` answers from what is already in context and never enters the conversation history. It has no tool access, gives one response, and works while Claude is busy with a turn.

**Background sessions and agent view.** A background session is a full conversation that keeps running with no terminal attached. `claude agents` opens agent view, one screen listing every background session and whether it is working, waiting for you, or done. From the shell, `claude attach <id>`, `claude logs <id>`, `claude stop <id>` and `claude rm <id>` manage them. Agent view is in research preview. [Worktrees and parallel sessions](16-worktrees-parallel.html) covers running several at once.

**Checkpoints, sessions and git** solve different problems:

| | Checkpoint | Session | Git |
| --- | --- | --- | --- |
| Holds | File snapshots per prompt | The conversation | Your code history |
| Undo with | `/rewind` | `/resume`, `/branch` | `git` commands |
| Scope | One session, local | One machine, default 30 days | Permanent, shared |
| Misses | Files only Bash changed | File contents | The conversation |

Checkpoint detail is in [Working well](03-working-well.html).

**Scheduling** comes in three built-in forms. This table follows the comparison in the docs:

| | `/loop` | Desktop scheduled task | Cloud scheduled task |
| --- | --- | --- | --- |
| Runs on | Your machine, in this session | Your machine, new session each run | Anthropic cloud, fresh clone |
| Needs | Session running and idle | App open, computer awake | Nothing local |
| Minimum interval | 1 minute | 1 hour in the forms, 1 minute when Claude sets it | 1 hour |
| Local files | Yes | Yes | No |
| Permissions | Inherits the session | Mode set per task | Auto mode by default |
| Created with | `/loop`, or ask Claude | Desktop app | `/schedule`, the web, Desktop app |

Cloud scheduled tasks were called routines. The old name survives in the `/routines` alias and the `claude.ai/code/routines` address. They are in research preview and need a claude.ai subscription login.

## When to use it

| Situation | Use | Why |
| --- | --- | --- |
| Try a risky idea without losing the current thread | `/branch` | The original stays intact and resumable |
| Hand a side task to a copy and keep working | `/fork` | The copy runs as a background session |
| "What was that file called?" mid-task | `/btw` | Costs little, adds nothing to context |
| Poll a build for the next hour | `/loop 5m ...` | Quick, dies with the session |
| Daily job that reads uncommitted local files | Desktop task | Runs against your real working directory |
| Nightly job that must run with the laptop closed | Cloud task | No machine of yours involved |
| Schedule that belongs with the repo's CI config | GitHub Actions `schedule` | See [GitHub and CI](19-github-ci.html) |
| You already run cron and want full control of flags | cron plus `claude -p` | See [Headless mode](17-headless.html) |
| React to an event the moment it happens | Not a schedule | The docs point to channels or a GitHub trigger instead of polling |

## Worked example

You will name a session, branch it, return to the original, then start and cancel a recurring check. Nothing here needs a git repository.

1. Make a scratch folder and start a named session.

```bash
mkdir session-lab && cd session-lab
```

```bash
claude -n parser-plan
```

The name `parser-plan` appears in the prompt box.

2. Give the session some history.

```text
Create notes.txt listing three ways to parse one CSV line in Python. One line each. No code.
```

Approve the file write. `notes.txt` now has three lines.

3. Branch to try an alternative.

```text
/branch regex-idea
```

The confirmation prints two session IDs: the branch you are now in, and the original. Then, in the branch:

```text
Add a fourth line to notes.txt about using a regular expression.
```

4. Ask a side question.

```text
/btw which file have you edited so far?
```

An overlay shows the answer. Press `Esc` to dismiss it. Nothing was added to the conversation.

5. Return to the original.

```text
/resume parser-plan
```

Now ask `How many approaches did you write in notes.txt? Answer from memory, do not read the file.` The original conversation says three. Run `!cat notes.txt` and you see four lines. The conversation branched; the file did not.

6. Start a short recurring check.

```text
/loop 1m read notes.txt and tell me in one line how many lines it has
```

Claude converts the interval to a cron expression, schedules it, and confirms the cadence and an 8-character job ID. Wait about two minutes. The prompt fires between your turns. Runs can start a little late: Claude Code deliberately offsets recurring tasks.

7. List, then cancel.

```text
what scheduled tasks do I have?
```

Claude calls `CronList` and shows the task with its next run time.

```text
cancel the notes.txt loop
```

Claude calls `CronDelete`. Ask for the list again and it is empty. `Esc` would not have stopped this loop; that only works for loops with no fixed interval.

8. Export and leave.

```text
/export parser-plan.txt
```

Exit with `/exit`. Back in the shell, check the file exists, then reopen the session by name:

```bash
claude --resume parser-plan
```

Your history is back. Exit again when done.

## Going deeper

### How resume finds a session

`claude --continue` takes the most recent session in the current directory. It skips sessions created with `claude -p` or the Agent SDK, and sessions whose first prompt was `/loop`. You can still reach those with `claude --resume <session-id>`, which works from any directory. An ambiguous name opens the picker with the name as a search term when given to `claude --resume`; `/resume <name>` reports an error instead.

In the picker, `Space` previews, `Ctrl+R` renames, `Ctrl+B` filters to the current git branch, `Ctrl+W` widens to all worktrees and `Ctrl+A` to all projects.

### What resume does not restore

Launch flags are not saved. Pass `--mcp-config`, `--plugin-dir`, `--add-dir`, `--settings`, `--fallback-model`, `--tools`, `--allowedTools` and `--disallowedTools` again. A session that ended in `bypassPermissions` does not come back in that mode.

### Two writers, one transcript

If you resume the same session in two terminals, both write to one file and messages can go missing later. Add `--fork-session` to each command so each gets its own ID. Note that `/branch` keeps "allow for this session" permission grants because it stays in the same process, while `--fork-session` starts a new process without them.

### /loop rules

| Rule | Value |
| --- | --- |
| Interval units | `s`, `m`, `h`, `d`; seconds round up to a minute |
| No interval given | Claude picks a delay from one minute to one hour each time |
| No prompt given | A built-in maintenance prompt, or your `.claude/loop.md` |
| Tasks per session | Up to 50 |
| Recurring task expiry | 30 days after creation (7 days before v2.1.330) |
| Missed fires | No catch-up; fires once when Claude is idle again |
| Time zone | Your local time |
| Off switch | `CLAUDE_CODE_DISABLE_CRON=1` |

For a one-time reminder, skip `/loop` and say it: `in 45 minutes, check whether the tests passed`. Tasks are restored when you resume the session, except expired ones and one-shots whose time has passed. Running `/background` carries `/loop` tasks into the background session, so they keep firing with no terminal open.

### Cloud task limits

Cron expressions that run more than once an hour are rejected, and a bare five-field expression is read in UTC. Per-hour caps apply on top of your normal usage: 100 scheduled runs per account, and 30 manual or API-triggered starts per task. If your GitHub connection is missing, runs are skipped for up to 72 hours, then the task turns itself off. Manage tasks with `/schedule list`, `/schedule update` and `/schedule run`.

### Desktop task behaviour

If the computer slept through runs, the app starts exactly one catch-up run for the most recent miss in the last seven days. A 9am task may therefore run at 11pm. Say in the prompt what to do when it is late.

### Compared with cron and GitHub Actions

Operating-system cron plus `claude -p` is something you assemble yourself: you own logging, credentials, retries and limits. For runs nobody can answer, the docs give `--permission-prompts none`, which denies anything that would otherwise prompt. GitHub Actions schedules run only from the default branch, and in public repositories GitHub disables them after 60 days without repository activity.

### Safety for unattended runs

- Give the task the fewest repositories, connectors and network hosts it needs. Cloud tasks include every connected connector by default; remove the extras.
- Write a self-contained prompt that states what success looks like and where results go. A scheduled run cannot ask you a question.
- Text sent to a cloud task's API endpoint arrives labelled as untrusted data. The saved prompt must refer to it explicitly before Claude acts on it.
- Cloud tasks act as you: commits, pull requests and connector actions carry your identity. Use branch protection to limit where pushes can land.
- For a Desktop task, click **Run now** once and watch for permission prompts before trusting the schedule.
- The API trigger token is shown once. Store it in a secret manager, never in the repository.

More on permissions in [Security](20-security.html).

## Common mistakes

| Mistake | What happens | Fix |
| --- | --- | --- |
| Expecting `/branch` to give you separate files | Both conversations edit the same working directory | Use a worktree, or `/fork`, whose copy is told to make its own worktree in a git repository |
| Confusing `/branch` and `/fork` | You switch conversations when you meant to stay, or the reverse | `/branch` moves you into the copy; `/fork` leaves you here |
| Pressing `Esc` to stop `/loop 5m ...` | Nothing; the loop keeps firing | Ask Claude to cancel it |
| Closing the terminal with a loop running | The task stops firing | `/background` first, or use a Desktop or cloud task |
| Writing a cloud cron in local time | Runs at the wrong hour | Bare expressions are UTC |
| Deleting a background session with `claude rm` to erase it | The transcript stays on disk | `claude purge` removes a project's local state |

## Self-check

```quiz
[
  {"q": "You run `/branch try-b`, edit a file in the branch, then `/resume` the original session. What does the original see?", "options": ["The old conversation and the old file contents", "The old conversation, but the file as the branch left it", "The branch's conversation and the new file contents", "An error, because the file changed underneath it"], "answer": 1, "why": "Branching copies the conversation only. Both sessions work in the same directory, so file edits are shared."},
  {"q": "You need a check to run every night at 02:00 while your laptop is shut. Which option fits?", "options": ["`/loop` in a session you leave open", "A Desktop scheduled task", "A cloud scheduled task", "`/btw` with a reminder"], "answer": 2, "why": "Only cloud scheduled tasks run without your machine. `/loop` needs a running session and Desktop tasks need the app open and the computer awake."},
  {"q": "You started `/loop 10m check the deploy` and want it to stop. What works?", "options": ["Press `Esc` on an empty prompt", "Press `Ctrl+C` while Claude is idle", "Ask Claude to cancel the task", "Run `/clear`"], "answer": 2, "why": "A fixed-interval loop is a scheduled task. `Esc` and `Ctrl+C` only stop self-paced loops; a fixed one is cancelled by asking Claude, which calls `CronDelete`."},
  {"q": "Why is `/btw` cheaper on context than asking the same question as a normal prompt?", "options": ["It uses a smaller model", "The question and answer never enter the conversation history", "It compacts the conversation first", "It runs in a subagent with its own tools"], "answer": 1, "why": "A side question is answered from existing context and kept out of the history. It has no tool access and is not a subagent."},
  {"q": "A recurring `/loop` task has been running in a long-lived background session. What bounds how long it can keep firing?", "options": ["Nothing; it runs until cancelled", "It expires 30 days after creation", "It stops after 50 runs", "It stops when the transcript is 30 days old"], "answer": 1, "why": "Recurring session-scoped tasks expire 30 days after creation, firing once more and then deleting themselves. Fifty is the cap on tasks per session, not runs."},
  {"q": "You resume a session that was started with `--mcp-config tools.json --add-dir ../shared`. What should you do?", "options": ["Nothing; flags are stored in the transcript", "Pass both flags again on the resume command", "Run `/rename` so the flags reload", "Use `--fork-session` to copy the flags"], "answer": 1, "why": "Launch flags such as `--mcp-config` and `--add-dir` are not restored on resume, so you pass them again."}
]
```

## What was verified

Checked on 2026-12-06 against these doc pages: `sessions`, `scheduled-tasks`, `routines`, `desktop-scheduled-tasks`, `agent-view`, `commands`, `cli-reference`, `interactive-mode` (the `/btw` section), `checkpointing`, `claude-directory` (retention), `headless` and `github-actions` (schedule section).

Run locally with Claude Code 2.1.332:

- `claude --version`
- `claude --help`, which confirmed `-n/--name`, `-c/--continue`, `-r/--resume`, `--fork-session`, `--bg/--background`, `--no-session-persistence` and `--permission-prompts`.

**Not** run:

- No interactive session was started, so the worked example (`/branch`, `/btw`, `/resume`, `/loop`, `/export`) is written from the docs and its exact on-screen wording is untested.
- `claude -p`, `claude agents`, `/fork`, `/background` and `/schedule` were not run.
- No Desktop or cloud scheduled task was created; their limits and the 72-hour GitHub rule are quoted from the docs. Cloud scheduled tasks and agent view are research previews, so recheck their numbers before relying on them.
- The statement that a branch shares your working directory follows from the docs saying `/branch` copies the transcript within the same process; it was not tested.
