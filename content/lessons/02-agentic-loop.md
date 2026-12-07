---
title: The agentic loop
module: Start here
order: 2
summary: How Claude Code actually works: the gather, act, verify loop, the built-in tools, what fills the context window, how sessions are saved and resumed, and how to pick a model.
time: 30 min
level: Beginner
docs: https://code.claude.com/docs/en/how-claude-code-works, https://code.claude.com/docs/en/tools-reference, https://code.claude.com/docs/en/context-window, https://code.claude.com/docs/en/sessions, https://code.claude.com/docs/en/model-config
---

## The mental picture

A chat assistant answers once and stops. Claude Code keeps going. It looks at your project, does something, checks the result, and decides what to do next. That cycle is the **agentic loop**.

```text
            your prompt
                 |
                 v
   +---------------------------+
   |  1. gather context        |  read files, search, look at git state
   |  2. take action           |  edit files, run commands
   |  3. verify results        |  run tests, read the output
   +---------------------------+
        |               ^
        | not done yet  |      you can press Esc at any point
        +---------------+      to interrupt and redirect
                 |
                 v  done
           final answer
```

Two parts make this work. The **model** does the reasoning. The **harness** is Claude Code itself: the program around the model that supplies tools, manages context, and asks for permission. A **tool** is one thing the model can ask the harness to do, such as reading a file or running a shell command.

Think of a mechanic. They do not fix a car from a description alone. They look, try something, start the engine, and listen. The three phases blend together, and a simple question may only need the first one.

## What it is

### The built-in tools

Every step of the loop is a tool call. These are the ones you will see most.

| Tool | What it does | Asks permission |
|---|---|---|
| `Read` | Reads a file. Also images, PDFs and notebooks | No |
| `Edit` | Makes a targeted change to a file | Yes |
| `Write` | Creates or overwrites a file | Yes |
| `Bash` | Runs a shell command | Yes, except for built-in read-only commands |
| `WebFetch` | Fetches a URL | Yes |
| `WebSearch` | Searches the web | Yes |
| `Agent` | Starts a subagent, a helper with its own separate context | No |
| `AskUserQuestion` | Asks you a multiple-choice question | No |

On Windows, `PowerShell` plays the role of `Bash` when Git Bash is not installed. Whether a "Yes" row actually prompts you depends on the permission mode. [Permissions and settings](06-permissions-settings.html) covers that.

To see the real list in your session, ask:

```text
What tools do you have access to?
```

### The context window

The **context window** is everything the model can see at once. It is the model's working memory, measured in tokens (pieces of words). It holds:

- the system instructions and tool definitions
- your `CLAUDE.md` files and auto memory
- the conversation so far
- every file Claude has read and every command output it has seen
- any skills that have loaded

Claude does not see your whole repository. It sees only what has been loaded into the window. If it has not read a file, it is guessing about that file.

When the window gets close to full, Claude Code **compacts** it: older conversation is replaced by a summary. You can do this yourself with `/compact`, and you can check usage with `/context`. Most current models have a 1M token window, so the docs describe running out as rare. They still recommend `/clear` between unrelated tasks.

### Sessions

A **session** is one saved conversation. Claude Code writes it to disk as you go, so you can leave and come back.

| You want to | Do this |
|---|---|
| Reopen the most recent session in this folder | `claude --continue` or `claude -c` |
| Pick from a list | `claude --resume` or `/resume` |
| Reopen a named session | `claude --resume my-name` |
| Name a session at start | `claude -n my-name` |
| Name the current session | `/rename my-name` |
| Try a different direction without losing this one | `/branch` |

Sessions belong to the folder they were started in. A new session starts with an empty conversation. It does not remember earlier sessions, only what is in `CLAUDE.md` and auto memory.

### Models

A model **alias** is a short name that points at the current version of a model.

| Alias | Points at |
|---|---|
| `default` | The recommended model for your account. On most plans this is Opus |
| `opus` | The most capable general model |
| `sonnet` | A balance of speed and capability |
| `haiku` | The fastest and cheapest |
| `opusplan` | Opus while in plan mode, Sonnet when executing |

There are also `best`, `fable`, `sonnet[1m]` and `opus[1m]`. What an alias resolves to depends on your provider, so check `/status` instead of assuming.

## When to use it

Knowing the loop changes how you ask.

| Situation | What to do | Why |
|---|---|---|
| A task has a clear pass or fail | Tell Claude the command that checks it | The verify phase needs something to run |
| Claude is going the wrong way | Press `Esc` and redirect | The loop is interruptible and keeps the work so far |
| You are switching to an unrelated task | `/clear` | Old context is noise for the new task |
| A long task, same topic | Let auto-compaction work, or `/compact` | You keep a summary and continue |
| You will come back tomorrow | `/rename` the session now | Names are easier to resume than a list of first prompts |
| Routine edits, quick questions | `sonnet` or `haiku` | Faster and uses less of your limit |
| Hard design or debugging work | `opus`, or stay on `default` | More capable reasoning |

## Worked example

You will watch the loop run, look at the context window, and resume a named session. Use the `hello-claude` folder from [Install and first session](01-install-first-session.html), which contains `greet.py`.

1. Start a named session.

```bash
claude -n loop-demo
```

2. Give a task that needs all three phases.

```text
add a unittest file for greet.py, run it, and fix anything that fails
```

Watch the tool calls appear. You should see a `Read` of `greet.py` (gather), a `Write` of a new test file (act), and a `Bash` call running `python3 -m unittest` (verify). Approve the prompts if you are asked. If a test fails, Claude goes around again without being told.

3. Open the detailed transcript to see each call and its result.

Press `Ctrl+O`. Press it again to return.

4. Look at what is in the window.

```text
/context
```

You get a coloured grid and a live breakdown by category, including which `CLAUDE.md` and auto memory files loaded. The file Claude read and the test output count toward the conversation's share.

5. Run a command yourself and put its output in context. The `!` prefix runs a shell command directly.

```text
! git status
```

If this folder is not a git repository, you will see git's error instead. Either way, the output is now part of the conversation.

6. Check the model, then leave.

```text
/status
```

```text
/exit
```

7. Resume by name from the same folder.

```bash
claude --resume loop-demo
```

The conversation is back, including the earlier tool results. Ask a question that depends on it:

```text
which test did you add first?
```

8. Start an empty conversation and ask the same thing.

```text
/clear
```

```text
which test did you add first?
```

Claude no longer knows. It has to read the test file to answer, and it cannot know the order. That is the difference between context and the project on disk.

## Going deeper

### Search is not what you may expect

On macOS, Linux and WSL, the dedicated `Glob` and `Grep` tools are absent by default. Claude searches by running `find` and `grep` through `Bash`, and the native build redirects those to fast embedded search programs. This matters when you write permission rules or hooks: a search arrives as a `Bash` call, not a `Grep` call. On Windows the dedicated tools are present.

### Bash does not behave like your terminal

Each `Bash` call is a separate process.

- A `cd` carries over to the next call only when the command succeeded and ended inside the project or an added directory.
- Environment variables set in one call are gone in the next. To keep them, set `CLAUDE_ENV_FILE` to a script, or use a `SessionStart` hook.
- Activate a Python virtual environment **before** you start `claude`, so every command inherits it.

### What survives compaction

After a compaction, Claude Code re-injects the system prompt, the project-root `CLAUDE.md`, auto memory, and the list of skill descriptions. It re-reads up to five of the most recently modified files. Rules that are scoped to a path, and `CLAUDE.md` files in subdirectories, come back only when Claude next touches matching files. An instruction you typed once in chat may be reduced to a line in the summary. If it must persist, put it in `CLAUDE.md`. You can also steer the summary:

```text
/compact keep the list of failing tests and the decision about Decimal
```

### Resume does not restore everything

Resuming brings back the conversation and usually the model. It does **not** reapply flags from the original launch. Pass these again if you need them: `--add-dir`, `--mcp-config`, `--plugin-dir`, `--settings`, `--fallback-model`, `--tools`, `--allowedTools`, `--disallowedTools`.

Other details that bite:

- `claude --continue` only looks at the current directory. With nothing to resume it prints `No conversation found to continue`.
- The short label a session gets automatically is for display. To resume by name, use a name you set, or the generated title.
- Do not open the same session in two terminals. Both write to one transcript and messages can go missing. Use `claude --continue --fork-session` to get a copy with a new session ID.
- Transcripts are plain files under `~/.claude/projects/` and are deleted after 30 days by default. The `cleanupPeriodDays` setting changes that.

### Which model setting wins

From highest to lowest priority:

1. `/model` during the session
2. `--model` at startup
3. the `ANTHROPIC_MODEL` environment variable
4. the `model` field in settings

`/model sonnet` also **saves** that model as your default for new sessions. To switch for the current session only, run `/model` with no argument and press `s` on the row you want. `--model` and `ANTHROPIC_MODEL` affect only the session they start.

### Subagents and the window

A subagent started with the `Agent` tool has its own context window. It can read fifty files, and only its final summary comes back to yours. [Subagents](10-subagents.html) covers when that trade is worth it.

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| Assuming Claude knows a file it has not read | Confident answers about code it never saw | Name the file, or ask it to read first |
| Expecting a new session to remember the last one | It starts empty | Put lasting facts in `CLAUDE.md`, or resume the old session |
| Using `export FOO=1` in one command and relying on it later | The variable is gone in the next `Bash` call | Set it before launching, or use `CLAUDE_ENV_FILE` |
| Writing a hook or deny rule for `Grep` on macOS or Linux | It never fires, because searches run through `Bash` | Match `Bash` as well |
| Running `/model haiku` for one quick question | Haiku becomes your default everywhere | Use the picker and press `s` |
| Resuming a session and expecting `--add-dir` to still apply | The extra directory is missing | Pass the flag again |
| One endless session for a week of unrelated work | Old context distracts the model | `/clear` between tasks, and name sessions worth keeping |

## Self-check

```quiz
[
  {"q": "What are the three phases of the agentic loop?", "options": ["Plan, code, deploy", "Gather context, take action, verify results", "Read, write, commit", "Prompt, answer, stop"], "answer": 1, "why": "Claude gathers context, takes action and verifies results, repeating until the task is done. The phases blend and you can interrupt at any point."},
  {"q": "On macOS, you add a permission rule that denies the `Grep` tool. Claude still searches the code. Why?", "options": ["Permission rules do not apply to search", "By default there is no `Grep` tool there, so Claude searches with `grep` and `find` through `Bash`", "The rule needs a restart", "Search runs on Anthropic's servers"], "answer": 1, "why": "On macOS, Linux and WSL the dedicated `Glob` and `Grep` tools are absent by default. Searches reach permissions and hooks as `Bash` calls."},
  {"q": "You type `/model haiku` in today's session. What model does a brand-new session use tomorrow?", "options": ["The account default, because `/model` is per session", "Haiku, because `/model` with a name saves it as the default", "Whatever `--model` was last used", "It asks you each time"], "answer": 1, "why": "`/model <name>` writes the choice to your user settings. Press `s` in the picker to change only the current session."},
  {"q": "You start a session with `claude --add-dir ../shared`, exit, then run `claude --continue`. What is true?", "options": ["The extra directory is restored with the conversation", "The conversation is restored but the `--add-dir` flag is not", "Nothing is restored", "The session is forked"], "answer": 1, "why": "Resume restores history, not launch flags. Flags such as `--add-dir` and `--mcp-config` must be passed again."},
  {"q": "You run `export API_URL=http://localhost:8000` through Claude, and the next command cannot see it. Why?", "options": ["Claude Code blocks `export`", "Each `Bash` call is a separate process, so environment variables do not persist", "The variable name is reserved", "The sandbox removed it"], "answer": 1, "why": "Environment variables do not carry between `Bash` calls. Set them before launching, or point `CLAUDE_ENV_FILE` at a script."},
  {"q": "Which of these reliably survives compaction?", "options": ["An instruction you typed once in chat", "The project-root `CLAUDE.md`", "Every file Claude ever read", "A `CLAUDE.md` in a subdirectory, immediately"], "answer": 1, "why": "The project-root `CLAUDE.md` is re-injected after compaction. Chat instructions may be summarised away, and nested files reload only when matching files are touched again."}
]
```

## What was verified

Checked on 2026-12-06.

- **Doc pages read:** `how-claude-code-works`, `tools-reference`, `context-window`, `sessions`, `model-config`, `interactive-mode` (for `Ctrl+O` and the `!` prefix) and `cli-reference` (for `-c`, `-r`, `-n`, `--fork-session`), all under `https://code.claude.com/docs/en/`.
- **Run locally:** `claude --version` (printed `2.1.332 (Claude Code)`) and `claude --help`. The help output lists `-c, --continue`, `-r, --resume`, `-n, --name`, `--fork-session`, `--model` and `--add-dir`.
- **Not run:** the whole worked example. No interactive session was started for this lesson, so the tool calls in step 2, the `/context` layout, and the resume behaviour are described from the docs and not observed. The exact tools Claude picks for a task vary from run to run.
- **Not tested:** Windows behaviour, the 30-day transcript cleanup, and what an alias resolves to on Bedrock, Google Cloud or Foundry.
