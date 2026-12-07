---
title: Context and cost
module: Core control
order: 8
summary: See what fills the context window, measure it, shrink it with clear, compact and subagents, and read what a session costs.
time: 35 min
level: Intermediate
docs: https://code.claude.com/docs/en/context-window, https://code.claude.com/docs/en/costs, https://code.claude.com/docs/en/prompt-caching, https://code.claude.com/docs/en/model-config, https://code.claude.com/docs/en/statusline, https://code.claude.com/docs/en/commands, https://code.claude.com/docs/en/mcp
---

## The mental picture

The context window is a desk. Everything Claude knows about this session has to be on it: instructions, every file it read, every command's output, the whole conversation. The model remembers nothing between requests, so Claude Code sends the entire desk again with every request. A bigger desk does not make that free.

```text
loaded before you type                    grows as you work
+--------------------------------------+ +----------------------------------------+
| system prompt and tool definitions   | | your prompts                           |
| CLAUDE.md, unscoped rules            | | files Claude reads                     |
| auto memory (start of MEMORY.md)     | | command and search output              |
| MCP tool names, skill descriptions   | | Claude's replies, loaded skills, rules |
+--------------------------------------+ +----------------------------------------+
          re-sent, whole, on every request (cheaply while the cache is warm)

/clear    -> empty the right-hand side and start a new conversation
/compact  -> replace the right-hand side with a summary
subagent  -> do the reading on a second desk; only a summary comes back
```

## What it is

**Context** is everything in the window. The docs' example session shows the rough proportions: a few thousand tokens before you type (system prompt, CLAUDE.md, auto memory, MCP tool names, skill descriptions), then file reads and command output dominate. Those figures are illustrative; measure your own.

| Command | What it does |
|---|---|
| `/context` | Shows current usage as a grid, by category: system prompt, system tools, MCP tools, custom subagents, memory files, skills, messages. `/context all` expands the per-item list |
| `/clear [name]` | Starts a new conversation with empty context. The old one stays available through `/resume`. Aliases: `/reset`, `/new` |
| `/compact [instructions]` | Summarises the conversation so far, optionally with a focus |
| `/autocompact [auto\|<tokens>]` | Sets how full the window gets before automatic compaction |
| `/usage` | Session cost, plan usage limits and activity stats. `/cost` and `/stats` are aliases for it |
| `/statusline` | Sets up a status line, for example one that shows context percentage |
| `/model`, `/effort` | Change model and effort level |

**Auto-compaction** runs when the conversation approaches the auto-compact window, so a long session does not simply stop. It works like `/compact`. Details from early in the conversation can be lost, which is why persistent rules belong in CLAUDE.md.

**Cost.** Claude Code is charged by token. `/usage` shows two different things depending on how you pay:

| You use | What `/usage` tells you |
|---|---|
| API key (Console) or a cloud provider | The **Session** block: estimated cost in dollars, durations, tokens by model. Computed locally at list price, so it is an estimate, not a bill |
| Pro, Max, Ultra, Team or Enterprise | Plan usage bars and a breakdown of recent usage by skill, subagent, plugin and MCP server, with recommendations. The session dollar figure is not what you are billed |

For scale, the docs report an enterprise average of about $13 per developer per active day and $150 to $250 per developer per month, with 90% of users under $30 per active day.

## When to use it

| Situation | Do this | Why |
|---|---|---|
| Switching to unrelated work | `/clear` | Old history is re-sent on every turn; clearing costs nothing |
| Long task reaching a natural break | `/compact` with a focus | You choose what the summary keeps |
| You went down a wrong path | `/rewind` | Returns to a prefix that is already cached, instead of building a new one |
| A noisy side task: wide search, full test run, big log | A subagent | The output stays in its window |
| A quick question about something already in context | Ask directly | A subagent would have to gather the context again |
| You want a better answer, not less noise | Not a subagent | The docs note delegation does not improve the answer; it costs extra tokens |
| Simple, mechanical work | A smaller model or lower effort | Cheaper per request |
| Hours-old idle session, one small question | A new session | The first request after the cache expires reprocesses everything |

## Worked example

You will measure context before and after a subagent, a direct read, and a compaction.

1. Create a project with a log file large enough to see.

```bash
mkdir -p ~/cc-scratch/ctx && cd ~/cc-scratch/ctx && git init -q
```

2. Create `make_log.py`:

```python
import random

random.seed(7)
with open("big_log.txt", "w") as f:
    for i in range(600):
        level = "ERROR" if random.random() < 0.05 else "INFO"
        f.write(f"2026-01-01T00:{i // 60:02d}:{i % 60:02d} {level} request {i} handled by worker {i % 8}\n")
```

3. Run it and count the errors yourself. Expect 600 lines and 34 errors.

```bash
python3 make_log.py && wc -l big_log.txt && grep -c ERROR big_log.txt
```

4. Start Claude Code.

```bash
claude
```

5. Type `/context` and write down the total and the size of the messages category. This is your baseline: almost everything here loaded before you typed.

6. Ask: `Use a subagent to count the ERROR lines in big_log.txt. Report only the number.` Expect the answer 34.

7. The subagent runs in the background, so wait for its report to arrive. Then type `/context` again. The messages category should have grown only a little: the request, the call to the subagent and its short summary. The file contents went to the subagent's own window.

8. Now ask: `Read big_log.txt yourself, in full, and tell me which worker has the most errors.`

9. Type `/context`. Expect a much larger jump: the whole file is now in your conversation, and it will be re-sent with every later request.

10. Type `/compact keep only the error counts per worker`. When it finishes, run `/context` once more. The messages category should be far smaller. Ask `How many errors were there?` to confirm the fact you asked to keep survived.

11. Type `/usage`. On an API key, read the **Session** block. On a subscription, read the plan bars and the breakdown; press `d` or `w` to switch between the last 24 hours and 7 days. Note that the subagent's tokens are included: isolation keeps your context small, it does not make the work free.

12. Type `/clear`. Run `/context` a final time and compare with step 5.

## Going deeper

### What survives compaction

| Thing | After compaction |
|---|---|
| System prompt, output style | Still apply |
| Project-root CLAUDE.md, unscoped rules, auto memory | Re-read from disk |
| The plan from plan mode | Re-read from disk |
| Path-scoped rules, subdirectory CLAUDE.md | Gone until a matching file is touched again |
| Files Claude read or edited | Up to five are re-read, most recently modified first; a file over 5,000 tokens returns as a path reference only |
| Invoked skill bodies | Re-injected, capped at 5,000 tokens per skill and 25,000 in total |
| Instructions given only in chat | Summarised; may be lost |

Steer the summary in two ways: `/compact <instructions>` for one run, or a section in the project CLAUDE.md for every run, automatic ones included:

```markdown
# Compact instructions

When compacting, keep test output and the list of changed files.
```

### The auto-compact window

- On current models with a native 1M-token window, the default `auto` setting compacts near 400K tokens, not at 1M. Models with a 200K window compact at that boundary.
- Change it with `/autocompact 500k` (saved for the current model), `claude --autocompact 500k` (one launch), the `autoCompactWindow` setting, or the `CLAUDE_CODE_AUTO_COMPACT_WINDOW` variable. The minimum is 100K. Note the trap: `/autocompact 200` means 200,000, but the variable set to `200` means 200 tokens.
- Turn it off with `"autoCompactEnabled": false` or `DISABLE_AUTO_COMPACT=1`. Manual `/compact` still works.
- Idle compaction: on the one-hour cache, a conversation past about 200,000 tokens that sits idle for about an hour is compacted before the cache expires. Set `"idleCompaction": false` to stop that (v2.1.290 or later).
- `/rewind` can summarise only part of a conversation: pick a message and choose **Summarize from here** or **Summarize up to here**.

### Prompt caching explains most cost surprises

The API caches by exact prefix. Each request repeats the previous one and appends, so the unchanged start is read from cache at a lower rate. A change anywhere in the prefix recomputes everything after it.

| Keeps the cache | Invalidates it (one slower, dearer turn) |
|---|---|
| Editing files in your repo | Switching model |
| Editing CLAUDE.md mid-session (it is not reloaded until `/clear`, `/compact` or restart) | Changing effort level, on most models |
| Changing permission mode | Connecting or removing an MCP server |
| Invoking a skill or command | Enabling or disabling a plugin |
| Starting a subagent | `/compact` (the conversation layer is rebuilt) |
| `/rewind` | Upgrading Claude Code |

Cache lifetime is the other half. By default the main conversation gets a one-hour lifetime on a subscription within plan usage, and five minutes on an API key, a cloud provider or usage credits. Subagents get five minutes. So the first message after a long break reprocesses the full context, and `/compact` is most expensive on a cold, resumed session because the summary request has no cache to read. `/usage` shows a `Prompt cache (main)` line with hit share, misses and whether the cache is warm (v2.1.251 or later).

The practical rule from the docs: pick model and effort at the start of a session, and compact at natural breaks.

### Model and effort

- Sonnet handles most coding work and costs less than Opus. Set `model: haiku` on subagents that do simple jobs.
- Effort levels are `low`, `medium`, `high`, `xhigh` and `max`, depending on the model. Set with `/effort`, the `/model` picker, `--effort`, or settings. `max` is session-only.
- Thinking tokens are billed as output tokens. Phrases like "think hard" are plain prompt text; only `ultrathink` is recognised, and it applies to one turn.
- `MAX_THINKING_TOKENS` lowers the budget only on models with a fixed thinking budget; adaptive-reasoning models ignore it.

### MCP and tool search

MCP tool definitions are deferred by default: only tool names and server instructions load at session start, and Claude fetches a full definition through tool search when it needs it. The `ENABLE_TOOL_SEARCH` variable controls this: unset or `true` defers everything, `auto` or `auto:N` defers only once definitions pass a share of the window (10% by default), and `false` loads everything up front. Beyond that, disable servers you are not using from `/mcp`, and prefer a CLI such as `gh` where one exists, because a CLI adds no tool listing at all. See [MCP](14-mcp.html).

### A status line that shows usage

`/statusline show model name and context percentage` asks Claude Code to write the script and the setting for you. By hand, a status line is a command that receives session JSON on standard input. Save this as `~/.claude/statusline.py`:

```python
#!/usr/bin/env python3
import json
import sys

data = json.load(sys.stdin)
pct = (data.get("context_window") or {}).get("used_percentage") or 0
cost = (data.get("cost") or {}).get("total_cost_usd") or 0
print(f"[{data['model']['display_name']}] context {pct:.0f}% | ${cost:.2f}")
```

Test it without Claude Code. Expect `[Sonnet] context 12% | $0.55`.

```bash
echo '{"model":{"display_name":"Sonnet"},"context_window":{"used_percentage":12.4},"cost":{"total_cost_usd":0.55}}' | python3 ~/.claude/statusline.py
```

Then add it to `~/.claude/settings.json`:

```json
{
  "statusLine": {
    "type": "command",
    "command": "python3 ~/.claude/statusline.py"
  }
}
```

`cost.total_cost_usd` is the same local estimate as `/usage`. Subscribers may prefer `rate_limits.five_hour.used_percentage` and `rate_limits.seven_day.used_percentage`. The docs say that from v2.1.336 `used_percentage` is measured against the auto-compact window, not the model's full window; earlier versions used the full window.

### Limits for scripts and teams

| Where | Control |
|---|---|
| One `claude -p` run | `--max-budget-usd <amount>` and `--max-turns <n>` (print mode only). The budget uses the local estimate, so leave headroom |
| Claude Console (API) | Workspace spend limits. Claude Code creates a workspace named "Claude Code" on first sign-in |
| Team and Enterprise plans | The seat allowance is the ceiling; with usage credits on, spend limits per organisation, group or member |
| Bedrock, Google Cloud, Foundry | Your cloud's budget controls |
| Any setup | OpenTelemetry export for per-user token and cost metrics |

Organisations on contracted rates can set the managed `modelPricing` key so the estimates match their bill.

### Tokens spent while you are away

A session keeps spending when a `/loop` or scheduled task fires, when agent teammates are still running, when goal or background-command check-ins start turns, and for prompt suggestions after each reply. Each of those sends the full context.

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| One session for a whole day of unrelated tasks | Every turn re-sends all of it | `/clear` between tasks; pass a name to find the old one in `/resume` |
| Looking for a separate `/cost` report | It is an alias for `/usage` | Read the Session block in `/usage` |
| Treating the session dollar figure as a subscription bill | It is a list-price estimate meant for API users | Read the plan usage bars |
| Switching model or effort repeatedly mid-task | A cache miss each time | Choose at the start |
| Running `/compact` on a session resumed after hours | A large uncached request | Start fresh if you do not need the history |
| Using subagents to save money | They add their own requests | Use them for noise and parallelism; give simple ones `model: haiku` |
| Keeping a critical rule only in chat | Lost at compaction | Put it in CLAUDE.md, or a rule or hook |
| Pasting a 10,000-line log into the conversation | It stays for the rest of the session | Filter first, or have a subagent or hook extract the relevant lines |
| Assuming a 1M window means compaction at 1M | Default is near 400K | `/autocompact` if you need it later |

## Self-check

```quiz
[
  {"q": "After a subagent reads a large file and reports back, what is added to your main context?", "options": ["The whole file", "Nothing at all", "The call to the subagent and its summary", "The subagent's full transcript"], "answer": 2, "why": "A subagent works in its own context window. Only its final report returns, though its tokens still count toward your usage."},
  {"q": "You are on a Max subscription. What is the most useful part of `/usage` for you?", "options": ["The Session block's dollar figure, which is your bill", "The plan usage bars and the breakdown with recommendations", "Nothing; `/usage` is for API users only", "The `/cost` tab, which is separate"], "answer": 1, "why": "The session cost figure is a list-price estimate intended for API users. Subscribers see plan limits and an attribution breakdown on the same screen."},
  {"q": "Which action does NOT invalidate the prompt cache?", "options": ["Switching from Sonnet to Opus", "Changing permission mode from Manual to accept edits", "Connecting an MCP server", "Running `/compact`"], "answer": 1, "why": "A mode change does not alter the system prompt or tool definitions. The other three change the prefix or the model, each of which has its own cache."},
  {"q": "A path-scoped rule was loaded earlier. After `/compact`, is it still in context?", "options": ["Yes, all rules are re-read from disk", "No, it reloads only when Claude touches a matching file again", "Yes, but truncated to 5,000 tokens", "No, and it never loads again in this session"], "answer": 1, "why": "Path-scoped rules enter message history when triggered, so the summary replaces them. Root CLAUDE.md and unscoped rules are the ones re-read from disk."},
  {"q": "You return to a session after a two-hour break and ask a one-line question. Why can it be expensive?", "options": ["The model has to be reloaded", "The cache lifetime has passed, so the full conversation is reprocessed as uncached input", "Claude Code re-runs every earlier command", "Idle sessions are billed per minute"], "answer": 1, "why": "Every request sends the whole conversation. Once the cached prefix expires, the next request pays the full input rate for all of it."},
  {"q": "What does `/compact focus on the API changes` give you that waiting for auto-compaction does not?", "options": ["A larger context window", "Control over what the summary keeps, at a moment you choose", "A free summary", "Permanent storage of the conversation"], "answer": 1, "why": "Both produce a summary, but the manual form lets you direct it and time it at a natural break instead of mid-task."}
]
```

## What was verified

- **Docs checked on 2026-12-06:** `context-window`, `costs`, `prompt-caching`, `model-config` (effort levels, auto-compact window and thresholds), `statusline` (setup, available data, context window fields), `commands` (`/context`, `/clear`, `/compact`, `/autocompact`, `/usage`, `/cost`, `/stats`, `/statusline`), `mcp` (tool search), `settings-reference` (`autoCompactEnabled`, `idleCompaction`), `best-practices`, `debug-your-config` (the `/context` categories) and `cli-reference` (`--max-budget-usd`, `--max-turns`, `--autocompact`).
- **Run locally** with `claude --version` 2.1.332: `claude --help` (confirmed `--autocompact`, `--effort`, `--max-budget-usd` and `--model`). `make_log.py` was run and produced 600 lines with 34 `ERROR` lines. The status line script was run against the sample JSON and printed the expected line. Both JSON examples were validated with `python3 -I -m json.tool`.
- **Not run:** every interactive step (4 to 12): `/context`, the subagent, `/compact`, `/usage`, `/clear`. The size of the changes you will see is not measured here; only their direction is predicted from the docs. The status line was not installed into a real settings file, and `/statusline` was not run.
- **Version note:** the docs describe behaviour up to v2.1.336, newer than the 2.1.332 installed here, so the `used_percentage` change may not match your version. The cost figures are quoted from the docs' costs page and were not independently checked.
