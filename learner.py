"""What the creator learns from play results. Milestone 1: the solve-rate table only."""
from player import PERSONAS


def new_policy():
    """Version 0 has no opinions: every kind of word starts at a solve rate of 0.5."""
    cells = {}
    for access in ("full", "headlines"):
        for place in ("headline", "body"):
            for level in ("direct", "oblique"):
                cells[f"{access}|{place}|{level}"] = {"solved": 0, "tried": 0}
    return {"version": 0, "cells": cells, "lessons": []}


def cell_name(persona, word, level):
    """Which table cell a word belongs to, seen from one persona."""
    access = "full" if word["topic"] == PERSONAS[persona]["topic"] else "headlines"
    place = "headline" if word["in_headline"] else "body"
    return f"{access}|{place}|{level}"


def rate(policy, cell):
    counts = policy["cells"][cell]
    return (counts["solved"] + 1) / (counts["tried"] + 2)


def learn(policy, words, plays):
    """Return the next policy. Words a persona never reached are not counted as misses."""
    cells = {name: dict(counts) for name, counts in policy["cells"].items()}
    by_id = {word["id"]: word for word in words}
    for play in plays:
        for attempt in play["attempts"]:
            word = by_id[attempt["word"]]
            cell = cells[cell_name(play["persona"], word, word["level"])]
            cell["tried"] += 1
            if attempt["guess"] == word["answer"]:
                cell["solved"] += 1
    return {"version": policy["version"] + 1, "cells": cells, "lessons": policy["lessons"]}
