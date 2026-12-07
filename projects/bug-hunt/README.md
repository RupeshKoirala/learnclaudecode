# tally

A tiny command-line tool that summarises a CSV file of expenses. It uses only the Python 3 standard library (Python 3.9 or later).

This is the starter for the **Bug hunt** project in the Learn Claude Code course. It is broken on purpose: it has four bugs and one feature that is not written yet. The project page walks you through fixing it with Claude Code.

## Run it

```bash
python3 -m tally summary data/sample.csv
```

```bash
python3 -m tally top data/sample.csv -n 3
```

```bash
python3 -m tally range data/sample.csv --from 2026-03-01 --to 2026-03-07
```

On Windows, use `python` or `py` if `python3` is not found.

## Run the tests

```bash
python3 -m unittest
```

Some tests fail by design. A fresh checkout reports `Ran 35 tests` and `FAILED (failures=11, errors=4)`.

## Ledger format

One expense per line: `date,category,amount,note`. The note is optional and a header row is allowed.

```text
date,category,amount,note
2026-03-02,food,19.99,groceries
```

- Dates are `YYYY-MM-DD`.
- Amounts are plain decimals with no currency symbol. They are stored as whole cents.
- Categories are not case sensitive, and spaces around them do not matter: `Food`, `food ` and `food` are the same category.

## Layout

```text
tally/ledger.py   read and parse the CSV into Entry records
tally/report.py   pure functions that summarise entries
tally/cli.py      the command-line interface (argparse)
tests/            unittest suite
data/sample.csv   example ledger
```

## The budget feature

Not written yet. `tests/test_budget.py` describes it and fails until it exists.

```bash
python3 -m tally budget data/sample.csv --limit food=150 --limit transport=40
```

Expected behaviour:

- `--limit CATEGORY=AMOUNT` can be given several times. The amount uses the same format as the ledger.
- Print one line per limit, in alphabetical order of category: category, amount spent, limit, and `OVER` or `ok`.
- A category is `OVER` only when it spent more than its limit. Spending exactly the limit is `ok`.
- A limit for a category with no expenses shows `0.00` spent.
- Categories that have expenses but no limit are not printed.
- Exit code `1` if any category is over, otherwise `0`. A malformed `--limit` is a usage error (exit code `2`).

In code, `report.budget_status(entries, limits)` takes a mapping of category to limit in cents and returns a tuple of `BudgetLine` records sorted by category.
