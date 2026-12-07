"""Checks for the starter itself: the legacy quirks and the two scripts.

These keep passing while you migrate modules. They never call Claude.
"""
import json
import subprocess
import sys
import unittest
from pathlib import Path

import legacy

ROOT = Path(__file__).resolve().parent.parent


def script(*args):
    return subprocess.run([sys.executable, "-B", *args], cwd=ROOT, capture_output=True, text=True)


class LegacyQuirksTest(unittest.TestCase):
    def test_clamp_swaps_reversed_bounds(self):
        self.assertEqual(legacy.clamp(50, 30, 0), 30)

    def test_first_accepts_any_iterable(self):
        self.assertEqual(legacy.first(n for n in (7, 8)), 7)
        self.assertIsNone(legacy.first({}))

    def test_squash_collapses_all_whitespace(self):
        self.assertEqual(legacy.squash(" a\t b\n"), "a b")

    def test_to_int_falls_back_to_default(self):
        self.assertEqual(legacy.to_int(" 4 "), 4)
        self.assertEqual(legacy.to_int("n/a"), 0)
        self.assertEqual(legacy.to_int(None, 9), 9)


class ScriptsTest(unittest.TestCase):
    def test_verify_reports_every_module(self):
        report = json.loads(script("verify.py", "--json").stdout)
        self.assertEqual(len(report["modules"]), 10)
        for checks in report["modules"].values():
            self.assertIsNone(checks["behaviour"])

    def test_dry_run_prints_one_command_per_unfinished_module(self):
        done = json.loads(script("verify.py", "--json").stdout)["done"]
        run = script("fanout.py", "--dry-run")
        commands = [line for line in run.stdout.splitlines() if line.startswith("claude -p ")]
        self.assertEqual(run.returncode, 0)
        self.assertEqual(len(commands), 10 - len(done))
        self.assertTrue(all("--max-budget-usd" in c and "--allowedTools" in c for c in commands))


if __name__ == "__main__":
    unittest.main()
