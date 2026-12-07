---
title: Team rollout
module: Operate safely
order: 21
summary: Roll Claude Code out to a team with enforced policy, shared project configuration, usage monitoring and cost controls, and know which parts to leave personal.
time: 45 min
level: Advanced
docs: https://code.claude.com/docs/en/admin-setup, https://code.claude.com/docs/en/managed-settings, https://code.claude.com/docs/en/server-managed-settings, https://code.claude.com/docs/en/authentication, https://code.claude.com/docs/en/third-party-integrations, https://code.claude.com/docs/en/monitoring-usage, https://code.claude.com/docs/en/analytics, https://code.claude.com/docs/en/costs
---

## The mental picture

Think of three rings. The outer ring is policy the organisation enforces. The middle ring is what a repository shares with everyone who clones it. The inner ring is each person's own preferences.

```text
┌─ Organisation: managed settings, managed CLAUDE.md, managed MCP ─────────┐
│   cannot be overridden by the rings inside (few documented exceptions)   │
│  ┌─ Repository: CLAUDE.md, .claude/settings.json, .mcp.json, skills, ──┐ │
│  │   agents, plugin marketplaces. Committed, reviewed like code        │ │
│  │  ┌─ Person: ~/.claude/settings.json, .claude/settings.local.json, ┐ │ │
│  │  │   CLAUDE.local.md, theme, model, personal allow rules          │ │ │
│  │  └────────────────────────────────────────────────────────────────┘ │ │
│  └─────────────────────────────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────────────────────┘
```

A rollout is mostly deciding which ring each decision belongs in.

## What it is

### Settings precedence

Highest first: managed settings, command line (`--settings`), project local (`.claude/settings.local.json`), shared project (`.claude/settings.json`), user (`~/.claude/settings.json`). List keys such as `permissions.allow` merge across levels instead of overriding. A deny rule at any level wins over an allow at any other.

### Four ways to deliver managed settings

| Mechanism | Where it lives | When it is read |
|---|---|---|
| Server-managed | claude.ai admin console: Organization settings, Claude Code, Managed settings | Fetched at startup, polled hourly |
| MDM or OS policy | macOS preferences domain `com.anthropic.claudecode`; Windows `HKLM\SOFTWARE\Policies\ClaudeCode`, value `Settings` | Startup, rechecked every 30 minutes |
| File | `managed-settings.json` in the system directory (below), plus optional `managed-settings.d/` | Startup, reloaded on change |
| Windows `HKCU` registry | `HKCU\SOFTWARE\Policies\ClaudeCode` | Only when no admin source is present |

System directory for the file, `managed-mcp.json` and a managed `CLAUDE.md`:

| OS | Path |
|---|---|
| macOS | `/Library/Application Support/ClaudeCode/` |
| Linux and WSL | `/etc/claude-code/` |
| Windows | `C:\Program Files\ClaudeCode\` |

When several managed sources reach one machine, the default (`managedSourcesBehavior: "first-wins"`) uses the highest-ranked source that delivers a policy key and ignores the rest: server-managed first, then MDM, then files. `"merge"` composes them.

Server-managed settings need a Claude for Teams or Enterprise plan, the Owner or Primary Owner role, and a direct connection to `api.anthropic.com`. Endpoint-managed settings (MDM and files) give stronger guarantees on managed devices, but do not reach Anthropic-hosted cloud sessions.

### Keys that only work from a managed source

Placing these in user or project files has no effect. This is a selection; the settings reference marks the rest.

| Key | Effect |
|---|---|
| `allowManagedPermissionRulesOnly` | Only managed permission rules count |
| `allowManagedHooksOnly` | Restricts which hooks run |
| `allowManagedMcpServersOnly` | Only the managed `allowedMcpServers` list is respected |
| `strictKnownMarketplaces`, `blockedMarketplaces` | Control which plugin marketplaces can be added |
| `strictPluginOnlyCustomization` | Block skills, agents, hooks and MCP servers from user and project sources |
| `sandbox.network.allowManagedDomainsOnly` | Only managed domains are allowed; others are blocked without a prompt |
| `forceRemoteSettingsRefresh` | Block startup until server-managed settings are freshly fetched |
| `disableSideloadFlags` | Reject `--plugin-dir`, `--plugin-url`, `--agents`, `--mcp-config` |
| `allowedProviders` | Limit which services (Anthropic API, Bedrock, a gateway) a machine may use |

Useful keys that work in any scope but are usually set by admins: `permissions.disableBypassPermissionsMode`, `permissions.disableAutoMode`, `permissions.defaultMode`, `availableModels`, `forceLoginMethod`, `forceLoginOrgUUID`, `minimumVersion`.

### Authentication and providers

| Option | How people sign in | Variables the docs name |
|---|---|---|
| Claude for Teams or Enterprise | `/login` with a claude.ai account | none |
| Claude Console (API billing) | `/login` with Console credentials, or a key | `ANTHROPIC_API_KEY` |
| Amazon Bedrock | AWS credentials | `CLAUDE_CODE_USE_BEDROCK=1`, `AWS_REGION`, `AWS_PROFILE`, `AWS_BEARER_TOKEN_BEDROCK` |
| Google Cloud's Agent Platform (formerly Vertex AI) | Google Cloud credentials | `CLAUDE_CODE_USE_VERTEX=1`, `CLOUD_ML_REGION`, `ANTHROPIC_VERTEX_PROJECT_ID` |
| Microsoft Foundry | API key, Entra ID or bearer token | `CLAUDE_CODE_USE_FOUNDRY=1`, `ANTHROPIC_FOUNDRY_RESOURCE`, `ANTHROPIC_FOUNDRY_API_KEY` |
| LLM gateway or proxy | Gateway token | `ANTHROPIC_BASE_URL`, `ANTHROPIC_AUTH_TOKEN` (provider variants: `ANTHROPIC_BEDROCK_BASE_URL`, `ANTHROPIC_VERTEX_BASE_URL`, `ANTHROPIC_FOUNDRY_BASE_URL`) |
| CI and scripts | Long-lived token from `claude setup-token` | `CLAUDE_CODE_OAUTH_TOKEN` |

The docs also describe Claude Platform on AWS and a self-hosted Claude apps gateway; see the deployment overview if those apply. On cloud providers, pin model versions with `ANTHROPIC_DEFAULT_OPUS_MODEL`, `ANTHROPIC_DEFAULT_SONNET_MODEL` and `ANTHROPIC_DEFAULT_HAIKU_MODEL` so an alias does not move under you.

## When to use it

| Situation | Use | Why |
|---|---|---|
| Rule must hold on every machine | Managed settings | Nothing below can override it |
| Convention for one codebase | Committed `.claude/settings.json` and `CLAUDE.md` | Versioned and reviewed with the code |
| Guidance, not enforcement | Managed or project `CLAUDE.md` | The model follows it; nothing enforces it |
| Personal taste | User or local settings | No commit needed |
| No MDM, unmanaged laptops | Server-managed settings | Follows the signed-in member, not the device |
| Devices under MDM | Endpoint-managed settings | Protected from user edits at the OS level |
| Developers use Bedrock, Agent Platform or Foundry | Endpoint-managed settings, or a gateway | Sessions that set a `CLAUDE_CODE_USE_*` variable skip the server-managed fetch |

## Worked example

You will build the repository ring, then simulate an organisation policy for one session with `--settings`, which sits just below managed settings in precedence. Nothing here needs admin rights.

1. Create a scratch repository.

```bash
mkdir -p ~/rollout-demo/.claude && cd ~/rollout-demo && git init -q
```

2. Write the shared project settings.

```bash
python3 -c "
import json
json.dump({'permissions': {'allow': ['Bash(python3 -m unittest *)'], 'deny': ['Read(./.env)', 'Read(./secrets/**)', 'Bash(git push *)']}}, open('.claude/settings.json', 'w'), indent=2)
"
```

3. Add a short team `CLAUDE.md`.

```bash
python3 -c "open('CLAUDE.md','w').write('# Team conventions\n\n- Run tests with: python3 -m unittest\n- Never commit files under secrets/\n')"
```

4. Write a policy file that stands in for managed settings.

```bash
python3 -c "
import json
json.dump({'permissions': {'deny': ['WebFetch'], 'disableBypassPermissionsMode': 'disable'}}, open('/tmp/org-policy.json', 'w'), indent=2)
"
```

5. Check the files without starting a session. `claude doctor` prints read-only diagnostics and reports invalid settings entries.

```bash
claude doctor
```

Look for no settings validation errors for this folder.

6. Start a session with the policy applied.

```bash
claude --settings /tmp/org-policy.json
```

Accept the trust dialog; it lists the project allow rule, because allow rules from a repository apply only after you trust the folder. Then run `/status`. On the Status tab the `Setting sources` line should list `Command line arguments` and the project settings. Run `/permissions`: you should see deny rules from both files merged, each labelled with its source.

7. Optional: see telemetry locally with the console exporter, no collector needed.

```bash
CLAUDE_CODE_ENABLE_TELEMETRY=1 OTEL_METRICS_EXPORTER=console OTEL_METRIC_EXPORT_INTERVAL=10000 claude
```

Metrics such as `claude_code.session.count` print to the terminal. Exit when you have seen them.

On a real fleet you would put the step 4 content in `managed-settings.json` at the system path, or paste it into the admin console, and `/status` would show `Enterprise managed settings` with the source in parentheses.

## Going deeper

### What a repository file cannot do

Committing a key does not guarantee it applies to teammates.

- `permissions.allow`, `permissions.additionalDirectories`, `extraKnownMarketplaces` and most `env` values wait until each person trusts the folder. `deny` and `ask` rules apply immediately.
- `permissions.defaultMode` values `auto` and `bypassPermissions` are ignored from project and local settings.
- OpenTelemetry exporter variables in a project `env` block are ignored, so a repository cannot switch telemetry on or redirect it.
- Sandbox `strictAllowlist` has no effect from a repository file.
- `mcpServers` is not a `settings.json` key. Project servers go in `.mcp.json` at the repository root, and each person approves them once.

### Sharing plugins through the repository

Declare the marketplace and enable plugins in `.claude/settings.json`:

```json
{
  "extraKnownMarketplaces": {
    "acme-tools": {
      "source": { "source": "github", "repo": "acme-corp/claude-plugins" }
    }
  },
  "enabledPlugins": {
    "code-formatter@acme-tools": true
  }
}
```

Admins who want a closed list set `strictKnownMarketplaces` in managed settings. See [Plugins](15-plugins.html).

### Authentication precedence causes most "wrong account" tickets

When several credentials exist, the order is: cloud provider variables, `ANTHROPIC_AUTH_TOKEN`, `ANTHROPIC_API_KEY`, `apiKeyHelper`, `CLAUDE_CODE_OAUTH_TOKEN`, Anthropic profile credentials, then the `/login` subscription. A stray `ANTHROPIC_API_KEY` in a shell profile therefore beats a Team login once approved. `/status` shows which is active.

Two related traps from the docs:

- A Console API key belongs to a Console organisation, which is separate from your claude.ai Team or Enterprise organisation. A CI job using that key does not receive your server-managed settings. Use a `CLAUDE_CODE_OAUTH_TOKEN` authorised for the organisation, or deploy a managed file to the runner.
- With `forceLoginMethod` or `forceLoginOrgUUID` set, sessions authenticated by `ANTHROPIC_API_KEY`, `ANTHROPIC_AUTH_TOKEN` or `apiKeyHelper` are blocked at startup. Deliver these keys by device management: server-managed settings arrive only after a login.

### Monitoring with OpenTelemetry

Set these in managed settings `env`, or in each developer's shell or user settings:

```json
{
  "env": {
    "CLAUDE_CODE_ENABLE_TELEMETRY": "1",
    "OTEL_METRICS_EXPORTER": "otlp",
    "OTEL_LOGS_EXPORTER": "otlp",
    "OTEL_EXPORTER_OTLP_PROTOCOL": "grpc",
    "OTEL_EXPORTER_OTLP_ENDPOINT": "https://collector.example.com:4317",
    "OTEL_RESOURCE_ATTRIBUTES": "department=engineering,team.id=platform"
  }
}
```

| Metric | Meaning |
|---|---|
| `claude_code.session.count` | Sessions started |
| `claude_code.lines_of_code.count` | Lines modified |
| `claude_code.pull_request.count` | Pull requests created |
| `claude_code.commit.count` | Commits created |
| `claude_code.cost.usage` | Estimated cost in USD |
| `claude_code.token.usage` | Tokens used |
| `claude_code.code_edit_tool.decision` | Edit permission decisions |
| `claude_code.active_time.total` | Active seconds |

Events arrive on the logs exporter, for example `claude_code.user_prompt`, `claude_code.tool_result`, `claude_code.api_request`, `claude_code.tool_decision`, `claude_code.mcp_server_connection` and `claude_code.permission_mode_changed`. Content is redacted by default: `OTEL_LOG_USER_PROMPTS=1` and `OTEL_LOG_TOOL_DETAILS=1` opt in to prompt text and tool arguments, so decide that with your privacy owner first. `OTEL_*` variables are not passed to subprocesses such as Bash commands and MCP servers.

Do not confuse this with Anthropic's own operational telemetry, which `DISABLE_TELEMETRY=1` turns off. Turning that off also stops the data that feeds the analytics dashboard.

### Dashboards and cost

| Setup | See spend | Cap spend | Per-user numbers |
|---|---|---|---|
| Teams or Enterprise | Spend report in organisation analytics | Seat allowance; usage credits with limits per organisation, group or member | Spend report CSV; Enterprise Analytics API |
| Claude Console | Console Cost page | Workspace spend limits | `platform.claude.com/claude-code`; Claude Code Analytics API |
| Bedrock, Agent Platform, Foundry | Cloud billing console | Cloud budget controls | OpenTelemetry or a gateway |

The Teams and Enterprise analytics dashboard at `claude.ai/analytics/claude-code` shows adoption: active users, sessions, lines accepted, and contribution metrics once the GitHub app is connected. Cloud-provider usage does not appear there. Individually, `/usage` shows a member's own session cost and plan limits. The habits that cut cost most, per the docs: clear context between unrelated tasks and match the model to the job. See [Context and cost](08-context-cost.html).

### Onboarding a new repository

1. Run `/init` to draft `CLAUDE.md`, then trim it to what a new teammate needs: build and test commands, conventions, where things live.
2. Commit `.claude/settings.json` with deny rules for secrets and allow rules for the safe, frequent commands.
3. Add `.mcp.json` for shared servers, with secrets read from environment variables, never committed.
4. Move repeated procedures into `.claude/skills/` and reviewers into `.claude/agents/`.
5. Have one person clone fresh, trust the folder, and run `/status`, `/permissions`, `/mcp` and `/context` to confirm everything loaded.
6. Start people on codebase questions and small fixes before long autonomous runs.

### Standardise or leave personal

| Standardise | Leave personal |
|---|---|
| Deny rules, bypass-mode policy, sandbox policy | Theme, editor mode, keybindings |
| Login method, provider, model pins on cloud providers | Default model and effort, within allowed models |
| Approved MCP servers and plugin marketplaces | Personal MCP servers, where policy allows |
| Project `CLAUDE.md`, shared skills and agents | `CLAUDE.local.md`, personal skills |
| Telemetry destination, update channel or minimum version | Status line, output style |

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| Putting policy in `CLAUDE.md` | Claude usually follows it; nothing enforces it | Managed permission rules, hooks, sandbox |
| Managed-only key in a project file | Silently ignored | Deliver it from a managed source |
| File at `C:\ProgramData\ClaudeCode\` | Not read; that legacy path is ignored | `C:\Program Files\ClaudeCode\` |
| Expecting server-managed settings on Bedrock sessions | The fetch is skipped when a provider variable or custom base URL is exported | Endpoint-managed file or a gateway |
| Two managed sources, expecting a merge | Default is first-wins | Consolidate, or set `managedSourcesBehavior` to `"merge"` |
| Committed allow rules "do not work" for a teammate | They wait for folder trust; or an `ask` rule outranks them | Trust the folder; check `/permissions` |
| Shared `ANTHROPIC_API_KEY` in everyone's shell | Overrides subscription logins; no per-user attribution | Per-user login or gateway keys |

## Self-check

```quiz
[
  {"q": "A team commits `\"permissions\": {\"defaultMode\": \"bypassPermissions\"}` to `.claude/settings.json`. What happens for teammates?", "options": ["Everyone starts in bypass mode", "The value does not take effect from a project file", "Claude Code refuses to start"], "answer": 1, "why": "`auto` and `bypassPermissions` are ignored as `defaultMode` values in project and local settings; they must come from user or managed settings or a flag."},
  {"q": "Your organisation deploys both server-managed settings and a `managed-settings.json` file, with default behaviour. Which applies?", "options": ["Both, merged key by key", "Only the file, because it is local", "Only the highest-ranked source that delivers a policy key, which is the server-managed one", "Whichever was modified most recently"], "answer": 2, "why": "The default `first-wins` behaviour uses the top-ranked source and ignores the others, apart from a few keys read from every admin source."},
  {"q": "A CI job authenticates with a Claude Console API key and ignores the policy set in the claude.ai admin console. Why?", "options": ["CI never reads settings", "The key belongs to a Console organisation, which is separate from the claude.ai organisation", "API keys disable permissions"], "answer": 1, "why": "A session receives the managed settings of the organisation that owns its credential, so use an organisation OAuth token or a managed file on the runner."},
  {"q": "You want per-user token and cost numbers for developers on Amazon Bedrock. What does the documentation point to?", "options": ["The claude.ai analytics dashboard", "OpenTelemetry export or a gateway", "The `/usage` command run by an admin"], "answer": 1, "why": "Cloud-provider usage is not sent to Anthropic, so the dashboards do not cover it; OpenTelemetry works on every setup."},
  {"q": "A teammate clones the repo and the committed allow rule for the test command still prompts. What is the most likely documented cause?", "options": ["Allow rules never work from project files", "They have not accepted the workspace trust dialog for that folder", "Allow rules need a restart of the machine"], "answer": 1, "why": "Project allow rules grant capability, so they apply only after the folder is trusted; deny and ask rules apply right away."}
]
```

## What was verified

- Checked on 2026-12-06 against these doc pages: `admin-setup`, `managed-settings`, `server-managed-settings`, `settings`, `authentication`, `third-party-integrations`, `amazon-bedrock`, `google-vertex-ai`, `microsoft-foundry`, `monitoring-usage`, `analytics`, `costs`, `memory` (managed `CLAUDE.md` paths), `mcp` (scopes), `discover-plugins`, `settings-reference` (`extraKnownMarketplaces`, `enabledPlugins`), `permissions` (workspace trust).
- Run locally with Claude Code 2.1.332: `claude --version`, `claude --help`, `claude doctor --help`. JSON examples and the quiz were parsed with `python3`.
- **Not run:** `claude doctor` itself, the interactive steps (`claude --settings ...`, `/status`, `/permissions`), the console telemetry exporter, any managed settings deployment (file, MDM, registry or admin console), any provider other than the one already configured, and the analytics dashboards. The exact `/status` labels are quoted from the docs, not observed.
- Not covered in depth: Claude Platform on AWS, the Claude apps gateway, HIPAA configuration and zero data retention. The docs list them; read those pages if they apply.
