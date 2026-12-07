---
title: Commands and skills
module: Extend
order: 9
summary: Use the built-in commands that matter, then package your own procedures as skills that you or Claude can invoke.
time: 40 min
level: Intermediate
docs: https://code.claude.com/docs/en/skills, https://code.claude.com/docs/en/commands
---

## The mental picture

A skill is a recipe card in a box. Claude always sees the labels on the cards. It only pulls a card out and reads it when the label matches the job, or when you hand it the card by typing `/name`.

```text
Always in context          Loaded when invoked            Loaded only if needed
+----------------------+   +-------------------------+    +----------------------+
| skill listing        |   | SKILL.md body           |    | supporting files     |
| name + description   |-->| instructions, with any  |--->| reference.md (read)  |
| (a few lines each)   |   | !`command` output baked |    | scripts/ (executed,  |
+----------------------+   | in before Claude sees it|    |  never loaded)       |
                           +-------------------------+    +----------------------+
```

This three-step loading is called progressive disclosure. It is why a long skill costs almost nothing until it is used, unlike `CLAUDE.md`, which is loaded every session.

## What it is

A **command** is anything you run by typing `/` at the start of a message. There are four sources:

| Kind | Where it comes from | Example |
|------|--------------------|---------|
| Built-in command | Fixed logic inside the CLI | `/compact`, `/model` |
| Bundled skill | A prompt shipped with Claude Code | `/code-review`, `/debug`, `/doctor`, `/batch`, `/loop`, `/simplify` |
| Your skill | A `SKILL.md` you wrote | `/test-gaps` |
| MCP prompt | A connected MCP server | covered in [MCP](14-mcp.html) |

**Custom commands and skills are one system now.** The docs state that custom commands have been merged into skills. A file at `.claude/commands/deploy.md` still works and still creates `/deploy`, and Claude can invoke it on its own just like a skill. The skill form, `.claude/skills/deploy/SKILL.md`, is preferred for new work because a folder can hold supporting files. A command file accepts the same frontmatter except `name` and `paths`. If a skill and a command file share a name, the skill wins.

### Built-in commands worth knowing

| When | Commands |
|------|----------|
| Setting up | `/init`, `/memory`, `/permissions`, `/mcp`, `/hooks`, `/config`, `/statusline` |
| During a task | `/plan`, `/model`, `/effort`, `/context`, `/compact`, `/btw`, `/tasks` |
| Before shipping | `/diff`, `/code-review` (alias `/review`), `/security-review` |
| Between tasks | `/clear`, `/resume`, `/rewind` |
| Something is wrong | `/doctor`, `/debug`, `/usage` |
| Managing skills | `/skills`, `/reload-skills`, `/skill-doctor` |

Type `/` to see what your install offers. Availability depends on platform and plan.

### SKILL.md anatomy

A skill is a folder with a `SKILL.md`: YAML frontmatter between `---` lines, then Markdown instructions. The opening `---` must be the first line of the file. Every field is optional; `description` is the one you should always write.

| Field | What it does |
|-------|--------------|
| `name` | Command name. Defaults to the folder name. |
| `description` | What the skill does and when to use it. Claude matches requests against this. |
| `when_to_use` | Extra trigger phrases, appended to the description in the listing. |
| `argument-hint` | Autocomplete hint such as `[issue-number]`. |
| `arguments` | Names for positional arguments, so `$issue` works in the body. |
| `disable-model-invocation` | `true` means only you can run it. |
| `user-invocable` | `false` hides it from the `/` menu; only Claude can load it. |
| `allowed-tools` | Tools pre-approved while the skill is active. |
| `disallowed-tools` | Tools removed while the skill is active. |
| `model`, `effort` | Model and effort level for the turn when you run it with `/name`. |
| `context` | `fork` runs the skill in a subagent. |
| `agent` | Subagent type for `context: fork`. Defaults to `general-purpose`. |
| `background` | With `context: fork`: `false` waits for the result. Default `true`. |
| `hooks` | Hooks scoped to this skill (see [Hooks](13-hooks.html)). |
| `paths` | Glob patterns for the files that activate the skill. |
| `shell` | `bash` or `powershell` for injected commands. |
| `metadata`, `license`, `compatibility` | Accepted, not acted on by Claude Code. |

Field names are matched exactly. A misspelled field is ignored without an error.

### Arguments and substitutions

| Placeholder | Expands to |
|-------------|-----------|
| `$ARGUMENTS` | Everything typed after the command |
| `$ARGUMENTS[0]`, `$0`, `$1` | One argument by zero-based position (quote multi-word values) |
| `$name` | A named argument declared in `arguments` |
| `${CLAUDE_SKILL_DIR}` | The folder that holds this `SKILL.md` |
| `${CLAUDE_PROJECT_DIR}` | The project root |
| `${CLAUDE_SESSION_ID}`, `${CLAUDE_EFFORT}` | Current session ID and effort level |

If you pass arguments and the body has no placeholder, Claude Code appends `ARGUMENTS: <your input>` to the end.

### Dynamic context injection

A line containing `` !`command` `` runs the shell command *before* Claude sees the skill, and the output replaces the placeholder. For several commands, use a fenced code block whose opening fence is three backticks followed directly by `!`. Claude receives data, not the command.

### Scopes

| Scope | Path | Loads in |
|-------|------|----------|
| Enterprise | `.claude/skills/<name>/SKILL.md` in the managed settings directory | Every user the organization deploys to |
| Personal | `~/.claude/skills/<name>/SKILL.md` | All your projects on this machine |
| Project | `.claude/skills/<name>/SKILL.md` | This repository (commit it to share) |
| Plugin | `<plugin>/skills/<name>/SKILL.md` | Wherever the plugin is enabled, as `/plugin-name:skill-name` |

## When to use it

| Situation | Use a skill? | Why |
|-----------|--------------|-----|
| You paste the same checklist into chat every week | Yes | That is the definition of a skill |
| A `CLAUDE.md` section has become a procedure | Yes | It stops costing tokens in every session |
| A fact Claude needs in every session ("we use pnpm") | No, `CLAUDE.md` | Skills load on demand; facts should always be there |
| Something that must happen every time, no exceptions | No, a hook | A skill is an instruction Claude follows, not enforcement |
| A deploy or anything with side effects | Yes, with `disable-model-invocation: true` | You decide the timing, not Claude |
| Verbose research whose details you do not need | Skill with `context: fork`, or a [subagent](10-subagents.html) | Keeps the noise out of your context |

## Worked example

You will build `/test-gaps`: a project skill with a helper script that lists Python functions no test mentions, then asks Claude to rank what to test first.

1. Make a demo project.

```bash
mkdir -p skill-demo/tests skill-demo/.claude/skills/test-gaps/scripts
```

```bash
cd skill-demo
```

2. Create `calc.py`:

```python
def add(a, b):
    return a + b


def divide(a, b):
    return a / b
```

3. Create `tests/test_calc.py`. It tests only `add`:

```python
import unittest

from calc import add


class CalcTests(unittest.TestCase):
    def test_add(self):
        self.assertEqual(add(2, 3), 5)
```

4. Create the helper at `.claude/skills/test-gaps/scripts/untested.py`:

```python
#!/usr/bin/env python3
"""List public functions that no test file mentions by name.

A name-mention check, not coverage: it finds functions nobody even tried to test.
"""
import ast
import sys
from pathlib import Path

SKIP = {".git", ".venv", "venv", "node_modules", "__pycache__", ".claude"}
root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
files = [p for p in root.rglob("*.py") if not SKIP & set(p.parts)]


def is_test(path):
    return path.name.startswith("test_") or "tests" in path.parts


test_text = "\n".join(p.read_text(errors="replace") for p in files if is_test(p))
missing = []
for path in sorted(p for p in files if not is_test(p)):
    try:
        tree = ast.parse(path.read_text(errors="replace"))
    except SyntaxError as error:
        print(f"skipped {path}: {error.msg}")
        continue
    for node in ast.walk(tree):
        is_function = isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        if is_function and not node.name.startswith("_") and node.name not in test_text:
            missing.append(f"{path}:{node.lineno} {node.name}")

print("\n".join(missing) or "every public function is mentioned in a test")
```

5. Test the script by itself before involving Claude.

```bash
python3 .claude/skills/test-gaps/scripts/untested.py .
```

Expected output: `calc.py:5 divide`. The script always exits 0, even when it finds gaps. That matters in step 6.

6. Create `.claude/skills/test-gaps/SKILL.md`:

```markdown
---
name: test-gaps
description: Lists Python functions that no test mentions and proposes the most valuable tests to add. Use when the user asks about test coverage, untested code, missing tests, or what to test next.
argument-hint: "[focus area]"
allowed-tools: Bash(python3 "${CLAUDE_SKILL_DIR}/scripts/untested.py" *)
---

## Functions no test mentions

!`python3 "${CLAUDE_SKILL_DIR}/scripts/untested.py" .`

## Your task

Focus area, if the user gave one: $ARGUMENTS

1. Rank the functions above by risk: code that handles input, money, files or errors first.
2. For the top three, name the test file and write one sentence per test case, including an edge case.
3. Do not write test code unless asked. If the list is empty, say so and stop.

For how to judge risk, read [risk-guide.md](risk-guide.md) only if the ranking is not obvious.
```

The same `${CLAUDE_SKILL_DIR}` path appears in `allowed-tools` and in the injected command. That is the documented pattern for letting a skill run its own script without a permission prompt.

7. Add a supporting file, `.claude/skills/test-gaps/risk-guide.md`:

```markdown
# Risk guide

Highest risk first:

1. Parses or validates outside input (user text, files, network).
2. Writes or deletes data.
3. Has branches for errors or edge cases (division, empty lists, missing keys).
4. Pure helpers with one path.
```

8. Check the frontmatter parses, without starting a session.

```bash
claude plugin validate .claude/skills
```

Expected: `Validation passed`.

9. Start `claude` in `skill-demo` and test **manual invocation**:

```text
/test-gaps error handling
```

Look for: Claude names `divide` and proposes a divide-by-zero case, without running a search first. The list was already in the prompt.

10. Run `/clear`, then test **automatic invocation** with words from the description, not the skill name:

```text
What should I test next in this project?
```

Look for a line in the transcript showing the `test-gaps` skill being loaded. If Claude answers from scratch instead, ask `What skills are available?` and check the skill is listed.

## Going deeper

### Who wins when names collide

| Same name in | Which one `/name` runs |
|--------------|------------------------|
| Enterprise, personal, project | Enterprise over personal over project. Note that personal beats project. |
| Your skill and a bundled skill or built-in command | Yours, unless the name is reserved. Built-in aliases still run the built-in. |
| A skill and a `.claude/commands/` file | The skill |
| A plugin skill and anything else | Both; plugin skills are namespaced |
| Root skill and one in a nested `.claude/skills/` | Both; the nested one is `/apps/web:deploy` |

Skills in a `.claude/skills/` folder *below* where you started do not load at startup. They load when Claude first touches a file in that subdirectory. If you sign in with a claude.ai account, skills enabled there are downloaded to `~/.claude/skills/synced/` and listed under `claude.ai sync` in `/skills`; when a name clashes, your local skill keeps `/name` and the synced one runs as `/anthropic-skills:name`.

### How Claude decides to invoke

Claude only sees the listing: each skill's name plus `description` and `when_to_use`, capped at 1,536 characters per skill. The whole listing gets a budget of about 1% of the model's context window. When you have too many skills, Claude Code drops descriptions, starting with the skills you invoke least. A skill with no description in context cannot be matched. So:

- Put the trigger first: what it does, then "Use when the user asks...", with the words people actually type.
- Run `/skill-doctor` to see what each skill costs and which are never used.
- Set rarely needed skills to `"name-only"` in the `skillOverrides` setting, or raise `skillListingBudgetFraction`.

### Invocation control

| Frontmatter | You can run it | Claude can run it | Description in context |
|-------------|----------------|-------------------|------------------------|
| default | Yes | Yes | Yes |
| `disable-model-invocation: true` | Yes | No | No |
| `user-invocable: false` | No | Yes | Yes |

A slash command only runs directly at the *start* of a message. Written mid-sentence, as in `go ahead and /deploy`, it does not run; it counts as your permission for Claude to run the skill in that message.

### Injected commands fail loudly

- Any non-zero exit aborts the whole skill invocation, and Claude never sees the skill. Append `|| true` to commands that may exit non-zero. Search commands such as `grep` get a pass for exit code 1.
- Injected commands never prompt. If your permission rules do not already allow a command, the invocation aborts (outside auto mode). Pre-approve it with `allowed-tools`.
- `!` is only recognised at the start of a line or after whitespace. In `` KEY=!`cmd` `` the text stays literal and nothing runs.
- Output is not re-scanned, so a command cannot inject another command.
- Administrators can turn the feature off with `disableSkillShellExecution`.

### `allowed-tools` is temporary, and it is trust

The grant ends when you send your next message after the turn that invoked the skill. It also applies to project skills even in a `-p` run in a folder you never trusted, so read the `allowed-tools` of skills in a repository before running Claude Code there.

### Skill content lifecycle

An invoked skill stays in the conversation as one message; the file is not re-read on later turns. After auto-compaction, Claude Code re-attaches the most recent invocation of each skill, keeping the first 5,000 tokens of each within a shared 25,000-token budget. Put the rules that matter most at the top, and re-invoke the skill if Claude drifts after a compaction.

### `context: fork` is not a conversation fork

A forked skill runs in a fresh subagent that does not see your conversation. It runs in the background by default, with the narrower background tool set; set `background: false` to wait for it. With `agent: Explore` the subagent also starts without your `CLAUDE.md`. A skill that is only guidelines, with no task, returns nothing useful when forked.

### Portability

Skills follow the Agent Skills open standard. Outside Claude Code (claude.ai uploads, the Skills API) only `name`, `description`, `license`, `compatibility`, `metadata` and `allowed-tools` are accepted, and any other field is a hard error. Injection with `!` works only in Claude Code.

## Common mistakes

| Mistake | What happens | Fix |
|---------|--------------|-----|
| Vague description such as "Helps with tests" | Claude never picks the skill | Lead with the action and the phrases users type |
| `allowed_tools` or another misspelled field | Silently ignored | Match field names exactly; hyphens, not underscores |
| Blank line or comment above the opening `---` | Whole file is treated as body; no frontmatter | Make `---` the first line |
| Check script exits 1 when it finds problems | Skill aborts with a shell command failure | Make the script exit 0, or end the command with an or-true guard |
| Deploy skill left model-invocable | Claude may run it when the code "looks ready" | `disable-model-invocation: true` |
| Putting project facts in a skill | Claude does not know them until the skill loads | Facts go in `CLAUDE.md` |
| Expecting `allowed-tools` to last the session | Prompts return on the next message | Add allow rules in settings instead |
| Naming a skill folder `synced` | It is skipped; the name is reserved | Pick another name |

## Self-check

```quiz
[
  {"q": "You have 60 personal skills and Claude has stopped choosing one you rarely use, although typing its `/name` still works. What is the most likely cause?", "options": ["The skill body is longer than 500 lines", "Its description was dropped from the listing to fit the character budget", "Personal skills cannot be invoked automatically", "The skill needs `user-invocable: true`"], "answer": 1, "why": "The listing has a budget of about 1% of the context window, and when it overflows Claude Code drops descriptions starting with the least-invoked skills. Without a description Claude has nothing to match against."},
  {"q": "A skill injects the output of `python3 check.py` with the `!` syntax, and `check.py` exits with code 1 when it finds problems. What happens when the skill is invoked?", "options": ["Claude sees the output and a note that the command failed", "The placeholder is replaced with an empty string", "The whole invocation aborts and Claude never sees the skill content", "Claude is asked to run the command itself"], "answer": 2, "why": "With the default shell, a non-zero exit from an injected command aborts the entire invocation. Make the script exit 0 or append `|| true`."},
  {"q": "A project and your home directory both contain a skill named `deploy`. Which one does `/deploy` run?", "options": ["The project skill, because project settings usually win", "The personal skill in `~/.claude/skills/`", "Both, one after the other", "Neither; Claude Code reports a conflict"], "answer": 1, "why": "For skills the order is enterprise over personal over project, so the personal skill runs. This is the opposite of what many people expect from settings precedence."},
  {"q": "What does `user-invocable: false` do?", "options": ["Stops Claude from loading the skill", "Hides the skill from the `/` menu while Claude can still load it when relevant", "Makes the skill run in a subagent", "Removes the description from Claude's context"], "answer": 1, "why": "`user-invocable: false` is for background knowledge only Claude should pull in. To stop Claude invoking a skill, use `disable-model-invocation: true` instead."},
  {"q": "You add `context: fork` to a skill that says only \"Follow our API naming conventions\". What is the likely result?", "options": ["The conventions apply to the rest of your session", "A subagent receives guidelines with no task and returns nothing useful", "The skill fails to load", "The skill inherits your conversation so far and continues it"], "answer": 1, "why": "A forked skill becomes the task prompt of a fresh subagent that cannot see your conversation. Reference-style content has no task to perform, so fork only skills with explicit instructions."}
]
```

## What was verified

- Checked against the official docs on 2026-12-06: `skills`, `commands`, `permissions` (Bash rule wildcards) and `hooks` (the `PreSkillShellCommand` entry), fetched as Markdown from `code.claude.com/docs/en/`.
- Run locally with Claude Code 2.1.332: `claude --version`, `claude --help`, `claude plugin validate --help`, and `claude plugin validate .claude/skills` on the exact skill above (passed). A deliberately broken frontmatter was also validated and correctly reported as a parse error.
- The helper script `untested.py` was run on the demo project with Python 3 and printed `calc.py:5 divide` with exit code 0.
- **Not run:** steps 9 and 10. No interactive `claude` session was started, so manual and automatic invocation, the `allowed-tools` grant and the injected command were not observed live. Their behaviour is described from the docs.
- Not confirmed by the docs and therefore left out: whether `$ARGUMENTS` is substituted inside an injected command before it runs. The example keeps arguments out of the injected command for that reason.
