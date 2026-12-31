"""The success metric. Fixed before any round runs, so it cannot be bent to fit results."""
LOW, HIGH = 5, 6


def distance(solved):
    """How far one score is from the 5-6 band. 5 and 6 are 0, 4 and 7 are 1."""
    if solved < LOW:
        return LOW - solved
    if solved > HIGH:
        return solved - HIGH
    return 0


def evaluate(plays):
    """Summarise any number of plays (3 for one puzzle, 9 for three puzzles)."""
    distances = [distance(play["words_solved"]) for play in plays]
    return {
        "scores": [[play["persona"], play["words_solved"]] for play in plays],
        "in_band": distances.count(0),
        "out_of": len(distances),
        "mean_distance": round(sum(distances) / len(distances), 3),
    }
