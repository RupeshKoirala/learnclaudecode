import legacy


def slugify(title):
    cleaned = legacy.squash(title).lower()
    kept = [ch if ch.isalnum() else "-" for ch in cleaned]
    return "-".join(part for part in "".join(kept).split("-") if part)
