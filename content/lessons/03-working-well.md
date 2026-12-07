---
title: Working well
module: Start here
order: 3
summary: The habits that make sessions go right: explore, plan, implement, verify. Give Claude a check to run, write specific prompts, steer early, rewind mistakes, and use the keyboard.
time: 35 min
level: Beginner
docs: https://code.claude.com/docs/en/best-practices, https://code.claude.com/docs/en/common-workflows, https://code.claude.com/docs/en/interactive-mode, https://code.claude.com/docs/en/checkpointing, https://code.claude.com/docs/en/model-config
---

## The mental picture

Claude Code can do a lot from one sentence. Whether it does the right thing depends mostly on two things you control: what Claude can see, and whether it has a way to check its own work.

```text
  explore  ------>  plan  ------>  implement  ------>  verify
  read only         you review      Claude edits        a check runs
  "how does X       the approach    and runs            and you see
   work today?"     before code     commands            the evidence
     ^                                                      |
     |        Esc = stop now      /rewind = go back         |
     +------------------  not right yet  -------------------+
```

Think of briefing a capable new colleague. You would not say "fix the login thing" and walk away. You would point at the file, describe the symptom, say what done looks like, and check in after the first few minutes.

## What it is

### The four-step workflow

1. **Explore.** Ask Claude to read the relevant code and explain it. No edits yet.
2. **Plan.** Ask for an approach. **Plan mode** is a permission mode where Claude researches and proposes but does not edit your files. Enter it with `/plan` or by pressing `Shift+Tab` until the status bar under the prompt shows plan mode.
3. **Implement.** Approve the plan and let Claude write the code.
4. **Verify.** Claude runs a check and shows you the result.

Skip the plan for small changes. If you could describe the diff in one sentence, just ask for it.

### Give Claude a check

A **check** is anything Claude can run that gives a pass or fail: a test, a build's exit code, a linter, a diff against an expected output file, or a screenshot of a page. With a check, the loop from [The agentic loop](02-agentic-loop.html) can close itself. Without one, "done" means "Claude stopped".

Ask for evidence too: the command that ran and its output. "All tests pass" alone tells you little.

### Specific prompts

| Vague | Specific |
|---|---|
| fix the tests | `tests/test_report.py` fails on the range test. Find the root cause and fix the code, not the test. Run the suite and show me the output |
| add validation | add input validation to `parse_amount` in `ledger.py`. Reject empty strings and negative numbers with a `ValueError`. Add tests for both |
| make it look better | here is a screenshot of the current page. Match the spacing in the attached design, then take a new screenshot and compare |
| why is this slow | `load()` takes four seconds on `data/big.csv`. Profile it and tell me where the time goes before changing anything |

A good prompt names the place, the symptom, the constraint, and the check.

### Ways to give context

| Method | How | Notes |
|---|---|---|
| File mention | Type `@` and a path, such as `@tally/report.py` | Puts the file content in the prompt. A directory gives a listing |
| Image | Drag it in, paste with `Ctrl+V`, or give its path | Good for errors, designs and screenshots |
| Shell output | Start the line with `!`, such as `! git diff --stat` | Runs the command and adds the output to context |
| Pipe | `cat error.log | claude -p "what went wrong here"` | From your own shell, not inside a session. See [Headless mode](17-headless.html) |
| URL | Paste a link | Claude fetches it with `WebFetch` |

### Steering

| Key or command | Effect |
|---|---|
| `Esc` | Stops Claude now. Work so far is kept. Type a correction |
| Type and press `Enter` while Claude works | Queues a message. Claude reads it when the current tool calls finish |
| `Esc` twice on an empty prompt, or `/rewind` | Opens the rewind menu |
| `/clear` | Starts over with an empty conversation |
| `Shift+Tab` | Cycles permission modes |

### Checkpoints

A **checkpoint** is a restore point for the files Claude edits. Claude Code makes one for each prompt you send. The rewind menu lists your prompts. Pick one, then choose:

- **Restore code and conversation**
- **Restore conversation** (keep the code as it is now)
- **Restore code** (keep the conversation)
- **Summarize from here** or **Summarize up to here** (compress part of the conversation)

## When to use it

| Situation | Do this | Why |
|---|---|---|
| One-line change, typo, rename | Ask directly | Planning costs more than the change |
| Unfamiliar code, or a change across several files | Explore, then `/plan` | Cheap to correct a plan, expensive to correct a diff |
| There is a test or build command | Name it in the prompt | Claude can verify without you |
| No check exists | Ask Claude to write a failing test first | You get a check and a spec at once |
| Claude drifts in the first minute | `Esc` and correct | Early corrections are cheapest |
| You corrected the same thing twice | `/clear` and write one better prompt | Failed attempts stay in context and get re-read |
| An experiment went badly | `/rewind` | Rolls code and conversation back together |
| A dev server or long test run | Run it in the background | You keep working while it runs |

## Worked example

Use the `hello-claude` folder from [Install and first session](01-install-first-session.html). You will add a small feature using all four steps, then undo a bad change.

1. Start a session in the folder.

```bash
claude
```

2. Explore. Mention the file with `@` so its content is included.

```text
explain what @greet.py does and how it is run. do not change anything
```

3. Plan. Give the constraint and the check in the same prompt.

```text
/plan add a --name command-line option to greet.py using argparse. default is "world". the check: python3 greet.py --name Ada must print "Hello, Ada"
```

Claude researches and shows a plan. Read it. If something is off, pick the option to keep planning and say what to change. Press `Ctrl+G` to open the plan in your text editor if you want to edit it directly.

4. Implement. Choose the approval option that asks you before each edit. Approve the edits as they come.

5. Verify. Claude should run the check itself. If it did not, ask:

```text
run the check from the plan and show me the exact command and output
```

You should see `Hello, Ada` in the output.

6. Review what changed.

```text
/diff
```

7. Now make a change you will regret.

```text
rewrite greet.py as a class hierarchy with an abstract base class
```

Press `Esc` after a few seconds to interrupt it, or let it finish.

8. Undo it. Press `Esc` twice on an empty prompt, or type:

```text
/rewind
```

Select the prompt from step 7 and choose **Restore code and conversation**. The file is back to the step 5 version, and your prompt is back in the input box. Clear it.

9. Confirm from the shell without leaving the session.

```text
! python3 greet.py --name Ada
```

10. Ask a side question that should not pollute the conversation.

```text
/btw what does argparse do when a required option is missing?
```

The answer appears in an overlay and is not added to the history.

## Going deeper

### Effort and thinking

**Effort** controls how much reasoning the model spends on each step. The levels are `low`, `medium`, `high`, `xhigh` and `max`. Not every model has every level, and the default differs by model. Set it with `/effort`, with the `--effort` flag, or with the arrow keys in the `/model` picker.

For one hard question in an otherwise routine session, put the word `ultrathink` anywhere in your prompt. It asks for deeper reasoning on that turn only.

Phrases such as "think hard" or "be thorough" are not keywords. The docs describe them as ordinary prompt text that nudges Claude within its current effort setting. Effort is the real control.

`Ctrl+O` opens the transcript viewer, where you can read the thinking. `Option+T` on macOS or `Alt+T` elsewhere toggles extended thinking, but on the newest models thinking cannot be turned off. You are charged for thinking tokens.

### What rewind cannot undo

- A file changed **only** by shell commands is not tracked. If Claude ran `rm` or `sed -i` on a file it never edited with its edit tools, rewind leaves it alone. Once Claude has edited a file with its edit tools, later shell changes to that file are undone too.
- Edits made by a subagent are usually not restored.
- Anything outside your disk: a pushed commit, a sent request, a dropped database table.
- Your own edits to a file Claude also edited can be discarded by a restore. Commit first.
- A message you queued while Claude was working has no checkpoint of its own. The menu marks it **No code restore**. Select the prompt that started the turn instead.

Checkpoints keep the 100 most recent prompts and survive a resume. They are not a replacement for git.

### What an at-mention really does

`@file` includes up to the `Read` tool's limit of the file. It also loads any `CLAUDE.md` in that file's directory and its parents. `PreToolUse` hooks do **not** run for at-mentions, because no tool call happens. If you rely on a hook to block reading secrets, add a `Read` deny rule as well. [Hooks](13-hooks.html) and [Permissions and settings](06-permissions-settings.html) cover both.

### Input modes and keys worth learning

| Key | Effect |
|---|---|
| `\` then `Enter` | New line, in any terminal |
| `Ctrl+J` | New line, in any terminal |
| `Shift+Enter` | New line in many terminals. Run `/terminal-setup` if it does not work in yours |
| `Ctrl+G` | Edit the prompt in your external editor |
| `Ctrl+R` | Search your prompt history |
| `Ctrl+S` | Stash the current draft |
| `Ctrl+B` | Move a running command to the background |
| `Ctrl+T` | Show or hide the task list |
| `?` | Show shortcut help |

Vim keybindings are a setting now. Open `/config` and change the editor mode.

### Background tasks

Ask Claude to run a command in the background, or press `Ctrl+B` while a command runs. Inside tmux, press it twice. Output goes to a file that Claude can read later, and `/tasks` lists what is running. A command that reaches its timeout is moved to the background instead of being killed. Background tasks are cleaned up when Claude Code exits.

### Habits you can drop

The current docs list advice that newer models no longer need: writing instructions in capital letters, telling Claude to "keep going" or not be lazy, and describing your architecture in `CLAUDE.md` when Claude can read the code. With 1M token windows, context is also less often the main limit. The docs still recommend `/clear` between unrelated tasks.

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| No check in the prompt | Claude declares success without proof | Name a command to run and ask for its output |
| Correcting a third and fourth time in the same conversation | Each failed attempt stays in context | After two failed corrections, `/clear` and rewrite the prompt |
| Trusting `/rewind` after Claude ran `rm` or a migration | Shell-only changes and remote effects are not restored | Commit before risky work |
| Writing "think harder" to get deeper reasoning | It is plain text, not a switch | Raise `/effort`, or use `ultrathink` for one turn |
| Planning every tiny change | Slow, with no benefit | Plan only when the change spans files or you are unsure |
| Pressing `Esc` twice with a draft typed | The draft is cleared instead of opening rewind | Press `Up` to recall the draft. Use `/rewind` when the prompt has text |
| Pasting a 2,000-line log into the prompt | Most of it is noise | Save it to a file and mention the file, or pipe it to `claude -p` |

## Self-check

```quiz
[
  {"q": "Which prompt gives Claude the best chance of finishing correctly without you?", "options": ["fix the bug", "the export is broken, please look", "`in_range` in `tally/report.py` drops entries on the end date. Fix the code, not the test, then run `python3 -m unittest` and show the output", "think very hard and fix everything"], "answer": 2, "why": "It names the place, the symptom, a constraint and a check Claude can run. The others leave Claude to guess what done means."},
  {"q": "Claude edited `app.py` with its edit tool, then ran a shell command that deleted `notes.txt`, a file it never edited. You rewind and restore code. What happens?", "options": ["Both files are restored", "`app.py` is restored, `notes.txt` stays deleted", "Neither is restored", "`notes.txt` is restored, `app.py` is not"], "answer": 1, "why": "Checkpoints track files Claude changed with its file editing tools. A file changed only by a shell command is not tracked, so use git for that."},
  {"q": "You want deeper reasoning for one tricky question, without changing your settings. What works?", "options": ["Write `think hard` in the prompt", "Put `ultrathink` in the prompt", "Press `Shift+Tab`", "Type the prompt in capitals"], "answer": 1, "why": "`ultrathink` is the documented keyword for one-turn deeper reasoning. Phrases like `think hard` are ordinary text."},
  {"q": "You have corrected Claude twice on the same point and it is still wrong. What do the docs recommend?", "options": ["A third, more detailed correction", "`/clear`, then one new prompt that includes what you learned", "Switch to a different terminal", "Turn on plan mode and repeat the correction"], "answer": 1, "why": "Failed attempts stay in the conversation and keep being re-read. A fresh context with a better prompt usually works better."},
  {"q": "A `PreToolUse` hook blocks `Read` on `.env`. You type `@.env` in a prompt. What happens?", "options": ["The hook blocks it", "The file content is included, because hooks do not run for at-mentions", "Claude Code exits", "The mention is ignored silently"], "answer": 1, "why": "An at-mention includes the file without a tool call, so `PreToolUse` hooks do not fire. Use a `Read` deny rule to cover this."},
  {"q": "Claude is running a long test command and you want to keep prompting. What do you press?", "options": ["`Ctrl+C`", "`Ctrl+B`", "`Ctrl+D`", "`Ctrl+L`"], "answer": 1, "why": "`Ctrl+B` moves the running command to the background. `Ctrl+C` would interrupt it."}
]
```

## What was verified

Checked on 2026-12-06.

- **Doc pages read:** `best-practices`, `common-workflows`, `interactive-mode`, `checkpointing`, `model-config`, `permission-modes` (for plan mode and its approval options) and `commands` (for `/plan`, `/diff`, `/btw`, `/tasks`, `/effort`), all under `https://code.claude.com/docs/en/`.
- **Run locally:** `claude --version` (printed `2.1.332 (Claude Code)`) and `claude --help`, which lists `--effort` and `--permission-mode`.
- **Not run:** the whole worked example, including plan mode, `/diff`, `/rewind`, `/btw` and every keyboard shortcut. No interactive session was started and `claude -p` was not run for this lesson. The wording of the plan approval options changes with your account and settings, so the example describes them instead of quoting them.
- **Not tested:** image paste and drag and drop, `Shift+Enter` in any specific terminal, and tmux behaviour for `Ctrl+B`.
- **Left out on purpose:** a `#` shortcut for adding memory. It is widely repeated, but the current `interactive-mode` page does not list it, so this lesson does not teach it.
