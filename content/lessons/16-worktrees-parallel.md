---
title: Worktrees and parallel sessions
module: Scale and automate
order: 16
summary: Run several Claude Code sessions at once without their edits colliding, using git worktrees, named sessions and background sessions.
time: 35 min
level: Advanced
docs: https://code.claude.com/docs/en/worktrees, https://code.claude.com/docs/en/agents, https://code.claude.com/docs/en/sessions, https://code.claude.com/docs/en/agent-view
---

## The mental picture

One checkout is one desk. Two people cannot both rearrange the same desk. A git worktree is a second desk in the same office: its own files and its own branch, but the same filing cabinet (the repository history).

```text
my-app/                          main checkout, branch main      <- you
  .git/                          shared history, shared by every worktree
  .claude/worktrees/
    fix-login/                   branch worktree-fix-login       <- session A
    add-export/                  branch worktree-add-export      <- session B
```

Each session edits its own desk. Nothing collides until you merge, and merging is a step you control.

## What it is

A **git worktree** is an extra working directory attached to one repository. Claude Code can create one for a session, for a subagent, or for a background session.

| Way to get isolation | How | Where the files go | Who cleans up |
|---|---|---|---|
| By hand | `git worktree add ../app-fix -b fix`, then `cd` and `claude` | Wherever you say | You, with `git worktree remove` |
| `--worktree` / `-w` flag | `claude -w fix-login` | `<repo>/.claude/worktrees/fix-login`, branch `worktree-fix-login` | Claude Code asks or removes on exit (interactive only) |
| Ask mid-session | "work in a worktree" (Claude uses the `EnterWorktree` tool) | `.claude/worktrees/` | Same as above |
| Subagent | `isolation: worktree` in the subagent's frontmatter | `.claude/worktrees/` | Removed if untouched, otherwise a periodic sweep |
| Background session | `claude --bg "task"` or agent view (`claude agents`) | Moves into a worktree before its first edit | Deleted with the session, or the sweep |
| Desktop app | Turn on **Worktree** before starting a session | `<project>/.claude/worktrees/` by default | The app, when the session is archived |

Three related tools are not isolation by themselves:

- **Session names.** `claude -n auth-refactor` or `/rename auth-refactor` lets you return with `claude --resume auth-refactor` or `/resume auth-refactor`.
- **`/batch <instruction>`.** A bundled skill that splits one large change into 5 to 30 units, shows you the plan, then runs one background subagent per unit, each in its own worktree.
- **Cloud sessions.** `claude --cloud "task"` starts a session on Anthropic's infrastructure from your repository's GitHub remote. `claude --teleport` pulls one back into your terminal.
- **Projects.** At `claude.ai/code` or in the desktop app, one conversation starts and tracks parallel cloud threads for you, each on its own branch, so they need no worktrees. A thread you ask to run on your computer through `claude remote-control --spawn worktree` gets one. See [Projects](24-projects.html).

## When to use it

| Situation | Use it? | Why |
|---|---|---|
| Two unrelated tasks in one repository, both editing files | Yes, one worktree each | Separate files and branches, so no half-finished state leaks across |
| One session writes, another only reads and reviews | A worktree is optional | A reader cannot collide. A fresh session is a better reviewer because it did not watch the code being written |
| The same mechanical change across many files | `/batch`, or a script (see [Headless mode](17-headless.html)) | One unit per worktree, each verified separately |
| A side question that would flood your context | No, use a [subagent](10-subagents.html) | That is a context problem, not a file problem |
| Workers that must talk to each other | No, see [Agent teams](11-agent-teams.html) | Teams share a task list. Teammates are not isolated in worktrees, so you partition files yourself |
| A tiny fix while another session is mid-task | Yes | `claude -w hotfix` costs seconds |
| A directory that is not a git repository | No, unless you configure a `WorktreeCreate` hook | `--worktree` needs git or the hook |

The rule under all of this: **one writer per set of files**. Worktrees enforce it with the file system. Without them you enforce it with discipline.

## Worked example

You need git and Claude Code. Use a scratch repository so nothing real is at risk.

1. Create a repository with one commit.

```bash
mkdir wt-demo && cd wt-demo && git init -b main
```

```bash
printf 'def greet(name):\n    return "Hello, " + name\n' > greet.py
```

```bash
printf '.claude/worktrees/\n' > .gitignore
```

```bash
git add -A && git commit -m "Initial commit"
```

The `.gitignore` line keeps worktree contents from showing up as untracked files in the main checkout.

2. Make a worktree by hand, to see what one is.

```bash
git worktree add ../wt-demo-es -b greet-es
```

```bash
git worktree list
```

You see two lines: `wt-demo` on `[main]` and `wt-demo-es` on `[greet-es]`, both at the same commit. Remove it again:

```bash
git worktree remove ../wt-demo-es && git branch -d greet-es
```

3. Run `claude` once in `wt-demo` and accept the workspace trust dialog, then exit. An interactive `--worktree` run exits with an error in a directory you have not trusted yet.

4. Let Claude Code create the worktree. In terminal A:

```bash
claude -w spanish -n spanish
```

Ask: `Add greet_es(name) to greet.py that returns "Hola, " + name. Commit it.` In terminal B, from `wt-demo` again:

```bash
claude -w shout -n shout
```

Ask: `Add shout(name) to greet.py that returns greet(name).upper() + "!". Commit it.`

Both sessions edit `greet.py` at the same time. Neither sees the other's change.

5. In a third terminal, look at the result.

```bash
git worktree list
```

You see three entries: the main checkout, `.claude/worktrees/spanish` on `[worktree-spanish]` and `.claude/worktrees/shout` on `[worktree-shout]`. `greet.py` in the main checkout is unchanged.

6. Exit both sessions. Because each has a name and new commits, Claude Code asks whether to keep or remove the worktree. Choose **keep**.

7. Merge, which is where the two changes finally meet.

```bash
git merge worktree-spanish
```

```bash
git merge worktree-shout
```

The second merge may report a conflict, because both branches appended to the end of the same file. That is the point of the exercise: isolation postpones the conflict to a moment you choose. Resolve it by hand, or run `claude` in the main checkout and ask it to resolve the merge.

8. Clean up.

```bash
git worktree remove .claude/worktrees/spanish && git worktree remove .claude/worktrees/shout
```

```bash
git branch -D worktree-spanish worktree-shout
```

To go back into a kept worktree instead, run `claude --worktree spanish --resume spanish` from the main checkout.

## Going deeper

### What a new worktree starts from

By default the worktree branches from the repository's **default branch on the remote**, not from what you have checked out. Unpushed commits on your feature branch are not there. If no remote is configured it falls back to your local `HEAD`, which is why the worked example behaves as you expect. To always branch from current work, set this in settings:

```json
{
  "worktree": {
    "baseRef": "head"
  }
}
```

The only values are `"fresh"` (default) and `"head"`. For a specific existing branch, use `git worktree add` yourself. To start from a pull request, pass its number: `claude --worktree "#1234"` creates `.claude/worktrees/pr-1234`.

### Untracked files: `.worktreeinclude`

A worktree is a fresh checkout, so gitignored files such as `.env` are missing. Put a `.worktreeinclude` file in the project root, in `.gitignore` syntax:

```text
.env
.env.local
config/secrets.json
```

Only files that match a pattern and are also gitignored are copied. It copies rather than links, so keep it to small files and reinstall dependencies inside the worktree.

### Cleanup rules are different for each kind of run

| Run | What happens to the worktree |
|---|---|
| Interactive, unnamed, no changes | Removed with its branch, no prompt |
| Interactive, named, or with changes or commits | You are asked to keep or remove |
| `claude -p --worktree` | Never cleaned up, and left locked. Run `git worktree unlock <path>` then `git worktree remove <path>` |
| Subagent with `isolation: worktree` | Removed at once if clean. Otherwise kept until the sweep |
| Background session | Deleted with the session. The sweep handles leftovers older than `cleanupPeriodDays` |

Gitignored files do not count as work. A `.env` you edited inside a worktree is deleted with it.

### Isolation is enforced, with one hole

A session started with `--worktree`, or moved by `EnterWorktree`, is blocked from editing paths in the main checkout with `Edit` or `Write`, from running shell commands whose working directory is the main checkout, and from redirecting git there (`git -C`, `GIT_DIR`). The checks read paths and command text. They do not track what a shell command writes, so `cp file ../../..` is governed only by your normal [permissions](06-permissions-settings.html) and sandbox.

### What is shared anyway

- The `.git` directory. Commits, branches and stashes are visible from every worktree.
- "Yes, and don't ask again" approvals. They are saved to the main checkout's `.claude/settings.local.json` and apply to every worktree.
- `${CLAUDE_PROJECT_DIR}` in [hooks](13-hooks.html). After Claude enters a worktree it still points at the directory where the session started. A hook that needs the worktree path must read `cwd` from its JSON input.
- A subagent in its own worktree takes its instruction files from the main conversation, not from the worktree's branch.

### Resuming finds the worktree for you

`claude --resume <id>` looks in the current project and its worktrees first, then every other project on the machine. A session that ended inside its worktree is returned to it, including with `claude -p --resume`. Launch flags are not restored: pass `--allowedTools`, `--mcp-config`, `--add-dir` and `--settings` again. `--fork-session` starts the copy in the directory you launched from and leaves the original worktree alone.

### Hooks for other version control systems

A `WorktreeCreate` hook replaces the git logic. It receives a `name` on stdin and must print the path of the directory it created as the last line of stdout. Pair it with `WorktreeRemove`. When the hook is in charge, `.worktreeinclude` is not processed, and Claude Code never deletes a branch the hook made.

### Patterns that hold up

- **Writer and reviewer.** Session A implements in a worktree. Session B, started fresh, reviews the branch (`/code-review worktree-spanish`) without having seen A's reasoning. You carry findings back to A.
- **Fan-out.** Split by file ownership, never by "half the work each". Give each unit a check it can run. Try three units before thirty.
- **Background dispatch.** `claude --bg --name flaky-test "investigate the flaky test"` returns at once. `claude agents` lists sessions, `claude attach <id>`, `claude logs <id>`, `claude stop <id>` and `claude rm <id>` manage them. Agent view is a research preview, and `--bg` cannot be combined with `-p`.

Every parallel session uses your quota independently. Ten at once spend roughly ten times as fast.

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| Two sessions in the same checkout editing the same files | Each overwrites or misreads the other's half-finished work | One worktree per writer |
| Expecting the worktree to contain your unpushed work | It starts from the remote default branch | Push first, or set `worktree.baseRef` to `"head"` |
| Forgetting `.env` | Tests fail inside the worktree | Add `.worktreeinclude` |
| Not ignoring `.claude/worktrees/` | The main checkout shows piles of untracked files | Add it to `.gitignore` |
| Choosing "remove" with uncommitted work | The directory and branch are deleted, work included | Commit first, or choose keep |
| Scripting `claude -p --worktree` and never cleaning up | Locked worktrees pile up | `git worktree unlock`, then `git worktree remove` |
| Using a hook path built from `${CLAUDE_PROJECT_DIR}` to reach edited files | The hook inspects the main checkout | Read `cwd` from the hook input |
| Splitting work so two units touch one file | Merge conflicts at the end | Partition by file set before you start |

## Self-check

```quiz
[
  {"q": "You run `claude -w fix-login` in a repository with a remote, while on a feature branch with two unpushed commits. What does the new worktree contain by default?", "options": ["Your feature branch including the unpushed commits", "The remote's default branch, without your unpushed commits", "An empty directory until Claude copies files in"], "answer": 1, "why": "The default `worktree.baseRef` is `fresh`, which branches from the default branch on the remote. Set it to `head` to branch from your current work."},
  {"q": "Which run leaves its worktree behind, locked, for you to remove?", "options": ["An unnamed interactive session with no changes", "A subagent with `isolation: worktree` that changed nothing", "A non-interactive `claude -p --worktree` run"], "answer": 2, "why": "A `-p` run has no exit prompt, so Claude Code does not clean up, and the lock taken at creation stays until a later sweep or until you unlock and remove it."},
  {"q": "A hook command uses `${CLAUDE_PROJECT_DIR}/src` to lint the files Claude just edited. The session is inside a worktree. What goes wrong?", "options": ["Nothing, the variable follows the session", "The hook lints the main checkout, because the variable stays at the directory where the session started", "Hooks do not run inside worktrees"], "answer": 1, "why": "`${CLAUDE_PROJECT_DIR}` does not follow the worktree. The `cwd` field in the hook input does."},
  {"q": "What does `.worktreeinclude` copy into a new worktree?", "options": ["Every file listed in it", "Files that match a pattern and are also gitignored", "Only tracked files that changed since the last commit"], "answer": 1, "why": "Tracked files arrive through the checkout itself, so only gitignored files that match are copied."},
  {"q": "Two agents must each change half of the call sites of one function, and several call sites are in the same file. What is the sound way to split the work?", "options": ["By alphabetical order of call site", "By file, so each file has exactly one writer", "Let both edit and rely on worktrees to merge it"], "answer": 1, "why": "Worktrees postpone conflicts, they do not resolve them. Partitioning by file set means the branches merge cleanly."},
  {"q": "Why is a second, fresh session a better reviewer than asking the writing session to review itself?", "options": ["It uses a larger model", "It has not seen the writer's reasoning, so it judges the code as written", "It can edit files the writer cannot"], "answer": 1, "why": "Independence is the value. The fresh session has only the code and your instructions, not the chain of decisions that led there."}
]
```

## What was verified

- Checked on 2026-12-06 against these doc pages: `worktrees`, `agents`, `agent-view`, `sessions`, `sub-agents` (the `isolation` field), `hooks` (`WorktreeCreate`, `WorktreeRemove`), `commands` (`/batch`, `/rename`, `/resume`), `cli-reference`, `claude-code-on-the-web`, `desktop` and `best-practices`.
- Run locally with `claude --version` 2.1.332 and git 2.56: `claude --help`, to confirm `-w/--worktree`, `--tmux`, `-n/--name`, `-r/--resume`, `--fork-session`, `--bg`, `--cloud` and `--teleport` exist, plus the `agents`, `attach`, `logs`, `stop` and `rm` subcommands. Steps 1 and 2 of the worked example (the plain git commands) were run in a scratch repository and produced the output described.
- Not run: any interactive `claude` session, so steps 3 to 8, the exit prompts, the isolation checks, `.worktreeinclude`, `worktree.baseRef`, background sessions, cloud sessions, the desktop app and `/batch` are described from the docs only. Whether step 7 conflicts depends on what each session writes.
