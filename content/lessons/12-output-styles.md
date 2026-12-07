---
title: Output styles and the status line
module: Extend
order: 12
summary: Change how Claude responds for a whole session with an output style, and show live session data in a status line you script yourself.
time: 30 min
level: Intermediate
docs: https://code.claude.com/docs/en/output-styles, https://code.claude.com/docs/en/statusline, https://code.claude.com/docs/en/cli-reference
---

## The mental picture

Both features shape what you see, from opposite ends.

```text
                 +----------------------------------------------+
 output style -->| system prompt: "how to respond, what role"   |  goes TO the model
                 +----------------------------------------------+
                                     |
                                  Claude
                                     |
                 +----------------------------------------------+
                 | responses in your terminal                   |
                 +----------------------------------------------+
 status line  -->| [Opus] my-app | ctx ####------ 42% | $0.12   |  never reaches the model
                 +----------------------------------------------+
```

An output style is a dress code for the model: it changes the instructions Claude works under. The status line is a dashboard gauge: a script on your machine that Claude never sees and that costs no tokens.

## What it is

### Output styles

An **output style** is a set of instructions that sets Claude's role, tone and response format for every response in a session. Claude Code sends the active style's instructions with every request.

| Built-in style | What changes |
|----------------|--------------|
| Default | No style selected. The standard software engineering instructions. |
| Proactive | Starts work immediately and makes reasonable assumptions instead of asking about routine decisions. Does not change your permission mode. |
| Concise | Leads with the result; no preamble, narration or recap. Engineering work is as thorough as Default. |
| Explanatory | Adds short `Insight` blocks explaining the choices behind the code. |
| Learning | Adds `Insight` blocks and leaves small pieces for you to write, marked `TODO(human)`. |

Each of the four keeps the default instructions and adds its own.

**Switching.** Three routes. The command and the menu save your choice to `.claude/settings.local.json` in the project:

| Route | How |
|-------|-----|
| Command | `/output-style <style>`, or `/output-style` alone to list styles. Requires v2.1.269 or later. |
| Menu | `/config`, then **Output style** |
| Settings file | `"outputStyle": "Explanatory"` |

A new style applies from your next message.

**Custom styles.** A custom style is a Markdown file with optional frontmatter. The file name becomes the style name unless you set `name`.

| Level | Folder |
|-------|--------|
| User | `~/.claude/output-styles/` |
| Project | `.claude/output-styles/` |
| Managed policy | `.claude/output-styles/` inside the managed settings directory |

| Frontmatter field | Purpose | Default |
|-------------------|---------|---------|
| `name` | Name shown in the picker | File name |
| `description` | Shown in the picker | none |
| `keep-coding-instructions` | `true` keeps Claude Code's built-in software engineering instructions alongside your style | `false` |
| `force-for-plugin` | Plugin styles only: apply automatically whenever the plugin is enabled | `false` |

Plugins can ship styles in an `output-styles/` folder.

### The status line

The **status line** is a row at the bottom of Claude Code that shows whatever a shell command prints. Claude Code runs your command, passes JSON session data on stdin, and displays stdout. It runs locally and uses no API tokens.

Configure it with the `statusLine` key in user or project settings:

```json
{
  "statusLine": {
    "type": "command",
    "command": "python3 ~/.claude/statusline.py",
    "padding": 1,
    "refreshInterval": 5
  }
}
```

`padding` and `refreshInterval` (seconds, minimum 1) are optional. Or run `/statusline` with a description of what you want, and Claude Code writes a script and the setting for you.

The most useful input fields:

| Field | Meaning |
|-------|---------|
| `model.id`, `model.display_name` | Current model |
| `workspace.current_dir`, `workspace.project_dir` | Current directory, and where Claude Code was launched |
| `context_window.used_percentage` | Context used. May be `null` early in a session. |
| `context_window.context_window_size` | Maximum context size in tokens |
| `cost.total_cost_usd` | Estimated session cost, computed client-side |
| `cost.total_duration_ms`, `cost.total_lines_added`, `cost.total_lines_removed` | Session time and lines changed |
| `output_style.name` | Active output style |
| `effort.level`, `thinking.enabled` | Effort level and extended thinking |
| `rate_limits.five_hour.used_percentage`, `rate_limits.seven_day.used_percentage` | Plan usage. Subscribers only, after the first response. |
| `session_id`, `session_name`, `transcript_path`, `version` | Session identity |
| `agent.name`, `worktree.name`, `vim.mode`, `pr.number` | Present only when relevant |

## When to use it

| You want | Use | Why |
|----------|-----|-----|
| Every response shorter, or in a set format | Output style | Applies to the whole session, one command to switch |
| Claude in a non-coding role (editor, analyst) | Custom output style without `keep-coding-instructions` | Drops the software engineering instructions |
| Claude to know project commands and conventions | `CLAUDE.md` ([lesson 5](05-claude-md-memory.html)) | Stays loaded whichever style you pick |
| A procedure for one kind of task | A [skill](09-commands-skills.html) | Loads only when relevant |
| Something guaranteed to happen every time | A [hook](13-hooks.html) | A style is an instruction, not enforcement |
| One extra rule for a single launch or script | `--append-system-prompt` | Adds to the prompt without removing anything |
| To see context, cost or branch at a glance | Status line | Free, always visible |
| To tell Claude something | Not the status line | Claude never sees it |

## Worked example

You will create a `Handoff` style and a Python status line that shows which style is active.

1. In any project folder, create the styles directory.

```bash
mkdir -p .claude/output-styles
```

2. Create `.claude/output-styles/handoff.md`:

```markdown
---
name: Handoff
description: Short answers that end with a Done / Not done / Next block
keep-coding-instructions: true
---

Lead with the result in one sentence. No preamble and no recap of what was asked.

End every response that changed files or ran commands with exactly this block:

Done: what now works, with file paths.
Not done: anything skipped, failing or unverified. Write "nothing" if so.
Next: the single most useful next step.

Keep full detail for errors, failing test output and anything destructive.
```

3. Start `claude` in that folder. Style files are read at startup, so a style created during a running session needs a restart. Then switch:

```text
/output-style handoff
```

Run `/output-style` with no argument to confirm `Handoff` is marked as current.

4. Give Claude a small task, such as "add a .gitignore for Python". Look for a one-sentence result followed by the three-line `Done / Not done / Next` block.

5. Check where the choice was saved.

```bash
cat .claude/settings.local.json
```

Expected: an `"outputStyle": "Handoff"` entry.

6. Now the status line. Create `~/.claude/statusline.py`. If you already saved a script under that name in [Context and cost](08-context-cost.html), this one replaces it:

```python
#!/usr/bin/env python3
"""Claude Code status line: model, folder, context use, cost, output style."""
import json
import os
import sys

try:
    data = json.load(sys.stdin)
except ValueError:
    data = {}

model = (data.get("model") or {}).get("display_name") or "?"
folder = os.path.basename((data.get("workspace") or {}).get("current_dir") or "") or "?"
used = (data.get("context_window") or {}).get("used_percentage") or 0
cost = (data.get("cost") or {}).get("total_cost_usd") or 0
style = (data.get("output_style") or {}).get("name") or "default"

bar = "#" * round(used / 10) + "-" * (10 - round(used / 10))
print(f"[{model}] {folder} | ctx {bar} {used:.0f}% | ${cost:.2f} | style: {style}")
```

Every lookup uses `or` with a fallback because fields can be missing or `null`.

7. Test it with mock input before wiring it up.

```bash
echo '{"model":{"display_name":"Opus"},"workspace":{"current_dir":"/home/user/project"},"context_window":{"used_percentage":42.5},"cost":{"total_cost_usd":0.1234},"output_style":{"name":"Handoff"}}' | python3 ~/.claude/statusline.py
```

Expected output:

```text
[Opus] project | ctx ####------ 42% | $0.12 | style: Handoff
```

8. Test the empty case, which is what the script receives before the first response.

```bash
echo '{"context_window":{"used_percentage":null}}' | python3 ~/.claude/statusline.py
```

Expected: `[?] ? | ctx ---------- 0% | $0.00 | style: default`, with no traceback.

9. Add the setting to `~/.claude/settings.json`, merging it with what is already there:

```json
{
  "statusLine": {
    "type": "command",
    "command": "python3 ~/.claude/statusline.py"
  }
}
```

Claude Code reloads settings on save. The line appears at the bottom, and `style: Handoff` changes when you switch styles.

10. To undo, run `/statusline delete` and `/output-style default`.

## Going deeper

### What a custom style removes

On the full system prompt, a custom style leaves out Claude Code's built-in software engineering section (how to scope changes, write comments, verify work) unless `keep-coding-instructions` is `true`. Forgetting the flag on a "just be terse" style can quietly make Claude a worse engineer. The docs note that the shorter system prompt does not contain that section at all, so the field has no effect there; set `CLAUDE_CODE_SIMPLE_SYSTEM_PROMPT` to `0` to select the full prompt if you rely on it.

### `outputStyle` is case-sensitive, the command is not

In a settings file, write built-in names exactly: `Proactive`, `Concise`, `Explanatory`, `Learning`. A value that does not match, such as `explanatory`, gives you Default with no warning. `/output-style` ignores case.

### Precedence and nesting

`outputStyle` in `~/.claude/settings.json` is your default everywhere, but a project's settings files take precedence, and the command and menus write to `.claude/settings.local.json`. Project styles load from every `.claude/output-styles/` between the working directory and the repository root; the closest one wins on a name clash. A plugin style with `force-for-plugin: true` overrides your `outputStyle` setting.

### Styles and subagents

A style applies to the main conversation and to a fork. Other subagents run their own system prompt, so your style does not change how they write. If you want terse reports from a [subagent](10-subagents.html), say so in its own prompt.

### Style versus `--append-system-prompt` versus `--system-prompt`

| Mechanism | Effect on the system prompt | Lifetime |
|-----------|----------------------------|----------|
| Output style | Adds style instructions to what Claude is told; a custom style may drop the coding section | Saved in settings, switchable mid-session |
| `--append-system-prompt` (and `-file`) | Appends your text, removes nothing | That launch |
| `--system-prompt` (and `-file`) | Replaces the entire prompt | That launch |
| `CLAUDE.md` | None; it is loaded as project context alongside the conversation | Every session in the project |

### Cost

Style instructions add input tokens on every request, mostly absorbed by prompt caching after the first. Explanatory and Learning produce longer responses by design; Concise produces shorter ones. Switching styles mid-session does not throw away the prompt cache: Claude Code delivers the new style's instructions as a message in the conversation, so the next request still reads the system prompt and earlier turns from the cache.

### When the status line runs

Once at session start, then after each new assistant message, when `/compact` finishes, when the permission mode changes and when vim mode toggles, plus on your `refreshInterval` timer if set. Updates are debounced at 300 ms. If a new update arrives while your script is still running, the in-flight run is cancelled, so a slow script may never display. Cache anything expensive such as `git status`.

### Status line failure modes

- Output is shown only if the script exits 0 and prints something. A non-zero exit or empty output blanks the line.
- It stays blank until you accept the workspace trust dialog, because it runs a shell command.
- With `disableAllHooks` set, or `allowManagedHooksOnly` in managed settings, your status line is disabled.
- `stty size` and similar calls fail because the script has no terminal. Read the `COLUMNS` and `LINES` environment variables instead, and keep each line at least four columns narrower than the terminal.
- `used_percentage` is measured against your auto-compact window in a local session, not the model's full window. For the full window, compute `total_input_tokens * 100 / context_window_size`. The docs say this changed in v2.1.336; before that it was a percentage of `context_window_size`.
- `claude --debug` logs the script's stderr on every run.

### More than one line

Each line your script prints becomes a row. ANSI colour codes work, and OSC 8 escape sequences make clickable links in terminals that support them. Multi-line output with escape codes is the most likely to glitch; fall back to plain text if it does.

## Common mistakes

| Mistake | What happens | Fix |
|---------|--------------|-----|
| `"outputStyle": "concise"` in settings | Silently falls back to Default | Use `Concise`, or run `/output-style concise` |
| Custom tone style without `keep-coding-instructions` | Coding guidance is dropped | Add `keep-coding-instructions: true` |
| Editing a style file mid-session and expecting a change | Nothing changes | Restart Claude Code |
| Putting project facts in a style | They vanish when you switch styles | Put facts in `CLAUDE.md` |
| Using a style for a must-always rule | Claude usually complies, not always | Use a hook |
| Status script crashes on `null` | Blank status line | Fallbacks for every field |
| Status script that takes seconds | Line is stale or never shows | Cache slow calls |
| Writing status output to stderr | Nothing displays | Print to stdout |

## Self-check

```quiz
[
  {"q": "You write a custom output style that only says \"Answer in three sentences or fewer\" and leave out `keep-coding-instructions`. What else changes, on the full system prompt?", "options": ["Nothing else", "Claude Code's built-in software engineering instructions are left out", "Your `CLAUDE.md` is no longer loaded", "Permission prompts are disabled"], "answer": 1, "why": "Custom styles drop the built-in software engineering section unless `keep-coding-instructions: true` is set. `CLAUDE.md` still loads whichever style is active."},
  {"q": "Your team wants Claude to always know that the project uses `make test`. Where does that belong?", "options": ["A custom output style", "The status line script", "`CLAUDE.md`", "`--append-system-prompt` on each launch"], "answer": 2, "why": "A project fact belongs in `CLAUDE.md`, which stays loaded regardless of style. Styles are about how Claude responds, and the status line never reaches the model."},
  {"q": "A status line script works when you test it by hand but the line is blank at the start of every session, then appears later. What is the most likely cause?", "options": ["The script needs `refreshInterval`", "Fields such as `context_window.used_percentage` are `null` before the first response and the script crashes on them", "Status lines only run after `/compact`", "The model does not support status lines"], "answer": 1, "why": "Early in a session some fields are `null` or missing. A script that exits non-zero shows nothing, so every field needs a fallback."},
  {"q": "You are using the Concise style and delegate a review to a custom subagent. Its report is long and chatty. Why?", "options": ["Subagents ignore all instructions", "Output styles apply to the main conversation and forks; other subagents run their own system prompt", "Concise only works with Haiku", "The subagent's report is expanded by the main conversation"], "answer": 1, "why": "A non-fork subagent has its own system prompt, so the session's output style does not reach it. Put the format you want in the subagent's own prompt."},
  {"q": "How much does the status line cost in API tokens?", "options": ["A few tokens per refresh", "It depends on the model", "Nothing; it runs locally and the model never sees it", "The same as one short message per update"], "answer": 2, "why": "The status line is a local script fed JSON by Claude Code. Its output is displayed to you only and is not sent to the model."}
]
```

## What was verified

- Checked against the official docs on 2026-12-06: `output-styles`, `statusline`, `prompt-caching` (changing output style), `commands` (the `/output-style`, `/config` and `/statusline` rows) and `cli-reference` (system prompt flags).
- Run locally with Claude Code 2.1.332: `claude --version` and `claude --help`, which lists `--append-system-prompt` and `--system-prompt`.
- Tested: `statusline.py` was run with the mock JSON from steps 7 and 8 and with empty input. It printed exactly the outputs shown and exited 0 each time. It was run from a scratch folder, not installed into `~/.claude`.
- **Not run:** steps 3 to 5, 9 and 10. No interactive session was started, so switching styles, the saved `outputStyle` value, the live status line and `/statusline delete` were not observed. No user settings file was read or changed.
- Noted from the docs but not testable on the installed version: the `used_percentage` change is documented for v2.1.336, which is newer than the 2.1.332 used here.
