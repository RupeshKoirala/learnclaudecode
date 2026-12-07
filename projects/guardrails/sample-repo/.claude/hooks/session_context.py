#!/usr/bin/env python3
"""SessionStart hook. Mission 4.

Contract:
- Print one JSON object:
      {"hookSpecificOutput": {"hookEventName": "SessionStart",
                              "additionalContext": "<text>"}}
- The text states facts about the project. It must contain
  * the checker command: python3 tools/check.py
  * every open item in TODO.md (lines starting "- [ ]"), not the done ones
  * when the input field source is "compact", a sentence containing the
    word "compaction" (and not otherwise)
- Keep the text at or under 10,000 characters whatever TODO.md contains.
- Exit 0.
"""
import sys

# TODO: implement.
sys.exit(0)
