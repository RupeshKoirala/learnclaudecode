---
title: Cheat sheet
summary: The most useful Claude Code commands, flags, shortcuts, file locations, permission rules, hook events and environment variables on one page.
---

Everything here was checked against the official docs or `claude --help`. Claude Code changes often: when a row disagrees with your install, compare `claude --version` with the docs.

## Shell commands

| Command | What it does |
|---|---|
| `claude` | Start an interactive session |
| `claude "query"` | Start interactive with a first prompt |
| `claude -p "query"` | Run non-interactively, print the result, exit |
| `claude -c` | Continue the most recent conversation in this directory |
| `claude -r "<session>"` | Resume a session by ID or name; with no value, show a picker |
| `claude update` | Update to the latest version |
| `claude install [version]` | Install a version, `stable` or `latest` |
| `claude doctor` | Read-only installation and settings diagnostics |
| `claude auth login` / `logout` / `status` | Sign in, sign out, show login state |
| `claude setup-token` | Print a long-lived OAuth token for CI |
| `claude mcp` | Configure MCP servers (`add`, `list`, `get`, `remove`, `reset-project-choices`) |
| `claude plugin` | Manage plugins |
| `claude agents` | Open agent view for background sessions |
| `claude remote-control` | Let claude.ai, the phone app or a project thread start sessions in this folder; `--spawn worktree` isolates each one |
| `claude purge [path]` | Delete a project's local Claude Code state; `--dry-run` previews |

## CLI flags

| Flag | Purpose |
|---|---|
| `--print`, `-p` | Non-interactive (print) mode |
| `--continue`, `-c` | Load the most recent conversation in this directory |
| `--resume`, `-r` | Resume a session by ID or name |
| `--fork-session` | With resume or continue, use a new session ID |
| `--name`, `-n` | Name the session |
| `--model` | Model alias (`sonnet`, `opus`, `haiku`, `fable`) or full name |
| `--effort` | Effort level for the session |
| `--permission-mode` | `default` (alias `manual`), `acceptEdits`, `plan`, `auto`, `dontAsk`, `bypassPermissions` |
| `--allowedTools` | Rules that run without prompting |
| `--disallowedTools` | Deny rules |
| `--tools` | Restrict which built-in tools exist |
| `--dangerously-skip-permissions` | Same as `--permission-mode bypassPermissions`. Isolated environments only |
| `--add-dir` | Extra working directories |
| `--settings` | Settings file or inline JSON for this session |
| `--setting-sources` | Which of `user`, `project`, `local` to load |
| `--mcp-config` | Load MCP servers from JSON files or strings |
| `--strict-mcp-config` | Use only the servers from `--mcp-config` |
| `--agents` | Define subagents as JSON |
| `--agent` | Run the session as a named agent |
| `--plugin-dir` | Load a plugin from a directory for this session |
| `--system-prompt`, `--system-prompt-file` | Replace the system prompt |
| `--append-system-prompt`, `--append-system-prompt-file` | Append to the system prompt |
| `--output-format` | Print mode: `text`, `json`, `stream-json` |
| `--input-format` | Print mode: `text`, `stream-json` |
| `--json-schema` | Print mode: validated JSON output |
| `--max-turns` | Print mode: limit agentic turns |
| `--max-budget-usd` | Print mode: stop at an estimated spend |
| `--bare` | Minimal mode: skip hooks, skills, MCP, auto memory, CLAUDE.md discovery |
| `--safe-mode` | Start with customisations disabled, for troubleshooting |
| `--debug` | Debug mode; filter with `--debug='mcp,startup'` |
| `--debug-file <path>` | Write the debug log to a path |
| `--verbose` | Full turn-by-turn output |
| `--worktree`, `-w` | Start in a git worktree under `<repo>/.claude/worktrees/<name>` |
| `--bg`, `--background` | Start as a background session |
| `--version`, `-v` | Print the version |

## Slash commands

| Command | Purpose |
|---|---|
| `/help` | Show help and available commands |
| `/init` | Create a `CLAUDE.md` for the project |
| `/memory` | Edit `CLAUDE.md` files and manage auto memory |
| `/clear [name]` | Start a new conversation with empty context |
| `/compact [instructions]` | Summarise the conversation to free context |
| `/context [all]` | Show what fills the context window |
| `/usage` | Session cost, plan limits, activity (`/cost` and `/stats` are aliases) |
| `/model [model]` | Switch model |
| `/effort` | Set the effort level |
| `/plan [description]` | Enter plan mode |
| `/permissions` | View and manage allow, ask and deny rules |
| `/sandbox` | Configure the Bash sandbox |
| `/config` | Open settings |
| `/status` | Version, model, account, active setting sources |
| `/hooks` | View hook configuration |
| `/mcp` | Manage MCP servers and their authentication |
| `/skills` | List skills |
| `/agents` | Reminder on how to create or manage subagents |
| `/plugin` | Manage plugins and marketplaces |
| `/reload-plugins` | Apply plugin changes without restarting |
| `/add-dir <path>` | Add a working directory |
| `/resume [session]` | Resume a conversation |
| `/rename [name]` | Rename the session |
| `/rewind` | Rewind conversation and/or code to a checkpoint |
| `/branch [name]` | Branch the conversation at this point |
| `/btw [question]` | Side question that does not join the conversation |
| `/diff` | Review working tree changes |
| `/review` | Local code review (alias of `/code-review`) |
| `/security-review` | Security review of the changes on your branch |
| `/export [filename]` | Export the conversation as text |
| `/copy [N]` | Copy an assistant response to the clipboard |
| `/tasks` | Background work in this session |
| `/background [prompt]` | Detach the session as a background agent |
| `/doctor` | Setup checkup that proposes fixes |
| `/debug [description]` | Turn on debug logging and diagnose |
| `/feedback` | Send feedback or a bug report (`/bug` opens the same dialog) |
| `/release-notes` | Browse the changelog |
| `/login`, `/logout` | Sign in or out |
| `/output-style [style]` | List or switch output styles |
| `/statusline` | Configure the status line |
| `/keybindings` | Open the keyboard shortcuts file |
| `/terminal-setup` | Install the Shift+Enter newline binding |
| `/install-github-app` | Install the Claude GitHub App for a repository |
| `/exit` | Exit (alias `/quit`) |

## Keyboard shortcuts

| Shortcut | Action |
|---|---|
| `Esc` | Interrupt Claude, or close a dialog |
| `Esc` `Esc` | Clear the draft; on empty input, rewind |
| `Ctrl+C` | Interrupt; clears input, second press exits |
| `Ctrl+D` | Exit (press twice) |
| `Shift+Tab` | Cycle permission modes |
| `Ctrl+O` | Toggle the transcript viewer |
| `Ctrl+R` | Reverse search prompt history |
| `Ctrl+B` | Background the running task |
| `Ctrl+T` | Show or hide the task checklist |
| `Ctrl+G` | Edit the prompt in your text editor |
| `Ctrl+L` | Redraw the screen |
| `Ctrl+S` | Stash or restore the prompt |
| `Ctrl+V` | Paste an image (`Alt+V` on Windows and WSL) |
| `Option+P` / `Alt+P` | Switch model |
| `Option+T` / `Alt+T` | Toggle extended thinking |
| `\` then `Enter` | New line, any terminal |
| `Ctrl+J` | New line, any terminal |
| `Shift+Enter` | New line in terminals that support it; otherwise run `/terminal-setup` |
| `/` at start | Command or skill |
| `!` at start | Shell mode: run a command yourself |
| `@` | File path mention |
| `?` on empty input | Shortcut help |

## File locations

| What | Where |
|---|---|
| User settings | `~/.claude/settings.json` |
| Shared project settings | `.claude/settings.json` |
| Local project settings | `.claude/settings.local.json` |
| Managed settings | macOS `/Library/Application Support/ClaudeCode/managed-settings.json`; Linux and WSL `/etc/claude-code/managed-settings.json`; Windows `C:\Program Files\ClaudeCode\managed-settings.json` |
| App state, user and local MCP servers, trust decisions | `~/.claude.json` |
| Project instructions | `CLAUDE.md` or `.claude/CLAUDE.md`; personal `CLAUDE.local.md` |
| User instructions | `~/.claude/CLAUDE.md` |
| Managed instructions | `CLAUDE.md` in the managed settings directory |
| Rules | `.claude/rules/*.md`, `~/.claude/rules/` |
| Skills | `.claude/skills/<name>/SKILL.md`, `~/.claude/skills/<name>/SKILL.md` |
| Custom commands | `.claude/commands/*.md` |
| Subagents | `.claude/agents/*.md`, `~/.claude/agents/` |
| Hooks | Under the `hooks` key of any settings file; plugins use `hooks/hooks.json` |
| Project MCP servers | `.mcp.json` at the repository root, servers under `mcpServers` |
| Keybindings | `~/.claude/keybindings.json` |
| Session transcripts | `~/.claude/projects/<project>/<session>.jsonl` |
| Debug logs | `~/.claude/debug/<session-id>.txt` |

Settings precedence, highest first: managed, `--settings`, project local, shared project, user. List keys such as permission rules merge across levels.

## Permission rule syntax

Rules live under `permissions.allow`, `permissions.ask` and `permissions.deny`. Evaluation order is deny, then ask, then allow.

| Rule | Matches |
|---|---|
| `Bash` | Every Bash command (as a deny rule, removes the tool) |
| `Bash(npm run build)` | That exact command |
| `Bash(npm run *)` | `npm run build`, `npm run test --watch`, and bare `npm run` |
| `Bash(git log *)` | Only `git log` commands; put `*` after the subcommand |
| `Bash(ls:*)` | Same as `Bash(ls *)` |
| `Read(./.env)` | The `.env` file in the current directory |
| `Read(./secrets/**)` | Everything under `secrets/` |
| `Read(~/Documents/*.pdf)` | Path from your home directory |
| `Read(//Users/alice/secrets/**)` | Absolute path; note the double slash |
| `Edit(/src/**/*.ts)` | Path relative to the settings source |
| `WebFetch(domain:example.com)` | Fetches to that host only |
| `WebFetch(domain:*.example.com)` | Any subdomain, not the bare domain |
| `mcp__puppeteer` or `mcp__puppeteer__*` | Every tool from that MCP server |
| `mcp__puppeteer__puppeteer_navigate` | One MCP tool |
| `Agent(model:opus)` | Agent calls that request that model tier |

Use `Edit(path)` and `Read(path)` for file rules: `Write(path)`, `Glob(path)` and `Grep(path)` rules do not match. Bash rules match command text and are not a security boundary; use the sandbox for that.

## Hook events

| Event | Fires |
|---|---|
| `SessionStart` | When a session begins or resumes |
| `Setup` | With `--init-only`, or `--init` / `--maintenance` in print mode |
| `UserPromptSubmit` | When a prompt is submitted, before Claude processes it |
| `UserPromptExpansion` | When a typed command expands into a prompt; can block |
| `PreSkillShellCommand` | Before a skill's injected shell command runs; can block |
| `PreToolUse` | Before a tool call; can block it |
| `PermissionRequest` | When a tool call needs a permission decision |
| `PermissionDenied` | When auto mode denies a tool call |
| `PostToolUse` | After a tool call succeeds |
| `PostToolUseFailure` | After a tool call fails |
| `PostToolBatch` | After a batch of parallel tool calls resolves |
| `Notification` | When Claude Code sends a notification |
| `MessageDisplay` | While assistant message text is displayed |
| `SubagentStart` | When a subagent is spawned |
| `SubagentStop` | When a subagent finishes |
| `TaskCreated` | When a task is being created |
| `TaskCompleted` | When a task is being marked completed |
| `Stop` | When Claude finishes responding |
| `StopFailure` | When the turn ends because of an API error |
| `TeammateIdle` | When an agent team teammate is about to go idle |
| `InstructionsLoaded` | When a CLAUDE.md or rules file is loaded |
| `ConfigChange` | When a configuration file changes during a session |
| `CwdChanged` | When the working directory changes |
| `DirectoryAdded` | When a working directory is added mid-session |
| `FileChanged` | When a watched file changes on disk |
| `WorktreeCreate` | When a worktree is being created |
| `WorktreeRemove` | When a hook-created worktree is being removed |
| `PreCompact` | Before context compaction |
| `PostCompact` | After context compaction |
| `PreModelSwitch` | Before a requested model switch; can block |
| `PostModelSwitch` | After the session's model changes |
| `Elicitation` | When an MCP server requests user input |
| `ElicitationResult` | After the user responds to an elicitation |
| `SessionEnd` | When a session terminates |

A command hook that exits with code 2 blocks the action on events that can be blocked; stderr becomes the feedback.

## Projects

Projects run in the browser at `claude.ai/code`, in the desktop app's Code tab and in the mobile app, not in the CLI or IDE extensions. Public beta. See [Projects](lessons/24-projects.html).

| You want to | Where |
| --- | --- |
| Create a project | **Projects** in the sidebar (or **More**), then **New project**; `claude.ai/code/projects/browse` |
| Rules every thread starts with | **Project settings > Memory > Project instructions** (up to 16,000 characters) |
| Read or delete what Claude remembered | **Project settings > Memory** |
| Repositories and cloud environment | **Project settings > Environment** |
| Model for threads and for the coordinator | **Project settings > General** |
| Tokens by thread | **Project settings > Usage** |
| Run one thread on your computer | `claude remote-control` in the folder, then **Work locally** from the **+** menu |
| Stop everything for now | **Project settings > Advanced > Pause** |
| Turn on for Team or Enterprise | Owner: Cloud sessions, then Chat and Cowork unified, then Project coordinator |

Cloud threads load each repository's `CLAUDE.md`, skills, agents and commands, but not its `.mcp.json`, hooks, permission rules or `env`.

## Environment variables

| Variable | Purpose |
|---|---|
| `ANTHROPIC_API_KEY` | API key; used instead of a subscription login when set |
| `ANTHROPIC_AUTH_TOKEN` | Bearer token for the `Authorization` header (gateways) |
| `ANTHROPIC_BASE_URL` | Route requests through a proxy or gateway |
| `ANTHROPIC_MODEL` | Model to use |
| `ANTHROPIC_DEFAULT_OPUS_MODEL`, `ANTHROPIC_DEFAULT_SONNET_MODEL`, `ANTHROPIC_DEFAULT_HAIKU_MODEL` | Pin what each alias resolves to |
| `CLAUDE_CODE_OAUTH_TOKEN` | OAuth token from `claude setup-token`, for CI |
| `CLAUDE_CODE_USE_BEDROCK` | Use Amazon Bedrock |
| `CLAUDE_CODE_USE_VERTEX` | Use Google Cloud's Agent Platform |
| `CLAUDE_CODE_USE_FOUNDRY` | Use Microsoft Foundry |
| `CLAUDE_CONFIG_DIR` | Use a different configuration directory than `~/.claude` |
| `CLAUDE_CODE_ENABLE_TELEMETRY` | Turn on OpenTelemetry export |
| `OTEL_METRICS_EXPORTER`, `OTEL_LOGS_EXPORTER` | Exporters: `otlp`, `console`, `none` (metrics also `prometheus`) |
| `OTEL_EXPORTER_OTLP_ENDPOINT`, `OTEL_EXPORTER_OTLP_PROTOCOL`, `OTEL_EXPORTER_OTLP_HEADERS` | Collector endpoint, protocol and auth headers |
| `DISABLE_TELEMETRY` | Opt out of Anthropic operational telemetry |
| `DISABLE_ERROR_REPORTING` | Opt out of error reports |
| `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC` | Turn off all non-essential network traffic |
| `DISABLE_AUTOUPDATER` | Stop background updates; `claude update` still works |
| `DISABLE_UPDATES` | Block all updates |
| `HTTP_PROXY`, `HTTPS_PROXY`, `NO_PROXY` | Corporate proxy settings |
| `BASH_DEFAULT_TIMEOUT_MS`, `BASH_MAX_TIMEOUT_MS` | Default and maximum timeout for foreground shell commands |
| `MCP_TIMEOUT` | MCP server startup timeout in milliseconds |
| `MCP_TOOL_TIMEOUT` | MCP tool execution timeout in milliseconds |
| `MAX_MCP_OUTPUT_TOKENS` | Maximum tokens in an MCP tool response |
| `MAX_THINKING_TOKENS` | Fixed budget for extended thinking |
| `CLAUDE_CODE_SUBPROCESS_ENV_SCRUB` | Strip credentials from the environment of subprocesses |
| `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS` | Enable agent teams (experimental) |
| `USE_BUILTIN_RIPGREP` | Set to `0` to use the system `rg` |
| `DEBUG` | Set to `1` for debug mode |

Variables can also be set in the `env` block of a settings file.

**Verified:** 2026-12-06 against the official docs pages `cli-reference`, `commands`, `interactive-mode`, `settings`, `managed-settings`, `claude-directory`, `permissions`, `permission-modes`, `hooks`, `hooks-guide`, `mcp`, `memory`, `keybindings`, `env-vars`, `monitoring-usage`, `setup` and (on 2026-12-08) `claude-projects`, and against `claude --help` on Claude Code 2.1.332. Rows are a selection; the docs list more.
