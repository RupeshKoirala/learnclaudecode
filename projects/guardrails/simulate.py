#!/usr/bin/env python3
"""Run the hooks in a settings file against a sample payload, offline.

    python3 simulate.py payloads/bash_rm_rf.json
    python3 simulate.py payloads/read_env.json --project sample-repo

This is a teaching aid, not Claude Code. It follows the documented rules for
matchers, exit codes and PreToolUse decision precedence, and it ignores the
`if` field, timeouts, async hooks and every hook type except "command".
"""
import argparse
import json
import os
import re
import subprocess
import sys

EXACT = re.compile(r"^[A-Za-z0-9_\-, |]*$")
PRECEDENCE = ["deny", "defer", "ask", "allow"]


def matches(matcher, value):
    """Documented matcher rule: empty or * matches all; plain names are an
    exact list split on | or ,; anything else is an unanchored regex."""
    if matcher is None or matcher in ("", "*"):
        return True
    if EXACT.match(matcher):
        return value in [part.strip() for part in re.split(r"[|,]", matcher)]
    return re.search(matcher, value) is not None


def match_value(payload):
    """The field each event matches on (tool events and SessionStart only)."""
    if "tool_name" in payload:
        return payload["tool_name"]
    return payload.get("source", "")


def plan(settings, event, value):
    """Return the command handlers that would run for this event and value."""
    handlers = []
    for group in settings.get("hooks", {}).get(event, []):
        if matches(group.get("matcher"), value):
            handlers.extend(h for h in group.get("hooks", []) if h.get("type") == "command")
    return handlers


def load_payload(path, project):
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    return json.loads(text.replace("${PROJECT}", project.replace("\\", "\\\\")))


def run_handler(handler, payload, project):
    env = dict(os.environ, CLAUDE_PROJECT_DIR=project)
    command = handler["command"].replace("${CLAUDE_PROJECT_DIR}", project)
    if "args" in handler:  # exec form: no shell
        argv = [command] + [a.replace("${CLAUDE_PROJECT_DIR}", project) for a in handler["args"]]
        done = subprocess.run(argv, input=json.dumps(payload), capture_output=True,
                              text=True, cwd=project, env=env, timeout=60)
    else:  # shell form
        done = subprocess.run(command, shell=True, input=json.dumps(payload),
                              capture_output=True, text=True, cwd=project, env=env, timeout=60)
    return done.returncode, done.stdout, done.stderr


def decision_of(event, code, stdout):
    """Reduce one hook result to deny / ask / allow / block / None."""
    if code == 2:
        return "deny" if event == "PreToolUse" else "block"
    text = stdout.strip()
    if code != 0 and not text.startswith("{"):
        return None  # non-blocking error
    try:
        data = json.loads(text) if text.startswith("{") else {}
    except ValueError:
        return None
    specific = data.get("hookSpecificOutput", {})
    if event == "PreToolUse":
        return specific.get("permissionDecision")
    return data.get("decision")


def run(settings_path, payload, project):
    with open(settings_path, encoding="utf-8") as handle:
        settings = json.load(handle)
    event = payload["hook_event_name"]
    results = []
    for handler in plan(settings, event, match_value(payload)):
        code, stdout, stderr = run_handler(handler, payload, project)
        results.append({"handler": handler, "exit": code, "stdout": stdout,
                        "stderr": stderr, "decision": decision_of(event, code, stdout)})
    decisions = [r["decision"] for r in results if r["decision"]]
    verdict = next((d for d in PRECEDENCE + ["block"] if d in decisions), None)
    return results, verdict


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("payload")
    parser.add_argument("--project", default="sample-repo")
    args = parser.parse_args()
    project = os.path.abspath(args.project)
    settings_path = os.path.join(project, ".claude", "settings.json")
    if not os.path.exists(settings_path):
        sys.exit("No settings file at %s (you write it in mission 6)." % settings_path)
    payload = load_payload(args.payload, project)
    results, verdict = run(settings_path, payload, project)
    for result in results:
        handler = result["handler"]
        print("-", " ".join([handler["command"]] + handler.get("args", [])))
        print("    exit %d  decision %s" % (result["exit"], result["decision"]))
        for label in ("stdout", "stderr"):
            if result[label].strip():
                print("    %s: %s" % (label, result[label].strip()))
    print("%d hook(s) ran. Combined verdict: %s" % (len(results), verdict or "no decision"))


if __name__ == "__main__":
    main()
