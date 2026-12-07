# Fleet

Starter for the Fleet project: run the same change over ten small modules with headless Claude Code, in parallel, without the runs colliding.

Python 3.9 or later, standard library only. Nothing to install.

## The job

Every file in `modules/` imports helpers from `legacy.py`, which is deprecated. A module is finished when:

1. it no longer imports `legacy`
2. the module and each public function have a docstring
3. each public function has full type hints
4. `tests/test_<module>.py` exists, has at least two tests, and passes
5. its behaviour is unchanged, including the quirks the legacy helpers had

`legacy.py` stays in the repository. Other code may still use it.

## Files

| Path | What it is |
|---|---|
| `modules/*.py` | The ten modules to migrate |
| `legacy.py` | The deprecated helpers, with their quirks noted |
| `verify.py` | Checks the five conditions for each module |
| `fanout.py` | Runs `claude -p` once per unfinished module. You set the policy block at the top |
| `prompts/migrate.md` | The headless prompt. You write it |
| `tests/test_starter.py` | Tests for the starter itself. They never call Claude |

## Commands

```bash
python3 verify.py
```

```bash
python3 verify.py --module slug
```

```bash
python3 -m unittest discover -s tests -t .
```

```bash
python3 fanout.py --dry-run
```

`--dry-run` prints the commands and calls nothing. A real run needs Claude Code installed and signed in, costs money, and refuses to start until `prompts/migrate.md` no longer contains `TODO`.

Results of a real run go to `results/` (one JSON file per module, plus `summary.md`). With `--worktrees`, each module gets a worktree under `.claude/worktrees/fleet-<module>` on branch `fleet/<module>`. Both paths are in `.gitignore`.
