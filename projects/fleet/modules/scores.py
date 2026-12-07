from legacy import clamp


def grade(score):
    score = clamp(score, 0, 100)
    for floor, letter in ((90, "A"), (80, "B"), (70, "C"), (60, "D")):
        if score >= floor:
            return letter
    return "F"


def average(scores):
    scores = [clamp(s, 0, 100) for s in scores]
    return round(sum(scores) / len(scores), 2) if scores else 0.0
