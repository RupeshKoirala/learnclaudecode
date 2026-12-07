from legacy import to_int

PARTS = ("major", "minor", "patch")


def parse_version(text):
    pieces = text.strip().lstrip("v").split(".")
    numbers = [to_int(piece) for piece in pieces[:3]]
    return tuple(numbers + [0] * (3 - len(numbers)))


def bump(text, part):
    numbers = list(parse_version(text))
    index = PARTS.index(part)
    numbers[index] += 1
    numbers[index + 1:] = [0] * (2 - index)
    return ".".join(str(n) for n in numbers)
