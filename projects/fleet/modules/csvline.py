from legacy import squash


def split_line(line):
    if not line.strip():
        return []
    return [squash(field) for field in line.split(",")]


def join_line(fields):
    return ",".join(squash(str(field)) for field in fields)
