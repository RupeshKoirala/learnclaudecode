---
title: Troubleshooting
module: Operate safely
order: 22
summary: Diagnose Claude Code problems methodically by checking what actually loaded, reading the debug log, and isolating the faulty piece of configuration.
time: 40 min
level: Intermediate
docs: https://code.claude.com/docs/en/troubleshooting, https://code.claude.com/docs/en/debug-your-config, https://code.claude.com/docs/en/troubleshoot-install, https://code.claude.com/docs/en/errors, https://code.claude.com/docs/en/setup, https://code.claude.com/docs/en/changelog
---

## The mental picture

Almost every Claude Code problem is one of three things, and each has its own first tool.

```text
Does `claude` start and connect?
   no  ─> INSTALL / LOGIN        claude doctor, claude auth status, PATH checks
   yes
Did my configuration load the way I think it did?
   no  ─> CONFIGURATION          /context, /status, /hooks, /mcp, /permissions, /doctor
   yes
Is it slow, stuck, or running out of room?
   yes ─> RUNTIME                /context, /compact, --debug, --safe-mode, /heapdump
```

The habit that saves the most time: look at what loaded before you edit anything. The usual cause is that a file did not load, loaded from a different place than you expected, or was overridden.

## What it is

| Tool | Where | What it tells you |
|---|---|---|
| `claude doctor` | Shell | Read-only diagnostics without starting a session: install health, settings validation errors, auto-update status, search (ripgrep) status |
| `/doctor` | In session | A fuller setup checkup that proposes fixes and asks before applying them |
| `claude auth status` | Shell | Whether you are logged in (exit code 0 or 1); JSON by default, `--text` for plain text |
| `/status` | In session | Version, model, account, connectivity, and the `Setting sources` line showing which settings files are active |
| `/context` | In session | What fills the context window by category: system prompt, tools, MCP tools, memory files, skills, messages |
| `/memory`, `/skills`, `/hooks`, `/mcp`, `/permissions` | In session | The loaded instruction files, skills, hooks, MCP servers and resolved permission rules |
| `--debug` | Flag | Debug mode, with optional category filter such as `--debug='mcp,startup'` or `--debug='!mcp'` |
| `--debug-file <path>` | Flag | Write the debug log to a path you choose |
| `/debug [description]` | In session | Turn on debug logging mid-session and have Claude read the log |
| `Ctrl+O` | In session | Toggle the transcript viewer: detailed tool use, timestamps and the model on each message |
| `--verbose` | Flag | Full turn-by-turn output |
| `--safe-mode` | Flag | Start with customisations disabled: CLAUDE.md, skills, plugins, hooks, MCP servers, custom commands and agents |
| `/feedback` | In session | Report a problem to Anthropic; `/bug` opens the same dialog |

Where things live, as documented:

| Data | Location |
|---|---|
| Debug logs | `~/.claude/debug/<session-id>.txt`, written only while debug logging is on |
| Session transcripts | `~/.claude/projects/<project>/<session>.jsonl`, plaintext, removed after `cleanupPeriodDays` (30 by default) |
| Subagent transcripts | `~/.claude/projects/<project>/<session>/subagents/` |
| Account, MCP servers, trust decisions | `~/.claude.json` (not the same file as `~/.claude/settings.json`) |
| Backups of `~/.claude.json` | `~/.claude/backups/` |
| Cached changelog | `~/.claude/cache/changelog.md` |
| Native launcher | `~/.local/bin/claude` on macOS and Linux; `%USERPROFILE%\.local\bin\claude.exe` on Windows |

## When to use it

| Symptom | Start with | Why |
|---|---|---|
| `command not found: claude` | PATH check | The install directory is not on your PATH |
| Login loop, 403, wrong account | `/logout` then `/login`; `claude auth status`; `/status` | Stale or competing credentials |
| A setting, hook or MCP server "does nothing" | `/status`, `/hooks`, `/mcp`, `claude doctor` | See whether it loaded before changing it |
| Claude ignores CLAUDE.md | `/context`, `/memory` | Confirm the file is in context at all |
| Context fills too fast | `/context` | Find the largest category |
| Slow, hung, high memory | `--safe-mode`, then `/heapdump` | Separate your extensions from the core |
| API errors (`429`, `529`, 5xx), model not found | The error reference page | These are not configuration faults |
| Claude edits without asking | Permission mode indicator | New sessions start in auto mode |

## Worked example

You will break a configuration on purpose and find the fault with the diagnostic tools. Steps 1 to 5 make no model calls.

1. Check the basics.

```bash
claude --version
```

```bash
claude auth status --text
```

Expect a version number and your login state.

2. Create a scratch project with a deliberately wrong hook: the `matcher` is an array, which the docs list as a common mistake.

```bash
mkdir -p ~/ts-demo/.claude && cd ~/ts-demo
```

```bash
python3 -c "
import json
cfg = {'hooks': {'PostToolUse': [{'matcher': ['Edit', 'Write'], 'hooks': [{'type': 'command', 'command': 'echo edited'}]}]}}
json.dump(cfg, open('.claude/settings.json', 'w'), indent=2)
"
```

3. Run the read-only diagnostics from that folder.

```bash
claude doctor
```

Look for a settings entry reported as invalid, naming the file and the `matcher` field. Also read the lines for auto-updates and Search.

4. Fix it. A matcher is a single string; `|` separates tool names.

```bash
python3 -c "
import json
cfg = {'hooks': {'PostToolUse': [{'matcher': 'Edit|Write', 'hooks': [{'type': 'command', 'command': 'echo edited'}]}]}}
json.dump(cfg, open('.claude/settings.json', 'w'), indent=2)
"
```

5. Run `claude doctor` again. The invalid entry should be gone.

6. Now look from inside a session, with hook debugging on.

```bash
claude --debug=hooks
```

Run `/hooks` and confirm the `PostToolUse` hook is listed. Run `/status` and read the `Setting sources` line. Run `/context` to see what occupies the window in an empty project. Press `Ctrl+O` to open the transcript viewer, and `q` to leave it. Exit.

7. Find the debug log for that session.

```bash
ls -t ~/.claude/debug | head -3
```

The newest file is named after the session ID. Open it and look for hook-related lines.

8. Compare with a clean start.

```bash
claude --safe-mode
```

Run `/hooks`: your hook is not active. If a real problem disappears in safe mode, one of your customisations causes it. Delete `~/ts-demo` when done.

## Going deeper

### `--debug` filters only bind with `=`

`claude --debug='mcp,startup'` filters to those categories and `--debug='!mcp'` excludes one. Written with a space, the flag enables debug mode without filtering. The docs give `mcp`, `startup` and `hooks` as example categories; they do not publish a full list. `DEBUG=1` in the environment is equivalent to `--debug`. `CLAUDE_CODE_DEBUG_LOGS_DIR` is, despite its name, a file path, and `--debug-file` takes precedence over it.

### The clean-configuration test

When safe mode is not enough, start with none of your configuration:

```bash
mkdir -p ~/claude-clean/empty && cd ~/claude-clean/empty
```

```bash
CLAUDE_CONFIG_DIR=~/claude-clean/config claude --setting-sources user
```

You will see first-run setup again, which confirms the clean directory is in use. If the problem is gone, copy files from `~/.claude` into the clean directory one at a time until it returns. If it persists, the cause is outside your configuration: check `/status` for managed settings and your shell for environment variables. Managed settings still apply in both safe mode and this test.

### Common failures and documented fixes

| Problem | Cause | Fix |
|---|---|---|
| `command not found` after install | `~/.local/bin` not on PATH | Add it to PATH; the installer prints the exact fix under `Setup notes:` |
| Only the VS Code extension installed | The extension bundles a private CLI and does not add `claude` to PATH | Run the standalone install |
| Login keeps failing | Stale session | `/logout`, close Claude Code, start again and log in |
| Browser will not open in WSL2, SSH or a container | No local browser, or the `localhost` callback fails | Press `c` to copy the login URL, sign in on another machine, paste the code; or use `claude auth login` |
| Subscription ignored, API errors | `ANTHROPIC_API_KEY` is set and takes precedence | `unset ANTHROPIC_API_KEY`, confirm with `/status` |
| Search, `@file`, skills or agents find nothing | Bundled ripgrep does not run on your system | Install `ripgrep`, set `USE_BUILTIN_RIPGREP=0`, confirm on the Search line of `claude doctor` |
| Fewer search results on WSL | Project is on the Windows filesystem (`/mnt/c/`) | Move it to the Linux filesystem, or narrow searches |
| `Sandboxing needs WSL2` | The distribution runs WSL1 (check with `wsl -l -v` in PowerShell) | Upgrade it to WSL2, or run without the sandbox |
| High memory | Large context, extensions | `/compact`, restart and `claude --continue`, try `--safe-mode`, then `/heapdump` |
| Session frozen | Stuck operation | `Ctrl+C`; if needed close the terminal and `claude --resume` in the same directory |
| `Autocompact is thrashing` | A file or tool output refills the window after each compaction | Read in smaller ranges, `/compact` with a focus, move the work to a subagent, or `/clear` |
| MCP server missing | Approval prompt dismissed; `.mcp.json` not at the repository root; `servers` key instead of `mcpServers` | `claude mcp reset-project-choices` and restart; fix the file |
| MCP server fails from some directories | Relative path in `command` or `args` | Absolute paths |
| MCP server connected with zero tools | Server not returning a tool list | Reconnect from `/mcp`; then `claude --debug=mcp` and read its stderr in the debug log |
| MCP startup or tool timeouts | Defaults too short for the server | `MCP_TIMEOUT` (startup, default 30 seconds); per-server `timeout` in `.mcp.json` or `MCP_TOOL_TIMEOUT` |
| Hook never fires | Matcher is an array, lowercase (`bash`), misspelt, or hooks are in a standalone file | One case-sensitive string (tool names joined with a pipe character, as in step 4 above), under the `hooks` key of a settings file |
| Hook error in transcript | Script exits non-zero, not executable, or `jq` missing | Pipe sample JSON into the script by hand and check its exit code |
| Skill not listed | File at `.claude/skills/name.md` | Use `.claude/skills/name/SKILL.md` |
| Skill listed but never triggers | `disable-model-invocation: true`, vague description, or broken frontmatter | Check the badge in `/skills`; rewrite the description; `claude plugin validate .claude/skills` |
| Subdirectory CLAUDE.md ignored | It loads on demand, when Claude touches a file there | Ask Claude to read a file in that directory |
| Subagent ignores CLAUDE.md | Built-in Explore and Plan agents skip it | Restate the instruction in the delegating prompt |
| Permissions or hooks in `~/.claude.json` ignored | That file holds app state | Put them in `~/.claude/settings.json` |
| Garbled text in an editor terminal | GPU renderer | `/terminal-setup` |

### Why permission prompts repeat

The docs describe several distinct causes, so check which one you have before adding broad allow rules.

- File edit approvals last only until the session ends. Bash and WebFetch approvals are saved to `.claude/settings.local.json`.
- An `ask` rule from a project or managed file outranks your saved `allow` rule. Order is deny, ask, allow.
- Some prompts offer only a one-time approval, because the rule could not show you everything it would allow.
- A compound command needs every subcommand allowed. Exec wrappers such as `watch`, and `find` with `-exec` or `-delete`, cannot be approved by a prefix rule.
- Claude Code asks before a command it cannot fully analyse, and an allow rule for part of the command does not skip that.
- Project allow rules wait until you trust the folder.
- In `claude -p`, nothing can answer a prompt, so those calls are denied. Pass `--allowedTools` or a permission mode.

Run `/permissions` to see every rule and the file it came from.

### When CLAUDE.md is loaded but not followed

If `/context` shows the file, the problem is the writing, not the loading. Adherence drops when an instruction is vague, when two files conflict, or when the file is long. For anything that must always hold, use a permission rule or hook instead. See [CLAUDE.md and memory](05-claude-md-memory.html).

### Context filling too fast

`/context` breaks usage down by category. If `Messages` dominates, a large file or tool output is the cause: read narrower ranges and delegate verbose work to subagents. If the rows above it dominate, too much loads at startup: trim CLAUDE.md, disable unused MCP servers, and move procedures into skills. See [Context and cost](08-context-cost.html).

### Resetting safely

Prefer the narrowest reset.

| Goal | Command or action |
|---|---|
| Re-ask MCP project approvals | `claude mcp reset-project-choices` |
| Reset auto mode classifier config | `claude auto-mode reset` |
| Sign in again | `/logout` then `/login` |
| Preview deleting one project's local state | `claude purge --dry-run` |
| Delete one project's transcripts and state | `claude purge [path]` |
| Recover a broken `~/.claude.json` | Restore a copy from `~/.claude/backups/` |
| Test without touching your real config | `CLAUDE_CONFIG_DIR` pointing at an empty directory |

A broken user, project or local settings file is not fatal: an interactive session shows a dialog offering to fix it, exit, or continue without it, and a `-p` run lists what was skipped on stderr.

### Sharing diagnostics without leaking

`/heapdump` writes two files to `~/Desktop`. The `.heapsnapshot` contains every string in the process, including your conversation and credentials; attach only the `-diagnostics.json` file to an issue. `/feedback` sends conversation history, including code, after a consent step. On third-party providers it writes a local archive under `~/.claude/feedback-bundles/` instead.

### Keeping up with releases

| Task | How |
|---|---|
| Update now | `claude update` |
| See what changed | `/release-notes`, or the changelog page, generated from `CHANGELOG.md` in the `anthropics/claude-code` repository |
| Follow the slower channel | `"autoUpdatesChannel": "stable"`: typically about a week old, skipping releases with major regressions. The default is `"latest"` |
| Install a specific version | `claude install <version>`, or `claude install stable` |
| Stop background updates | `DISABLE_AUTOUPDATER=1` (manual `claude update` still works) |
| Block all updates | `DISABLE_UPDATES=1` |

Many doc notes say "requires v2.1.N or later". When behaviour differs from the docs, compare `claude --version` with that note first.

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| Editing config before looking at what loaded | You fix the wrong file | `/status`, `/context`, `/hooks`, `/mcp` first |
| `claude --debug mcp` | Debug mode is enabled without the filter | `claude --debug=mcp` |
| Expecting `claude doctor` to fix things | It is read-only | `/doctor` in a session proposes fixes |
| Deleting all of `~/.claude` to "reset" | Loses sessions, auto memory and settings | Clean-config test, or `claude purge` for one project |
| Attaching a `.heapsnapshot` publicly | Leaks conversation and credentials | Attach only `-diagnostics.json` |
| Testing a hook only by waiting for it | Slow, silent failure | Pipe sample JSON into the script |
| Assuming an API error is your config | Wasted time | Check the error reference |

## Self-check

```quiz
[
  {"q": "Claude does not follow a rule in your project CLAUDE.md. What should you check first?", "options": ["Reinstall Claude Code", "Run `/context` to confirm the file is loaded at all", "Add the rule a second time in capitals", "Switch models"], "answer": 1, "why": "If the file is not in context the problem is location or loading; if it is, the problem is how the instruction is written."},
  {"q": "What is the difference between `claude doctor` and `/doctor`?", "options": ["They are identical", "`claude doctor` is read-only and runs from the shell without a session; `/doctor` runs in a session and can propose fixes", "`/doctor` only checks MCP servers"], "answer": 1, "why": "The shell command prints diagnostics only, which also makes it the right tool when `claude` will not start a session."},
  {"q": "A problem disappears when you start with `claude --safe-mode`. What have you learned?", "options": ["The problem is in the model", "The problem is in your network", "One of your customisations, such as a hook, plugin, MCP server or CLAUDE.md, causes it", "Your login is broken"], "answer": 2, "why": "Safe mode disables customisations while authentication, model selection, built-in tools and permissions work normally."},
  {"q": "You approved a file edit with the option to allow it, but a new session asks again. Why?", "options": ["A bug", "File modification approvals last until the session ends and are not saved to a settings file", "Edits can never be pre-approved"], "answer": 1, "why": "Bash and WebFetch approvals can be saved to local settings, but file edit approvals are session-scoped unless you add a rule yourself."},
  {"q": "Which invocation filters the debug log to MCP messages?", "options": ["`claude --debug mcp`", "`claude --debug=mcp`", "`claude --verbose mcp`"], "answer": 1, "why": "The category filter binds only in the `=` form; with a space, debug mode is enabled without filtering."},
  {"q": "A project MCP server defined in `.claude/.mcp.json` never appears in `/mcp`. What is wrong?", "options": ["The file must be at the repository root as `.mcp.json`", "MCP servers cannot be shared in a repository", "It needs `--debug` to load"], "answer": 0, "why": "Project MCP configuration lives at the repository root with servers under the `mcpServers` key, not inside `.claude/`."}
]
```

## What was verified

- Checked on 2026-12-06 against these doc pages: `troubleshooting`, `debug-your-config`, `troubleshoot-install`, `cli-reference`, `commands`, `interactive-mode`, `claude-directory`, `setup` (updates and release channels), `env-vars`, `settings`, `permissions`, `permission-modes`, `hooks`, `hooks-guide`, `skills`, `mcp`, `changelog`, `data-usage`.
- Run locally with Claude Code 2.1.332: `claude --version`, `claude --help`, and `--help` for `doctor`, `update`, `mcp`, `purge`, `auth status` and `install`. These confirmed the flags and subcommands named above, including `--debug [filter]`, `--debug-file`, `purge --dry-run` and `mcp reset-project-choices`. The quiz was parsed with `python3`.
- **Not run:** `claude doctor` itself, any interactive session (`/doctor`, `/status`, `/context`, `/hooks`, `/heapdump`, `/feedback`, `Ctrl+O`), `claude --safe-mode`, the clean-configuration test, `claude update`, `claude purge` and any login flow. The exact wording of `claude doctor` output in the worked example is described from the docs, not observed.
- Unconfirmed: the docs do not publish a complete list of `--debug` categories; only `mcp`, `startup` and `hooks` appear as examples.
