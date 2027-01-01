"""The fixed player. It has no memory, never changes, and never sees answers or sources."""
import json
from pathlib import Path

from llm import PLAYER_MODEL, ask

PERSONAS = {
    "sports_fan": {"topic": "sports", "miss_limit": 3},
    "entertainment_fan": {"topic": "entertainment", "miss_limit": 4},
    "current_affairs_fan": {"topic": "current_affairs", "miss_limit": 6},
}
CONFIDENT = 0.7  # first pass plays only guesses at or above this; the rest are deferred


def build_input(persona, articles, words, solved_ids):
    """Everything the player may see. Words are copied field by field so nothing else leaks."""
    topic = PERSONAS[persona]["topic"]
    full = [{"headline": a["headline"], "body": a["body"]} for a in articles if a["topic"] == topic]
    headlines = [a["headline"] for a in articles if a["topic"] != topic]
    known = known_letters(words, solved_ids)
    clues = []
    for word in words:
        if word["id"] not in solved_ids:
            pattern = "".join(known.get(cell, "?") for cell in cells_of(word))
            clues.append({"id": word["id"], "clue": word["clue"],
                          "length": len(word["answer"]), "pattern": pattern})
    return {"full_articles": full, "headlines_only": headlines, "clues": clues}


def cells_of(word):
    for i in range(len(word["answer"])):
        if word["direction"] == "across":
            yield word["row"], word["col"] + i
        else:
            yield word["row"] + i, word["col"]


def known_letters(words, solved_ids):
    known = {}
    for word in words:
        if word["id"] in solved_ids:
            known.update(zip(cells_of(word), word["answer"]))
    return known


def get_guesses(persona, articles, words, solved_ids, tried_ids, ask_llm):
    """Ask for guesses. Return {word id: (guess, confidence)}, blank if unusable."""
    visible = build_input(persona, articles, words, solved_ids)
    visible["clues"] = [c for c in visible["clues"] if c["id"] not in tried_ids]
    prompt = Path("prompts/play.txt").read_text(encoding="utf-8")
    prompt = prompt.replace("{input}", json.dumps(visible, ensure_ascii=False, indent=1))
    reply = ask_llm(PLAYER_MODEL, prompt, "play")

    guesses = {clue["id"]: ("", 0.0) for clue in visible["clues"]}
    lengths = {clue["id"]: clue["length"] for clue in visible["clues"]}
    for item in reply.get("guesses", []):
        guess = "".join(ch for ch in str(item.get("guess") or "").upper() if "A" <= ch <= "Z")
        if item.get("word") in guesses and len(guess) == lengths[item["word"]]:
            guesses[item["word"]] = (guess, float(item.get("confidence") or 0))
    return guesses


def play(persona, articles, words, ask_llm=ask):
    """One persona plays one puzzle: at most two LLM calls, one attempt per word."""
    limit = PERSONAS[persona]["miss_limit"]
    answers = {word["id"]: word["answer"] for word in words}
    attempts, solved, tried, streak = [], set(), set(), 0

    for this_pass in (1, 2):
        if streak >= limit or len(tried) == len(words):
            break
        guesses = get_guesses(persona, articles, words, solved, tried, ask_llm)
        # Most confident first; blanks have confidence 0 and come last.
        order = sorted(guesses, key=lambda word_id: (-guesses[word_id][1], word_id))
        for word_id in order:
            guess, confidence = guesses[word_id]
            if this_pass == 1 and confidence < CONFIDENT:
                continue  # deferred to pass 2, not a miss
            attempts.append({"word": word_id, "guess": guess})
            tried.add(word_id)
            if guess == answers[word_id]:
                solved.add(word_id)
                streak = 0
            else:
                streak += 1
            if streak >= limit:
                break

    return {"persona": persona, "attempts": attempts,
            "gave_up": streak >= limit, "words_solved": len(solved)}
