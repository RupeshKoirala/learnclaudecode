#!/usr/bin/env python3
"""PreToolUse hook for Bash. Mission 1.

Contract (see ../../../README.md):
- Read one JSON object from stdin.
- If tool_name is not "Bash": exit 0 and print nothing.
- Deny (print the PreToolUse JSON decision, exit 0) when the command
  1. runs rm with both a recursive and a force flag,
  2. pipes curl or wget into sh or bash,
  3. runs git push with --force or -f.
- Ask (permissionDecision "ask") for any other git push,
  including --force-with-lease.
- Otherwise: exit 0 and print nothing.
"""
import sys

# TODO: implement. Until then this hook lets everything through.
sys.exit(0)
