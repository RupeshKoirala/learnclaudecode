import unittest
from datetime import date

from tally import ledger, report
from tally.ledger import Entry

ENTRIES = (
    Entry(date(2026, 3, 1), "rent", 95000),
    Entry(date(2026, 3, 2), "food", 1999),
    Entry(date(2026, 3, 9), "food", 6410),
    Entry(date(2026, 3, 14), "transport", 3150),
    Entry(date(2026, 3, 31), "food", 1115),
)


class TotalsTests(unittest.TestCase):
    def test_grand_total(self):
        self.assertEqual(report.grand_total(ENTRIES), 107674)

    def test_totals_by_category(self):
        self.assertEqual(
            report.totals_by_category(ENTRIES),
            {"food": 9524, "rent": 95000, "transport": 3150},
        )

    def test_mixed_case_categories_are_one_category(self):
        entries = ledger.load_lines(["2026-03-02,food,1\n", "2026-03-05,Food,2\n", "2026-03-15,food ,3\n"])
        self.assertEqual(report.totals_by_category(entries), {"food": 600})


class TopExpensesTests(unittest.TestCase):
    def test_returns_exactly_n(self):
        self.assertEqual(len(report.top_expenses(ENTRIES, 2)), 2)

    def test_top_one_is_the_largest(self):
        self.assertEqual(report.top_expenses(ENTRIES, 1), (ENTRIES[0],))

    def test_biggest_first(self):
        amounts = [entry.amount_cents for entry in report.top_expenses(ENTRIES, 10)]
        self.assertEqual(amounts, sorted(amounts, reverse=True))

    def test_n_larger_than_ledger_returns_everything(self):
        self.assertEqual(len(report.top_expenses(ENTRIES, 10)), len(ENTRIES))

    def test_input_is_not_reordered(self):
        before = list(ENTRIES)
        report.top_expenses(ENTRIES, 3)
        self.assertEqual(list(ENTRIES), before)


class InRangeTests(unittest.TestCase):
    def test_includes_the_start_date(self):
        found = report.in_range(ENTRIES, date(2026, 3, 1), date(2026, 3, 5))
        self.assertIn(ENTRIES[0], found)

    def test_includes_the_end_date(self):
        found = report.in_range(ENTRIES, date(2026, 3, 20), date(2026, 3, 31))
        self.assertIn(ENTRIES[4], found)

    def test_excludes_dates_outside(self):
        found = report.in_range(ENTRIES, date(2026, 3, 3), date(2026, 3, 10))
        self.assertEqual(found, (ENTRIES[2],))


if __name__ == "__main__":
    unittest.main()
