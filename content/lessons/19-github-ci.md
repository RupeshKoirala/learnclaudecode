---
title: GitHub, pull requests and CI
module: Scale and automate
order: 19
summary: Put Claude Code into pull request workflows with the GitHub Action, managed Code Review, local review commands and GitLab CI, with tight permissions and cost caps.
time: 45 min
level: Advanced
docs: https://code.claude.com/docs/en/github-actions, https://code.claude.com/docs/en/code-review, https://code.claude.com/docs/en/code-review-local, https://code.claude.com/docs/en/gitlab-ci-cd, https://github.com/anthropics/claude-code-action
---

## The mental picture

Claude can meet a pull request in three places. They differ in who runs the compute and who holds the keys.

```text
1. Your machine        claude + gh        /code-review, /security-review, "create a pr"
2. Your CI runner      claude-code-action your workflow file, your secret, your minutes
                       or claude -p       (GitHub Actions, GitLab CI/CD)
3. Anthropic's cloud   Code Review        managed service, no workflow file, Team/Enterprise
```

Place 2 is the one you configure most. It is [headless mode](17-headless.html) wrapped in an action that handles GitHub tokens, comments and trigger checks.

## What it is

| Piece | What it does |
|---|---|
| `/install-github-app` | Run inside Claude Code. Installs the Claude GitHub App, saves a secret, and opens a pull request that adds workflow files. github.com only, and you need repository admin access |
| `anthropics/claude-code-action@v1` | The GitHub Action. Without a `prompt` input it waits for the trigger phrase (`@claude`) in comments, reviews and new issues. With a `prompt` it runs immediately on whatever event started the workflow |
| Code Review | A managed service for Team and Enterprise plans. An organization Owner turns it on. Reviews run on Anthropic infrastructure and post inline findings plus a check run named Claude Code Review |
| `/code-review` | A command in your own session. Reviews your branch, a PR number, a path or a commit range. `/review` is an alias |
| `/security-review` | Checks the diff between your branch and origin's default branch for vulnerabilities |
| GitLab CI/CD | A job in `.gitlab-ci.yml` that runs `claude -p`. Beta, and maintained by GitLab |

The action inputs you will use, exactly as named in its `action.yml`:

| Input | Purpose |
|---|---|
| `prompt` | Instructions or a skill invocation. Presence switches the action to automation mode |
| `claude_args` | Any Claude Code CLI arguments: `--max-turns`, `--model`, `--allowedTools`, `--mcp-config`, `--json-schema` |
| `anthropic_api_key` | Claude API key from a secret |
| `claude_code_oauth_token` | Alternative: a subscription token made with `claude setup-token` |
| `github_token` | Optional. When omitted the action authenticates as the Claude GitHub App |
| `settings` | Claude Code settings as JSON or a file path |
| `trigger_phrase` | Defaults to `@claude` |
| `plugin_marketplaces`, `plugins` | Install plugins before the run |
| `use_bedrock`, `use_vertex`, `use_foundry` | Route inference through a cloud provider with OIDC |
| `allowed_bots`, `allowed_non_write_users` | Widen who may trigger a run. Both default to nobody extra |

Outputs include `structured_output` (a JSON string, when `--json-schema` is in `claude_args`), `session_id`, `conclusion`, `branch_name` and `execution_file`.

## When to use it

| Situation | Use | Why |
|---|---|---|
| Ask Claude to implement or explain from an issue or PR comment | The action, no `prompt` | Mention-driven, replies in a comment it keeps updating |
| A custom check on every PR with your own prompt and tools | The action with `prompt` | You control triggers, model and tools |
| Automatic review of every PR without maintaining YAML | Managed Code Review | Verified, ranked findings. Needs Team or Enterprise |
| Review before you push | `/code-review` locally | Any plan, runs in your session |
| A scheduled report or triage | The action on `schedule` | Cron in the workflow file |
| GitLab | A `claude -p` job | There is no GitLab equivalent of the action in the docs |
| Pull requests from forks on a public repository | Be very careful | Fork runs get no secrets, and the action skips fork PRs by default |

## Worked example

You need a GitHub repository where you are admin, the GitHub CLI (`gh`), and either a Claude API key or a paid Claude plan. Runs cost Actions minutes and tokens. Use a throwaway repository.

1. Create a repository with one file and push it.

```bash
mkdir claude-ci-demo && cd claude-ci-demo && git init -b main
```

```bash
printf 'def average(xs):\n    return sum(xs) / len(xs)\n' > stats.py && git add -A && git commit -m "Add stats"
```

```bash
gh repo create claude-ci-demo --private --source . --push
```

2. Start `claude` in that directory and run `/install-github-app`. Install the app in the browser, select the workflows, choose a credential, confirm, then create and merge the pull request it opens. Check that the files arrived:

```bash
git pull && ls .github/workflows
```

Expect `claude.yml`, and `claude-code-review.yml` if you selected the review workflow.

3. Trigger a mention.

```bash
gh issue create --title "average crashes on empty list" --body "@claude average([]) raises ZeroDivisionError. Return 0.0 for an empty list and open a PR."
```

```bash
gh run list --limit 3
```

Expect a run of the Claude workflow. Within a few minutes the issue gets a comment from Claude that it updates as it works, ending with a branch or a pull request link.

4. Review that pull request locally before merging. Replace `2` with the PR number.

```bash
gh pr checkout 2 && claude
```

Inside the session run `/code-review`. Findings arrive in the conversation. `/code-review 2 --comment` would post them on the PR as inline comments.

5. Add the cost-capped review workflow from the next section as `.github/workflows/claude-pr-check.yml`, push it to `main`, then open a PR that changes `stats.py`. Expect one run per push to the PR, and a comment or inline comments from Claude.

## Going deeper

### A mention workflow with brakes

This is the documented mention workflow plus three brakes: a job timeout, a turn limit and one run at a time per issue or PR.

```yaml
name: Claude
on:
  issue_comment:
    types: [created]
  pull_request_review_comment:
    types: [created]
  issues:
    types: [opened]
jobs:
  claude:
    if: >-
      contains(github.event.comment.body, '@claude') ||
      contains(github.event.issue.body, '@claude')
    runs-on: ubuntu-latest
    timeout-minutes: 20
    concurrency:
      group: claude-${{ github.event.issue.number || github.event.pull_request.number }}
      cancel-in-progress: false
    permissions:
      contents: write
      pull-requests: write
      issues: write
      id-token: write
      actions: read
    steps:
      - uses: actions/checkout@v6
        with:
          fetch-depth: 1
      - uses: anthropics/claude-code-action@v1
        with:
          anthropic_api_key: ${{ secrets.ANTHROPIC_API_KEY }}
          claude_args: --max-turns 25
```

`id-token: write` is needed for the action's default GitHub App authentication. `actions: read` lets Claude read CI results. The `if` only saves runner starts: the action checks the trigger phrase itself, and it refuses users without write access and bot actors unless you list them.

### An automated PR check that can only comment

```yaml
name: Claude PR check
on:
  pull_request:
    types: [opened, synchronize, ready_for_review]
    paths:
      - "**.py"
jobs:
  check:
    if: github.event.pull_request.draft == false
    runs-on: ubuntu-latest
    timeout-minutes: 10
    concurrency:
      group: claude-pr-check-${{ github.event.pull_request.number }}
      cancel-in-progress: true
    permissions:
      contents: read
      pull-requests: write
      id-token: write
    steps:
      - uses: actions/checkout@v6
        with:
          fetch-depth: 1
      - uses: anthropics/claude-code-action@v1
        with:
          anthropic_api_key: ${{ secrets.ANTHROPIC_API_KEY }}
          prompt: |
            REPO: ${{ github.repository }}
            PR NUMBER: ${{ github.event.pull_request.number }}

            Review only the changed Python files in this pull request.
            Report correctness bugs and missing error handling. Skip style.
            Use mcp__github_inline_comment__create_inline_comment for line-level issues.
            Use gh pr comment for one short summary. If you find nothing, say so in one line.
          claude_args: |
            --max-turns 12
            --permission-mode default
            --allowedTools "mcp__github_inline_comment__create_inline_comment,Bash(gh pr comment:*),Bash(gh pr diff:*),Bash(gh pr view:*)"
```

What each choice buys you:

- `contents: read` means the job's token cannot push, whatever the prompt or the diff says.
- The action's usage guide says it runs Claude in auto mode by default, where a safety review decides calls your rules do not cover. `--permission-mode default` restores a strict list: only the allowed tools run.
- `cancel-in-progress: true` stops paying for a review of a commit that has already been replaced.
- `paths` and the draft check skip runs nobody needs.
- In automation mode results go to the run log unless the prompt tells Claude to post and a posting tool is allowed. The inline-comment MCP server only starts when `--allowedTools` names its tool.

### A scheduled job where Claude reads and a normal step writes

```yaml
name: Weekly change digest
on:
  schedule:
    - cron: "0 7 * * 1"
  workflow_dispatch: {}
jobs:
  digest:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    permissions:
      contents: read
      issues: write
      id-token: write
    steps:
      - uses: actions/checkout@v6
        with:
          fetch-depth: 200
      - id: digest
        uses: anthropics/claude-code-action@v1
        with:
          anthropic_api_key: ${{ secrets.ANTHROPIC_API_KEY }}
          prompt: |
            Run git log --since="7 days ago" --oneline and summarise the week.
            Set risky to true only if a commit touches authentication, payments or migrations.
          claude_args: |
            --max-turns 8
            --permission-mode default
            --allowedTools "Read,Bash(git log:*)"
            --json-schema '{"type":"object","properties":{"summary":{"type":"string"},"risky":{"type":"boolean"}},"required":["summary","risky"]}'
      - name: Open an issue when the week looks risky
        if: fromJSON(steps.digest.outputs.structured_output || '{}').risky == true
        env:
          GH_TOKEN: ${{ github.token }}
          SUMMARY: ${{ fromJSON(steps.digest.outputs.structured_output).summary }}
        run: gh issue create --repo "$GITHUB_REPOSITORY" --title "Weekly digest needs a look" --body "$SUMMARY"
```

Claude decides, an ordinary step acts. The model never holds a write-capable tool, and its text reaches the shell through an environment variable, not by being pasted into the script. Scheduled workflows run only from the default branch, and GitHub disables them in public repositories after 60 days without activity.

### Secrets and who can trigger

- Store `ANTHROPIC_API_KEY` or `CLAUDE_CODE_OAUTH_TOKEN` as a secret. An OAuth token is tied to the subscription of the person who ran `claude setup-token`, so prefer an API key for anything shared. Organizations can avoid long-lived secrets with workload identity federation (`anthropic_federation_rule_id` and `anthropic_organization_id` inputs).
- GitHub withholds secrets from runs triggered by fork pull requests, and the action skips fork PRs unless `allow_fork_prs` is `"true"`. Do not work around this with `pull_request_target` plus a checkout of the PR head: that runs untrusted code with your secrets.
- Installing the Claude GitHub App grants its whole permission set, which is wider than the action needs. A custom GitHub App with Contents, Issues and Pull requests is the narrow alternative, but then Code Review will not work.
- If CI does not run on Claude's commits, check whether you passed `github_token: ${{ secrets.GITHUB_TOKEN }}`. GitHub does not trigger workflows from commits made with that token.

### Cost control checklist

`--max-turns` in `claude_args`, `timeout-minutes` on the job, `concurrency` groups, `paths` filters, skipping drafts, a cheaper `--model` for routine checks, a short `CLAUDE.md`, and specific prompts. Each run spends both Actions minutes and tokens. With an OAuth token, runs draw on your subscription instead of API billing.

### Bedrock, Vertex and Foundry

Set `use_bedrock: "true"`, `use_vertex: "true"` or `use_foundry: "true"`. Authentication is OIDC: a cloud step such as `aws-actions/configure-aws-credentials` assumes a role, no Claude API key is used, and the docs' examples pass a custom GitHub App token as `github_token`. Model names are provider-specific and go in `claude_args`, for example a Bedrock ID with its region prefix.

### Managed Code Review versus doing it yourself

Managed Code Review reads the diff and surrounding code with several agents, verifies candidate findings, and posts what survives. It has read-only access, does not run your code, and by itself neither approves nor blocks a PR. Tune it with a `REVIEW.md` file, which is read from the base or default branch and never from the PR's own changes. Anyone with write access can comment `@claude review` to start one. It is not available to organizations with Zero Data Retention enabled.

Local `/code-review` takes an effort level (`low` to `max`, or `ultra` for a cloud review), `--fix` to apply findings, `--comment` to post them, and a target: `/code-review high 1234`, `/code-review main...my-feature`, `/code-review src/auth`. It follows `CLAUDE.md` and does not read `REVIEW.md`. From a shell, `claude ultrareview` runs the cloud review of the current branch.

### Local PR hygiene with `gh`

- Ask in plain language: "create a pr for my changes". Claude uses `gh pr create`. The session is linked to the PR it created.
- `claude --from-pr 1234` opens the session picker filtered to sessions linked to that PR, so you can return to the conversation that wrote the code.
- To handle feedback, ask "read the review comments on PR 1234 and address them". The old `/pr-comments` command was removed in v2.1.91.
- `/ship` commits, pushes, opens the PR, reviews it and then watches it. `/steward` only watches. `/autofix-pr` starts a cloud session that pushes fixes when CI fails.

### GitLab CI/CD

```yaml
stages:
  - ai
claude:
  stage: ai
  image: node:24-alpine3.21
  timeout: 20m
  rules:
    - if: '$CI_PIPELINE_SOURCE == "merge_request_event"'
  before_script:
    - apk add --no-cache git curl bash
    - curl -fsSL https://claude.ai/install.sh | bash
    - export PATH="$HOME/.local/bin:$PATH"
  script:
    - >
      claude -p "Review this merge request for correctness bugs. Report findings only."
      --permission-mode dontAsk
      --allowedTools "Read" "Bash(git diff *)" "Bash(git log *)"
      --max-turns 10
```

Store `ANTHROPIC_API_KEY` as a masked CI/CD variable. Mention-driven triggers need a webhook listener of your own that starts the pipeline. The integration is in beta and GitLab maintains it.

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| Still using `@beta` with `direct_prompt`, `mode`, `max_turns` inputs | Inputs are ignored or the run fails | Use `@v1`, `prompt`, and put CLI options in `claude_args` |
| Missing `id-token: write` | The action cannot obtain its GitHub App token | Add it to the job's `permissions` |
| `contents: write` on a job that only reviews | A prompt injection in a diff can push commits | Give review jobs `contents: read` |
| A `prompt` workflow with no posting tool | The review exists only in the run log | Tell Claude where to post and allow that tool |
| Relying on `--allowedTools` as a strict list under the action's default mode | Auto mode may run other calls that pass its review | Add `--permission-mode default` |
| `pull_request_target` with a checkout of the PR head | Untrusted code runs with your secrets | Use `pull_request`, and accept that forks get no review |
| No `concurrency`, no timeout | Rapid pushes start many paid runs, a stuck run burns minutes | Add both |
| Committing a key to the workflow file | The key leaks | Use `${{ secrets.NAME }}` and rotate anything exposed |
| Expecting `REVIEW.md` to steer local `/code-review` | It is ignored | Put those rules in `CLAUDE.md` |

## Self-check

```quiz
[
  {"q": "What switches `anthropics/claude-code-action@v1` from waiting for `@claude` mentions to running immediately on the workflow's event?", "options": ["Setting `mode: automation`", "Providing a `prompt` input", "Adding `--print` to `claude_args`"], "answer": 1, "why": "v1 detects the mode from configuration. With a `prompt` it runs in automation mode. The old `mode` input was removed."},
  {"q": "A review workflow should never be able to push commits, even if a malicious diff persuades Claude to try. Which setting guarantees that?", "options": ["`--max-turns 5`", "`permissions: contents: read` on the job", "A prompt that says never push"], "answer": 1, "why": "The job's token permissions are enforced by GitHub. Turn limits and prompts are not security boundaries."},
  {"q": "Your `prompt` workflow finishes successfully but nothing appears on the pull request. What is the most likely cause?", "options": ["Automation mode writes to the run log unless the prompt directs Claude to post and a posting tool is allowed", "The GitHub App is not installed", "Automation mode cannot comment at all"], "answer": 0, "why": "By default automation results go to the workflow log. Posting needs an instruction and a tool such as the inline comment MCP tool or an allowed `gh pr comment`."},
  {"q": "Why does a secret-dependent review workflow not run usefully on pull requests from forks of a public repository?", "options": ["Forks cannot open pull requests against workflows", "GitHub withholds secrets from fork-triggered runs, and the action skips fork PRs by default", "The action only supports private repositories"], "answer": 1, "why": "Without the secret there is no credential, and the action's default is to skip fork PRs so it never checks out a fork's code itself."},
  {"q": "Which file tunes the managed Code Review service, and where is it read from?", "options": ["`CLAUDE.md` from the PR branch", "`REVIEW.md` from the base or default branch", "`.github/claude.yml` from any branch"], "answer": 1, "why": "`REVIEW.md` is read from the base or default branch, never from the PR's own changes, so a PR cannot rewrite its own review rules."},
  {"q": "In the scheduled digest workflow, why does a normal `run` step create the issue instead of Claude?", "options": ["Claude cannot use the `gh` CLI in Actions", "It keeps write actions deterministic and out of the model's tool list, with the model's output passed as data", "Scheduled workflows forbid the action from writing"], "answer": 1, "why": "Claude returns structured output with read-only tools. A plain step acts on it, so no write-capable tool is ever exposed to the model."}
]
```

## What was verified

- Checked on 2026-12-06 against these doc pages: `github-actions`, `github-actions-cloud-providers`, `code-review`, `code-review-local`, `gitlab-ci-cd`, `commands` (`/install-github-app`, `/code-review`, `/review`, `/security-review`, `/ship`, `/steward`, `/autofix-pr`, `/pr-comments`), `common-workflows`, `authentication` and `cli-reference`. Also the `anthropics/claude-code-action` repository on its `main` branch: `action.yml` (input and output names), `docs/usage.md`, `docs/solutions.md` and `docs/security.md`.
- Run locally with `claude --version` 2.1.332: `claude --help`, which lists `--from-pr`, the `setup-token` command and the `ultrareview` command. The four YAML blocks in this lesson were parsed with Ruby's standard YAML library (Psych) and load without errors. That checks syntax only.
- Not run: no workflow was executed on GitHub or GitLab, `/install-github-app` was not run, and no review was posted. The worked example and the behaviour of each workflow are described from the docs. The workflows are original compositions of documented inputs and flags, so test them in a throwaway repository first.
- Two sources differ and both are reported above: the Claude Code docs say a plain-text `prompt` has no shell access until tools are granted, while the action's `docs/usage.md` says the action runs in auto mode by default. The workflows here set `--permission-mode default` so the allow list is strict either way.
