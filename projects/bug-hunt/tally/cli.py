"""Command-line interface: python3 -m tally <command> <ledger.csv>"""
from __future__ import annotations

import argparse
import sys
from datetime import date

from tally import ledger, report

EXIT_OK = 0
EXIT_USAGE = 2
DEFAULT_TOP = 3
LABEL_WIDTH = 12
AMOUNT_WIDTH = 9


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="tally", description="Summarise a CSV expense ledger.")
    commands = parser.add_subparsers(dest="command", required=True)

    summary = commands.add_parser("summary", help="total per category")
    summary.add_argument("path")

    top = commands.add_parser("top", help="largest expenses")
    top.add_argument("path")
    top.add_argument("-n", type=int, default=DEFAULT_TOP, help="how many to show")

    between = commands.add_parser("range", help="expenses between two dates, inclusive")
    between.add_argument("path")
    between.add_argument("--from", dest="start", type=date.fromisoformat, required=True)
    between.add_argument("--to", dest="end", type=date.fromisoformat, required=True)

    return parser


def money_line(label: str, cents: int) -> str:
    return f"{label:<{LABEL_WIDTH}}{ledger.format_cents(cents):>{AMOUNT_WIDTH}}"


def entry_line(entry: ledger.Entry) -> str:
    return f"{entry.day.isoformat()}  {money_line(entry.category, entry.amount_cents)}  {entry.note}".rstrip()


def run(args: argparse.Namespace) -> int:
    entries = ledger.load(args.path)
    if args.command == "summary":
        for category, cents in report.totals_by_category(entries).items():
            print(money_line(category, cents))
        print(money_line("total", report.grand_total(entries)))
    elif args.command == "top":
        for entry in report.top_expenses(entries, args.n):
            print(entry_line(entry))
    elif args.command == "range":
        for entry in report.in_range(entries, args.start, args.end):
            print(entry_line(entry))
    return EXIT_OK


def main(argv: list[str]) -> int:
    """Run the CLI and return an exit code instead of raising."""
    try:
        args = build_parser().parse_args(argv)
    except SystemExit as stop:
        return int(stop.code or 0)
    try:
        return run(args)
    except (OSError, ledger.LedgerError) as err:
        print(f"tally: {err}", file=sys.stderr)
        return EXIT_USAGE
