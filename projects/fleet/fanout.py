#!/usr/bin/env python3
"""Fan one headless Claude Code prompt out over every unfinished module.

  python3 fanout.py --dry-run               print the commands, call nothing
  python3 fanout.py --modules slug,percent  run two modules
  python3 fanout.py --jobs 4                run every unfinished module, 4 at a time
  python3 fanout.py --worktrees --jobs 4    same, one git worktree and branch per module

The mechanics are done. The policy is yours: write prompts/migrate.md
(Mission 2) and set the POLICY block below (Mission 3).
"""
import argparse
import json
import shlex
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROMPT_FILE = ROOT / "prompts" / "migrate.md"
RESULTS = ROOT / "results"

# --- POLICY: edit in Mission 3 ---------------------------------------------
# "{module}" is replaced with the module name in every entry and in the prompt.
# The starter values are deliberately too tight to finish the job.
ALLOWED_TOOLS = ["Read"]          # TODO(mission 3): permission rules for one module
PERMISSION_MODE = "dontAsk"       # deny anything the rules above do not allow
MAX_TURNS = 5                     # TODO(mission 3): enough turns for edit + test + fix
MAX_BUDGET_USD = 0.10             # TODO(mission 3): per-run cap, with headroom
EXTRA_ARGS = []                   # for example ["--bare"] or ["--model", "sonnet"]
# -----------------------------------------------------------------------------


def run(cmd, cwd, **kwargs):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, **kwargs)


def verify(root, module=None):
    """Return verify.py's JSON report for a checkout."""
    cmd = [sys.executable, "-B", str(ROOT / "verify.py"), "--root", str(root), "--json"]
    return json.loads(run(cmd + (["--module", module] if module else []), ROOT).stdout)


def build_command(module, prompt, args):
    cmd = ["claude", "-p", prompt.replace("{module}", module),
           "--output-format", "json",
           "--permission-mode", PERMISSION_MODE,
           "--max-turns", str(args.max_turns),
           "--max-budget-usd", str(args.max_budget_usd)]
    cmd += EXTRA_ARGS
    # --allowedTools takes a list, so it goes last and the prompt stays right after -p.
    return cmd + ["--allowedTools"] + [rule.replace("{module}", module) for rule in ALLOWED_TOOLS]


def worktree_plan(module):
    """Return (git command that creates the worktree, directory Claude runs in)."""
    top = Path(run(["git", "rev-parse", "--show-toplevel"], ROOT, check=True).stdout.strip())
    prefix = run(["git", "rev-parse", "--show-prefix"], ROOT, check=True).stdout.strip()
    path = top / ".claude" / "worktrees" / f"fleet-{module}"
    return ["git", "worktree", "add", "-b", f"fleet/{module}", str(path), "HEAD"], path / prefix


def process(module, prompt, args):
    """Run one module end to end and return its summary row."""
    cwd = worktree_plan(module)[1] if args.worktrees else ROOT
    proc = run(build_command(module, prompt, args), cwd, stdin=subprocess.DEVNULL)
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / f"{module}.json").write_text(proc.stdout or proc.stderr)
    try:
        result = json.loads(proc.stdout)
    except ValueError:  # bad flag, crash, or killed: there is no result object
        result = {"is_error": True, "subtype": f"no JSON (exit {proc.returncode})"}
    done = module in verify(cwd, module)["done"]
    if done and args.worktrees:  # the script owns git; the agent never needs git permissions
        run(["git", "add", "-A"], cwd, check=True)
        run(["git", "commit", "-m", f"Migrate {module} off legacy"], cwd, check=True)
    return {
        "module": module,
        "verified": "yes" if done else "NO",
        # A result can say subtype "success" and still have is_error true (an API error, a refusal).
        "result": "error" if result.get("is_error") else result.get("subtype", "?"),
        "exit": proc.returncode,
        "turns": result.get("num_turns", 0),
        "cost_usd": result.get("total_cost_usd") or 0.0,
        "denials": len(result.get("permission_denials") or []),
    }


def summarize(rows):
    cols = ["module", "verified", "result", "exit", "turns", "cost_usd", "denials"]
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for row in sorted(rows, key=lambda r: r["module"]):
        cells = [f"{row[c]:.4f}" if c == "cost_usd" else str(row[c]) for c in cols]
        lines.append("| " + " | ".join(cells) + " |")
    lines.append(f"\nTotal estimated cost: ${sum(r['cost_usd'] for r in rows):.4f}")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dry-run", action="store_true", help="print commands, call nothing")
    parser.add_argument("--modules", help="comma-separated names (default: every unfinished module)")
    parser.add_argument("--jobs", type=int, default=2, help="parallel runs (default 2)")
    parser.add_argument("--worktrees", action="store_true", help="one git worktree per module")
    parser.add_argument("--max-turns", type=int, default=MAX_TURNS)
    parser.add_argument("--max-budget-usd", type=float, default=MAX_BUDGET_USD)
    args = parser.parse_args(argv)

    prompt = PROMPT_FILE.read_text()
    status = verify(ROOT)
    wanted = args.modules.split(",") if args.modules else sorted(status["modules"])
    unknown = sorted(set(wanted) - set(status["modules"]))
    if unknown:
        parser.error(f"unknown module(s): {', '.join(unknown)}")
    todo = [m for m in wanted if m not in status["done"]]
    print(f"{len(todo)} module(s) to do, {len(wanted) - len(todo)} already done", file=sys.stderr)

    if args.dry_run:
        for module in todo:
            print(f"# {module}")
            cmd = build_command(module, "<prompts/migrate.md>", args)
            if args.worktrees:
                add_cmd, cwd = worktree_plan(module)
                print(shlex.join(add_cmd))
                print(f"cd {shlex.quote(str(cwd))} && {shlex.join(cmd)}")
            else:
                print(shlex.join(cmd))
        return 0

    if "TODO" in prompt:
        sys.exit("prompts/migrate.md still contains TODO. Write the prompt first (Mission 2).")
    if not shutil.which("claude"):
        sys.exit("claude is not on PATH.")
    if not todo:
        return 0
    if args.worktrees:  # created one at a time: parallel "git worktree add" can collide on git's locks
        for add_cmd, cwd in map(worktree_plan, todo):
            if not cwd.exists():
                run(add_cmd, ROOT, check=True)
    with ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
        rows = list(pool.map(lambda m: process(m, prompt, args), todo))
    table = summarize(rows)
    (RESULTS / "summary.md").write_text(table + "\n")
    print(table)
    return 0 if all(r["verified"] == "yes" for r in rows) else 1


if __name__ == "__main__":
    sys.exit(main())
