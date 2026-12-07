#!/usr/bin/env python3
"""Project checker for Tidepool. Usage: python3 tools/check.py FILE [FILE...]

Exits 0 when every file passes, 1 when any file has a problem.
Rules: the file must compile, must not indent with tabs, and no line may
be longer than 100 characters.
"""
import sys

MAX_LINE = 100


def problems(path):
    try:
        with open(path, encoding="utf-8") as handle:
            source = handle.read()
    except OSError as error:
        return ["%s: cannot read file (%s)" % (path, error)]
    found = []
    try:
        compile(source, path, "exec")
    except SyntaxError as error:
        found.append("%s:%s: syntax error: %s" % (path, error.lineno, error.msg))
    for number, line in enumerate(source.splitlines(), start=1):
        if line.startswith("\t"):
            found.append("%s:%d: indent with spaces, not tabs" % (path, number))
        if len(line) > MAX_LINE:
            found.append("%s:%d: line longer than %d characters" % (path, number, MAX_LINE))
    return found


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 1
    found = [problem for path in argv[1:] for problem in problems(path)]
    for problem in found:
        print(problem)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
