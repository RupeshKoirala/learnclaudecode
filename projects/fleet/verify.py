#!/usr/bin/env python3
"""Check which modules have finished the legacy migration.

A module is done when all five checks pass:

  legacy     it no longer imports legacy.py
  docs       the module and every public function have a docstring
  hints      every public function has full type hints (arguments and return)
  tests      tests/test_<module>.py exists, has 2+ tests, avoids legacy, and passes
  behaviour  the pinned input/output cases below still hold

Usage:
  python3 verify.py                  check every module, print a table
  python3 verify.py --module slug    check one module (repeatable)
  python3 verify.py --json           machine-readable output
  python3 verify.py --root DIR       check another checkout, such as a worktree

Exit status is 0 only when every checked module passes.
"""
import argparse
import ast
import importlib
import json
import os
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True

CHECKS = ("legacy", "docs", "hints", "tests", "behaviour")

# (function, arguments, expected result). These pin the current behaviour,
# including the quirks inherited from legacy.py. Do not edit them to make a
# migration pass: fix the module instead.
GOLDEN = {
    "textstats": [
        ("word_count", ("  a  b\tc\n",), 3),
        ("word_count", ("   ",), 0),
        ("longest_word", ("a bbb cc",), "bbb"),
        ("longest_word", ("",), ""),
    ],
    "slug": [
        ("slugify", ("  Hello,   World!  ",), "hello-world"),
        ("slugify", ("A\tB",), "a-b"),
        ("slugify", ("",), ""),
    ],
    "percent": [
        ("percent", (1, 3), 33.3),
        ("percent", (5, 0), 0.0),
        ("clamp_percent", (150,), 100),
        ("clamp_percent", (-5,), 0),
    ],
    "csvline": [
        ("split_line", (" a ,  b  c ,d",), ["a", "b c", "d"]),
        ("split_line", ("  ",), []),
        ("join_line", (["a ", 2, " b  c"],), "a,2,b c"),
    ],
    "durations": [
        ("parse_duration", ("1h30m",), 5400),
        ("parse_duration", (" 2M5s ",), 125),
        ("parse_duration", ("xm",), 0),
        ("format_duration", (3725,), "1h02m05s"),
        ("format_duration", ("90",), "0h01m30s"),
        ("format_duration", ("oops",), "0h00m00s"),
    ],
    "temperature": [
        ("c_to_f", (100,), 212.0),
        ("f_to_c", (32,), 0.0),
        ("clamp_celsius", (50, 30, 0), 30),
        ("clamp_celsius", (-500, -300, 0), -273.15),
    ],
    "inventory": [
        ("restock_needed", ("3", 10), 7),
        ("restock_needed", (12, 10), 0),
        ("restock_needed", ("n/a", " 4 "), 4),
        ("first_empty", ({"a": 2, "b": "0", "c": 0},), "b"),
        ("first_empty", ({"a": 1},), None),
    ],
    "scores": [
        ("grade", (95,), "A"),
        ("grade", (140,), "A"),
        ("grade", (-3,), "F"),
        ("grade", (60,), "D"),
        ("average", ([50, 150],), 75.0),
        ("average", ([],), 0.0),
    ],
    "initials": [
        ("initials", ("  ada   lovelace ",), "AL"),
        ("initials", ("",), ""),
        ("display_name", (" grace  HOPPER",), "Grace Hopper"),
        ("display_name", ("  ",), "Anonymous"),
    ],
    "version": [
        ("parse_version", ("v1.2",), (1, 2, 0)),
        ("parse_version", ("1.x.3",), (1, 0, 3)),
        ("parse_version", ("1.2.3.4",), (1, 2, 3)),
        ("bump", ("1.2.3", "minor"), "1.3.0"),
        ("bump", ("v0.9", "major"), "1.0.0"),
        ("bump", ("1.2.3", "patch"), "1.2.4"),
    ],
}


def imports_legacy(tree):
    for node in ast.walk(tree):
        if isinstance(node, ast.Import) and any(a.name.split(".")[0] == "legacy" for a in node.names):
            return True
        if isinstance(node, ast.ImportFrom) and (node.module or "").split(".")[0] == "legacy":
            return True
    return False


def public_functions(tree):
    return [n for n in tree.body if isinstance(n, ast.FunctionDef) and not n.name.startswith("_")]


def missing_hints(func):
    a = func.args
    params = a.posonlyargs + a.args + a.kwonlyargs + [p for p in (a.vararg, a.kwarg) if p]
    missing = [p.arg for p in params if p.annotation is None]
    if func.returns is None:
        missing.append("return")
    return missing


def check_tests(root, name):
    path = root / "tests" / f"test_{name}.py"
    if not path.exists():
        return f"tests/test_{name}.py is missing"
    tree = ast.parse(path.read_text())
    if imports_legacy(tree):
        return "the test file imports legacy"
    count = sum(isinstance(n, ast.FunctionDef) and n.name.startswith("test") for n in ast.walk(tree))
    if count < 2:
        return f"only {count} test method(s), need at least 2"
    run = subprocess.run(
        [sys.executable, "-B", "-m", "unittest", f"tests.test_{name}"],
        cwd=root, capture_output=True, text=True, timeout=120,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
    )
    if run.returncode != 0:
        tail = (run.stderr.strip().splitlines() or ["no output"])[-1]
        return f"unittest failed: {tail}"
    return None


def check_behaviour(name):
    try:
        module = importlib.import_module(f"modules.{name}")
    except Exception as exc:  # a broken module must fail the check, not crash verify
        return f"import failed: {exc!r}"
    for func, args, expected in GOLDEN[name]:
        try:
            got = getattr(module, func)(*args)
        except Exception as exc:
            return f"{func}{args!r} raised {exc!r}"
        if got != expected or type(got) is not type(expected):
            return f"{func}{args!r} returned {got!r}, expected {expected!r}"
    return None


def check_module(root, name):
    """Return {check: None if it passed, otherwise a short reason}."""
    tree = ast.parse((root / "modules" / f"{name}.py").read_text())
    funcs = public_functions(tree)
    undocumented = [f.name for f in funcs if not ast.get_docstring(f)]
    if not ast.get_docstring(tree):
        undocumented.insert(0, "module")
    unhinted = [f"{f.name}({', '.join(m)})" for f in funcs if (m := missing_hints(f))]
    return {
        "legacy": "still imports legacy" if imports_legacy(tree) else None,
        "docs": f"no docstring: {', '.join(undocumented)}" if undocumented else None,
        "hints": f"missing hints: {'; '.join(unhinted)}" if unhinted else None,
        "tests": check_tests(root, name),
        "behaviour": check_behaviour(name),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Check migration status of each module.")
    parser.add_argument("--root", default=Path(__file__).resolve().parent, type=Path)
    parser.add_argument("--module", action="append", choices=sorted(GOLDEN), help="repeatable")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    root = args.root.resolve()
    sys.path.insert(0, str(root))
    names = args.module or sorted(GOLDEN)
    report = {name: check_module(root, name) for name in names}
    done = [name for name, checks in report.items() if not any(checks.values())]

    if args.json:
        print(json.dumps({"root": str(root), "done": done, "modules": report}, indent=2))
    else:
        print(f"{'module':<12} " + " ".join(f"{c:<9}" for c in CHECKS))
        for name, checks in report.items():
            print(f"{name:<12} " + " ".join(f"{'FAIL' if checks[c] else 'ok':<9}" for c in CHECKS))
            for check, reason in checks.items():
                if reason:
                    print(f"  - {check}: {reason}")
        print(f"\n{len(done)}/{len(names)} modules done")
    return 0 if len(done) == len(names) else 1


if __name__ == "__main__":
    sys.exit(main())
