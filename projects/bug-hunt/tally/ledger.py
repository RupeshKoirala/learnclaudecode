"""Read a CSV ledger of expenses into Entry records.

A ledger row looks like:  2026-03-04,food,12.50,lunch
Money is stored as a whole number of cents so sums stay exact.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date
from typing import Iterable

HEADER_FIRST_CELL = "date"
MIN_COLUMNS = 3


class LedgerError(ValueError):
    """A ledger row or value could not be understood."""


@dataclass(frozen=True)
class Entry:
    day: date
    category: str
    amount_cents: int
    note: str = ""


def parse_amount(text: str) -> int:
    """Convert an amount such as '12.50' into cents (1250)."""
    try:
        value = float(text.strip())
    except ValueError:
        raise LedgerError(f"not an amount: {text!r}") from None
    if value < 0:
        raise LedgerError(f"amount must not be negative: {text!r}")
    return int(value * 100)


def parse_row(row: list[str]) -> Entry:
    """Turn one CSV row (date, category, amount[, note]) into an Entry."""
    if len(row) < MIN_COLUMNS:
        raise LedgerError(f"expected at least {MIN_COLUMNS} columns, got {len(row)}")
    try:
        day = date.fromisoformat(row[0].strip())
    except ValueError:
        raise LedgerError(f"not a date (want YYYY-MM-DD): {row[0]!r}") from None
    note = row[3].strip() if len(row) > MIN_COLUMNS else ""
    return Entry(day=day, category=row[1], amount_cents=parse_amount(row[2]), note=note)


def load_lines(lines: Iterable[str]) -> tuple[Entry, ...]:
    """Parse ledger text. Skips blank lines and an optional header row."""
    entries = []
    for line_no, row in enumerate(csv.reader(lines), start=1):
        if not row or not any(cell.strip() for cell in row):
            continue
        if line_no == 1 and row[0].strip().lower() == HEADER_FIRST_CELL:
            continue
        try:
            entries.append(parse_row(row))
        except LedgerError as err:
            raise LedgerError(f"line {line_no}: {err}") from None
    return tuple(entries)


def load(path: str) -> tuple[Entry, ...]:
    """Read a ledger file from disk."""
    with open(path, newline="", encoding="utf-8") as handle:
        return load_lines(handle)


def format_cents(cents: int) -> str:
    """Render cents as a plain decimal string: 1250 -> '12.50'."""
    return f"{cents // 100}.{cents % 100:02d}"
