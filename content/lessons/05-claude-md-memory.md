---
title: CLAUDE.md and memory
module: Core control
order: 5
summary: Write instruction files that load where you expect, scope rules to paths, manage auto memory, and debug instructions that seem to be ignored.
time: 35 min
level: Intermediate
docs: https://code.claude.com/docs/en/memory, https://code.claude.com/docs/en/best-practices, https://code.claude.com/docs/en/features-overview, https://code.claude.com/docs/en/debug-your-config, https://code.claude.com/docs/en/context-window
---

## The mental picture

Every session starts with an empty context window. Think of CLAUDE.md as the briefing note a contractor reads at the door each morning, and of auto memory as the contractor's own notebook. Neither is a lock on the door: both are text Claude reads, not rules the program enforces.

```text
broadest, loaded first                                most specific, read last
+----------------+   +----------------+   +---------------------+   +-----------------+
| Managed policy | > | User           | > | Project             | > | Local           |
| (organisation) |   | ~/.claude/     |   | ./CLAUDE.md or      |   | ./CLAUDE.local  |
|                |   |   CLAUDE.md    |   | ./.claude/CLAUDE.md |   |   .md           |
+----------------+   +----------------+   +---------------------+   +-----------------+
        all of these are concatenated into context; nothing overrides anything

loaded later, on demand:  subdirectory CLAUDE.md files, path-scoped rules
written by Claude:        ~/.claude/projects/<project>/memory/MEMORY.md + topic files
```

## What it is

A CLAUDE.md file is plain Markdown that Claude Code loads into every session. The docs list four scopes, in load order:

| Scope | Location | Shared with |
|---|---|---|
| Managed policy | macOS `/Library/Application Support/ClaudeCode/CLAUDE.md`; Linux and WSL `/etc/claude-code/CLAUDE.md`; Windows `C:\Program Files\ClaudeCode\CLAUDE.md` | Everyone on the machine |
| User | `~/.claude/CLAUDE.md` | Only you, every project |
| Project | `./CLAUDE.md` or `./.claude/CLAUDE.md` | The team, through git |
| Local | `./CLAUDE.local.md` (add it to `.gitignore`) | Only you, this project |

How loading works:

- **Parent directories.** Claude Code walks up from the directory you start in and loads every `CLAUDE.md` and `CLAUDE.local.md` it finds. Content is ordered from the filesystem root down, and within a directory `CLAUDE.local.md` comes after `CLAUDE.md`.
- **Subdirectories.** A `CLAUDE.md` below your starting directory is not loaded at launch. It loads when Claude reads, writes or edits a file in that subdirectory.
- **Imports.** `@path/to/file` inside a CLAUDE.md pulls that file in. Relative paths resolve from the importing file. Imports can nest to a depth of four hops.
- **Rules.** Markdown files in `.claude/rules/` (found recursively) load at launch with the same priority as `.claude/CLAUDE.md`. Add `paths:` frontmatter and a rule becomes path-scoped: it loads only when Claude touches a matching file. `~/.claude/rules/` holds personal rules for every project.
- **AGENTS.md.** With Claude Code v2.1.277 or later, if no `CLAUDE.md` or `CLAUDE.local.md` exists in your working directory or above it, Claude reads the repository's `AGENTS.md` instead.

**Auto memory** is the second system. Claude writes notes for itself in `~/.claude/projects/<project>/memory/`: a `MEMORY.md` index plus one topic file per memory. Each note has a `type` of `user`, `feedback`, `project` or `reference`. It skips anything it can derive from the code or that your CLAUDE.md already says. The first 200 lines or 25KB of `MEMORY.md` load at session start; topic files are read on demand. The directory is keyed to the git repository, so worktrees share it, and it never leaves your machine.

Two commands manage all of this:

- `/init` generates a starting CLAUDE.md from your codebase, or suggests improvements if one exists. Set `CLAUDE_CODE_NEW_INIT=1` for an interactive flow that also offers skills, hooks and a personal file.
- `/memory` lists every instruction file location, opens any of them in your editor, toggles auto memory, and opens the auto memory folder.

## When to use it

The docs draw the line between text Claude reads (it usually follows it) and configuration Claude Code enforces (it always applies).

| Situation | Put it in | Why |
|---|---|---|
| Build, test and lint commands; conventions; gotchas | CLAUDE.md | Needed in every session |
| A fact Claude could read from the code (file layout, dependency list) | Nowhere | Claude reads the repo itself; the line only costs attention |
| Rules for one part of the codebase | Path-scoped rule in `.claude/rules/` | Loads only when a matching file is touched |
| A multi-step procedure (release, migration review) | A skill, see [Commands and skills](09-commands-skills.html) | Loads on demand, not every session |
| Something that must happen every time, with no exceptions | A hook, see [Hooks](13-hooks.html) | Runs whatever Claude decides |
| Something that must never happen | A deny rule, see [Permissions and settings](06-permissions-settings.html) | Enforced by the program |
| Your sandbox URL, your preferred test data | `CLAUDE.local.md` | Personal and uncommitted |
| A correction you keep giving in chat | Say "remember this" (auto memory) or "add this to CLAUDE.md" | Stops the repeat |

A useful trigger from the docs: add a line when Claude makes the same mistake a second time.

## Worked example

You will build a small project with a CLAUDE.md and one path-scoped rule, then check both load.

1. Create the project.

```bash
mkdir -p ~/cc-scratch/memo/src/api ~/cc-scratch/memo/tests ~/cc-scratch/memo/.claude/rules
```

```bash
cd ~/cc-scratch/memo && git init -q && touch src/__init__.py src/api/__init__.py tests/__init__.py
```

2. Create `src/api/handlers.py`:

```python
def handle_ping(request):
    return {"ok": True, "data": "pong", "error": None}
```

3. Create `tests/test_handlers.py`:

```python
import unittest
from src.api.handlers import handle_ping


class PingTest(unittest.TestCase):
    def test_ping(self):
        self.assertEqual(handle_ping({})["data"], "pong")


if __name__ == "__main__":
    unittest.main()
```

4. Run the tests yourself. You should see `Ran 1 test` and `OK`.

```bash
python3 -m unittest -q
```

5. Create `CLAUDE.md` in the project root. Every line is something Claude could not work out from the code, and each one can be checked.

```markdown
# Commands
- Run all tests: python3 -m unittest -q
- Run one test file: python3 -m unittest tests.test_handlers -q

# Conventions
- Python standard library only. Do not add third-party packages.
- After changing code under src/, run the tests and report the result.

# Compact instructions
When compacting, keep the list of changed files and the last test result.
```

6. Create `.claude/rules/api.md`. The frontmatter scopes it to API files.

```markdown
---
paths:
  - "src/api/**/*.py"
---

# API handler rules
- Handler function names start with `handle_`.
- Every handler returns a dict with exactly the keys `ok`, `data` and `error`.
```

7. Start Claude Code in the project.

```bash
claude
```

8. Type `/context all`. Under **Memory files** you should see `CLAUDE.md`. If you do not, Claude cannot see the file.

9. Ask: `Add a handler that returns the server time, with a test.` Claude has to read `src/api/handlers.py`, which matches the rule. Check the result: the function name should start with `handle_`, the return value should have the three keys, and Claude should run `python3 -m unittest -q` and report it.

10. Type `/memory`. You should see the user and project file locations (including ones that do not exist yet), the auto memory toggle, and an option to open the auto memory folder.

11. Say `Remember that I prefer tests named test_<behaviour>.` Claude saves this to auto memory, not CLAUDE.md. Open the auto memory folder from `/memory` to read the Markdown file it wrote.

## Going deeper

### Order is not precedence

All discovered files are concatenated. A project file appears after a user file, and a local file after a project file, but the docs are explicit that neither overrides the other: if two instructions conflict, Claude may follow either. Keep your files consistent rather than relying on "the last one wins".

### How CLAUDE.md reaches the model

CLAUDE.md is delivered as a user message after the system prompt, not inside it. That is why compliance is likely but not guaranteed. For text at system-prompt level, the docs point to `--append-system-prompt`, which suits scripts more than interactive use.

### Path-scoped rule details

| Pattern | Matches |
|---|---|
| `**/*.ts` | `.ts` files anywhere under the base directory |
| `*.md` | `.md` files anywhere under the base directory |
| `/*.md` | `.md` files directly in the base directory only |
| `src/**/*.{ts,tsx}` | Brace expansion: both extensions under `src/` |

- The base directory for a project rule is the folder that contains `.claude`. For a user rule it is the session's primary working directory.
- `paths` is the only frontmatter field read. It accepts a YAML list or a comma-separated string. If the YAML does not parse, the rule loads as if it had no `paths`, so it applies everywhere. Run `claude --debug` to see the parse error.
- A rule loads when Claude uses Read, Write or Edit on a matching file, or a Bash command that counts as a read, such as `cat` on a single file.

### Imports

- A path in backticks is not imported, and import parsing skips code blocks. Write `` `@README` `` to mention a path without loading it.
- Escape spaces with a backslash. A quoted path is not imported at all.
- An import that resolves outside the working directory is "external". Claude Code asks once per project to approve external imports; if you decline, they stay off and the dialog does not return.
- Imports organise a file but do not shrink it: imported files load with the file that imports them.

### Size limits

| Thing | Limit |
|---|---|
| Recommended CLAUDE.md length | Under 200 lines per file |
| CLAUDE.md hard skip | Over 4 MiB |
| `MEMORY.md` at startup | First 200 lines or 25KB, whichever comes first |
| On-demand files (subdirectory CLAUDE.md, path-scoped rules) | 40,000 characters on a 200K context window; larger on 1M. Past it, Claude gets only the start plus a note to read the rest |

Block-level HTML comments in a CLAUDE.md are stripped before injection, so maintainer notes cost no tokens.

### Auto memory switches

| Goal | How |
|---|---|
| Toggle for yourself | `/memory`, which saves `autoMemoryEnabled` to `~/.claude/settings.json` |
| Off for one project | `"autoMemoryEnabled": false` in that project's settings |
| Off by environment | `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1` |
| Move the folder | `autoMemoryDirectory` (absolute path or starting with `~/`) |

The main conversation's auto memory is not loaded into subagents, except forks.

### Monorepos and teams

- `claudeMdExcludes` in settings skips other teams' files by absolute-path glob. It cannot exclude the managed file.
- `--add-dir` directories do not contribute CLAUDE.md files unless you set `CLAUDE_CODE_ADDITIONAL_DIRECTORIES_CLAUDE_MD=1`.
- The built-in Explore and Plan subagents start without your CLAUDE.md. Restate a critical rule in the request when you delegate.
- `/doctor prompt-audit` (v2.1.283 or later) reports outdated or contradictory instructions and proposes edits without applying them.

### After compaction

The project-root CLAUDE.md and unscoped rules are re-read from disk after `/compact`. Subdirectory files and path-scoped rules are summarised away and reload only when a matching file is touched again. Editing a root CLAUDE.md mid-session does not take effect until `/clear`, `/compact` or a restart.

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| Adding IMPORTANT or capitals to a line Claude keeps missing | Current models tend to over-apply it, and the real cause remains | Shorten the file, or move a no-exceptions rule to a hook or deny rule |
| Describing architecture and file layout | Tokens spent in every session on things Claude can read | Keep only what is not in the repo |
| Expecting a subdirectory CLAUDE.md under **Memory files** at launch | It is absent, because it loads on demand | Ask Claude to read a file in that folder; a `Loaded` line appears |
| Asking Claude to create a nested CLAUDE.md, then testing it | The test is unreliable | Create it from your shell, then have Claude read a file there |
| Adding `CLAUDE.local.md` to a repo that relies on `AGENTS.md` | Claude stops reading `AGENTS.md`, because the local file counts | Import it with `@AGENTS.md`, or set **Project instructions** in `/config` to read both |
| Writing "never read `.env`" in CLAUDE.md | It is a request, not a block | Use a `Read` deny rule |
| Splitting a long file into `@` imports to save context | No saving | Use path-scoped rules or skills |
| Conflicting commit rules | Your rule competes with built-in git guidance | Turn that off with the `includeGitInstructions` setting |

## Self-check

```quiz
[
  {"q": "You start Claude Code in `repo/services/api/`. Which files load at launch?", "options": ["Only `repo/services/api/CLAUDE.md`", "`CLAUDE.md` and `CLAUDE.local.md` from `repo/services/api/` and every directory above it, plus user and managed files", "Every `CLAUDE.md` anywhere in the repository", "Only the file closest to the repository root"], "answer": 1, "why": "Claude Code walks up from the working directory and concatenates what it finds. Files in subdirectories below the start directory load later, on demand."},
  {"q": "A user rule says 'use tabs' and a project rule says 'use spaces'. What do the docs say happens?", "options": ["The project rule wins because it loads later", "The user rule wins because it is personal", "Claude may follow either, so the files should be made consistent", "Claude Code reports a conflict at startup"], "answer": 2, "why": "Files are concatenated, not merged by precedence. The docs state that neither set overrides the other."},
  {"q": "Your CLAUDE.md is 600 lines. Which change actually reduces what loads at session start?", "options": ["Splitting it into files pulled in with `@` imports", "Moving folder-specific sections into rules with `paths:` frontmatter", "Adding headings", "Moving it to `.claude/CLAUDE.md`"], "answer": 1, "why": "Imported files load together with the importing file. Path-scoped rules load only when Claude works with a matching file."},
  {"q": "Claude ignores a line in your project CLAUDE.md. What is the first check the docs recommend?", "options": ["Rewrite the line in capitals", "Run `/context all` and confirm the file is listed under Memory files", "Reinstall Claude Code", "Move the line to the top of the file"], "answer": 1, "why": "If the file is not listed, Claude cannot see it. Only once loading is confirmed is wording or conflict the likely cause."},
  {"q": "Which statement about auto memory is correct?", "options": ["It is shared with teammates through git", "It stores notes in `~/.claude/projects/<project>/memory/` and loads the start of `MEMORY.md` each session", "It is the same file as `CLAUDE.local.md`", "It is loaded in full into every subagent"], "answer": 1, "why": "Auto memory is machine-local, keyed to the repository, and only the first 200 lines or 25KB of the index load at startup."},
  {"q": "A rule must hold with no exceptions: never edit `src/gen/`. Where does it belong?", "options": ["CLAUDE.md, with strong wording", "Auto memory", "A deny rule or hook, because Claude Code enforces those", "A path-scoped rule"], "answer": 2, "why": "Instruction files are context that Claude usually follows. Only settings and hooks are enforced regardless of what the model decides."}
]
```

## What was verified

- **Docs checked on 2026-12-06:** `memory`, `best-practices`, `features-overview`, `debug-your-config`, `context-window`, `prompt-caching` (the section on editing CLAUDE.md mid-session) and `sub-agents` (what loads at startup), all fetched as Markdown from `https://code.claude.com/docs/en/<page>.md`.
- **Run locally** with `claude --version` 2.1.332: `claude --help` (to confirm `--add-dir`, `--debug` and `--append-system-prompt` exist). The scratch project in steps 1 to 4 was created and `python3 -m unittest -q` passed.
- **Not run:** every interactive step (7 to 11): `/context all`, `/memory`, `/init`, the rule loading, and auto memory saving. Their described behaviour comes from the docs. No file under any real `~/.claude` directory was read or changed. The managed policy paths, AGENTS.md behaviour, external-import dialog and size limits are taken from the docs and were not tested.
