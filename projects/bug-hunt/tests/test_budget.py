"""Tests for the budget feature. It is not written yet, so these fail on purpose.

The behaviour they describe is in README.md under 'The budget feature'.
"""
import unittest
from datetime import date

from tally import report
from tally.ledger import Entry
from tests.test_cli import run_cli

ENTRIES = (
    Entry(date(2026, 3, 2), "food", 1999),
    Entry(date(2026, 3, 5), "food", 829),
    Entry(date(2026, 3, 14), "transport", 3150),
    Entry(date(2026, 3, 20), "fun", 2275),
)


class BudgetStatusTests(unittest.TestCase):
    def test_under_and_over(self):
        lines = report.budget_status(ENTRIES, {"food": 2000, "transport": 4000})
        self.assertEqual(
            lines,
            (
                report.BudgetLine("food", 2828, 2000, True),
                report.BudgetLine("transport", 3150, 4000, False),
            ),
        )

    def test_spending_exactly_the_limit_is_not_over(self):
        (line,) = report.budget_status(ENTRIES, {"fun": 2275})
        self.assertFalse(line.over)

    def test_limit_with_no_spending_shows_zero(self):
        (line,) = report.budget_status(ENTRIES, {"books": 1500})
        self.assertEqual(line, report.BudgetLine("books", 0, 1500, False))

    def test_categories_without_a_limit_are_left_out(self):
        lines = report.budget_status(ENTRIES, {"food": 5000})
        self.assertEqual([line.category for line in lines], ["food"])


class BudgetCommandTests(unittest.TestCase):
    def test_exit_code_0_when_everything_is_within_budget(self):
        code, out = run_cli("budget", "LEDGER", "--limit", "food=30", "--limit", "fun=22.75")
        self.assertEqual(code, 0)
        self.assertEqual(
            [line.split() for line in out.splitlines()],
            [["food", "28.28", "30.00", "ok"], ["fun", "22.75", "22.75", "ok"]],
        )

    def test_exit_code_1_when_any_category_is_over(self):
        code, out = run_cli("budget", "LEDGER", "--limit", "food=20", "--limit", "transport=40")
        self.assertEqual(code, 1)
        self.assertEqual(
            [line.split() for line in out.splitlines()],
            [["food", "28.28", "20.00", "OVER"], ["transport", "31.50", "40.00", "ok"]],
        )


if __name__ == "__main__":
    unittest.main()
