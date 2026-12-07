import unittest
from datetime import date

from tally import ledger


class ParseAmountTests(unittest.TestCase):
    def test_whole_number(self):
        self.assertEqual(ledger.parse_amount("12"), 1200)

    def test_two_decimals(self):
        self.assertEqual(ledger.parse_amount("12.50"), 1250)

    def test_surrounding_spaces_are_ignored(self):
        self.assertEqual(ledger.parse_amount(" 7.25 "), 725)

    def test_every_cent_survives(self):
        self.assertEqual(ledger.parse_amount("19.99"), 1999)
        self.assertEqual(ledger.parse_amount("0.29"), 29)

    def test_rejects_text(self):
        with self.assertRaises(ledger.LedgerError):
            ledger.parse_amount("twelve")

    def test_rejects_negative(self):
        with self.assertRaises(ledger.LedgerError):
            ledger.parse_amount("-3.00")


class ParseRowTests(unittest.TestCase):
    def test_basic_row(self):
        entry = ledger.parse_row(["2026-03-04", "food", "12.50", "lunch"])
        self.assertEqual(entry, ledger.Entry(date(2026, 3, 4), "food", 1250, "lunch"))

    def test_note_is_optional(self):
        self.assertEqual(ledger.parse_row(["2026-03-04", "food", "3"]).note, "")

    def test_category_is_normalised(self):
        entry = ledger.parse_row(["2026-03-04", "  Food ", "3"])
        self.assertEqual(entry.category, "food")

    def test_rejects_bad_date(self):
        with self.assertRaises(ledger.LedgerError):
            ledger.parse_row(["04/03/2026", "food", "3"])


class LoadLinesTests(unittest.TestCase):
    def test_skips_header_and_blank_lines(self):
        text = ["date,category,amount,note\n", "\n", "2026-03-04,food,3,tea\n"]
        self.assertEqual(len(ledger.load_lines(text)), 1)

    def test_error_names_the_line(self):
        text = ["date,category,amount\n", "2026-03-04,food,3\n", "2026-03-05,food,oops\n"]
        with self.assertRaises(ledger.LedgerError) as caught:
            ledger.load_lines(text)
        self.assertIn("line 3", str(caught.exception))


class FormatCentsTests(unittest.TestCase):
    def test_pads_cents(self):
        self.assertEqual(ledger.format_cents(1205), "12.05")

    def test_zero(self):
        self.assertEqual(ledger.format_cents(0), "0.00")


if __name__ == "__main__":
    unittest.main()
