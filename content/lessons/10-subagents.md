---
title: Subagents
module: Extend
order: 10
summary: Delegate noisy or specialised work to subagents with their own context, tools, model and system prompt, and know what that costs.
time: 40 min
level: Intermediate
docs: https://code.claude.com/docs/en/sub-agents, https://code.claude.com/docs/en/cli-reference
---

## The mental picture

A subagent is a contractor you send into another room. You hand over a written brief. They do the messy work there, with their own tools, and come back with a one-page report. The mess stays in their room.

```text
Main conversation (your context window)
  |
  |  1. Claude writes a delegation message (the only thing the subagent knows)
  v
+--------------------------------------------------+
| Subagent: fresh context window                   |
|   system prompt = the agent file's Markdown body |
|   tools, model, permission mode = frontmatter    |
|   reads 40 files, runs tests, 30k tokens of logs |
+--------------------------------------------------+
  |
  |  2. Only the final report returns
  v
Main conversation grows by a few hundred tokens, not 30k
```

Two consequences follow. The brief has to stand on its own, because the subagent does not see your conversation. And the report is a summary, so detail is lost on the way back.

## What it is

A **subagent** is a separate Claude instance that runs inside your session. It has its own context window, its own system prompt, a tool list you control, and optionally its own model. Its requests count toward the same usage limits as your main conversation.

### Built-in subagents

| Name | Tools | Notes |
|------|-------|-------|
| `Explore` | Read-only: no Edit, Write or NotebookEdit. Has Bash and MCP tools. | Codebase search. Starts without your `CLAUDE.md` and git status. Claude picks a thoroughness: quick, medium or very thorough. |
| `Plan` | Same read-only set | Research during plan mode. Also skips `CLAUDE.md` and git status. |
| `general-purpose` | Every tool available to subagents | Multi-step work that explores and modifies. |
| `claude`, `statusline-setup`, `claude-code-guide`, `web-fetch` | Varies | Helper agents for specific jobs. |

### Custom subagents

A custom subagent is a Markdown file: YAML frontmatter, then the system prompt. Only `name` and `description` are required. The subagent receives that body plus basic environment details, not the full Claude Code system prompt.

| Field | What it does |
|-------|--------------|
| `name` | Identifier. The filename does not have to match. No `:` allowed. |
| `description` | When Claude should delegate to it. |
| `tools` | Allowlist, comma-separated or a YAML list. Omit to inherit everything available to subagents. |
| `disallowedTools` | Removed from the inherited or listed set. |
| `model` | `sonnet`, `opus`, `haiku`, `fable`, a full model ID, or `inherit`. |
| `permissionMode` | `default`, `acceptEdits`, `auto`, `dontAsk`, `bypassPermissions` or `plan`. |
| `maxTurns` | Stop after this many agentic turns; output is marked partial. |
| `skills` | Skills whose full content is preloaded at startup. |
| `mcpServers` | Extra MCP servers, by name or defined inline. |
| `hooks` | Hooks that run only while this subagent is active. |
| `memory` | `user`, `project` or `local`: a persistent notes directory. |
| `background` | `true` keeps it in the background even when Claude asks to wait. |
| `isolation` | `worktree` runs it in a temporary git worktree. |
| `effort` | `low` to `max`, overriding the session level. |
| `omitClaudeMd` | `true` starts it without user, project and local `CLAUDE.md`. |
| `autoCompactWindow` | Compact earlier, at a token count of `100000` or more. |
| `initialPrompt` | First user turn when the agent runs as the main session. |
| `color` | Display colour in the task list. |
| `experimental` | Map of experimental options such as `cacheTtl`. |

Multi-word fields are camelCase here (`maxTurns`), while skill fields are hyphenated (`allowed-tools`). A field Claude Code does not recognise is ignored without an error.

### Scopes and precedence

When two subagents share a name, the higher row wins.

| Priority | Location | Scope |
|----------|----------|-------|
| 1 | Managed settings | Organization |
| 2 | `--agents` CLI flag | This session only |
| 3 | `.claude/agents/` | This project |
| 4 | `~/.claude/agents/` | All your projects |
| 5 | A plugin's `agents/` directory | Where the plugin is enabled |

Here project beats personal, which is the reverse of skills. Both agent directories are scanned recursively, and subfolders do not change the name.

> **Note:** On current versions `/agents` only prints a reminder to ask Claude or to edit the files in `.claude/agents/` and `~/.claude/agents/`. The interactive wizard existed on v2.1.197 and earlier.

## When to use it

| Situation | Use a subagent? | Why |
|-----------|-----------------|-----|
| Running tests, reading logs, fetching docs | Yes | Verbose output stays out of your context |
| Three independent research questions | Yes, in parallel | Each explores alone; Claude merges the reports |
| A reviewer that must never edit | Yes, with a `tools` allowlist | The restriction is enforced, not requested |
| Routine work that a cheaper model handles | Yes, with `model: haiku` | Cost control |
| Tight back-and-forth with you | No | You cannot iterate with a summary |
| A quick, targeted edit | No | Starting fresh and re-gathering context is slower |
| A question about what is already in context | No, use `/btw` | No tools needed, nothing added to history |
| Workers that must debate each other | No, see [Agent teams](11-agent-teams.html) | Subagents report to the caller |

## Worked example

You will write a `test-runner` subagent that runs a test suite and returns only the failures. Use any project with tests. The steps below use the course starter in `projects/review-crew`, which has six tests and one deliberate failure.

1. Get the starter if you do not have it yet, then go to the project and create the agents folder.

```bash
git clone https://github.com/RupeshKoirala/learnclaudecode.git
```

```bash
cd learnclaudecode/projects/review-crew
```

```bash
mkdir -p .claude/agents
```

2. Create `.claude/agents/test-runner.md`:

```markdown
---
name: test-runner
description: Runs the project's test suite and reports only the failures and their likely cause. Use proactively after code changes or when the user asks whether the tests pass.
tools: Bash, Read, Grep, Glob
model: haiku
maxTurns: 15
color: green
---

You run tests and report. You never edit files.

1. Find the test command: check the README first, then fall back to `python3 -m unittest`.
2. Run it once. Do not paste the full log into your answer.
3. First line of your answer: `PASS <n> tests` or `FAIL <x> of <n>`.
4. For each failure give the test name, `file:line`, and one sentence on the likely cause after reading the code under test.
```

3. Check that the frontmatter parses.

```bash
claude plugin validate .claude/agents
```

Expected: `Validation passed`. This catches YAML that does not parse. It does not catch a misspelled field name, so read your field names against the table above.

4. Start `claude` and delegate explicitly:

```text
Use the test-runner subagent to check whether the tests pass.
```

Look for a tool call row such as `test-runner(...)` in the transcript, then a short report that starts with `FAIL 1 of 6`. If a permission prompt for the test command appears, it names the subagent that is asking; approve it. Claude Code watches the agents folders, so no restart is needed after you add the file.

5. By default the subagent runs in the background and its report arrives as a notification. While it runs, open `/tasks`. The row shows which model the subagent is on.

6. Try the other two ways to invoke it. An @-mention forces delegation for one task:

```text
@agent-test-runner run the tests again
```

Automatic delegation relies on the description:

```text
I changed store.py. Are we still green?
```

7. Compare the cost. Run `/context` and note the size of the conversation. The unittest log and the files the subagent read are not in it.

8. Try a throwaway agent with no file. Quit, then start a session with one defined on the command line:

```bash
claude --agents '{"explainer": {"description": "Explains one file in plain language. Use when asked to explain a file.", "prompt": "Explain the file you are given in five bullet points for a new team member. Read only.", "tools": ["Read", "Grep", "Glob"], "model": "haiku"}}'
```

Ask it to explain `linkshelf/store.py`. The agent disappears when the session ends.

## Going deeper

### What a subagent actually starts with

A non-fork subagent receives: its own system prompt, the delegation message, your `CLAUDE.md` hierarchy (unless it is Explore, Plan, or sets `omitClaudeMd`), a git status snapshot, and any preloaded skills. It does not receive your conversation, files Claude already read, skills you already invoked, your output style, or the main conversation's auto memory. If a rule must reach the subagent, say so when you delegate.

### Foreground, background and fork mode

With nothing configured, a subagent that Claude spawns from your main conversation starts in the **background**: you keep working, and the result arrives later as a completion notification. Background subagents get a smaller built-in tool set (file tools, Bash, web tools, Skill, MCP tools and a few more) and surface permission prompts in your main session.

A **fork** is different: it inherits your whole conversation, system prompt and tools, shares the prompt cache, and returns only its result. Start one with `/subtask <task>`. Fork mode, which lets Claude start forks itself, is on by default. While it is on, Claude cannot wait for a subagent in interactive sessions. To let Claude wait, set `CLAUDE_CODE_FORK_SUBAGENT` to `0` in the `env` block of your settings, restart, and ask it to wait. In `claude -p` and the Agent SDK, Claude can wait without that change.

### Nesting and limits

Subagents **can** spawn subagents: by default up to three layers below the main conversation. At the limit the `Agent` tool is withheld. Set `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` to change it; `1` turns nesting off. To keep one subagent from spawning, leave `Agent` out of its `tools` or add it to `disallowedTools`. By default at least 20 subagents can run at once (`CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS`). A nested subagent with no `model` field runs on the model of the subagent that spawned it, not on your main model.

### Tool restriction traps

- `tools: Read, Grep, Glob, Bash` is not read-only. Bash can still write files.
- `disallowedTools: Bash(git push *)` removes **all** of Bash, not only the matching command. To block specific commands, use a `permissions.deny` rule in settings.
- If both fields are set, `disallowedTools` is applied first, then `tools`.
- Some tools are never available to a subagent whatever you list, including `AskUserQuestion` and `EnterPlanMode`.
- `memory` adds Read, Write and Edit to the subagent's tools, and they work outside the memory directory. A "read-only" reviewer with memory can write files unless you list those tools in `disallowedTools`.

### Permission mode is inherited more often than set

If the main conversation is in `bypassPermissions`, `acceptEdits` or auto mode, the subagent runs in that mode and your `permissionMode` field is ignored. If the main conversation is in plan mode, the subagent stays in plan mode. A subagent only runs in `bypassPermissions` when the main conversation does.

### Model order

Claude Code uses the first of: the model Claude passes for that invocation, the `model` field, the `CLAUDE_CODE_SUBAGENT_MODEL` environment variable, then the parent's model. Add `CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1` to force one model onto every subagent, which makes the `model` field ignored.

### Resuming

Each delegation creates a new instance. To continue earlier work, ask Claude to resume that subagent ("continue that review and now check authorization"). Claude uses the `SendMessage` tool with the agent's ID or name, and the subagent keeps its full history. Explore and Plan can finish without an ID, so use `general-purpose` or a custom agent for work you will continue. Transcripts live at `~/.claude/projects/{project}/{sessionId}/subagents/agent-{agentId}.jsonl` and survive compaction of the main conversation.

### Persistent memory

`memory: project` gives the subagent `.claude/agent-memory/<name>/`, which you can commit. `user` uses `~/.claude/agent-memory/<name>/`, and `local` uses `.claude/agent-memory-local/<name>/`. The first 200 lines or 25KB of `MEMORY.md` there are added to its system prompt. It is part of auto memory: turn auto memory off and the field does nothing.

### Running the whole session as an agent

`claude --agent <name>`, or the `agent` setting, makes the main thread take on that agent's prompt, tools and model. The agent's prompt replaces the default system prompt. Only in this mode does `tools: Agent(worker, researcher)` restrict which subagent types can be spawned.

### Patterns and their cost

| Pattern | Prompt shape | Watch out for |
|---------|--------------|---------------|
| Isolate verbose work | "Use a subagent to run the tests and report only failures" | Lost detail; ask for `file:line` in the report |
| Parallel research | "Research auth, storage and the API in parallel using separate subagents" | Each report lands in your context; many long reports add up |
| Chained specialists | "Use the reviewer to find performance issues, then the optimizer to fix them" | Claude relays context between them; it can drop facts |
| Reviewer agents | A read-only agent with a narrow checklist | Narrow descriptions so Claude routes to the right one |

Every subagent spends its own tokens, starts cold, and gathers context again. A fork is cheaper for work that needs your current context because it reuses the prompt cache. Custom subagent descriptions are loaded in every session; above a combined 15,000 tokens Claude Code warns at startup.

## Common mistakes

| Mistake | What happens | Fix |
|---------|--------------|-----|
| Vague delegation: "review this" | The subagent has no idea what "this" is | Name files, the goal and the report format |
| Expecting it to know the conversation | It repeats work or guesses | Put the facts in the brief, or use `/subtask` to fork |
| Treating `tools` with Bash as read-only | Files can still change through Bash | Drop Bash, or add a `PreToolUse` hook |
| `max-turns` or `maxturns` in frontmatter | Ignored silently | Use exact camelCase names |
| File with no `name` or no `description` | The file is skipped | Both are required |
| Asking Claude to "wait" in an interactive session | It reports the agent is still running | Turn fork mode off, or just keep working |
| Dozens of agents with long descriptions | Startup warning and wasted context | Short descriptions; detail goes in the body |
| Using a subagent for a two-line fix | Slower and more expensive | Do it in the main conversation |

## Self-check

```quiz
[
  {"q": "You have a long debugging conversation and delegate to a custom subagent with the message \"fix the bug we discussed\". Why does it struggle?", "options": ["Custom subagents cannot edit files", "It starts with a fresh context and only sees the delegation message, not your conversation", "Subagents always run on Haiku", "It needs `memory: project` to read the conversation"], "answer": 1, "why": "A non-fork subagent does not inherit conversation history. Everything it needs must be in the delegation message, or you should use a fork, which does inherit the conversation."},
  {"q": "A subagent has `tools: Read, Grep, Glob, Bash` and `disallowedTools: Bash(rm *)`. What can it do?", "options": ["Everything in the list except `rm` commands", "Only Read, Grep and Glob, because the entry removes the whole Bash tool", "Nothing; the definition fails to load", "Everything, because `tools` overrides `disallowedTools`"], "answer": 1, "why": "A `disallowedTools` entry with a specifier still removes the entire tool, and `disallowedTools` is applied before `tools`. Use a `permissions.deny` rule to block specific commands."},
  {"q": "The same agent name exists in `~/.claude/agents/` and in the project's `.claude/agents/`. Which definition is used?", "options": ["The personal one, as with skills", "The project one", "Whichever file is newer", "Both are merged field by field"], "answer": 1, "why": "For subagents, project (priority 3) beats user (priority 4). Skills resolve the other way round, with personal over project."},
  {"q": "Your main session is in `acceptEdits` mode and a subagent sets `permissionMode: plan`. What mode does the subagent run in?", "options": ["`plan`, because frontmatter wins", "`acceptEdits`, because the main conversation's mode takes over", "`default`", "It refuses to start"], "answer": 1, "why": "When the main conversation is in `bypassPermissions`, `acceptEdits` or auto mode, the subagent runs in that same mode and its `permissionMode` field is ignored."},
  {"q": "Which statement about nested subagents matches the current docs?", "options": ["Subagents can never spawn subagents", "Subagents can spawn their own subagents, by default up to three layers below the main conversation", "Nesting is unlimited", "Only built-in subagents can nest"], "answer": 1, "why": "Nesting is allowed by default with a depth limit of three layers, adjustable with `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH`. Setting it to `1` turns nesting off."}
]
```

## What was verified

- Checked against the official docs on 2026-12-06: `sub-agents`, `commands` (the `/agents`, `/tasks` and `/subtask` rows), `cli-reference` (`--agent`, `--agents`) and `permissions`.
- Run locally with Claude Code 2.1.332: `claude --version`; `claude --help`, which lists `--agent <agent>` and `--agents <json-or-file>`; and `claude plugin validate .claude/agents` on the exact `test-runner.md` above (passed).
- Tested: a second agent file with deliberately misspelled fields (`maxturns`, `disallowed-tools`) also passed `claude plugin validate`, even with `--strict`, on 2.1.332. That is why step 3 warns that the validator does not catch field-name typos.
- The starter's test suite was run with `python3 -m unittest`: 6 tests, 1 failure, matching the `FAIL 1 of 6` the example expects.
- **Not run:** steps 4 to 8. No interactive `claude` session and no `claude -p` was started, so delegation, the background notification, `/tasks`, the @-mention and the `--agents` session were not observed live. The JSON in step 8 was checked to parse with Python.
