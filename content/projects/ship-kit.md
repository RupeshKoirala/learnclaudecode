---
title: Ship Kit
order: 6
summary: Capstone. Package a skill, a subagent, a hook and an MCP server into one plugin, validate it, test it with --plugin-dir, then install it from a local marketplace you wrote.
time: 90 min
level: Advanced
lessons: 09-commands-skills, 10-subagents, 13-hooks, 14-mcp, 15-plugins
---

## What you will build

By now you have written skills, subagents, hooks and an MCP server as loose files inside one project. A plugin is how those files travel: one folder, one name, installable by a teammate with one command.

The starter gives you four working pieces for a small release workflow:

| Piece | File | What it does |
| --- | --- | --- |
| Skill | `pieces/skill/SKILL.md` | Drafts release notes from change fragments |
| Subagent | `pieces/agent/release-checker.md` | Read-only check that a repository is ready to release |
| Hook | `pieces/hook/no_direct_tag.py` | `PreToolUse` script that denies `git tag` commands that create a tag |
| MCP server | `pieces/server/changes_server.py` | Complete stdio server with one tool, `list_changes` |

You write no new behaviour. Your job is the packaging, which is where plugins usually go wrong: the layout, the manifest, paths that still work after the plugin is copied somewhere else, and the marketplace catalog. You build this tree:

```text
dist/                                  the marketplace
  .claude-plugin/marketplace.json
  plugins/ship-kit/                    the plugin
    .claude-plugin/plugin.json
    skills/release-notes/SKILL.md
    agents/release-checker.md
    hooks/hooks.json
    scripts/no_direct_tag.py
    servers/changes_server.py
    .mcp.json
```

`checklist.py` inspects that tree. It also runs your packaged hook and starts your packaged server from the paths in your own config files, so a wrong path fails here and not on a teammate's machine.

You need Python 3.8 or later and Claude Code. Read [Plugins](../lessons/15-plugins.html) first. If hooks or MCP are new to you, do [Guardrails](guardrails.html) and [MCP Bookshelf](mcp-bookshelf.html) before this one.

## Setup

Get the starter:

```bash
git clone https://github.com/RupeshKoirala/learnclaudecode.git
```

```bash
cd learnclaudecode/projects/ship-kit
```

Confirm the pieces work before you package them. On Windows, use `python` or `py` if `python3` is not found.

```bash
python3 -m unittest
```

```text
Ran 7 tests in 0.226s

OK
```

Then run the checklist, which fails because `dist/` does not exist yet:

```bash
python3 checklist.py
```

```text
FAIL  marketplace.json lists ship-kit with a relative source
```

Read the four pieces. They are short, and you cannot package what you have not read.

## Missions

### 1. Lay out the plugin

**Goal:** a plugin folder with a manifest and every piece in its standard place.

1. Create the folders:

```bash
mkdir -p dist/plugins/ship-kit/.claude-plugin dist/plugins/ship-kit/skills/release-notes dist/plugins/ship-kit/agents dist/plugins/ship-kit/hooks dist/plugins/ship-kit/scripts dist/plugins/ship-kit/servers
```

2. Write `dist/plugins/ship-kit/.claude-plugin/plugin.json`:

```json
{
  "name": "ship-kit",
  "version": "0.1.0",
  "description": "Release helpers: notes skill, readiness agent, tag guard and a changes server",
  "author": { "name": "Your Name" }
}
```

3. Copy the skill to `skills/release-notes/SKILL.md` and the agent to `agents/release-checker.md`, both inside `dist/plugins/ship-kit/`.
4. Copy the hook script to `scripts/no_direct_tag.py` and the server to `servers/changes_server.py`.

Only `name` is required in the manifest. The skill folder name becomes the command, so this skill will be `/ship-kit:release-notes`, and the agent will be `ship-kit:release-checker`.

**Checkpoint:**

```bash
claude plugin validate dist/plugins/ship-kit
```

The output lists the skill and the agent under `Provides:` and ends with `✔ Validation passed`. The validator also prints "plugin directory checks" about a missing README, licence and icon. Those describe what the public plugin directory would refuse; the same output says they do not change the result.

> **Warning:** Component folders go at the plugin root. A `skills/` or `hooks/` folder inside `.claude-plugin/` is not found.

### 2. Wire the hook

**Goal:** a `hooks/hooks.json` that finds its script wherever the plugin is installed.

1. Create `dist/plugins/ship-kit/hooks/hooks.json`. It has the same shape as the `hooks` object in a settings file, wrapped in a top-level `hooks` key:

```json
{
  "description": "Refuse direct git tag commands",
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "command": "python3",
            "args": ["${CLAUDE_PLUGIN_ROOT}/scripts/no_direct_tag.py"]
          }
        ]
      }
    ]
  }
}
```

2. Note what is not there: no path that starts at your home folder and no `${CLAUDE_PROJECT_DIR}`. The script lives in the plugin, and `${CLAUDE_PLUGIN_ROOT}` is the plugin's folder at run time. For a plugin installed from a hosted marketplace that folder is a cache directory whose path changes with every version.
3. Test the packaged script by hand, as the hook would run it:

```bash
echo '{"tool_name":"Bash","tool_input":{"command":"git tag v1.0.0"}}' | python3 dist/plugins/ship-kit/scripts/no_direct_tag.py
```

**Checkpoint:** the command prints a JSON object whose `permissionDecision` is `deny`, and `claude plugin validate dist/plugins/ship-kit` now lists `hooks: PreToolUse Bash command python3 ...` under `Provides:`.

> **Note:** With `args`, the command runs without a shell and each element is one argument. If you use the shell form instead, a single `command` string, wrap the path in double quotes so a plugin folder with a space in its path stays one word.

### 3. Wire the MCP server

**Goal:** a `.mcp.json` at the plugin root that starts the packaged server.

1. Create `dist/plugins/ship-kit/.mcp.json`:

```json
{
  "mcpServers": {
    "changes": {
      "command": "python3",
      "args": ["${CLAUDE_PLUGIN_ROOT}/servers/changes_server.py"]
    }
  }
}
```

2. Work out the names this produces. The server appears in `/mcp` as `plugin:ship-kit:changes`. Its tool is `mcp__plugin_ship-kit_changes__list_changes`, and that long form is what a permission rule or a hook matcher has to use.
3. The server reads the `CLAUDE_PROJECT_DIR` environment variable to find the `changes/` folder. Claude Code sets that variable for every stdio server it starts, so the same packaged server works in any project.

**Checkpoint:**

```bash
python3 checklist.py
```

The marketplace line says `FAIL`, which is expected until mission 5, and the five plugin lines say `PASS`. The last two matter most: the checklist ran your hook and started your server using the paths in your own `hooks.json` and `.mcp.json`. Then run the validator again:

```bash
claude plugin validate dist/plugins/ship-kit
```

`Provides:` now lists four kinds of component: hooks, mcpServers, skills and agents.

### 4. Test with --plugin-dir

**Goal:** see all four components work in a session, without installing anything.

1. Start Claude Code in the demo project and point it at your plugin folder:

```bash
cd demo-project
```

```bash
claude --plugin-dir ../dist/plugins/ship-kit
```

2. Run `/plugin` and open the Installed tab. The plugin is listed as `ship-kit@inline`. Check the Errors tab: it should be empty.
3. Run `/mcp`. `plugin:ship-kit:changes` should be connected.
4. Run `/hooks` and find your `PreToolUse` handler. Its source is the plugin.
5. Run the skill:

```text
/ship-kit:release-notes
```

Approve the `list_changes` tool call when asked. The draft should start with a warning about the removed `/v1/reports` endpoint and group four changes under Breaking, Added, Fixed and Internal.

6. Ask: "Use the release-checker agent to check this project." It should report four points and end with `READY`.
7. Ask Claude to run `git tag v0.4.0`. The hook denies it and Claude tells you why.
8. Change one word in the packaged `SKILL.md` in another terminal, then run `/reload-plugins` and run the skill again. Your change is picked up without restarting.

**Checkpoint:** the skill, the agent, the server and the hook each did their job in one session, and the Errors tab stayed empty.

> **Warning:** `--plugin-dir` takes a plugin folder, or a folder that holds several plugins. If you pass `../dist`, the marketplace root, nothing is read from `marketplace.json`.

### 5. Write the marketplace

**Goal:** a catalog that lets Claude Code install the plugin by name.

1. Create `dist/.claude-plugin/marketplace.json`:

```json
{
  "name": "ship-kit-local",
  "description": "Local marketplace for trying the ship-kit plugin",
  "owner": { "name": "Your Name" },
  "plugins": [
    {
      "name": "ship-kit",
      "source": "./plugins/ship-kit",
      "description": "Release helpers: notes skill, readiness agent, tag guard and a changes server"
    }
  ]
}
```

2. The `source` is relative to the marketplace root, the folder that contains `.claude-plugin/`. It must start with `./` and may not contain `..`.
3. Do not add a `version` to the entry. The manifest already has one, and the manifest wins when both are set.
4. Pick your own marketplace name. Names that look official, such as `claude-plugins-official` or `official-claude-plugins`, and the names Claude Code uses internally, such as `inline`, are refused.
5. Go back to the project folder and validate the marketplace, then run the checklist:

```bash
cd ..
```

```bash
claude plugin validate dist
```

```bash
python3 checklist.py
```

**Checkpoint:** the validator ends with `✔ Validation passed` and the checklist prints six `PASS` lines and `All checks passed.`

> **Note:** The validator does not check that a relative `source` exists. A typo in the path passes validation and fails at install time with `Source path does not exist`. The checklist does check it.

### 6. Install from the marketplace

**Goal:** go through the route a teammate would take.

1. Add your marketplace. This writes to your user settings.

```bash
claude plugin marketplace add ./dist
```

The command prints a line starting `✔ Added marketplace: ship-kit-local`.

2. Install the plugin into this project only, so it does not follow you into other work:

```bash
claude plugin install ship-kit@ship-kit-local --scope local
```

3. Start a plain session in the demo project, without `--plugin-dir`, and repeat steps 2 to 7 of mission 4. The plugin is now listed as `ship-kit@ship-kit-local`.
4. Change the hook's refusal message in `dist/plugins/ship-kit/scripts/no_direct_tag.py`, start a new session and ask for a tag again. The new message appears with no reinstall and no version change. A plugin with a relative `source` in a marketplace you added from a local path is loaded in place, straight from your folder.

5. Clean up when you are done:

```bash
claude plugin uninstall ship-kit@ship-kit-local --scope local
```

```bash
claude plugin marketplace remove ship-kit-local
```

**Checkpoint:** the installed plugin behaved the same as the `--plugin-dir` one, and after cleanup `claude plugin list` no longer shows it.

> **Warning:** In-place loading is a convenience of local marketplaces only. Once the marketplace is a Git repository, Claude Code copies the plugin into a cache folder named after its version, and users get your changes only when `version` in `plugin.json` changes and they update. A forgotten version bump is a common reason a fix does not arrive.

## Stretch goals

- Add a `userConfig` option to the manifest, for example the name of the changes folder, and read it in the server through its `CLAUDE_PLUGIN_OPTION_` environment variable.
- Add a second hook that matches the plugin's own MCP tool by its full name and logs each call under `${CLAUDE_PLUGIN_DATA}`.
- Push `dist/` to a Git repository and write the `extraKnownMarketplaces` and `enabledPlugins` entries a team would commit in `.claude/settings.json`.
- Run `claude plugin validate --strict dist/plugins/ship-kit` in a CI job and make the build fail on warnings.
- Add a README and a licence to the plugin and get `claude plugin validate --profile directory` to pass.

## What was verified

- Checked on 2026-12-06 against the plugin documentation under `code.claude.com/docs/en/plugins/`: `create`, `components`, `manifest-reference`, `create-marketplace`, `marketplace-reference`, `cli-reference`, `loading` and `install`. Layout, `${CLAUDE_PLUGIN_ROOT}`, component naming, `--plugin-dir` behaviour, relative `source` rules, reserved names and version precedence come from those pages.
- Run locally: the seven piece tests pass in the starter and `checklist.py` fails with exit code 1 until `dist/` exists. With a reference build kept outside the repository, `checklist.py` prints six `PASS` lines and exits 0. `claude plugin validate` from Claude Code 2.1.332 was run on that reference plugin folder and marketplace folder: both ended with `✔ Validation passed`, the plugin run listed hooks, mcpServers, skills and agents under `Provides:`, and it printed the README, licence and icon notes described in mission 1. A deliberately broken copy without a `name` failed validation.
- Not run: missions 4 and 6. No interactive session was started, and `claude plugin marketplace add`, `install` and `uninstall` were not executed because they change user configuration. Their output lines and the in-session behaviour are described from the documentation. The packaged hook and server were exercised by piping JSON into them.
