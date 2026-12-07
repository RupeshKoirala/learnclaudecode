#!/usr/bin/env python3
"""PostToolUse hook for Edit and Write. Mission 3.

Contract:
- Only act on tool_input.file_path values that end in .py, exist, and are
  inside the project (the CLAUDE_PROJECT_DIR environment variable).
- Run the project checker on that one file:
      python3 tools/check.py <file>      (from the project directory)
- Checker passes: exit 0, print nothing.
- Checker fails: exit 0 and print one JSON object
      {"decision": "block", "reason": "<the checker output>"}
  so Claude sees the problems next to the tool result.
"""
import sys

# TODO: implement.
sys.exit(0)
