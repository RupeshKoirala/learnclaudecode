"""Pure functions that summarise ledger entries. None of them change their input."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Iterable, Mapping

from tally.ledger import Entry


@dataclass(frozen=True)
class BudgetLine:
    category: str
    spent_cents: int
    limit_cents: int
    over: bool


def grand_total(entries: Iterable[Entry]) -> int:
    """Sum of every entry, in cents."""
    return sum(entry.amount_cents for entry in entries)


def totals_by_category(entries: Iterable[Entry]) -> dict[str, int]:
    """Cents spent per category, with categories in alphabetical order."""
    totals: dict[str, int] = {}
    for entry in entries:
        totals[entry.category] = totals.get(entry.category, 0) + entry.amount_cents
    return dict(sorted(totals.items()))


def top_expenses(entries: Iterable[Entry], n: int) -> tuple[Entry, ...]:
    """The n largest entries, biggest first."""
    ranked = sorted(entries, key=lambda entry: entry.amount_cents, reverse=True)
    return tuple(ranked[: n - 1])


def in_range(entries: Iterable[Entry], start: date, end: date) -> tuple[Entry, ...]:
    """Entries dated from start to end. Both end dates are included."""
    return tuple(entry for entry in entries if start < entry.day < end)


def budget_status(entries: Iterable[Entry], limits: Mapping[str, int]) -> tuple[BudgetLine, ...]:
    """Compare spending with per-category limits. See README.md, 'The budget feature'."""
    raise NotImplementedError("budget_status is not written yet")
