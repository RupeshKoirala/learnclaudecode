# Authoring guide

How lessons and projects in this course are written. Follow it exactly: `build.py` depends on the format.

## Ground rules

- **Docs beat memory.** Claude Code changes often. Every command, flag, setting key, file path and hook event must be checked against the current official docs (`https://code.claude.com/docs/llms.txt` is the index; each page is available as Markdown at `https://code.claude.com/docs/en/<page>.md`). If the docs and your memory disagree, the docs win. If the docs do not confirm something, leave it out or say it is unconfirmed.
- **Original text only.** Explain in your own words. Do not paste paragraphs from the docs or from any other course. Command and config syntax is of course the same as the docs.
- **Runnable.** A reader on macOS, Linux or Windows (WSL) must be able to follow the worked example step by step. Prefer Python 3 standard library or Node built-ins so nothing needs installing.
- **No secrets, no personal data.** Use placeholders such as `YOUR_API_KEY` and environment variables.
- **Plain style.** Second person, short sentences, no hype, no emoji, no filler. Define a term the first time it appears. Do not mention other courses.

## Lesson file

Path: `content/lessons/NN-slug.md`. Starts with front matter (plain `key: value` lines, one per line, no quotes needed):

```text
---
title: Hooks
module: Extend
order: 13
summary: One sentence saying what the reader will be able to do.
time: 30 min
level: Intermediate
docs: https://code.claude.com/docs/en/hooks, https://code.claude.com/docs/en/hooks-guide
---
```

`level` is one of `Beginner`, `Intermediate`, `Advanced`. `module` is one of `Start here`, `Core control`, `Extend`, `Scale and automate`, `Operate safely`.

Body: these `##` sections, in this order, with these exact headings. Do not add an `#` title (the build adds it).

1. `## The mental picture`: an analogy or a small text diagram (in a ```` ```text ```` fence) that gives the reader a model to hang details on.
2. `## What it is`: the precise explanation. Use a table when comparing options.
3. `## When to use it`: and when not to. A table of situation / use it? / why works well.
4. `## Worked example`: numbered steps the reader runs, with expected output or what to look for after each step.
5. `## Going deeper`: the advanced material: precedence rules, edge cases, lesser-known flags, patterns that experienced users rely on. Use `###` subheadings.
6. `## Common mistakes`: a table or list of mistake / what happens / fix.
7. `## Self-check`: one `quiz` block (below) with 4 to 6 questions that test understanding, not recall of trivia.
8. `## What was verified`: a short honest list: which doc pages the lesson was checked against, which commands or files were actually run or tested locally (give the `claude --version` used), and which were **not** run.

Target 1,000 to 1,800 words of prose plus code.

### Markdown features available

- Fenced code with a language: `bash`, `json`, `python`, `javascript`, `yaml`, `markdown`, `text`. Shell commands for the reader go in `bash` fences, one logical command per fence where practical, no `$` prompt.
- Tables (GitHub style).
- Callouts: a blockquote whose first words are `**Note:**`, `**Tip:**` or `**Warning:**`.
- Links to other lessons: `[Hooks](13-hooks.html)`. To a project from a lesson: `[Guardrails](../projects/guardrails.html)`. To a lesson from a project: `../lessons/13-hooks.html`. To the cheat sheet: `../cheatsheet.html`.
- No raw HTML, no images, no Mermaid.

### Quiz block

A fence with language `quiz` containing a JSON array. `answer` is the zero-based index of the correct option. Three or four options each. `why` explains the right answer in one or two sentences.

````text
```quiz
[
  {"q": "Question text?", "options": ["First", "Second", "Third"], "answer": 1, "why": "Because ..."}
]
```
````

The JSON must parse. Do not use Markdown inside quiz strings except backticks for code.

## Lesson list (slugs are fixed)

| # | Slug | Module |
|---|------|--------|
| 01 | `01-install-first-session` | Start here |
| 02 | `02-agentic-loop` | Start here |
| 03 | `03-working-well` | Start here |
| 04 | `04-surfaces` | Start here |
| 05 | `05-claude-md-memory` | Core control |
| 06 | `06-permissions-settings` | Core control |
| 07 | `07-plan-mode` | Core control |
| 08 | `08-context-cost` | Core control |
| 09 | `09-commands-skills` | Extend |
| 10 | `10-subagents` | Extend |
| 11 | `11-agent-teams` | Extend |
| 12 | `12-output-styles` | Extend |
| 13 | `13-hooks` | Extend |
| 14 | `14-mcp` | Extend |
| 15 | `15-plugins` | Extend |
| 16 | `16-worktrees-parallel` | Scale and automate |
| 17 | `17-headless` | Scale and automate |
| 18 | `18-agent-sdk` | Scale and automate |
| 19 | `19-github-ci` | Scale and automate |
| 20 | `20-security` | Operate safely |
| 21 | `21-team-rollout` | Operate safely |
| 22 | `22-troubleshooting` | Operate safely |
| 23 | `23-sessions-scheduling` | Scale and automate |
| 24 | `24-projects` | Scale and automate |

## Project

A project is a starter folder plus a page.

- Starter: `projects/<slug>/` with a `README.md`, code, and tests. It must run with no installs where possible (Python 3 standard library, `python3 -m unittest`). Keep files small. No build artefacts, no `node_modules`, no secrets.
- Page: `content/projects/<slug>.md` with front matter:

```text
---
title: Guardrails
order: 2
summary: One sentence.
time: 60 min
level: Intermediate
lessons: 06-permissions-settings, 13-hooks
---
```

Body sections, in order: `## What you will build`, `## Setup` (how to get the starter: `git clone https://github.com/RupeshKoirala/learnclaudecode.git` then `cd learnclaudecode/projects/<slug>`), `## Missions` (numbered `###` missions, each with a goal, steps, and a **Checkpoint** the reader can verify by running something), `## Stretch goals`, `## What was verified`.

Project slugs: `bug-hunt` (1), `guardrails` (2), `mcp-bookshelf` (3), `review-crew` (4), `fleet` (5), `ship-kit` (6).

## Build

```bash
python3 -m pip install markdown
```

```bash
python3 build.py
```

Output goes to `site/`. Open `site/index.html`.
