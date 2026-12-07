#!/usr/bin/env python3
"""PreToolUse hook for every tool. Mission 5.

Contract:
- Append one JSON line per call to
      $CLAUDE_PROJECT_DIR/.claude/logs/tools.jsonl
  with the keys ts, session_id, event, tool, summary.
- summary is the command for Bash, the file_path for file tools, and ""
  for anything else. Never log file contents.
- This hook observes. It must never block: always exit 0, never print to
  stdout, even when stdin is not valid JSON.
"""
import sys

# TODO: implement.
sys.exit(0)
