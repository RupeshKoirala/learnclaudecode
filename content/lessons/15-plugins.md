---
title: Plugins
module: Extend
order: 15
summary: Bundle skills, subagents, hooks and MCP servers into one installable unit, publish it through a marketplace, and judge a plugin before you trust it.
time: 45 min
level: Advanced
docs: https://code.claude.com/docs/en/plugins/overview, https://code.claude.com/docs/en/plugins/create, https://code.claude.com/docs/en/plugins/components, https://code.claude.com/docs/en/plugins/manifest-reference, https://code.claude.com/docs/en/plugins/create-marketplace, https://code.claude.com/docs/en/plugins/marketplace-reference, https://code.claude.com/docs/en/plugins/cli-reference, https://code.claude.com/docs/en/plugins/loading, https://code.claude.com/docs/en/plugins/install, https://code.claude.com/docs/en/plugins/security
---

## The mental picture

So far you have built things inside one project: a skill, a subagent, a hook in `settings.json`, a server in `.mcp.json`. They work, but they are stuck there. Giving them to a teammate means sending four files and an explanation of where each goes.

A plugin is a box for those files: a folder with a name. Claude Code knows where to look inside it for each kind of component, and can install the whole folder from a catalog with one command.

```text
loose files in .claude/        ->   a plugin folder        ->   a marketplace
(one project, one person)           (one name, one version)     (a catalog others install from)
```

A **plugin** is the box. A **marketplace** is a catalog file that lists plugins and says where to fetch each one. Any Git repository or local folder can be a marketplace.

## What it is

**The layout.** A plugin is a directory. Each kind of component has a fixed place under its root:

```text
my-plugin/
  .claude-plugin/plugin.json     the manifest
  skills/<name>/SKILL.md         skills
  agents/<name>.md               subagents
  hooks/hooks.json               hooks
  .mcp.json                      MCP servers
  bin/                           executables added to the Bash tool's PATH
```

There are more, such as `commands/`, `.lsp.json` and `output-styles/`. Add only the directories you use.

**The manifest.** `.claude-plugin/plugin.json` describes the plugin. Only `name` is required.

```json
{
  "name": "my-plugin",
  "version": "0.1.0",
  "description": "What this plugin does, in one line",
  "author": { "name": "Your Name" }
}
```

**Namespacing.** Everything in a plugin is prefixed with the plugin's name so two plugins cannot collide:

| Component | Name in a session |
| --- | --- |
| Skill in `skills/review/` | `/my-plugin:review` |
| Agent `agents/checker.md` | `my-plugin:checker` |
| MCP server `db` | `plugin:my-plugin:db` in `/mcp` |
| A tool `query` on that server | `mcp__plugin_my-plugin_db__query` |

**Paths inside a plugin.** An installed plugin does not live where you wrote it, so hooks and servers must not use fixed paths. Three placeholders are substituted in hook commands and server entries: `${CLAUDE_PLUGIN_ROOT}` is the plugin's own folder, `${CLAUDE_PLUGIN_DATA}` is a folder for state that survives updates, and `${CLAUDE_PROJECT_DIR}` is the project the session is in.

**Three ways to load one.**

- `claude --plugin-dir ./my-plugin` loads a folder for one session. Nothing is installed. This is the development loop.
- `claude plugin install name@marketplace` installs from a marketplace you have added.
- `/plugin` inside a session opens a panel with tabs for discovering, installing, managing marketplaces and reading load errors.

**Install scopes.** `--scope user` (the default) enables the plugin for you everywhere. `--scope project` records it in `.claude/settings.json`, which is shared. `--scope local` records it in `.claude/settings.local.json`, for you in this project.

## When to use it

| Situation | Use |
| --- | --- |
| A skill or hook for one repository | Keep it in that repository's `.claude/` folder. A plugin adds ceremony for no gain |
| The same skills, agents or hooks in several repositories | A plugin |
| A team should all get the same setup | A plugin in a team marketplace, enabled from project settings |
| Hooks plus the scripts they call, or an MCP server plus its code, must travel together | A plugin, because it carries the files and gives them a stable root path |
| You want to try someone else's setup and be able to remove it cleanly | Install it as a plugin, and uninstall it later |

A plugin costs a namespace prefix on every name and a versioning duty. Start with loose files and package when a second repository needs them.

## Worked example

You will create a plugin with one skill, validate it, load it for a session, and wrap it in a marketplace.

Make the folders:

```bash
mkdir -p team-tools/plugins/standup/.claude-plugin team-tools/plugins/standup/skills/yesterday team-tools/.claude-plugin
```

Write the manifest at `team-tools/plugins/standup/.claude-plugin/plugin.json`:

```json
{
  "name": "standup",
  "version": "0.1.0",
  "description": "Summarise recent work for a daily standup",
  "author": { "name": "Your Name" }
}
```

Write the skill at `team-tools/plugins/standup/skills/yesterday/SKILL.md`:

```markdown
---
description: Summarise what changed in this repository since yesterday. Use when the user asks for a standup update or "what did I do yesterday".
---

Run `git log --since=yesterday --oneline` and `git status --short`.
Write at most five bullet points: what was finished, what is in progress,
and anything that looks blocked. Do not list commit hashes.
```

Validate the plugin. This command only reads files:

```bash
claude plugin validate team-tools/plugins/standup
```

The output includes these lines:

```text
Provides:

  ❯ skills: standup:yesterday

✔ Validation passed
```

If the skill is missing from the `Provides:` list, its folder is in the wrong place.

Load it for one session, from inside any Git repository:

```bash
claude --plugin-dir /full/path/to/team-tools/plugins/standup
```

Run `/standup:yesterday`. Edit the skill text, run `/reload-plugins`, and run it again to see the change without restarting.

Now the marketplace. Write `team-tools/.claude-plugin/marketplace.json`:

```json
{
  "name": "team-tools",
  "description": "Plugins for our team",
  "owner": { "name": "Your Name" },
  "plugins": [
    { "name": "standup", "source": "./plugins/standup", "description": "Summarise recent work for a daily standup" }
  ]
}
```

```bash
claude plugin validate team-tools
```

To install from it the way a teammate would, add the marketplace and install by name:

```bash
claude plugin marketplace add ./team-tools
```

```bash
claude plugin install standup@team-tools
```

Push `team-tools` to a Git host and a teammate replaces the first command with `claude plugin marketplace add owner/repo`. The [Ship Kit](../projects/ship-kit.html) project packages all four component types this way.

## Going deeper

### Manifest rules that bite

- The manifest is optional. With no `plugin.json`, a `--plugin-dir` plugin is named after its folder. If the file exists, it needs a `name`.
- `name` must have no spaces, `@`, `:` or path separators. Use kebab-case. Names that pass as Anthropic's own, such as ones starting with `claude-`, fail validation.
- Component folders belong at the plugin root. Putting `skills/` or `hooks/` inside `.claude-plugin/` is the classic layout error.
- Custom paths in the manifest must start with `./` and stay inside the plugin. The keys behave differently: `skills` adds directories to the default scan, `commands` and `agents` replace the default scan, and `hooks` and `mcpServers` are merged with `hooks/hooks.json` and `.mcp.json`.
- Unknown manifest fields are ignored at load time, so a typo in a key fails silently. The validator reports them as warnings.
- A `CLAUDE.md` at the plugin root is not loaded. Instructions go in a skill.

### How components change inside a plugin

- **Hooks** register when the session loads the plugin and fire from then on, whether or not anyone uses the plugin's skills. `hooks/hooks.json` wraps the usual structure in a top-level `hooks` key. In shell form, quote `"${CLAUDE_PLUGIN_ROOT}/scripts/x.sh"`; in exec form with `args`, no quoting is needed.
- **Agents** in a plugin ignore the frontmatter fields `permissionMode`, `hooks`, `mcpServers` and `initialPrompt`. A plugin agent cannot grant itself a permission mode. Add hooks and servers at plugin level.
- **MCP servers** take the long tool names shown above. A permission rule or hook matcher written for `mcp__db__query` does not match the plugin's copy.

### Versions and the cache

A plugin installed from a hosted marketplace is copied into a cache folder, one folder per version, and loaded from there. Three consequences:

- Files outside the plugin folder are not copied. A script that reads `../shared` works in development and breaks after install.
- `${CLAUDE_PLUGIN_ROOT}` changes with every version. Keep durable files in `${CLAUDE_PLUGIN_DATA}`.
- The version decides when users get an update. Claude Code takes it from `plugin.json`, then from the marketplace entry, then from the Git commit. With an explicit `version` that you forget to change, users stay on their cached copy. Leave it out to make every commit a new version, or bump it on every release. Do not set it in both places: the manifest wins, and the validator only warns.

The exceptions are `--plugin-dir` plugins and relative-path plugins in a marketplace you added from a local folder. Those load in place, so edits show up at the next session or `/reload-plugins`.

### Marketplace entries

A marketplace needs `name`, `owner` with a `name`, and a `plugins` array. Each entry needs `name` and `source`. A relative `source` starts with `./` and is resolved from the marketplace root, which is the folder that contains `.claude-plugin/`. Other source types include a `github` repository with an optional `ref` or pinned `sha`, a Git `url`, an `npm` package and an archive with a checksum.

Some marketplace names are reserved, including official-looking names and the ones Claude Code uses internally: `inline` for `--plugin-dir` plugins, and `builtin`, `skills-dir` and `synced`.

### What validation does not catch

`claude plugin validate <path>` exits 0 when validation passes, with or without warnings, 1 when it fails and 2 on an unexpected error. `--strict` turns warnings into failures and `--json` prints a machine-readable report; together they suit a CI job. It checks manifests, frontmatter, `hooks/hooks.json` and `.mcp.json`. It does not prove the plugin installs:

- A relative `source` that points at a folder that does not exist passes validation. The failure appears at install time.
- An invalid `.lsp.json` passes. The error appears in the Errors tab of `/plugin` after loading.
- Run on a marketplace folder, it does not open the skill, agent or server files of the plugins listed there. Validate each plugin folder as well.
- It does not run your hooks or start your servers.

So the checks stack: validate, then load with `--plugin-dir` and read the Errors tab, then install from the marketplace once on your own machine.

### Name conflicts and --plugin-dir

When two sources provide a plugin with the same manifest name, one wins: a plugin pinned by managed settings, then `--plugin-dir`, then an installed marketplace plugin, then one auto-loaded from a skills directory. A `--plugin-dir` copy silently replaces the installed plugin of the same name for that session: useful while developing, confusing if you forget the flag.

`--plugin-dir` accepts a plugin folder, a `.zip`, or a folder that holds several plugins, and the flag can be repeated. Pointing it at a marketplace root does not read `marketplace.json`.

### Rolling out to a team

Commit two settings to the project's `.claude/settings.json`. The first names the marketplace, the second enables plugins from it:

```json
{
  "extraKnownMarketplaces": {
    "team-tools": { "source": { "source": "github", "repo": "your-org/team-tools" } }
  },
  "enabledPlugins": { "standup@team-tools": true }
}
```

The marketplace entry applies only after a collaborator trusts the folder, and `enabledPlugins` does not install anything: each collaborator still runs `claude plugin install standup@team-tools --scope project` on their own machine. Organisations can go further in managed settings: `strictKnownMarketplaces` limits which marketplaces can be added at all, `blockedMarketplaces` bans specific ones, and `disableSideloadFlags` switches off `--plugin-dir`.

### Trusting a plugin

A plugin's hooks, monitors and MCP servers run as ordinary programs with your permissions, outside any sandbox, and the hooks start firing as soon as the plugin loads. Before installing one you did not write, read three places: `hooks/hooks.json`, `.mcp.json` and `bin/`. Updates can change files you reviewed; for a plugin that matters, pin the marketplace entry to a commit `sha`.

## Common mistakes

- **Component folders inside `.claude-plugin/`.** That folder is for the manifest. Skills, agents and hooks go at the plugin root.
- **Absolute or project-relative paths in hooks and servers.** They work on your machine only. Use `${CLAUDE_PLUGIN_ROOT}`.
- **Forgetting the namespace.** The skill is `/standup:yesterday`, not `/yesterday`, and permission rules need the long MCP tool name.
- **Pinning `version` and never changing it.** Users keep the cached copy and your fix never arrives.
- **Treating "validation passed" as "it installs".** Install from the marketplace once before you share it.
- **Installing a plugin without reading its hooks.** A plugin is code that runs on your machine.

## Self-check

```quiz
[
  {
    "q": "A plugin named `ship-kit` has a skill in `skills/release-notes/`. How do you run it?",
    "options": ["`/release-notes`", "`/ship-kit:release-notes`", "`/skills:release-notes`", "`/plugin release-notes`"],
    "answer": 1,
    "why": "Plugin components are namespaced with the plugin name, so the command is the plugin name, a colon, then the skill name."
  },
  {
    "q": "A plugin hook must run `scripts/check.sh`, which is shipped inside the plugin. Which path is correct in `hooks/hooks.json`?",
    "options": ["`./scripts/check.sh`", "`${CLAUDE_PROJECT_DIR}/scripts/check.sh`", "`${CLAUDE_PLUGIN_ROOT}/scripts/check.sh`", "`~/.claude/plugins/scripts/check.sh`"],
    "answer": 2,
    "why": "`${CLAUDE_PLUGIN_ROOT}` is the plugin's own folder wherever it was installed. The project directory is the user's project, not the plugin."
  },
  {
    "q": "You fix a bug in a plugin hosted on GitHub. `plugin.json` still says `\"version\": \"1.0.0\"`. What do users get when they update?",
    "options": ["The fix, because the commit changed", "Nothing new, because the version did not change", "An error about a version conflict", "The fix, but only after reinstalling the marketplace"],
    "answer": 1,
    "why": "An explicit version in the manifest takes precedence over the commit. Users stay on the cached 1.0.0 copy until the version changes."
  },
  {
    "q": "`claude plugin validate ./my-marketplace` prints `Validation passed`, but `claude plugin install` fails. Which cause is consistent with both?",
    "options": ["`marketplace.json` is not valid JSON", "The marketplace has no `name`", "An entry's relative `source` points at a folder that does not exist", "A plugin entry has no `name`"],
    "answer": 2,
    "why": "The validator does not check that a relative source path exists. That failure only appears at install time."
  },
  {
    "q": "Where do you run `claude --plugin-dir` to test the plugin `standup` that lives at `team-tools/plugins/standup`?",
    "options": ["`--plugin-dir team-tools`", "`--plugin-dir team-tools/.claude-plugin`", "`--plugin-dir team-tools/plugins/standup`", "`--plugin-dir team-tools/plugins/standup/skills`"],
    "answer": 2,
    "why": "The flag takes a plugin's root folder. Pointing it at a marketplace root does not read the marketplace catalog."
  },
  {
    "q": "A plugin agent's frontmatter sets `permissionMode: bypassPermissions`. What happens when the plugin loads?",
    "options": ["The agent runs with that mode", "The plugin fails to load", "The field is ignored", "You are asked to approve the mode"],
    "answer": 2,
    "why": "Plugin agents ignore `permissionMode`, `hooks`, `mcpServers` and `initialPrompt`, so a plugin cannot grant its own agent wider permissions."
  }
]
```

## What was verified

- Checked on 2026-12-06 against the plugin pages under `code.claude.com/docs/en/plugins/`: `overview`, `create`, `components`, `manifest-reference`, `create-marketplace`, `marketplace-reference`, `cli-reference`, `loading`, `install`, `org` and `security`. Older single-page plugin references are no longer in the documentation index.
- Run locally with Claude Code 2.1.332: the `standup` plugin and `team-tools` marketplace from the worked example were created and `claude plugin validate` was run on both. Each ended with `✔ Validation passed`, and the plugin run printed the `Provides:` line shown. A marketplace entry whose `source` pointed at a missing folder also passed validation, as the documentation says. `claude plugin --help` and the help for `install`, `validate`, `uninstall` and `marketplace` confirmed the subcommands, scopes and flags.
- Not run: `claude --plugin-dir`, `claude plugin marketplace add` and `claude plugin install` were not executed, because they start a session or change configuration. The in-session names, `/plugin` tabs, `/reload-plugins`, cache behaviour, conflict order and team settings are described from the documentation, not observed.
