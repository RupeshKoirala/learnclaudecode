from legacy import to_int

UNITS = {"h": 3600, "m": 60, "s": 1}


def parse_duration(text):
    total, digits = 0, ""
    for ch in text.strip().lower():
        if ch in UNITS:
            total += to_int(digits) * UNITS[ch]
            digits = ""
        else:
            digits += ch
    return total


def format_duration(seconds):
    seconds = to_int(seconds)
    hours, rest = divmod(seconds, 3600)
    minutes, secs = divmod(rest, 60)
    return f"{hours}h{minutes:02d}m{secs:02d}s"
