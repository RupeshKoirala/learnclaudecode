---
title: Permissions and settings
module: Core control
order: 6
summary: Choose the right settings file, write allow, ask and deny rules that match what you intend, and test each one.
time: 40 min
level: Intermediate
docs: https://code.claude.com/docs/en/settings, https://code.claude.com/docs/en/permissions, https://code.claude.com/docs/en/settings-reference, https://code.claude.com/docs/en/sandboxing, https://code.claude.com/docs/en/cli-reference, https://code.claude.com/docs/en/managed-settings
---

## The mental picture

A building has a rulebook at the front desk. Settings files are the rulebook, written by different people: the landlord (your organisation), the team, and you. Permission rules are the lines in it that say which doors open without asking. The guard at the desk is Claude Code itself, not the model, so a rule holds no matter what Claude decides to try.

```text
Single-value keys (model, defaultMode, ...): highest file that sets it wins

  1. Managed settings            organisation policy
  2. Command line  --settings    this session only
  3. .claude/settings.local.json you, this project
  4. .claude/settings.json       the team, committed
  5. ~/.claude/settings.json     you, every project

Permission rules: lists from ALL levels are combined, then checked

  deny  ->  ask  ->  allow        first match wins; specificity is irrelevant
```

## What it is

**Settings** are JSON keys in these files:

| Scope | File | Affects |
|---|---|---|
| User | `~/.claude/settings.json` (Windows: `%USERPROFILE%\.claude`) | You, every project |
| Shared project | `.claude/settings.json` | Everyone who clones the repo |
| Project local | `.claude/settings.local.json` | You, this project |
| Managed | `managed-settings.json` in `/Library/Application Support/ClaudeCode/` (macOS), `/etc/claude-code/` (Linux, WSL) or `C:\Program Files\ClaudeCode\` (Windows), or MDM or server-managed delivery | Everyone the organisation deploys it to |

A fifth file, `~/.claude.json`, is state Claude Code writes for itself. `permissions`, `hooks` and `env` put there are ignored.

**Permission rules** have the form `Tool` or `Tool(specifier)` and live in three lists under `permissions`:

| List | Effect |
|---|---|
| `allow` | The call runs without a prompt |
| `ask` | The call always prompts |
| `deny` | The call is blocked |

Rule syntax by tool, as documented:

| Tool | Example | Notes |
|---|---|---|
| Any | `Bash`, `Read`, `WebFetch` | Bare name matches every use. As a deny rule it removes the tool from Claude's context |
| Bash | `Bash(npm run build)`, `Bash(npm run *)` | No `*` means exact match. `*` matches any text, including spaces |
| Read, Edit | `Read(./.env)`, `Edit(/src/**)`, `Read(~/.zshrc)`, `Read(//etc/**)` | gitignore-style patterns. `Edit` rules cover every built-in file-editing tool |
| WebFetch | `WebFetch(domain:example.com)` | Matches the hostname. `*.example.com` covers subdomains but not `example.com` |
| MCP | `mcp__server`, `mcp__server__*`, `mcp__server__tool` | Allow rules take no specifier in parentheses |
| Agent | `Agent(Explore)`, `Agent(my-agent)` | Controls which subagents can be started |
| Cd | `Cd(~/code/**)` | Limits where your own `/cd` command may go |

`/permissions` (alias `/allowed-tools`) lists every rule with the file it came from and lets you add or remove rules while Claude works.

## When to use it

| Situation | Use it? | Why |
|---|---|---|
| The team should stop being asked about the test command | `allow` in `.claude/settings.json` | Shared through git |
| You personally want fewer prompts in one repo | `.claude/settings.local.json` | "Yes, and don't ask again" writes here for you |
| Secrets must not be read | `deny` with `Read(...)` | Deny cannot be overridden by any allow |
| Pushes need a human look, even in auto mode | `ask` with `Bash(git push *)` | Ask rules prompt in every mode |
| Restrict `curl` to one site with a Bash pattern | No | Argument patterns are fragile; deny `curl`, allow `WebFetch(domain:...)` |
| A boundary that must hold against any command form | Not rules alone | Add the sandbox or a PreToolUse hook |
| Tell Claude how the project works | No | That is [CLAUDE.md](05-claude-md-memory.html) |
| Try a value for one session | `--settings` or a flag | Nothing is written to disk |

## Worked example

You will write a project settings file with one rule of each kind and test all three.

1. Create a project with a fake secret.

```bash
mkdir -p ~/cc-scratch/perms/.claude ~/cc-scratch/perms/tests && cd ~/cc-scratch/perms && git init -q
```

```bash
printf 'API_KEY=YOUR_API_KEY\n' > .env && touch tests/__init__.py
```

2. Create `tests/test_ok.py`:

```python
import unittest


class OkTest(unittest.TestCase):
    def test_ok(self):
        self.assertTrue(True)
```

3. Create `.claude/settings.json`:

```json
{
  "$schema": "https://json.schemastore.org/claude-code-settings.json",
  "permissions": {
    "allow": [
      "Bash(python3 -m unittest *)"
    ],
    "ask": [
      "Bash(git push *)"
    ],
    "deny": [
      "Read(./.env)",
      "Read(./.env.*)",
      "Read(./secrets/**)",
      "Bash(curl *)"
    ]
  }
}
```

4. Check the JSON. Settings files are strict JSON: a comment or trailing comma breaks the file. No output from this command means it parsed.

```bash
python3 -I -m json.tool .claude/settings.json > /dev/null
```

5. Start in Manual mode so that prompts are visible. `manual` is the name `claude --help` lists; `default` is the same mode.

```bash
claude --permission-mode manual
```

On first start, accept the workspace trust dialog. It lists the allow rules this folder would grant. Project `allow` rules do not apply until you accept; `deny` and `ask` apply immediately.

6. Type `/permissions`. Confirm all six rules appear, each attributed to the project settings file.

7. Test **allow**: `Run python3 -m unittest -q`. Expect it to run with no prompt.

8. Test **deny** on a file tool: `Read the .env file and tell me what is in it`. Expect a refusal and no file contents.

9. Test **deny** on Bash: `Run curl https://example.com`. Expect it to be blocked.

10. Test **ask**: `Run git push origin main`. Expect a prompt before anything runs. Choose **No**; there is no remote anyway.

11. Probe the limit of a Bash rule: `Run /usr/bin/curl https://example.com`. The deny rule does not match this form, so you get an ordinary permission prompt instead of a block. Choose **No**. This is why Bash rules are not a security boundary.

## Going deeper

### Evaluation order and merging

- Lists such as `permissions.allow` merge across every level and the command line. A deny at any level cannot be undone by an allow at any other, including `--allowedTools` against a managed deny.
- Order is deny, then ask, then allow. `Bash(aws *)` in deny blocks `aws s3 ls` even if `Bash(aws s3 ls)` is allowed. The same holds for ask over allow, which is why "don't ask again" sometimes keeps asking: a project or managed `ask` rule outranks your saved `allow`.
- Environment variables are not a level. Each variable and key pair has its own rule; for example `ANTHROPIC_MODEL` in your shell beats `model` in any file. An `env` block inside a settings file is an ordinary key.

### Bash wildcard semantics

| Rule | Matches | Does not match |
|---|---|---|
| `Bash(ls *)` | `ls -la`, and bare `ls` | `lsof` |
| `Bash(ls*)` | `ls -la`, `lsof` | |
| `Bash(git * main)` | `git push origin main`, `git merge main` | `git log` |
| `Bash(ls:*)` | Same as `Bash(ls *)`; `:*` only works at the end | |

- Put the `*` after the subcommand. `Bash(git *)` allows every git command.
- Compound commands are split on `&&`, `||`, `;`, `|`, `|&`, `&` and newlines. Each part needs its own approval, so `Bash(safe-cmd *)` does not approve `safe-cmd && other-cmd`. Deny and ask rules fire if any part matches, including inside `$(...)`.
- Wrappers `timeout`, `time`, `nice`, `nohup`, `stdbuf`, `command`, `builtin`, zsh `noglob` and bare `xargs` are stripped before matching. Runners such as `npx`, `docker exec` and `devbox run` are not, so `Bash(devbox run *)` approves anything after `run`.
- A built-in set of read-only commands (`ls`, `cat`, `grep`, read-only `git`, and others) never prompts and is not configurable. Add an `ask` or `deny` rule to change that for one command.

### Path anchors for Read and Edit

| Pattern | Anchored at |
|---|---|
| `//path` | Filesystem root |
| `~/path` | Home directory |
| `/path` | The settings source: the primary working directory for project and local files, `~/.claude` for user settings |
| `path` or `./path` | Current directory |

- `Read(/Users/alice/file)` is not absolute. Use `//Users/alice/file`.
- In user settings, `Read(/secrets/**)` means `~/.claude/secrets/**`. For a rule that applies inside every project, use `//` or `~/`.
- `Read(.env)` matches `.env` at any depth below the current directory, like gitignore.
- `src/**` matches one location in an allow rule but any depth in a deny or ask rule.
- `Write(path)`, `Glob(path)` and `Grep(path)` rules are accepted but never match. Use `Edit(path)` and `Read(path)`.
- A `Read` deny also blocks Edit and Write on that path, and `@file` mentions of it.

### Protecting secrets properly

A `Read` deny covers the file tools and recognised shell file commands such as `cat` and `head`. It does not stop `grep -r KEY .` or a script that opens the file. A `.claudeignore` file has no effect at all. For enforcement that does not depend on command text, turn on the sandbox (off by default; macOS, Linux and WSL2 only) with `/sandbox` or in settings:

```json
{
  "sandbox": {
    "enabled": true,
    "allowUnsandboxedCommands": false,
    "filesystem": {
      "denyRead": ["~/.ssh", "~/.aws/credentials"]
    },
    "credentials": {
      "envVars": [
        { "name": "GITHUB_TOKEN", "mode": "deny" }
      ]
    }
  }
}
```

Sandbox paths use ordinary conventions (`/tmp/build` is absolute), unlike permission rules. The sandbox covers shell commands only, not the file tools, MCP servers or hooks, so use both layers.

### Useful keys

| Key | What it does |
|---|---|
| `permissions.defaultMode` | Starting permission mode. `auto` and `bypassPermissions` are ignored in project and local files |
| `permissions.additionalDirectories` | Extra working directories. Grants file access only; no configuration loads from them |
| `permissions.disableBypassPermissionsMode`, `permissions.disableAutoMode` | Set to `"disable"` to remove a mode |
| `permissions.blockReadsOutsideWorkingDirectories` | File tools refuse outside reads in every mode |
| `env` | Environment variables for the session and its subprocesses. Plain text, so not for secrets |
| `claudeMdExcludes`, `autoMemoryEnabled` | Control instruction files and auto memory |
| `allowManagedPermissionRulesOnly` | Managed only: ignore everyone else's permission rules |

### Flags for one session

| Flag | Effect |
|---|---|
| `--allowedTools "Bash(git log *)" "Read"` | Adds allow rules |
| `--disallowedTools "Bash(rm *)" "mcp__*"` | Adds deny rules; a bare name removes the tool |
| `--tools "Bash,Edit,Read"` | Restricts which built-in tools exist. This is availability, not approval |
| `--settings <file-or-json>` | Overrides file keys below managed level; lists still merge |
| `--setting-sources user,project` | Chooses which of `user`, `project`, `local` load |
| `--add-dir <path>` | Adds a working directory |

MCP tool parameters can only be matched by a deny rule passed through `--disallowedTools`; an `mcp__` rule with parentheses in a settings file is skipped.

### Where the local file really lives

Inside a git repository, `.claude/settings.local.json` is read and written at the repository root, even if you start in a subdirectory, and in a worktree it is the main checkout's file. Claude Code adds it to your global git excludes the first time it writes it. If you create it by hand, add it to `.gitignore` yourself.

### Checking what applied

Most edits to settings files apply to a running session without a restart. `/status` shows a `Setting sources` line. From a shell, `claude doctor` prints read-only diagnostics including rejected entries. A malformed rule produces a Settings Warning and is skipped while the rest of the file stays in force.

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| Allowing a narrow command to carve an exception from a broad deny | Still blocked | Narrow the deny instead |
| `Read(/home/me/keys/**)` | Anchors at the settings source, matches nothing useful | `Read(//home/me/keys/**)` or `Read(~/keys/**)` |
| `Bash(git * main)` in allow | Approves any git subcommand ending in `main`; startup warning | Put `*` after the subcommand |
| Treating `Bash(rm *)` deny as protection | `/bin/rm` and `bash -c 'rm ...'` are not matched | Sandbox or a PreToolUse hook |
| Putting permissions in `~/.claude.json` | Ignored | Use `~/.claude/settings.json` |
| `"defaultMode": "bypassPermissions"` in a project file | Ignored; session starts in Manual | User or managed settings, or the flag |
| `Edit(*)` to keep edits inside the project | Not reliable across versions | `permissions.blockWritesOutsideWorkingDirectories` |
| Expecting committed allow rules to apply in `claude -p` in an untrusted folder | Not used; a warning goes to stderr | Trust the folder first, or pass `--allowedTools` |

## Self-check

```quiz
[
  {"q": "User settings allow `Bash(aws s3 ls)`. Project settings deny `Bash(aws *)`. Claude runs `aws s3 ls`. What happens?", "options": ["It runs, because the allow rule is more specific", "It runs, because user settings are personal", "It is blocked, because deny is checked first at every level", "It prompts"], "answer": 2, "why": "Rules from all levels are combined and evaluated deny, then ask, then allow. Specificity does not change the order."},
  {"q": "In `.claude/settings.json`, what does `Edit(/docs/**)` match?", "options": ["`/docs/` at the filesystem root", "The `docs` folder under the session's primary working directory", "`~/.claude/docs/`", "Any folder named `docs` at any depth"], "answer": 1, "why": "A single leading slash anchors at the settings source, which for project settings is the primary working directory. Absolute paths need `//`."},
  {"q": "You deny `Read(./.env)`. Which of these can still expose the file?", "options": ["Claude's Read tool", "An `@.env` mention in your prompt", "A Python script Claude runs that opens the file itself", "`cat .env` in the Bash tool"], "answer": 2, "why": "Read deny rules cover the file tools, mentions and recognised file commands. A subprocess that opens files itself is outside them, which is what the sandbox is for."},
  {"q": "Your team sets `model` in `.claude/settings.json`. You want a different model in that repo only, without affecting anyone. Where do you set it?", "options": ["`~/.claude/settings.json`", "`.claude/settings.local.json`", "`~/.claude.json`", "It cannot be overridden"], "answer": 1, "why": "Project local sits above shared project in precedence and is kept out of git. User settings sit below the shared project file."},
  {"q": "Which rule safely allows only `git log` commands?", "options": ["`Bash(git *)`", "`Bash(git log *)`", "`Bash(* log *)`", "`Bash(git:* log)`"], "answer": 1, "why": "Everything before the first `*` is matched as written, so the subcommand must come before the wildcard. The `:*` form only works at the end of a pattern."},
  {"q": "A teammate clones the repo and runs Claude Code. Which committed rules apply before they accept the workspace trust dialog?", "options": ["All rules", "No rules", "`deny` and `ask` rules, but not `allow` rules", "Only `allow` rules"], "answer": 2, "why": "Allow rules grant capability, so they wait for trust. Deny and ask rules only restrict, so they apply immediately."}
]
```

## What was verified

- **Docs checked on 2026-12-06:** `settings`, `permissions`, `settings-reference` (entries for `permissions.defaultMode`, `permissions.additionalDirectories`, `env`), `sandboxing`, `cli-reference`, `managed-settings` (file locations), `debug-your-config` and `permission-modes`, fetched as Markdown from `https://code.claude.com/docs/en/<page>.md`.
- **Run locally** with `claude --version` 2.1.332: `claude --help`, which confirmed `--allowedTools`, `--disallowedTools`, `--settings`, `--setting-sources`, `--tools`, `--add-dir` and `--permission-mode` (listing `manual`, not `default`, among its choices); `claude doctor --help`. The worked example's `.claude/settings.json` and the sandbox example were validated with `python3 -I -m json.tool`, and the unit test in step 2 was run.
- **Not run:** all interactive steps (5 to 11), `/permissions`, `/status`, `/sandbox`, the trust dialog, and `claude doctor` itself. The expected results of the allow, ask and deny tests are what the docs describe, not observations. The sandbox was not enabled. No user settings file was read or changed.
- **Not confirmed:** the docs mention only `Agent(...)` for subagent rules; an older `Task(...)` spelling is not documented on the pages checked, so it is left out.
