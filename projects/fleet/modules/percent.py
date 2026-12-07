from legacy import clamp


def percent(part, whole):
    if whole == 0:
        return 0.0
    return round(100.0 * part / whole, 1)


def clamp_percent(value):
    return clamp(value, 0, 100)
