---
title: Fleet
order: 5
summary: Migrate ten modules with headless Claude Code in parallel, with tight permissions, per-run caps, a cost table, worktree isolation and a CI check.
time: 75 min
level: Advanced
lessons: 16-worktrees-parallel, 17-headless, 19-github-ci
---

## What you will build

A small fleet. Ten Python modules all import a deprecated `legacy.py`. You migrate one by hand with Claude to learn what a good result looks like, turn that into a prompt for an unattended run, then let a script start one `claude -p` per remaining module, several at a time.

By the end you will have:

- a headless prompt in `prompts/migrate.md`
- a policy block in `fanout.py`: which tools each run may use, how many turns, how many dollars
- `results/summary.md`, a table of what each run did and what it cost
- the same fan-out running in one git worktree per module, each on its own branch
- a GitHub Actions workflow that runs the check on every pull request

The starter gives you the mechanics (`fanout.py`), the judge (`verify.py`) and the modules. The prompt and the policy are yours. This uses [Worktrees and parallel sessions](../lessons/16-worktrees-parallel.html), [Headless mode](../lessons/17-headless.html) and [GitHub, pull requests and CI](../lessons/19-github-ci.html). Flags are summarised in the [cheat sheet](../cheatsheet.html).

> **Warning:** Missions 3 to 5 make real Claude Code runs that cost money or plan usage. The caps you set in Mission 3 bound each run. The worst case for a full fan-out is the per-run budget times the number of modules. Everything up to and including the dry runs is free.

## Setup

You need Python 3.9 or later, git, and Claude Code installed and signed in. Nothing else is installed.

```bash
git clone https://github.com/RupeshKoirala/learnclaudecode.git
```

```bash
cd learnclaudecode/projects/fleet
```

Copy the starter into its own repository. Worktrees and the workflow file are simpler when the project is the repository root.

```bash
cp -R . ~/fleet-work && cd ~/fleet-work && git init -b main && git add -A && git commit -m "Fleet starter"
```

Check the starting state.

```bash
python3 verify.py
```

Expect ten modules listed, `0/10 modules done`, and exit code 1. Every module fails `legacy`, `docs`, `hints` and `tests`, and passes `behaviour`.

```bash
python3 -m unittest discover -s tests -t .
```

Expect `Ran 6 tests` and `OK`. Read `README.md` for the five conditions that make a module finished, and skim `legacy.py`: its helpers have quirks that the migrated modules must keep.

## Missions

### Mission 1: Set the pattern by hand

**Goal:** migrate one module interactively so you know what a correct result looks like and what Claude needs to be told.

1. Start `claude` in the project directory.
2. Ask it to migrate `modules/slug.py`: remove the `legacy` import by inlining what the module needs, keep behaviour identical including the quirks, add docstrings and full type hints, and write `tests/test_slug.py` with at least two tests. Tell it to run `python3 verify.py --module slug` and fix what it reports.
3. Watch what it asks permission for, and where it goes wrong the first time. Write those down. They are your prompt and your policy.
4. Commit the result.

```bash
git add -A && git commit -m "Migrate slug off legacy"
```

**Checkpoint:**

```bash
python3 verify.py --module slug
```

Expect all five checks to pass for `slug` and exit code 0. `python3 verify.py` now reports `1/10 modules done`.

### Mission 2: Write the headless prompt

**Goal:** a prompt that works with nobody there to answer questions.

1. Open `prompts/migrate.md` and replace all of it. `fanout.py` substitutes `{module}` with the module name.
2. An unattended prompt has to say what a conversation would have sorted out. Include:
   - the two files that may change (`modules/{module}.py` and `tests/test_{module}.py`) and that nothing else may, including `legacy.py` and `verify.py`
   - what done means, as a command: `python3 verify.py --module {module}` exits 0
   - what must not change: behaviour, including the legacy quirks
   - the notes you made in Mission 1
   - the final answer you want, for example one line starting `DONE` or `BLOCKED` with a reason
3. Do not tell it to commit. In worktree mode the script commits, and only when `verify.py` passes.

**Checkpoint:**

```bash
grep -c TODO prompts/migrate.md
```

Expect `0`.

```bash
python3 fanout.py --dry-run --modules percent
```

Expect a line `# percent` followed by one `claude -p` command, with the prompt shown as the placeholder `<prompts/migrate.md>`, plus `--output-format json`, `--permission-mode dontAsk`, `--max-turns`, `--max-budget-usd` and `--allowedTools`. Nothing was called.

### Mission 3: Fan out with a tight policy

**Goal:** run several modules in parallel, each allowed to do only what the job needs.

1. Run one module with the starter policy, which allows only `Read`.

```bash
python3 fanout.py --modules percent
```

Expect it to fail verification. Open `results/percent.json` and look at `permission_denials`: with `dontAsk`, a call that no rule allows is denied and the run carries on, it does not hang waiting for you.

2. Edit the POLICY block at the top of `fanout.py`. A reasonable starting point:

```python
ALLOWED_TOOLS = [
    "Read",
    "Edit(./modules/{module}.py)",
    "Edit(./tests/test_{module}.py)",
    "Bash(python3 -m unittest *)",
    "Bash(python3 verify.py *)",
]
MAX_TURNS = 25
MAX_BUDGET_USD = 0.75
```

`Edit(path)` rules also cover the Write tool, which is how the new test file gets created. Each run can edit only its own module's two files, so two runs cannot both edit `legacy.py`.

3. Check the command, then run three modules, two at a time.

```bash
python3 fanout.py --dry-run --modules percent
```

```bash
python3 fanout.py --modules percent,initials,version --jobs 2
```

4. If a run stops early, read its JSON file before raising a cap. A `subtype` that mentions max turns or budget means the cap was hit. Denials mean the policy or the prompt is wrong.

> **Note:** These rules are not a sandbox. An allowed `python3 -m unittest` runs whatever the test file contains, and that code can write anywhere you can. The rules stop accidents and drift. Review the diff before you trust it.

**Checkpoint:**

```bash
python3 verify.py --module percent --module initials --module version
```

Expect all three to pass and exit code 0.

```bash
git status --short
```

Expect changes only under `modules/` and `tests/` for those three modules, plus your edits to `fanout.py` and `prompts/migrate.md`. Commit them.

```bash
git add -A && git commit -m "Migrate percent, initials, version; set fan-out policy"
```

### Mission 4: Read the bill

**Goal:** turn a handful of JSON files into one decision: is this safe to run over everything?

1. Open the table the script wrote.

```bash
cat results/summary.md
```

The columns are `module`, `verified`, `result`, `exit`, `turns`, `cost_usd` and `denials`, with a total estimated cost underneath. `verified` comes from `verify.py`, not from Claude. `result` is what Claude reported.

2. Compare `verified` with `result` row by row. A run that says it succeeded but fails verification is the case the table exists to catch. Never treat the model's own report as the result.
3. Look at `denials`. A non-zero count on a run that still verified means Claude tried something it did not need. Decide whether to tighten the prompt.
4. Work out the cost of the remaining modules from the average `cost_usd`, and compare it with your worst case of `MAX_BUDGET_USD` times the number of modules left. Set `MAX_TURNS` and `MAX_BUDGET_USD` to about twice what the successful runs used.

**Checkpoint:**

```bash
python3 -c "import json,glob; print(sorted((f, json.load(open(f)).get('total_cost_usd')) for f in glob.glob('results/*.json')))"
```

Expect one entry per module you ran, each with a number. The numbers for your latest run match the `cost_usd` column (`summary.md` is rewritten on every run), and you can state the worst-case cost of Mission 5 before you start it.

### Mission 5: One worktree per run

**Goal:** run the rest so that parallel writers cannot collide, and so every module arrives as its own reviewable branch.

In Mission 3 every run shared one checkout. The per-module `Edit` rules kept them apart, but each run could still see the others' half-written files, and one bad run would have left its mess mixed in with good work. A worktree per run gives each one a private checkout and branch.

1. Make sure your work is committed. Worktrees are created from `HEAD`, so uncommitted module changes would not be in them.

```bash
git status --short
```

2. Look before you run.

```bash
python3 fanout.py --dry-run --worktrees
```

For each unfinished module expect a `git worktree add -b fleet/<module> ... HEAD` line and a `claude -p` command that runs inside `.claude/worktrees/fleet-<module>`. Finished modules are skipped.

3. Run it.

```bash
python3 fanout.py --worktrees --jobs 3
```

For each module the script creates the worktree, runs Claude inside it, runs `verify.py` against that checkout, and commits on `fleet/<module>` only if verification passes.

4. Review one branch, then merge the ones that verified.

```bash
git diff main...fleet/csvline
```

```bash
for m in csvline durations temperature inventory scores textstats; do git merge --no-edit "fleet/$m"; done
```

The merges do not conflict because each branch touched only its own two files.

5. For a module that failed, read `results/<module>.json`, look in its worktree to see what happened, then remove the worktree and branch and rerun that module.

```bash
git worktree remove --force .claude/worktrees/fleet-scores && git branch -D fleet/scores
```

6. Clean up the worktrees and branches you merged.

```bash
git worktree list
```

```bash
for m in csvline durations temperature inventory scores textstats; do git worktree remove ".claude/worktrees/fleet-$m"; git branch -d "fleet/$m"; done
```

**Checkpoint:**

```bash
python3 verify.py
```

Expect `10/10 modules done` and exit code 0.

```bash
git worktree list
```

Expect one line: the main checkout.

### Mission 6: Put the check in CI

**Goal:** the judge that gated your fan-out now gates every pull request, with no model and no secret involved.

1. Create `.github/workflows/fleet.yml`.

```yaml
name: Fleet verify
on:
  pull_request:
  push:
    branches: [main]
jobs:
  verify:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    permissions:
      contents: read
    steps:
      - uses: actions/checkout@v6
      - name: Starter tests and module tests
        run: python3 -m unittest discover -s tests -t .
      - name: Migration check
        run: python3 verify.py
```

2. Run locally exactly what the workflow runs. A workflow you cannot reproduce on your machine is slow to debug.

```bash
python3 -m unittest discover -s tests -t . && python3 verify.py
```

3. Commit it. If you have a GitHub account and the `gh` CLI, push and watch it.

```bash
git add -A && git commit -m "Add fleet verify workflow"
```

```bash
gh repo create fleet-work --private --source . --push && gh run watch
```

The deterministic check goes first on purpose. Claude belongs in CI as a second job that proposes or reviews, behind a check that cannot be argued with. See the stretch goals.

**Checkpoint:** the local command in step 2 exits 0, and `.github/workflows/fleet.yml` contains both `run` lines. If you pushed, `gh run list --limit 1` shows the `Fleet verify` workflow completed with success.

## Stretch goals

- Add `"--json-schema"` and a schema to `EXTRA_ARGS` so each run returns a `structured_output` object with `status` and `notes`, and add a column for it in the summary.
- Add a second job to the workflow that uses `anthropics/claude-code-action@v1` to review pull requests that touch `modules/`, with `contents: read`, `--max-turns` and a `concurrency` group, as in the lesson's PR check. It needs an `ANTHROPIC_API_KEY` secret.
- Try `EXTRA_ARGS = ["--bare"]` with an API key in the environment and compare turns and cost. Bare mode skips `CLAUDE.md`, hooks and plugins, so the prompt has to carry everything.
- Add a `CLAUDE.md` with the Mission 1 notes, shorten the prompt to match, and compare the table.
- Run the fan-out with a cheaper model through `EXTRA_ARGS = ["--model", "haiku"]` and see which modules still verify.
- Break a module on purpose in a branch, open a pull request, and confirm the workflow blocks it.

## What was verified

- Checked on 2026-12-06 against the Claude Code docs pages `headless`, `cli-reference`, `permissions`, `permission-modes`, `worktrees`, `common-workflows`, `costs` and `github-actions`, for the flags `fanout.py` builds (`-p`, `--output-format json`, `--permission-mode dontAsk`, `--max-turns`, `--max-budget-usd`, `--allowedTools`, `--bare`, `--model`, `--json-schema`), the rule syntax in Mission 3, and the statement that `Edit` rules cover Write.
- Run locally with Python 3 and git, and `claude --version` 2.1.332 installed: `python3 verify.py` on the starter (0/10 done, exit 1, every `behaviour` check passing); a hand-migrated `slug` in a scratch copy (`verify.py --module slug` exits 0); the starter's unit tests (6 tests, OK); `fanout.py --dry-run` with and without `--worktrees`, `--modules` and `--max-turns`; the refusal to start while the prompt contains `TODO`; and a full run of both modes against a stand-in `claude` script that edits files and prints JSON, which exercised the summary table, per-worktree verification, the commit on `fleet/<module>`, the merge and the cleanup commands. The workflow YAML was parsed with Ruby's YAML library.
- Not run: no real `claude -p` run completed. Two test calls on the authoring machine failed at sign-in, so the JSON field names the summary reads (`is_error`, `subtype`, `num_turns`, `total_cost_usd`, `permission_denials`, `result`) were observed on an error result and matched to the docs, not seen on a successful run. The suggested turn and budget caps are starting guesses, not measurements. The workflow was not executed on GitHub.
