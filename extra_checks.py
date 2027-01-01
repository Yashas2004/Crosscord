"""Measurements on the finished puzzles: python extra_checks.py predict | plays

predict  what the solve-rate table expected for each puzzle, against what happened. No API calls,
         but it replays the creator, so it needs the cache of the original run.
plays    plays the eval puzzles a second time, and shows every puzzle to the player without news.

Nothing here changes a puzzle, a policy or a score.
"""
import hashlib
import json
import sys
from pathlib import Path

from dotenv import load_dotenv

import llm
from creator import create_puzzle
from learner import cell_name, rate
from metric import evaluate
from news import get_news
from player import PERSONAS, get_guesses, play
from run import EVAL_DAYS, FINAL_DAYS, ROUND_DAYS, load_policy, save


def all_puzzles():
    """(id, day, policy version, explore, seed, folder) for all 14, exactly as run.py made them."""
    listed = []
    for i, day in enumerate(ROUND_DAYS, start=1):
        listed.append((f"round-{i}", day, i - 1, True, f"round-{i}", "rounds"))
    for name, version in (("first", 0), ("last", 5)):
        for i, day in enumerate(EVAL_DAYS, start=1):
            listed.append((f"eval-{name}-{i}", day, version, False, day, "eval"))
    for i, day in enumerate(FINAL_DAYS, start=1):
        listed.append((f"final-{i}", day, 5, False, day, "final"))
    return listed


def read_puzzle(puzzle_id, folder):
    return json.loads(Path(f"output/{folder}/{puzzle_id}.json").read_text(encoding="utf-8"))


def no_calls(model, prompt, job):
    raise SystemExit("A model reply is not in the cache, so this puzzle cannot be replayed")


def predict():
    llm.call_with_retries = no_calls  # the replay may only read the cache
    rows = []
    for puzzle_id, day, version, explore, seed, folder in all_puzzles():
        saved, policy = read_puzzle(puzzle_id, folder), load_policy(version)
        puzzle, words = create_puzzle(puzzle_id, day, get_news(day), policy, explore, seed)
        if puzzle["words"] != saved["words"]:
            raise SystemExit(f"{puzzle_id}: the replay differs from the saved puzzle")
        expected = {persona: round(sum(rate(policy, cell_name(persona, word, word["level"]))
                                       for word in words), 1) for persona in PERSONAS}
        rows.append({"puzzle": puzzle_id, "policy": version, "expected": expected,
                     "actual": {p["persona"]: p["words_solved"] for p in saved["plays"]},
                     "headline_answers": sum(word["in_headline"] for word in words),
                     "levels": {word["id"]: word["level"] for word in words}})
        print(puzzle_id, list(expected.values()), list(rows[-1]["actual"].values()))
    save(Path("output/predictions.json"), rows)


def ask_again(model, prompt, job):
    """Like llm.ask, but it never reads the original reply. Its own replies are cached separately."""
    path = Path("cache/again") / (hashlib.sha256(prompt.encode()).hexdigest()[:24] + ".json")
    if not path.exists():
        save(path, llm.call_with_retries(model, prompt, job))
    return json.loads(path.read_text(encoding="utf-8"))


def more_plays():
    """Every result is saved, whatever it shows."""
    repeats, without_news = [], []
    for puzzle_id, day, _, _, _, folder in all_puzzles():
        puzzle = read_puzzle(puzzle_id, folder)
        if folder == "eval":
            plays = [play(persona, get_news(day), puzzle["words"], ask_again) for persona in PERSONAS]
            repeats.append({"puzzle": puzzle_id, "plays": plays,
                            "first_time": [p["words_solved"] for p in puzzle["plays"]],
                            "second_time": [p["words_solved"] for p in plays]})
            print(puzzle_id, repeats[-1]["first_time"], repeats[-1]["second_time"])
        # No articles, no headlines, no crossing letters: whatever it solves, it already knew.
        guesses = get_guesses("sports_fan", [], puzzle["words"], set(), set(), ask_again)
        known = [word["answer"] for word in puzzle["words"] if guesses[word["id"]][0] == word["answer"]]
        without_news.append({"puzzle": puzzle_id, "solved": len(known), "answers": known,
                             "guesses": {word_id: guess for word_id, (guess, _) in guesses.items()}})
        print(puzzle_id, "without news:", known)
    summary = {name: evaluate([p for row in repeats if name in row["puzzle"] for p in row["plays"]])
               for name in ("first", "last")}
    save(Path("output/extra_checks.json"),
         {"eval_played_again": repeats, "eval_played_again_summary": summary, "without_news": without_news})
    print(summary, llm.usage)


if __name__ == "__main__":
    load_dotenv()
    command = sys.argv[1] if len(sys.argv) == 2 else ""
    if command == "predict":
        predict()
    elif command == "plays":
        more_plays()
    else:
        print(__doc__)
