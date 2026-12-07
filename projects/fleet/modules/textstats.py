from legacy import first, squash


def word_count(text):
    cleaned = squash(text)
    return len(cleaned.split(" ")) if cleaned else 0


def longest_word(text):
    words = sorted(squash(text).split(" "), key=len, reverse=True)
    return first(words, "")
