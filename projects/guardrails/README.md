# Guardrails

Build a small hook suite for a sample repo, test-first, without spending a
single token. Every test pipes a sample hook payload into one of your scripts
and checks the exit code and output, which is exactly what Claude Code does.

Full walkthrough: the Guardrails project page of the course.

## Layout

```text
guardrails/
├── sample-repo/                 the repo your hooks protect ("Tidepool")
│   ├── app/inventory.py         application code (do not edit)
│   ├── tools/check.py           the checker your PostToolUse hook runs
│   ├── TODO.md                  open work your SessionStart hook reports
│   ├── .env, secrets/           fake secrets to keep Claude away from
│   └── .claude/
│       ├── hooks/*.py           YOU WRITE THESE (stubs with contracts)
│       └── settings.json        YOU CREATE THIS in mission 6
├── payloads/*.json              sample hook input, one file per situation
├── simulate.py                  runs your settings.json against a payload
└── tests/test_hooks.py          the tests, one class per mission
```

## Run the tests

```bash
python3 -m unittest -v
```

One mission at a time:

```bash
python3 -m unittest -v tests.test_hooks.Mission1BlockDangerous
```

In the starter state most tests fail. That is the point: read the contract in
each stub's docstring, write the hook, and run the tests again.

## Try one payload by hand

```bash
python3 sample-repo/.claude/hooks/block_dangerous.py < payloads/bash_ls.json; echo "exit $?"
```

Payloads use the placeholder `${PROJECT}` for the project path. The tests and
`simulate.py` replace it; when you pipe a file by hand it stays as literal text,
which is fine for hooks that only look at a command.

## The contracts

| Mission | Script | Event and matcher | Blocks with |
|---------|--------|-------------------|-------------|
| 1 | `block_dangerous.py` | PreToolUse, `Bash` | JSON `permissionDecision` `deny` or `ask`, exit 0 |
| 2 | `protect_secrets.py` | PreToolUse, `Read`, `Edit`, `Write`, `Bash` | exit 2 and a reason on stderr |
| 3 | `check_after_edit.py` | PostToolUse, `Edit`, `Write` | JSON `decision` `block` with the checker output |
| 4 | `session_context.py` | SessionStart | never blocks; returns `additionalContext` |
| 5 | `log_tools.py` | PreToolUse, every tool | never blocks; appends to `.claude/logs/tools.jsonl` |
| 6 | `settings.json` | wires all five | checked by `Mission6Wiring` and `simulate.py` |

The exact rules are in the docstring at the top of each stub.

## Notes

- Python 3.8 or later, standard library only.
- On Windows use `python` if `python3` is not on your `PATH`, in the commands
  above and in your `settings.json`.
- `simulate.py` is a teaching aid. It implements the documented matcher, exit
  code and decision-precedence rules for command hooks, and ignores `if`,
  timeouts and async hooks. A live session is the final check.
