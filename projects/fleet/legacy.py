"""Deprecated helpers. Every module in modules/ must stop importing this file.

The helpers have quirks that callers rely on. A migration that drops a quirk
changes behaviour, and verify.py will catch it.
"""


def clamp(value, lo, hi):
    # Quirk: bounds given in the wrong order are swapped, not rejected.
    if lo > hi:
        lo, hi = hi, lo
    return max(lo, min(hi, value))


def first(items, default=None):
    # Quirk: works on any iterable, including generators and dicts.
    for item in items:
        return item
    return default


def squash(text):
    # Quirk: collapses every run of whitespace (tabs, newlines) and trims.
    return " ".join(text.split())


def to_int(text, default=0):
    # Quirk: bad input returns the default instead of raising.
    try:
        return int(str(text).strip())
    except (ValueError, TypeError):
        return default
