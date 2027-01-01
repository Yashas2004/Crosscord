"""What the creator learns from play results: a solve-rate table and a few clue lessons."""
import json
from pathlib import Path

from llm import LESSON_MODEL, ask
from metric import evaluate
from news import words_in
from player import PERSONAS

MAX_LESSONS = 5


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


def learn(policy, puzzle_id, words, plays, ask_llm=ask):
    """Return the next policy. It sees clues, answers and plays, never the articles."""
    return {"version": policy["version"] + 1,
            "cells": update_table(policy, words, plays),
            "lessons": update_lessons(policy, puzzle_id, words, plays, ask_llm)}


def update_table(policy, words, plays):
    """Count solved and tried. Words a persona never reached are not counted as misses."""
    cells = {name: dict(counts) for name, counts in policy["cells"].items()}
    by_id = {word["id"]: word for word in words}
    for play in plays:
        for attempt in play["attempts"]:
            word = by_id[attempt["word"]]
            cell = cells[cell_name(play["persona"], word, word["level"])]
            cell["tried"] += 1
            if attempt["guess"] == word["answer"]:
                cell["solved"] += 1
    return cells


def update_lessons(policy, puzzle_id, words, plays, ask_llm):
    """The LLM rewrites the short lesson list; code decides which lessons are allowed."""
    results = []
    for word in words:
        entry = {"id": f"{puzzle_id}:{word['id']}", "clue": word["clue"],
                 "answer": word["answer"], "level": word["level"]}
        for play in plays:
            guess = [a["guess"] for a in play["attempts"] if a["word"] == word["id"]]
            if not guess:
                entry[play["persona"]] = "gave up before reaching it"
            elif guess[0] == word["answer"]:
                entry[play["persona"]] = "solved"
            else:
                entry[play["persona"]] = f"missed, guessed '{guess[0]}'"
        results.append(entry)
    prompt = Path("prompts/lessons.txt").read_text(encoding="utf-8")
    prompt = prompt.replace("{scores}", json.dumps(evaluate(plays)["scores"]))
    prompt = prompt.replace("{lessons}", json.dumps(policy["lessons"], ensure_ascii=False, indent=1))
    prompt = prompt.replace("{results}", json.dumps(results, ensure_ascii=False, indent=1))
    proposed = ask_llm(LESSON_MODEL, prompt, "lessons").get("lessons", [])
    return allowed_lessons(proposed, policy["lessons"], results)


def allowed_lessons(proposed, old_lessons, results):
    """A lesson must be short, point to real evidence, and contain no puzzle answer."""
    known_ids = {entry["id"] for entry in results}
    for lesson in old_lessons:
        known_ids.update(lesson["evidence"])
    answers = {entry["answer"] for entry in results}
    good = []
    for lesson in proposed:
        text = str(lesson.get("text", "")).strip()
        evidence = [e for e in lesson.get("evidence", []) if e in known_ids]
        if text and evidence and len(text.split()) <= 30 and not answers & set(words_in(text)):
            good.append({"text": text, "evidence": evidence})
    return good[:MAX_LESSONS]


# --- the improvement log ---------------------------------------------------

def log_entry(puzzle, old, new):
    """What happened in one round and what the creator changed because of it."""
    result = evaluate(puzzle["plays"])
    table = {}
    for cell in old["cells"]:
        if old["cells"][cell] != new["cells"][cell]:
            table[cell] = {"rate_before": round(rate(old, cell), 2), "rate_after": round(rate(new, cell), 2),
                           "solved": new["cells"][cell]["solved"], "tried": new["cells"][cell]["tried"]}
    before = [lesson["text"] for lesson in old["lessons"]]
    after = [lesson["text"] for lesson in new["lessons"]]
    return {"round": puzzle["puzzle_id"], "news_date": puzzle["news_date"],
            "policy_used": old["version"], "policy_after": new["version"],
            "words_solved": dict(result["scores"]), "in_band": result["in_band"],
            "mean_distance": result["mean_distance"], "table_changes": table,
            "lessons_added": [text for text in after if text not in before],
            "lessons_removed": [text for text in before if text not in after]}


def log_as_markdown(entries):
    lines = ["# Improvement log", "", "Written by the code. Target: 5 or 6 of 8 words for each persona."]
    for entry in entries:
        lines += ["", f"## {entry['round']} ({entry['news_date']}), policy v{entry['policy_used']}", ""]
        for persona, solved in entry["words_solved"].items():
            lines.append(f"- {persona}: {solved} of 8")
        lines.append(f"- In the 5-6 band: {entry['in_band']} of 3. Mean distance: {entry['mean_distance']}")
        lines += ["", "What the creator changed:", ""]
        for cell, change in entry["table_changes"].items():
            lines.append(f"- Solve rate for `{cell}`: {change['rate_before']} -> {change['rate_after']} "
                         f"({change['solved']} of {change['tried']} solved so far)")
        lines += [f"- Lesson added: {text}" for text in entry["lessons_added"]]
        lines += [f"- Lesson removed: {text}" for text in entry["lessons_removed"]]
    return "\n".join(lines) + "\n"
