---
title: Bug hunt
order: 1
summary: Run a first real Claude Code session on a small broken Python tool, from exploring the code to committing a tested fix and a planned feature.
time: 45 min
level: Beginner
lessons: 01-install-first-session, 02-agentic-loop, 03-working-well, 07-plan-mode
---

## What you will build

You start with `tally`, a small command-line tool that summarises a CSV file of expenses. It is about 200 lines of Python standard library code, and it is broken on purpose:

- **Four seeded bugs.** Money loses a cent now and then, one category shows up as three, the "top expenses" list is one short, and the date filter drops the first and last day.
- **One missing feature.** A `budget` command is described in the README and has tests, but no code.
- **A test suite that fails by design.** A fresh checkout runs 35 tests: 20 pass, 11 fail and 4 error.

By the end, all 35 tests pass, the project has a `CLAUDE.md`, and your work is in a git commit. The tool is the excuse. What you are practising is the shape of a real session: explore, give Claude a check to run, plan before a bigger change, undo a bad change, and commit.

```text
explore -> /init -> fix one bug (test is the check) -> fix the rest
    -> plan the feature -> rewind a bad idea -> commit
```

You need Claude Code installed and signed in ([Install and first session](../lessons/01-install-first-session.html)), Python 3.9 or later, and git.

## Setup

Get the starter:

```bash
git clone https://github.com/RupeshKoirala/learnclaudecode.git
```

```bash
cd learnclaudecode/projects/bug-hunt
```

Work on your own branch so your commits stay separate from the course files:

```bash
git switch -c my-bug-hunt
```

Run the tests once before you change anything. On Windows, use `python` or `py` if `python3` is not found.

```bash
python3 -m unittest
```

The last two lines should read:

```text
Ran 35 tests in 0.005s

FAILED (failures=11, errors=4)
```

That is your baseline. A failure is an assertion that did not hold. An error is a test that crashed, here because the budget function raises `NotImplementedError`.

Now look at the tool misbehaving:

```bash
python3 -m tally summary data/sample.csv
```

You will see `Food`, `food` and a second `food` as separate lines. That is one of the bugs.

Start Claude Code in this folder:

```bash
claude
```

> **Note:** On current versions, a new terminal session starts in auto mode, where Claude edits files and runs commands without asking and a background classifier blocks risky actions. The mode is shown under the prompt. For this project, press `Shift+Tab` until it reads `manual mode on`. You will then approve each edit and command, which is the best way to see what Claude is doing on your first run.

## Missions

### 1. Explore before you touch anything

**Goal:** understand the project by asking, not by reading every file yourself.

1. Ask for an overview:

```text
what does this project do, and how is the code organised?
```

2. Watch the tool calls scroll past. Claude lists the folder, reads the README and opens the source files. You did not have to tell it which files matter.
3. Ask a narrower question:

```text
trace what happens when I run: python3 -m tally top data/sample.csv -n 3
```

4. Run the tests yourself from inside the session with shell mode. Type `!` as the first character, then the command:

```text
! python3 -m unittest
```

The output lands in the conversation, and Claude responds to it without a second prompt.

**Checkpoint:** nothing has changed on disk. In a second terminal, in the same folder:

```bash
git status --short
```

It prints nothing. (If you see `__pycache__` entries, your checkout is missing the starter's `.gitignore`.)

### 2. Create CLAUDE.md with /init

**Goal:** give every future session the project's basics without retyping them.

1. Run the command:

```text
/init
```

2. Claude inspects the project and writes a `CLAUDE.md`. In manual mode it asks before creating the file. Approve it.
3. Open `CLAUDE.md` in your editor and read it. Keep what Claude could not work out quickly on its own, mainly the test command. Delete lines that only repeat the README. A short file is better than a complete one.
4. If the test command is missing, add it yourself:

```markdown
## Commands
- Run all tests: `python3 -m unittest`
- Run one test class: `python3 -m unittest tests.test_ledger.ParseAmountTests`
```

**Checkpoint:**

```bash
grep -n "unittest" CLAUDE.md
```

It prints at least one line. [CLAUDE.md and memory](../lessons/05-claude-md-memory.html) covers this file in depth.

### 3. Fix one bug with a test as the check

**Goal:** fix the money bug and make Claude prove it with a test run, not with a claim.

1. Write a specific prompt. Name the symptom, the file, the check, and what Claude must not do:

```text
tests.test_ledger.ParseAmountTests.test_every_cent_survives fails: parse_amount("19.99") returns 1998. Find the root cause in tally/ledger.py and fix it. Do not edit any test. Run python3 -m unittest tests.test_ledger.ParseAmountTests afterwards and show me the output.
```

2. Read the proposed edit before approving it. The cause is that `19.99` cannot be stored exactly as a binary float, so multiplying by 100 gives `1998.9999999999998` and `int()` cuts it down to 1998. A good fix stops using `float` for money (for example with `decimal.Decimal`). A weak fix adds `round()` and moves on. If you get the weak one, say so: `use Decimal instead of rounding a float`.
3. Let Claude run the test command and show the result.

**Checkpoint:**

```bash
python3 -m unittest tests.test_ledger.ParseAmountTests
```

It ends with `Ran 6 tests` and `OK`. The whole suite now reports one failure fewer:

```bash
python3 -m unittest
```

```text
FAILED (failures=10, errors=4)
```

Only one failure went away, although the CLI `test_summary` test also depends on this bug. It still fails because it depends on a second bug too. One bug can break several tests, and one test can wait on several bugs.

### 4. Let Claude find the other three

**Goal:** use the failing tests as a to-do list, and keep Claude out of the unfinished feature.

1. Give Claude the scope and the stop condition:

```text
Fix the remaining bugs so that tests.test_ledger, tests.test_report and tests.test_cli all pass. Ignore tests/test_budget.py for now, that feature comes later. Fix the code, not the tests. For each bug, tell me the root cause in one sentence.
```

2. Watch the loop: run tests, read a failure, read the code, edit, run tests again. If Claude starts implementing the budget feature, press `Esc` and say `stop, budget is out of scope for now`.
3. Check each explanation against the diff. You are looking for three causes: categories are not normalised when a row is parsed, a slice ends one item early, and a date comparison leaves out both end dates.

**Checkpoint:**

```bash
python3 -m unittest tests.test_ledger tests.test_report tests.test_cli
```

It ends with `Ran 29 tests` and `OK`. The full suite is down to the budget tests:

```text
FAILED (failures=2, errors=4)
```

And the tool now tells the truth:

```bash
python3 -m tally summary data/sample.csv
```

```text
food           166.48
fun             36.75
rent           950.00
transport       39.90
total         1193.13
```

### 5. Plan the budget feature before writing it

**Goal:** agree on the approach while changing it is still free.

1. Enter plan mode with a task. `/plan` followed by a description starts planning straight away:

```text
/plan implement the budget command described in README.md under "The budget feature". tests/test_budget.py is the definition of done.
```

The line under the prompt shows `plan mode on`. Claude reads and explores but does not edit your source.

2. Read the plan. Check it against the README: alphabetical order, exactly-the-limit counts as `ok`, a limit with no spending shows `0.00`, exit code 1 when anything is over. Look at how it plans to parse `--limit food=150` and what happens with a malformed value such as `--limit food`.
3. If something is missing, choose **No, keep planning** and say what to change. You can also press `Ctrl+G` to open the plan in your text editor and edit it directly.
4. When the plan is right, approve it. **Yes, manually approve edits** keeps you reviewing each change. The other approve option switches the session to a mode that edits without asking.
5. Let Claude implement the plan and run the tests.

**Checkpoint:**

```bash
python3 -m unittest
```

```text
Ran 35 tests in 0.004s

OK
```

Try the command, then print its exit code:

```bash
python3 -m tally budget data/sample.csv --limit food=150 --limit transport=40
```

```text
food           166.48   150.00  OVER
transport       39.90    40.00  ok
```

```bash
echo $?
```

It prints `1`, because food is over. (In PowerShell, use `echo $LASTEXITCODE`.) Column spacing may differ from the sample above. The tests only check the words on each line.

[Plan mode](../lessons/07-plan-mode.html) covers the approval flow in detail.

### 6. Make a bad change, then rewind it

**Goal:** learn that a wrong turn costs seconds, so you can try bold ideas.

1. Ask for something you will regret:

```text
rewrite tally/report.py so every function becomes a method on a new class called ReportManager, and update the callers
```

2. Let it finish. Run the tests with `! python3 -m unittest`. Whether or not they pass, suppose you decide this was a bad idea.
3. Open the rewind menu. Run `/rewind`, or press `Esc` twice while the prompt is empty.
4. Select the prompt from step 1, then choose **Restore code and conversation**. The files Claude edited go back to how they were before that prompt, and the conversation forgets the detour. Your original prompt is put back in the input box so you could edit and resend it. Clear it instead.

**Checkpoint:**

```bash
grep -c "ReportManager" tally/report.py tally/cli.py
```

Both counts are `0`, and the suite is green again:

```bash
python3 -m unittest
```

> **Warning:** Rewind restores files that Claude changed with its file editing tools. A file that only a shell command touched (for example `sed -i`, `mv` or `rm` run through Bash) is not tracked, and rewind cannot undo anything outside your machine. Checkpoints are a session-level undo. Git is still your history.

### 7. Commit

**Goal:** turn the session's work into a permanent record.

1. Ask what changed:

```text
what files have I changed?
```

2. Review the diff yourself. Run `/diff` inside the session, or `git diff` in another terminal. Never commit a change you have not read.
3. Ask for the commit:

```text
commit these changes with a descriptive message. include CLAUDE.md.
```

4. Approve the `git add` and `git commit` commands when asked. By default Claude Code adds an attribution line to commit messages it writes. The `attribution` setting changes or removes it.

**Checkpoint:**

```bash
git log --oneline -1
```

It shows your new commit, and the working tree is clean:

```bash
git status --short
```

Leave the session with `/exit`.

## Stretch goals

- **Come back tomorrow.** Run `claude --continue` in this folder to reopen the session with its history. Or name it first with `/rename bug-hunt` and return with `claude --resume bug-hunt`.
- **Find a bug the tests miss.** Ask: `what inputs does parse_amount accept that it should not?` Candidates are `1.999`, `nan` and `inf`. Decide what should happen, have Claude write the failing test first, then the fix.
- **Edge of the slice.** What should `top -n 0` or `top -n -1` print? Ask Claude to add tests that pin the behaviour down.
- **A second opinion.** Run `/code-review` on your branch. It reviews the diff in a fresh subagent that never saw your conversation. Fix what affects correctness and skip style nits.
- **Do it again, differently.** Run `git switch -c second-try main`, start a new session, and give Claude a single prompt: `make every test pass without editing any test`. Compare the result and the time taken with your guided run.
- **A new command.** Use plan mode to add `python3 -m tally month data/sample.csv 2026-03`. Write the tests first.

## What was verified

Checked on 2026-12-06.

- **Starter tests, run locally:** `python3 -m unittest` in `projects/bug-hunt/` on macOS with Python 3.14.7 and again with Python 3.9.6. Both report `Ran 35 tests` and `FAILED (failures=11, errors=4)`, which is 20 passing.
- **Intermediate counts, run locally** by applying the fixes in stages to a scratch copy: after the money bug alone, `failures=10, errors=4`; after all four bugs, `failures=2, errors=4` with the 29 non-budget tests passing; `tests.test_ledger.ParseAmountTests` runs 6 tests.
- **Reference solution:** a complete solution (four bug fixes plus the budget feature) passes all 35 tests on both Python versions. It is deliberately not in the repository. The sample outputs for `summary` and `budget` on this page were copied from that solution's real output.
- **Not run:** the interactive Claude Code steps. This page was written without starting an interactive `claude` session, so the prompts, `/init`, `/plan`, `/rewind`, `/diff`, `/code-review`, shell mode and the commit flow were checked against the official docs (quickstart, commands, interactive-mode, checkpointing, permission-modes, sessions, best-practices at `code.claude.com/docs`), not executed. Claude's exact wording, the fix it chooses and the contents of the generated `CLAUDE.md` will differ from run to run.
- **Local version:** `claude --version` reported `2.1.332 (Claude Code)`. Auto mode as the starting permission mode is documented for v2.1.283 or later.
- **Not tested:** Windows and Linux. The starter uses only the standard library and no platform-specific calls.
