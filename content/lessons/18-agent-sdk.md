---
title: The Claude Agent SDK
module: Scale and automate
order: 18
summary: Embed the Claude Code agent loop in your own Python or TypeScript program, with custom tools, hooks, sessions and typed results.
time: 45 min
level: Advanced
docs: https://code.claude.com/docs/en/agent-sdk/overview, https://code.claude.com/docs/en/agent-sdk/quickstart, https://code.claude.com/docs/en/agent-sdk/python, https://code.claude.com/docs/en/agent-sdk/typescript
---

## The mental picture

The SDK is not a thin wrapper around an HTTP API. It starts the Claude Code program as a child process and talks to it over standard input and output.

```text
your app ──query(prompt, options)──> Agent SDK ──spawns──> claude (subprocess)
    ^                                    │                     │  owns: shell, cwd,
    │   typed messages, one by one       │                     │  session files on disk
    └────────────────────────────────────┘                     └──HTTPS──> Claude API
         your callbacks run here: custom tools, hooks, canUseTool
```

So you get everything from [Headless mode](17-headless.html), plus code that runs inside your process while the agent works.

## What it is

The Claude Agent SDK is a library for Python (3.10 or later) and TypeScript (Node.js 18.14 or later). It was previously called the Claude Code SDK. The current packages are `claude-agent-sdk` on PyPI and `@anthropic-ai/claude-agent-sdk` on npm. Both bundle a Claude Code binary for most platforms, pinned to the SDK version.

The entry point is `query()`. It returns an async iterator of messages and ends with one result message.

| Concept | Python | TypeScript |
|---|---|---|
| Options object | `ClaudeAgentOptions(...)` | `options: { ... }` |
| Pre-approve tools | `allowed_tools` | `allowedTools` |
| Restrict built-in tools | `tools` | `tools` |
| Deny or remove tools | `disallowed_tools` | `disallowedTools` |
| Permission mode | `permission_mode` | `permissionMode` |
| System prompt | `system_prompt` | `systemPrompt` |
| Which settings files load | `setting_sources` | `settingSources` |
| Working directory | `cwd` | `cwd` |
| Limits | `max_turns`, `max_budget_usd` | `maxTurns`, `maxBudgetUsd` |
| MCP servers, including in-process ones | `mcp_servers` | `mcpServers` |
| Hook callbacks | `hooks` | `hooks` |
| Subagents | `agents` | `agents` |
| Sessions | `resume`, `continue_conversation`, `fork_session` | `resume`, `continue`, `forkSession` |
| Structured output | `output_format` | `outputFormat` |
| Approval callback | `can_use_tool` | `canUseTool` |

The message types you handle most are the assistant message (text and tool-use blocks), and the result message with `subtype`, `is_error`, `result`, `session_id`, `num_turns`, `total_cost_usd` and, when requested, `structured_output`.

## When to use it

| Situation | Use | Why |
|---|---|---|
| A shell script, cron job or one CI step | `claude -p` | No dependency to install, JSON on stdout is enough |
| A language other than Python or TypeScript | `claude -p` as a subprocess | The docs recommend exactly this |
| Your own tools, approvals in your own UI, or hooks as functions | Agent SDK | Callbacks run in your process with your data |
| A long-lived service that holds many conversations | Agent SDK | Session handling, streaming and cost fields as objects |
| Responding to pull requests and issues on GitHub | The [GitHub Action](19-github-ci.html) | It is built on the SDK and handles tokens and comments |
| You do not want to host the agent at all | Managed Agents (Claude API) | Anthropic runs the loop. Outside the scope of this course |

## Worked example

You will build an agent that reads a file and calls a tool you wrote. Do it in Python or TypeScript. Both versions do the same thing. Every run makes billed API requests.

1. Create a project and a file to read.

```bash
mkdir sdk-demo && cd sdk-demo
```

```bash
printf 'Ship the report on Friday.\nCall the supplier.\n' > notes.txt
```

2. Install the SDK. Python:

```bash
python3 -m venv .venv && source .venv/bin/activate && pip install claude-agent-sdk
```

TypeScript:

```bash
npm init -y && npm pkg set type=module && npm install @anthropic-ai/claude-agent-sdk zod && npm install --save-dev tsx
```

3. Set an API key from the Claude Console. The SDK does not read `.env` files.

```bash
export ANTHROPIC_API_KEY=YOUR_API_KEY
```

4. Write the agent. Python, saved as `agent.py`:

```python
import asyncio
from typing import Any

from claude_agent_sdk import (
    ClaudeAgentOptions,
    ResultMessage,
    create_sdk_mcp_server,
    query,
    tool,
)


@tool("word_count", "Count the words in a piece of text", {"text": str})
async def word_count(args: dict[str, Any]) -> dict[str, Any]:
    return {"content": [{"type": "text", "text": str(len(args["text"].split()))}]}


textkit = create_sdk_mcp_server(name="textkit", version="1.0.0", tools=[word_count])


async def main() -> None:
    options = ClaudeAgentOptions(
        system_prompt={"type": "preset", "preset": "claude_code", "append": "Answer in one sentence."},
        setting_sources=[],                     # ignore settings files on this machine
        tools=["Read"],                         # the only built-in tool in context
        mcp_servers={"textkit": textkit},
        allowed_tools=["Read", "mcp__textkit__word_count"],
        permission_mode="dontAsk",              # deny anything not allowed above
        max_turns=6,
        max_budget_usd=0.50,
    )
    try:
        async for message in query(
            prompt="Read notes.txt, then use the word_count tool to count its words.",
            options=options,
        ):
            if isinstance(message, ResultMessage):
                print(message.subtype, message.num_turns, message.total_cost_usd)
                if message.subtype == "success":
                    print(message.result)
    except Exception as error:  # query() raises after yielding an error result
        print(f"Run ended with an error: {error}")


asyncio.run(main())
```

TypeScript, saved as `agent.ts`:

```javascript
import { createSdkMcpServer, query, tool } from "@anthropic-ai/claude-agent-sdk";
import { z } from "zod";

const wordCount = tool(
  "word_count",
  "Count the words in a piece of text",
  { text: z.string().describe("The text to count") },
  async (args) => ({
    content: [{ type: "text", text: String(args.text.split(/\s+/).filter(Boolean).length) }]
  })
);

const textkit = createSdkMcpServer({ name: "textkit", version: "1.0.0", tools: [wordCount] });

try {
  for await (const message of query({
    prompt: "Read notes.txt, then use the word_count tool to count its words.",
    options: {
      systemPrompt: { type: "preset", preset: "claude_code", append: "Answer in one sentence." },
      settingSources: [],                      // ignore settings files on this machine
      tools: ["Read"],                         // the only built-in tool in context
      mcpServers: { textkit },
      allowedTools: ["Read", "mcp__textkit__word_count"],
      permissionMode: "dontAsk",               // deny anything not allowed above
      maxTurns: 6,
      maxBudgetUsd: 0.5
    }
  })) {
    if (message.type === "result") {
      console.log(message.subtype, message.num_turns, message.total_cost_usd);
      if (message.subtype === "success") console.log(message.result);
    }
  }
} catch (error) {
  console.error(`Run ended with an error: ${error}`); // query() throws after an error result
}
```

5. Run it.

```bash
python agent.py
```

```bash
npx tsx agent.ts
```

Expect a line such as `success 3 0.01...`, then one sentence saying the file has 8 words. The custom tool's full name is `mcp__<server key>__<tool name>`, which is why the allow list says `mcp__textkit__word_count`.

6. Break it on purpose. Remove `"mcp__textkit__word_count"` from the allow list and run again. In `dontAsk` mode the tool call is denied, and Claude either counts the words itself or reports that it could not use the tool. That is the difference between a tool being available and a tool being approved.

## Going deeper

### Defaults that differ from `claude -p`

| Setting | `claude -p` | SDK `query()` with no options |
|---|---|---|
| System prompt | The full Claude Code prompt | A minimal prompt: tool calling only, without Claude Code's coding and safety guidance |
| Settings files and `CLAUDE.md` | User, project and local load | The same: all three load when the option is omitted |
| Permission mode | Manual (`default`): calls needing approval are denied | The same, unless `canUseTool` answers |

Two consequences. To behave like the CLI, ask for the preset: `{"type": "preset", "preset": "claude_code"}`, with optional `append`. To be reproducible on any machine, set the setting sources explicitly: `[]` for none, or `["project"]` to load the repository's `.claude/settings.json` and `CLAUDE.md` only. Managed policy settings load regardless.

### Errors arrive twice

A single-shot `query()` yields the result message and then raises (Python) or throws (TypeScript) when that result is an error such as `error_max_turns` or `error_max_budget_usd`. Capture `session_id` inside the loop, wrap the loop in `try`, and resume with a higher limit if you want to continue. Also check `is_error`: it can be true on a `success` subtype, for example when the model refused.

### Sessions

Read `session_id` from the result message, then pass it back:

```python
options = ClaudeAgentOptions(resume=session_id, fork_session=True)
```

`resume` continues that conversation. Adding `fork_session` copies its history into a new session and leaves the original alone. `continue_conversation=True` (`continue: true` in TypeScript) picks the most recent session in the working directory. For several turns in one process, Python offers `ClaudeSDKClient`, which keeps one session across `client.query()` calls and supports interrupts.

Sessions are files under `~/.claude/projects/` on the machine that ran them. Forking copies the conversation, not the file system. On another host, either mirror transcripts with a session store adapter, or pass the facts you need into a fresh prompt, which the docs call the more robust choice.

### Structured outputs

```python
schema = {"type": "object", "properties": {"words": {"type": "integer"}}, "required": ["words"]}
options = ClaudeAgentOptions(output_format={"type": "json_schema", "schema": schema})
```

In TypeScript the option is `outputFormat` with the same value. The agent can still use tools for many turns. The validated object arrives in `structured_output` on the result message. If validation keeps failing, the result subtype is `error_max_structured_output_retries` and there is no `structured_output`.

### Hooks are functions

A hook callback receives the event input and returns a decision. This one blocks edits to `.env`:

```python
from claude_agent_sdk import ClaudeAgentOptions, HookMatcher


async def protect_env(input_data, tool_use_id, context):
    if input_data["tool_input"].get("file_path", "").endswith(".env"):
        return {"hookSpecificOutput": {
            "hookEventName": input_data["hook_event_name"],
            "permissionDecision": "deny",
            "permissionDecisionReason": "Cannot modify .env files",
        }}
    return {}


options = ClaudeAgentOptions(hooks={"PreToolUse": [HookMatcher(matcher="Write|Edit", hooks=[protect_env])]})
```

In TypeScript the shape is `hooks: { PreToolUse: [{ matcher: "Write|Edit", hooks: [fn] }] }`. The TypeScript SDK supports more events than the Python SDK. `SessionStart` and `SessionEnd`, for example, are callback hooks in TypeScript only. Shell-command [hooks](13-hooks.html) from settings files also run when the matching setting source is loaded.

### Permissions: order of evaluation

Hooks run first, then deny rules, then ask rules, then the permission mode, then allow rules, and only then your `canUseTool` callback. A deny rule wins even in `bypassPermissions` mode. `dontAsk` never calls the callback.

In TypeScript, `canUseTool` is one option: `canUseTool: async (toolName, input) => ({ behavior: "allow", updatedInput: input })`, or `{ behavior: "deny", message: "..." }`. In Python, `can_use_tool` returns `PermissionResultAllow(updated_input=...)` or `PermissionResultDeny(message=...)`, and the documented example needs two extras: the prompt must be an async generator (streaming input), and a do-nothing `PreToolUse` hook is registered as a workaround that keeps the stream open.

### Subagents

```python
from claude_agent_sdk import AgentDefinition, ClaudeAgentOptions

options = ClaudeAgentOptions(
    allowed_tools=["Read", "Grep", "Glob", "Agent"],
    agents={"reviewer": AgentDefinition(
        description="Reviews code for bugs. Use for any review request.",
        prompt="You are a careful code reviewer. Report findings only.",
        tools=["Read", "Grep", "Glob"],
    )},
)
```

The main agent delegates through the `Agent` tool, so pre-approve it. A subagent starts with a fresh context and receives only its own prompt plus the task string. By default a spawned subagent runs in the background and its report arrives in a later turn.

### Hosting

- One session is one subprocess. Size hosts by memory: the docs suggest 1 GiB RAM, 5 GiB disk and 1 CPU per agent as a starting point, not a ceiling.
- Transcripts and memory files live on local disk and vanish with the container. Decide early whether you resume sessions or rebuild context.
- Give each concurrent session its own `cwd`.
- Supply `ANTHROPIC_API_KEY` from a secret manager. Anthropic does not allow third-party products to offer claude.ai login or subscription rate limits through the SDK without approval.
- The TypeScript `env` option replaces the child's environment, so spread `process.env` into it. The Python `env` option merges.
- Token cost usually dominates infrastructure cost. Set `max_budget_usd` and read `total_cost_usd` per session.

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| Assuming the SDK uses the Claude Code system prompt | The agent behaves differently from the CLI and lacks its safety guidance | Set the `claude_code` preset, or write a full prompt of your own |
| Assuming the SDK ignores local settings | Your personal hooks, rules and `CLAUDE.md` leak into the run | Set setting sources explicitly |
| Listing tools in `allowed_tools` to restrict the agent | Other tools are still in context | Use `tools` to restrict, `allowed_tools` to approve |
| Forgetting the `mcp__server__tool` name | The custom tool exists but every call is denied | Allow the fully qualified name |
| No `try` around the loop | An `error_max_turns` result becomes an uncaught exception | Catch it, keep the `session_id`, resume if needed |
| `permission_mode="bypassPermissions"` in a service | Subagents inherit it and any injected text can act | Use allow rules, `dontAsk`, hooks and a sandboxed container |
| Sharing one working directory across sessions | Sessions edit each other's files | One `cwd` per session, or [worktrees](16-worktrees-parallel.html) |
| Expecting `resume` to work on another machine | The session file is not there | Use a session store, or carry state in the prompt |

## Self-check

```quiz
[
  {"q": "You call `query()` with a prompt and no options. Which system prompt does the agent get?", "options": ["The full Claude Code system prompt", "A minimal prompt that covers tool calling only", "No system prompt at all, so tools are unavailable"], "answer": 1, "why": "The SDK default is a minimal prompt. To match the CLI you must ask for the `claude_code` preset."},
  {"q": "What does `allowed_tools=[\"Read\"]` do on its own?", "options": ["Limits the agent to the Read tool", "Pre-approves Read calls, while other tools stay available and go through the permission flow", "Disables every tool except custom ones"], "answer": 1, "why": "Allowed tools is a permission list. The `tools` option controls which built-in tools are in context."},
  {"q": "A run hits `max_turns`. What does a single-shot `query()` do?", "options": ["Returns silently with no result", "Yields a result with subtype `error_max_turns`, then raises", "Automatically resumes with a higher limit"], "answer": 1, "why": "The error result is yielded first, so you can read `session_id`, and then the call raises. Wrap the loop in try and resume if you want to continue."},
  {"q": "Your in-process server is registered as `mcp_servers={\"textkit\": server}` and defines a tool named `word_count`. What goes in the allow list?", "options": ["`word_count`", "`textkit.word_count`", "`mcp__textkit__word_count`"], "answer": 2, "why": "MCP tool names follow `mcp__{server key}__{tool name}`. The server key is the one you used in the MCP servers option."},
  {"q": "Why does hosting the SDK differ from hosting a stateless API client?", "options": ["Each session is a subprocess with a shell, a working directory and transcript files on local disk", "The SDK needs a GPU", "Each session needs its own API key"], "answer": 0, "why": "The SDK spawns the Claude Code process, which owns local state. That drives memory sizing, session persistence and isolation between tenants."},
  {"q": "In which mode is your `canUseTool` callback never called?", "options": ["`default`", "`dontAsk`", "`plan`"], "answer": 1, "why": "`dontAsk` turns every would-be prompt into a denial, so the permission flow never falls through to the callback."}
]
```

## What was verified

- Checked on 2026-12-06 against these doc pages under `https://code.claude.com/docs/en/agent-sdk/`: `overview`, `quickstart`, `python`, `typescript`, `custom-tools`, `hooks`, `subagents`, `sessions`, `structured-outputs`, `permissions`, `user-input`, `modifying-system-prompts`, `hosting` and `migration-guide`. Every option name, import, message field, package name and install command in this lesson appears on those pages.
- Local environment: `claude --version` 2.1.332. No SDK was installed and no SDK code was executed, because installing software was out of scope for this review. The Python and TypeScript examples are therefore checked against the docs, not run. Treat the expected output in step 5 as a description, not a recording.
- `zod` is installed explicitly because the lesson's code imports it. The TypeScript reference says the SDK's root entry inlines its own copy of `zod`, which your own `import` cannot use. The 8-word count assumes the model passes the file text to the tool unchanged.
