from legacy import first, squash


def initials(name):
    return "".join(first(word, "").upper() for word in squash(name).split(" "))


def display_name(name):
    return squash(name).title() or "Anonymous"
