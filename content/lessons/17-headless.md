---
title: Headless mode
module: Scale and automate
order: 17
summary: Run Claude Code from scripts with claude -p, parse its JSON result, and cap what an unattended run can do and spend.
time: 40 min
level: Advanced
docs: https://code.claude.com/docs/en/headless, https://code.claude.com/docs/en/cli-reference, https://code.claude.com/docs/en/permission-modes, https://code.claude.com/docs/en/authentication
---

## The mental picture

Interactive Claude Code is a conversation. Headless Claude Code is a Unix command: text in, text out, an exit status, and nobody to answer questions.

```text
stdin (optional data) ─┐
prompt argument ───────┼─> claude -p ──> stdout: text | one JSON object | JSON lines
flags: tools, caps ────┘        │
                                └─────> exit status: 0 ok, non-zero failed
```

Because nobody is there to click "allow", everything the run may do has to be decided before it starts.

## What it is

`claude -p "prompt"` (long form `--print`) runs the same agent loop as the interactive tool, prints the result and exits. The docs call this non-interactive mode. It is the Agent SDK driven from the command line.

| Need | Flag |
|---|---|
| Output shape | `--output-format text` (default), `json`, or `stream-json` |
| Validated JSON answer | `--json-schema '<schema>'` with `--output-format json` |
| Pre-approve tools | `--allowedTools "Read" "Bash(git diff *)"` |
| Deny or remove tools | `--disallowedTools "Bash(rm *)"`, or restrict the built-in set with `--tools "Read,Edit"` |
| Baseline permission behaviour | `--permission-mode dontAsk`, `acceptEdits`, `auto`, `plan` |
| Stop after N agentic turns | `--max-turns 10` |
| Stop at an estimated spend | `--max-budget-usd 0.50` |
| Add to or replace the system prompt | `--append-system-prompt`, `--system-prompt`, and the `-file` form of each |
| Continue a conversation | `--continue`, or `--resume <session-id>` |
| Model and fallback | `--model sonnet`, `--fallback-model sonnet,haiku` |
| MCP servers for this run only | `--mcp-config ./mcp.json`, plus `--strict-mcp-config` to ignore all others |
| Skip your local configuration | `--bare` |
| Streaming input | `--input-format stream-json` |

With `--output-format json` you get one object. The fields scripts use most:

| Field | Meaning |
|---|---|
| `type`, `subtype` | `"result"` and `success`, `error_max_turns`, `error_max_budget_usd`, `error_during_execution` or `error_max_structured_output_retries` |
| `is_error` | Whether the run ended in an error state. Check this, not only `subtype` |
| `result` | The final text (success shape only) |
| `structured_output` | Your schema-shaped answer, when `--json-schema` was used and validation succeeded |
| `session_id` | Pass to `--resume` |
| `num_turns`, `duration_ms`, `duration_api_ms` | How much work happened |
| `total_cost_usd`, `usage`, `modelUsage` | A client-side cost estimate and token counts. Not a bill |
| `permission_denials` | Tool calls that were refused |
| `terminal_reason`, `stop_reason` | Why the loop ended, for example `completed`, `max_turns`, `budget_exhausted` |

## When to use it

| Situation | Use it? | Why |
|---|---|---|
| A repeatable check in a build script or git hook | Yes | Same prompt, same flags, exit status to branch on |
| The same task over many files | Yes, in a loop or with `xargs` | Each file gets a fresh, small context |
| Summarising logs or diffs piped from another command | Yes | Piped data needs no tool permissions at all |
| Exploratory work where you will steer | No | You want the conversation. Use the interactive tool |
| A product feature with callbacks, custom tools or approvals in your own UI | No, use the [Agent SDK](18-agent-sdk.html) | Typed messages and in-process hooks beat parsing stdout |
| Work on GitHub events | Usually the [GitHub Action](19-github-ci.html) | It handles tokens, comments and trigger checks |

## Worked example

Work in an empty scratch directory. Every step makes a real, small, billed request. Python 3 is used to read JSON so you do not need `jq`.

1. Make one call and save the result.

```bash
mkdir headless-demo && cd headless-demo
```

```bash
claude -p "Reply with the single word ok" --output-format json --max-turns 1 > out.json; echo "exit=$?"
```

Expect `exit=0`.

2. Read the fields a script cares about.

```bash
python3 -c "import json; d=json.load(open('out.json')); print(d['subtype'], d['is_error'], d['num_turns'], d['total_cost_usd'], d['session_id'])"
```

Expect `success False 1`, a small cost and a UUID. If you see `True` and `exit=1`, print `d['result']`: a failure inside the run, such as an expired login, is reported there.

3. Pipe data in. No tools are needed because the data arrives on stdin.

```bash
printf 'ERROR db timeout\nINFO retry 1\nERROR db timeout\nINFO ok\n' | claude -p "Count the ERROR lines. Reply with the number only."
```

Expect `2`.

4. Ask for a validated shape.

```bash
claude -p "List three primary colours." --output-format json --json-schema '{"type":"object","properties":{"colours":{"type":"array","items":{"type":"string"}}},"required":["colours"]}' > colours.json
```

```bash
python3 -c "import json; print(json.load(open('colours.json')).get('structured_output'))"
```

Expect a dictionary with a `colours` list. Use `.get`: when the run ends without valid structured output, the field is absent.

5. Continue a specific conversation by id.

```bash
SID=$(python3 -c "import json; print(json.load(open('out.json'))['session_id'])")
```

```bash
claude -p "What single word did you reply with earlier?" --resume "$SID"
```

Expect `ok`.

6. See a denial instead of a hang. `dontAsk` refuses anything not pre-approved.

```bash
claude -p "Create a file named note.txt containing hi" --output-format json --permission-mode dontAsk --allowedTools "Read" > deny.json; ls
```

```bash
python3 -c "import json; d=json.load(open('deny.json')); print(len(d['permission_denials']), d['result'][:120])"
```

Expect no `note.txt`, at least one denial, and a result explaining that Claude could not write the file.

## Going deeper

### What decides a tool call when nobody is watching

From Claude Code v2.1.302, a `-p` run with no permission mode set starts in Manual mode (`default`, shown as `manual` in `claude --help`). A call that would have prompted is denied unless an allow rule, a hook or a permission prompt tool approves it. So the model for unattended runs is: allow rules open doors, the mode decides everything else.

| Combination | Effect |
|---|---|
| `--allowedTools` only | Listed calls run. Read-only actions run. Anything else that needs approval is denied |
| `--permission-mode dontAsk` plus `--allowedTools` | The same, stated explicitly. The usual choice for CI |
| `--permission-mode acceptEdits` | File edits and common file commands (`mkdir`, `mv`, `cp`) run. Other shell commands still need a rule |
| `--permission-mode auto` | A classifier reviews actions. A bare `Bash` allow rule is dropped so each command is still judged |
| `--permission-prompts none` | For runs with a permission host (an SDK callback or `--permission-prompt-tool`): deny rather than wait for it |

`--allowedTools` approves. It does not restrict. To remove tools from Claude's context use `--tools` (built-ins) or a bare name in `--disallowedTools`.

Rules use permission rule syntax. `Bash(git diff *)` matches `git diff` with any arguments. The space before `*` matters: `Bash(git diff*)` would also match `git diff-index`. For files, scope with `Edit(./src/**)`. A `Write(path)` rule is accepted but never matches, so use `Edit(path)` for both tools.

### `--bare` and why CI wants it

Without `--bare`, `claude -p` loads what an interactive session would: your hooks, skills, MCP servers, auto memory and `CLAUDE.md`, including a repository's own `.claude/settings.json` hooks and `.mcp.json` servers. There is no trust dialog in `-p` mode. A repository you do not trust can therefore run code on your machine the moment you run `claude -p` inside it.

`--bare` skips all of that discovery and starts faster. The trade-offs:

- It never reads OAuth credentials or the keychain. Set `ANTHROPIC_API_KEY`, or supply an `apiKeyHelper` through `--settings`. `CLAUDE_CODE_OAUTH_TOKEN` is not read in bare mode.
- Hooks do not run, even ones you pass with `--settings`.
- Pass what the run needs explicitly: `--append-system-prompt-file`, `--mcp-config`, `--settings`, `--agents`, `--plugin-dir`.

The docs say bare mode will become the default for `-p` in a future release.

### Authentication for automation

| Credential | Use |
|---|---|
| `ANTHROPIC_API_KEY` | Console API key. Always used in `-p` mode when present, and it outranks a subscription login |
| `CLAUDE_CODE_OAUTH_TOKEN` | A one-year token from `claude setup-token`, tied to your subscription. Not read by `--bare` |
| `apiKeyHelper` setting | A script that prints a short-lived key |
| Cloud provider variables | `CLAUDE_CODE_USE_BEDROCK`, `CLAUDE_CODE_USE_VERTEX`, `CLAUDE_CODE_USE_FOUNDRY` with that provider's own credentials |

A stray `ANTHROPIC_API_KEY` in your shell silently moves headless runs from your subscription to API billing.

### Caps are estimates and limits, not guarantees

- `--max-budget-usd` is checked against a client-side estimate. Spend can pass the cap, so leave headroom. On `--resume`, earlier runs' totals do not count toward the cap, although `total_cost_usd` does report the whole conversation.
- `--max-turns` ends the run with `error_max_turns` and a non-zero exit. Resume with a higher limit to continue.
- Add an outer time limit from your shell or CI system. SIGTERM makes Claude Code exit with code 143 and leaves the turn unfinished.
- Piped stdin is capped at 10 MB. For larger inputs, write a file and name its path in the prompt.

### Exit status and the result object disagree less than you fear

Exit 0 means success, non-zero means failure. An invalid flag is reported on stderr before the run starts. A failure inside the run is printed as the result on stdout. On the machine used for this lesson, an expired login produced exit code 1 together with a JSON object whose `subtype` was `success` and `is_error` was `true`. So gate on the exit status, or on `is_error`, never on `subtype` alone.

### Streaming

```bash
claude -p "Explain recursion" --output-format stream-json --verbose --include-partial-messages
```

Each line is a JSON event. The first is normally `system` with subtype `init` (model, tools, `mcp_servers`, plugins). Find the final `result` by `type`, not by position, because background work can add turns after a result. `system/init` also carries `mcp_server_errors` and `plugin_errors`, which let a CI job fail when a server it depends on did not load.

`--input-format stream-json` reads user messages from stdin as JSON lines, so one process can serve several turns. A message has the shape `{"type":"user","message":{"role":"user","content":"..."}}`.

### System prompts and resumed sessions

`--append-system-prompt` keeps Claude Code's default prompt and adds yours. `--system-prompt` replaces it, including the tool guidance and safety text. The prompt is recorded on a conversation's first request and reused on `--resume` and `--continue`, so changed prompt flags have no effect on a resumed conversation until it is compacted. Pass `--system-prompt-snapshot off` while you iterate.

`-p --continue` picks the most recent session in the current directory, including other `-p` runs. In parallel scripts always capture `session_id` and use `--resume`.

### Script patterns

Lint as reviewer, in a `package.json` script or a Makefile:

```bash
git diff main | claude -p "You are a typo linter. For each typo in this diff print file:line and the fix. Print nothing else."
```

Log triage with a machine-readable verdict:

```bash
tail -n 200 app.log | claude -p "Classify the most serious problem in this log." --output-format json --json-schema '{"type":"object","properties":{"severity":{"enum":["none","low","high"]},"summary":{"type":"string"}},"required":["severity","summary"]}'
```

Fan-out over files, four at a time, with every run boxed in:

```bash
mkdir -p out && printf '%s\n' src/*.py | xargs -P 4 -I {} sh -c 'claude -p "Summarise $1 in one sentence." --allowedTools Read --permission-mode dontAsk --max-turns 3 --max-budget-usd 0.20 > "out/$(basename "$1").txt"' _ {}
```

The file name is passed as `$1` rather than pasted into the command string, so an odd file name cannot change the command. Try a fan-out on three files before you run it on three hundred.

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| No allow rules in a `-p` run | Edits and commands are denied and Claude reports it could not do the task | Add `--allowedTools`, or a permission mode that fits |
| Treating `--allowedTools` as a sandbox | Other tools are still available, and an allowed `Bash(python3 *)` can write any file | Combine `--tools`, narrow rules and `dontAsk`. Use the sandbox or a container for real isolation |
| `--dangerously-skip-permissions` in CI on a real runner | Any injected instruction in a file or issue can run anything | Reserve it for throwaway sandboxes without network access |
| Putting the prompt after `--allowedTools` | The flag takes a list (`<tools...>` in `--help`), so the prompt can be read as a tool name | Put the prompt directly after `-p` |
| Checking only `subtype == "success"` | An API error can still carry that subtype | Check the exit status or `is_error` |
| Using `--continue` in parallel jobs | A job continues another job's conversation | Capture `session_id`, use `--resume` |
| `--bare` with a subscription token | Authentication fails | Use `ANTHROPIC_API_KEY` or drop `--bare` |
| Trusting `total_cost_usd` as the invoice | Small differences from the bill | Treat it as an estimate and set budgets with headroom |

## Self-check

```quiz
[
  {"q": "A CI job runs `claude -p \"Fix the lint errors\" --allowedTools \"Read\"` on Claude Code v2.1.302 or later with no permission mode set. What happens when Claude tries to edit a file?", "options": ["The job hangs waiting for approval", "The edit is denied and the run continues", "The edit runs because -p skips permissions"], "answer": 1, "why": "With no mode set a -p run starts in Manual mode, where a call that needs approval and matches no allow rule is denied. Nothing waits for a person."},
  {"q": "Which statement about `--allowedTools \"Read\" \"Edit\"` is correct?", "options": ["Claude can only use Read and Edit", "Read and Edit calls are pre-approved, and other tools remain available subject to the permission mode", "It removes every other tool from Claude's context"], "answer": 1, "why": "`--allowedTools` approves. Restricting availability is the job of `--tools` or a bare name in `--disallowedTools`."},
  {"q": "Your script decides success with `subtype == \"success\"`. Why is that not enough?", "options": ["`subtype` is only present in stream-json output", "A result can have subtype `success` while `is_error` is true, for example after an API or authentication error", "`subtype` is always `success`"], "answer": 1, "why": "The SDK reference documents `is_error` being true on the success shape in some cases, and it was observed locally with an expired login. Check `is_error` or the exit status."},
  {"q": "You add `--bare` to a job that authenticated with `CLAUDE_CODE_OAUTH_TOKEN`. What changes?", "options": ["Nothing, bare mode only affects speed", "Authentication fails, because bare mode does not read OAuth credentials", "The token is upgraded to an API key"], "answer": 1, "why": "Bare mode uses `ANTHROPIC_API_KEY` or an `apiKeyHelper` for the Anthropic API and never reads OAuth tokens or the keychain."},
  {"q": "Why is `claude -p` inside a freshly cloned, untrusted repository risky without `--bare`?", "options": ["It uploads the repository to a public server", "There is no trust dialog in -p mode, so the repository's own hooks and MCP servers are loaded and can run", "It disables all permission rules"], "answer": 1, "why": "Non-interactive runs skip the workspace trust dialog and load project configuration, including hooks in `.claude/settings.json` and servers in `.mcp.json`."},
  {"q": "A run is capped with `--max-budget-usd 1.00`. Which expectation is right?", "options": ["Spend can never exceed 1.00", "The cap is checked against a client-side estimate and spend can pass it, so leave headroom", "The cap includes the cost of earlier runs when you use --resume"], "answer": 1, "why": "The docs describe the cap as estimate-based and advise headroom. Totals restored from a resumed session do not count toward it."}
]
```

## What was verified

- Checked on 2026-12-06 against these doc pages: `headless`, `cli-reference`, `permission-modes`, `permissions`, `authentication`, `sessions`, `best-practices`, and the `SDKResultMessage` type in `agent-sdk/typescript`.
- Run locally with `claude --version` 2.1.332: `claude --help`, and every flag named in this lesson was compared with it. All appear except `--max-turns`, `--permission-prompt-tool` and the `-file` system prompt flags, which are in the CLI reference but not in this version's `--help` output. `--max-turns 1` was accepted without an unknown-option error.
- Two `claude -p "Reply with the single word ok" --output-format json --max-turns 1` calls were made from an empty directory. Both failed authentication in the test environment, so only the failure shape was observed: exit code 1, one JSON object on stdout with `type: result`, `subtype: success`, `is_error: true`, the error text in `result`, and the keys `api_error_status`, `duration_api_ms`, `duration_ms`, `is_error`, `modelUsage`, `num_turns`, `permission_denials`, `result`, `session_id`, `stop_reason`, `terminal_reason`, `total_cost_usd`, `usage` and `uuid`, plus a few newer diagnostic keys.
- The `xargs` line was run with `echo` in place of `claude` to confirm the quoting, including a file name containing a space.
- Not run: a successful `-p` call, so the expected outputs in the worked example, `--json-schema`, `--resume`, `dontAsk` denials, `stream-json`, `--input-format stream-json`, `--bare`, `--fallback-model`, `--mcp-config` and the budget and turn limits are described from the docs. The stdin message shape for `--input-format stream-json` comes from the Agent SDK streaming-input examples. The CLI pages do not spell it out.
