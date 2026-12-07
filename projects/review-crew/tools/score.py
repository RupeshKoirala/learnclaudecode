#!/usr/bin/env python3
"""Score a review report against the sealed answer key without spoiling it.

Usage:
    python3 tools/score.py reports/crew.md           # counts per category
    python3 tools/score.py reports/crew.md --ids     # also list the issue ids you found
    python3 tools/score.py --reveal                  # print the full answer key
"""
import argparse
import base64
import json
import re
import sys
from pathlib import Path

SEALED = Path(__file__).resolve().parent.parent / "ISSUES.sealed"

# One finding per chunk: blank lines, list items, table rows and headings start a new chunk.
CHUNK_BREAK = re.compile(r"\n\s*\n|\n(?=\s*(?:[-*+]\s|\d+[.)]\s|\||#))")


def load_key():
    try:
        return json.loads(base64.b64decode(SEALED.read_text(encoding="utf-8")))
    except (OSError, ValueError) as error:
        sys.exit(f"cannot read answer key {SEALED}: {error}")


def found_ids(report_text, issues):
    # ponytail: keyword match per chunk, so a vague chunk naming the right file can
    # score by luck and an unusual phrasing can miss. Read --reveal for the final word.
    chunks = [chunk.lower() for chunk in CHUNK_BREAK.split(report_text)]
    found = set()
    for issue in issues:
        filename = issue["file"].rsplit("/", 1)[-1].lower()
        for chunk in chunks:
            if filename in chunk and any(word in chunk for word in issue["keywords"]):
                found.add(issue["id"])
                break
    return found


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("report", nargs="?", help="Markdown or text report to score")
    parser.add_argument("--ids", action="store_true", help="list the ids of issues found")
    parser.add_argument("--reveal", action="store_true", help="print the answer key")
    args = parser.parse_args(argv)
    issues = load_key()["issues"]

    if args.reveal:
        for issue in issues:
            print(f"{issue['id']:8} {issue['severity']:6} {issue['file']}:{issue['line']} ({issue['symbol']})")
            print(f"         {issue['summary']}")
        return 0
    if not args.report:
        parser.error("give a report file, or --reveal")
    try:
        text = Path(args.report).read_text(encoding="utf-8")
    except OSError as error:
        sys.exit(f"cannot read report: {error}")

    found = found_ids(text, issues)
    categories = sorted({issue["category"] for issue in issues})
    for category in categories:
        ids = [issue["id"] for issue in issues if issue["category"] == category]
        hits = [issue_id for issue_id in ids if issue_id in found]
        line = f"{category:9} {len(hits)}/{len(ids)}"
        if args.ids and hits:
            line += "  " + " ".join(hits)
        print(line)
    print(f"{'total':9} {len(found)}/{len(issues)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
