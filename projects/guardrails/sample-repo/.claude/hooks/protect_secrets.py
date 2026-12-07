#!/usr/bin/env python3
"""PreToolUse hook for Read, Edit, Write and Bash. Mission 2.

Contract:
- Protected paths: a file named .env or .env.<anything> except .env.example,
  anything inside a directory named secrets, and files ending .pem or .key.
- Read / Edit / Write: look at tool_input.file_path. It is absolute and on
  Windows uses backslashes, so normalise separators first.
- Bash: block when any word of tool_input.command is a protected path.
- To block: write a reason containing the word "protected" and the file
  name to stderr and exit 2. Print nothing on stdout.
- Otherwise: exit 0 and print nothing.
"""
import sys

# TODO: implement.
sys.exit(0)
