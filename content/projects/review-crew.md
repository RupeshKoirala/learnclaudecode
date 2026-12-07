---
title: Review crew
order: 4
summary: Build two specialist reviewer subagents, a skill that orchestrates them into one structured report, and an output style for terse comments, then measure the crew against a single-agent review.
time: 75 min
level: Advanced
lessons: 09-commands-skills, 10-subagents, 12-output-styles
---

## What you will build

A code review crew for a small Python codebase called `linkshelf`. The starter has 12 deliberately planted issues in five categories: security, bug, tests, perf and style. An answer key is sealed in the repository so you can score your work without spoiling it.

By the end you will have written:

- two specialist subagents in `.claude/agents/`: `security-reviewer` and `test-gap-finder`
- a `/crew-review` skill that runs both and writes one structured report
- an output style, `review-notes`, for terse review comments in the main conversation
- two scored reports, `reports/solo.md` and `reports/crew.md`, and a short comparison of what the crew bought you and what it cost

The starter does not contain the agents, the skill or the style. Writing them is the project.

```text
/crew-review
     |
     +--> security-reviewer (read-only, narrow checklist) --+
     |                                                      +--> merged table --> reports/crew.md
     +--> test-gap-finder (runs tests, reads code)  --------+
```

## Setup

```bash
git clone https://github.com/RupeshKoirala/learnclaudecode.git
```

```bash
cd learnclaudecode/projects/review-crew
```

Run the tests. No installs are needed.

```bash
python3 -m unittest
```

Expected: `Ran 6 tests` and `FAILED (failures=1)`. The failing test is `test_tags_do_not_leak_between_calls`. That failure is one of the planted issues.

Look at what the starter gives you:

| Path | Purpose |
|------|---------|
| `linkshelf/` | The code under review: `store.py`, `urls.py`, `dedupe.py`, `exporter.py`, `cli.py` |
| `tests/` | A thin `unittest` suite |
| `tools/score.py` | Scores a report against the sealed key without revealing it |
| `ISSUES.sealed` | The answer key, base64-encoded |
| `.claude/settings.json` | One deny rule, `Read(./ISSUES.sealed)`, so reviewers do not read the key |

> **Warning:** Do not run `python3 tools/score.py --reveal` or decode `ISSUES.sealed` until Mission 6. Do not fix the code before you have scored both reviews.

**How scoring works.** `score.py` is a keyword matcher. A planted issue counts as found when a single chunk of your report (a table row, a list item or a paragraph) names the file, such as `store.py`, and describes the problem in normal review vocabulary. One finding per row, always with the file name.

## Missions

### Mission 1: Baseline with a single agent

**Goal:** get an honest single-agent score to beat.

1. Start `claude` in `projects/review-crew`.
2. Send one prompt, and do not coach it afterwards:

```text
Review this codebase (linkshelf/ and tests/). Report every problem you find:
security, bugs, missing or weak tests, performance and style. Write the report
to reports/solo.md as a Markdown table with columns: Severity, Category,
File:line, Finding, Fix. One finding per row. Do not change any code.
```

3. When it finishes, run `/usage` and write down the session cost, and `/context` for the context size. You will compare these later.
4. Score it from a second terminal.

```bash
python3 tools/score.py reports/solo.md
```

**Checkpoint:** the command prints five category lines and a `total  N/12` line. Write N down. If it prints `cannot read report`, the file is not where the prompt asked for it.

### Mission 2: Write the security reviewer

**Goal:** a read-only subagent with a narrow security checklist.

1. Run `/clear` so the baseline review is not in context.
2. Create `.claude/agents/security-reviewer.md` yourself. Requirements:
   - `name: security-reviewer`
   - a `description` that says what it reviews and when to use it. Keep it specific enough that Claude would not confuse it with a test reviewer.
   - a `tools` allowlist with no Edit, Write or Bash. Recall from [Subagents](../lessons/10-subagents.html) that Bash makes an agent able to write.
   - a body with a checklist for this kind of code. Think about what a small program with a SQLite store, file export and a token can get wrong: how queries are built, where file paths come from, where secrets live, what happens to errors.
   - an output contract: one finding per line as `file:line | severity | finding | fix`, and nothing else. Tell it to report only what it can point to in the code.
3. Start from this frontmatter and write the rest:

```markdown
---
name: security-reviewer
description: <what it reviews, and when Claude should use it>
tools: Read, Grep, Glob
---

<your system prompt: role, checklist, output contract>
```

4. Validate, then try it alone.

```bash
claude plugin validate .claude/agents
```

```text
Use the security-reviewer subagent to review linkshelf/. Save its findings to reports/security.md unchanged.
```

**Checkpoint:** `claude plugin validate .claude/agents` prints `Validation passed`, and this command reports at least 2 of 3 in the `security` row:

```bash
python3 tools/score.py reports/security.md
```

If it scores lower, improve the checklist, not the prompt you typed. The agent file is the product.

### Mission 3: Write the test-gap finder

**Goal:** a second specialist that looks only at tests, and is allowed to run them.

1. Create `.claude/agents/test-gap-finder.md`. Requirements:
   - It may use Bash, because it must run `python3 -m unittest`. Tell it in the body never to modify files.
   - It reports three kinds of gap: public functions with no test at all, tests whose assertions are too weak to fail, and failing tests with the cause traced into the code under test.
   - Same output contract as the security reviewer, so the two reports merge cleanly.
   - Choose a `model` on purpose. This job is mostly reading and listing. Decide whether a cheaper model is enough, and set `maxTurns` so it cannot wander.
2. Optional but worth it: give it the `untested.py` helper from the [Commands and skills](../lessons/09-commands-skills.html) worked example and tell it to run that first.
3. Validate and run it alone.

```text
Use the test-gap-finder subagent on this project. Save its findings to reports/tests.md unchanged.
```

**Checkpoint:** the `tests` row shows at least 2 of 3, and the `bug` row shows at least 1 of 2 (the failing test traced to its cause):

```bash
python3 tools/score.py reports/tests.md --ids
```

### Mission 4: Orchestrate with a `/crew-review` skill

**Goal:** one command that runs both specialists and writes a single structured report.

Name the skill `crew-review`, not `review`: `/review` is already an alias of the bundled `/code-review` skill.

1. Create `.claude/skills/crew-review/SKILL.md`. Requirements:
   - `disable-model-invocation: true`. This is a workflow you start on purpose.
   - An `argument-hint`, and use `$ARGUMENTS` as the path to review, defaulting to `linkshelf/` and `tests/` when empty.
   - Instructions that tell Claude to delegate to `security-reviewer` and `test-gap-finder` **in parallel**, wait for both reports, and not review the code itself.
   - A merge step: one table with columns `ID | Severity | Category | File:line | Finding | Fix | Found by`, sorted by severity, duplicates merged, written to `reports/crew.md`.
   - A final line in the report: counts per category.
2. Decide what the main conversation should add. The two specialists do not cover performance or style. Either add a short "also check" section that the lead handles itself after the merge, or accept the gap for now and close it in a stretch goal. Write your decision into the skill so the behaviour is repeatable.
3. Put the report template in a supporting file, `.claude/skills/crew-review/report-template.md`, and link to it from `SKILL.md` instead of pasting it in.
4. Validate, then run it in a fresh context.

```bash
claude plugin validate .claude/skills
```

```text
/crew-review
```

Subagents start in the background by default, so their results arrive as notifications. Watch `/tasks` while they run.

**Checkpoint:** `reports/crew.md` exists, contains the seven-column table, and scores at least as high as your Mission 1 baseline in the `security` and `tests` rows. If the total is lower than the baseline, keep going; explaining that is part of Mission 6.

```bash
python3 tools/score.py reports/crew.md --ids
```

### Mission 5: An output style for terse review comments

**Goal:** make the main conversation talk like a reviewer, without touching the specialists.

1. Create `.claude/output-styles/review-notes.md`. Leave `name` out of the frontmatter so the file name, `review-notes`, is the style name. Requirements:
   - `keep-coding-instructions: true`. You are changing the voice, not the engineering.
   - Rules for the voice: one line per comment in the form `file:line severity: comment`, no praise, no preamble, a fix in the same line when it fits, and a one-line verdict at the end (`approve`, `approve with nits` or `request changes`).
   - An exception: full detail for anything that could lose data or leak a secret.
2. Restart `claude` so the new style file is read, then switch to it.

```text
/output-style review-notes
```

3. Ask a review question in the main conversation, such as "What do you think of linkshelf/dedupe.py?"
4. Run `/crew-review` again and compare. The subagents' own reports should look the same as before, because an output style does not reach a non-fork subagent. What changes is how the lead talks to you.

**Checkpoint:** this prints a line containing `review-notes`:

```bash
grep outputStyle .claude/settings.local.json
```

And the answer to step 3 is a handful of `file:line severity: comment` lines ending in a verdict. When you are done, `/output-style default` switches back.

### Mission 6: Compare, then unseal

**Goal:** decide with numbers whether the crew was worth it.

1. Score both reports side by side.

```bash
python3 tools/score.py reports/solo.md --ids
```

```bash
python3 tools/score.py reports/crew.md --ids
```

2. Fill in this table in `reports/comparison.md`:

```markdown
| | Solo | Crew |
|---|------|------|
| Total found (of 12) | | |
| Security (of 3) | | |
| Tests (of 3) | | |
| Bug (of 2) | | |
| Perf (of 2) | | |
| Style (of 2) | | |
| Session cost from /usage | | |
| Main context size from /context | | |
| False or unhelpful findings (your count) | | |
```

3. Now reveal the key.

```bash
python3 tools/score.py --reveal
```

4. For every issue the crew missed, decide which file should have caught it: a reviewer's checklist, the skill's "also check" section, or a specialist you have not written yet. For every issue the scorer marked as missed that your report did describe, note it; the scorer matches keywords and can be wrong in both directions.
5. Write three sentences at the bottom of `reports/comparison.md`: what the crew found that solo did not, what it cost in tokens and time, and whether you would use it on a real pull request.

**Checkpoint:** `reports/comparison.md` exists with every cell filled, and you can name, for each missed issue, the file you would change to catch it.

## Stretch goals

- **Close the gaps.** Add a `perf-reviewer` and wire it into the skill. Re-score. Does a third specialist pay for itself on a codebase this small?
- **Give a reviewer memory.** Add `memory: project` to one reviewer and tell it to record this project's recurring problems. Run the review twice and read `.claude/agent-memory/`. Remember that memory adds Read, Write and Edit to the agent's tools.
- **Run it as a team.** With agent teams enabled ([Agent teams](../lessons/11-agent-teams.html)), spawn teammates from your two agent definitions and have each try to refute the other's findings before the lead merges them. Compare the score and the cost with the subagent crew.
- **Make it a forked skill.** Add `context: fork` to a copy of the skill and observe what changes: the skill content becomes the task of a subagent that cannot see your conversation.
- **Fix the code.** Fix all 12 issues with tests first. `python3 -m unittest` should end with `OK` and more than six tests.
- **Headless run.** After [Headless mode](../lessons/17-headless.html), run the review non-interactively and fail a script when the report contains a `high` finding.

## What was verified

- The starter was run on 2026-12-06 with Python 3.14.7 on macOS. `python3 -m unittest` in `projects/review-crew` printed `Ran 6 tests` and `FAILED (failures=1)`; the single failure is `tests.test_store.StoreTests.test_tags_do_not_leak_between_calls` with `AssertionError: Lists differ: ['read-later'] != []`.
- The planted security issues were confirmed to be real, not cosmetic: a crafted search term returned every row, and an export name containing `../` wrote a file outside `exports/` (in a temporary directory, removed afterwards).
- `python3 -m linkshelf.cli` `add` and `search` were run as shown in the starter README.
- `tools/score.py` was tested: `--reveal` lists 12 issues (security 3, tests 3, bug 2, perf 2, style 2); a sample five-finding report scored 5/12 with the right ids; a vague report scored 0/12; a missing file and a missing argument produce clear errors.
- Agent, skill and style field names and behaviour were checked against the official docs on 2026-12-06: `sub-agents`, `skills`, `output-styles`, `commands`, `permissions` (the `Read(./path)` deny rule). `claude plugin validate` was run with Claude Code 2.1.332 on example agent and skill folders and passed; it reports unparseable YAML but did not flag misspelled field names.
- **Not run:** every step that needs a Claude session. No interactive `claude` and no `claude -p` was started, so the missions' prompts, the baseline score, the crew score and the cost figures were not produced; the thresholds in the checkpoints (for example "at least 2 of 3") are targets, not measured results. No finished agents, skill or style are included in the starter.
