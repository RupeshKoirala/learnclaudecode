# Learn Claude Code

A free, open, hands-on course on Claude Code: from your first session to hooks, MCP servers, plugins, agent teams and unattended runs in CI.

**Read it here: https://rupeshkoirala.github.io/learnclaudecode/**

- 23 lessons, each with a mental picture, a worked example you run yourself, common mistakes, a self-check quiz and a note of what was verified.
- 6 projects with starter folders under `projects/`, each with tests that run on the Python standard library.
- Every command and setting is checked against the [official docs](https://code.claude.com/docs). If the two disagree, the docs are right: please open an issue.

## Use a project starter

```bash
git clone https://github.com/RupeshKoirala/learnclaudecode.git
cd learnclaudecode/projects/bug-hunt
```

## Build the site locally

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python build.py
```

Then open `site/index.html`. The build validates front matter, section headings, quiz JSON and internal links, and fails loudly if anything is off.

## Contributing

See [AUTHORING.md](AUTHORING.md) for the lesson format. Corrections that cite a doc page are especially welcome.

## Licence

Lesson text is CC BY 4.0; code and project starters are MIT. See [LICENSE](LICENSE).

An independent community project, not affiliated with or endorsed by Anthropic.

Created by Rupesh Koirala.
