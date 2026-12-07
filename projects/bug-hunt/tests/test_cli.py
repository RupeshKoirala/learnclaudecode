import contextlib
import io
import os
import tempfile
import unittest

from tally import cli

LEDGER = """date,category,amount,note
2026-03-02,food,19.99,groceries
2026-03-05,Food,8.29,lunch
2026-03-14,transport,31.50,train
2026-03-20,fun,22.75,board game
"""


def run_cli(*argv):
    """Run the CLI on a temporary copy of LEDGER. Returns (exit_code, stdout)."""
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "ledger.csv")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(LEDGER)
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = cli.main([part.replace("LEDGER", path) for part in argv])
        return code, out.getvalue()


class CliTests(unittest.TestCase):
    def test_summary(self):
        code, out = run_cli("summary", "LEDGER")
        self.assertEqual(code, 0)
        rows = [line.split() for line in out.splitlines()]
        self.assertEqual(
            rows,
            [["food", "28.28"], ["fun", "22.75"], ["transport", "31.50"], ["total", "82.53"]],
        )

    def test_top_shows_n_lines(self):
        code, out = run_cli("top", "LEDGER", "-n", "2")
        self.assertEqual(code, 0)
        self.assertEqual(len(out.splitlines()), 2)

    def test_missing_file_is_exit_code_2(self):
        code, _ = run_cli("summary", "no-such-file.csv")
        self.assertEqual(code, 2)

    def test_no_command_is_exit_code_2(self):
        code, _ = run_cli()
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
