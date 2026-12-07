# review-crew starter: linkshelf

`linkshelf` is a tiny bookmark manager written with the Python 3 standard library only. It works, mostly. It also contains **12 planted issues** of five kinds: security, bug, tests, perf and style. Your job in the [Review crew project](../../content/projects/review-crew.md) is to build a crew of Claude Code subagents that finds them.

## Layout

```text
linkshelf/
  store.py      SQLite store: add, search, list, tag counts
  urls.py       URL normalisation
  dedupe.py     duplicate finder
  exporter.py   JSON export
  cli.py        command line entry point
tests/          a thin unittest suite (one test fails on purpose)
tools/score.py  scores your review report against the sealed answer key
ISSUES.sealed   the answer key, base64-encoded so you do not read it by accident
```

## Run it

No installs needed.

```bash
python3 -m unittest
```

Expected: `Ran 6 tests` and `FAILED (failures=1)`. The failure is `test_tags_do_not_leak_between_calls`. It is one of the planted issues, not a broken setup.

```bash
python3 -m linkshelf.cli --db demo.db add https://example.com/docs "Example docs" --tag docs
```

```bash
python3 -m linkshelf.cli --db demo.db search example
```

## Score a review

Save a review report as Markdown or plain text, then:

```bash
python3 tools/score.py reports/crew.md
```

It prints how many issues you found per category, without telling you which ones you missed. Add `--ids` to list the ids you did find.

The scorer is a keyword matcher. A finding counts when one chunk of your report (a table row, a list item or a paragraph) names the file, for example `store.py`, and describes the problem in ordinary review vocabulary. So write one finding per row or bullet and always name the file.

When you are finished, and not before:

```bash
python3 tools/score.py --reveal
```

## Rules of the game

- Do not decode `ISSUES.sealed` or run `--reveal` until the last mission.
- `.claude/settings.json` denies Claude's Read tool on `ISSUES.sealed` so your reviewers do not find the key by accident. Leave that rule in place.
- Do not fix the code until you have scored your reviews. Fixing is a stretch goal.

## For maintainers

`ISSUES.sealed` is the base64 encoding of a JSON document: `{"issues": [{"id", "category", "severity", "file", "line", "symbol", "summary", "keywords"}]}`. If you change the code, update the line numbers and re-encode it.
