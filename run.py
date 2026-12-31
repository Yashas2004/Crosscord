"""Milestone 1: `python run.py dev` runs 2 practice rounds on Dec 18 news."""
import json
import sys
from pathlib import Path

from dotenv import load_dotenv

import llm
from check_puzzle import check
from creator import create_puzzle
from learner import learn, new_policy
from metric import evaluate
from news import get_news
from player import PERSONAS, play

DEV_DAYS = ["2026-12-18", "2026-12-18"]  # development only; never a round, eval or final day


def run_rounds(days, name, folder):
    policy = new_policy()
    save(folder / "policy_v0.json", policy)
    for i, day in enumerate(days, start=1):
        print(f"{name}-{i} ({day}) using policy v{policy['version']}")
        articles = get_news(day)
        puzzle, words = create_puzzle(f"{name}-{i}", day, articles, policy, explore=True)
        for persona in PERSONAS:
            puzzle["plays"].append(play(persona, articles, words))

        errors = check(puzzle)
        if errors:
            raise SystemExit(f"{name}-{i} failed check_puzzle: {errors}")
        save(folder / f"{name}-{i}.json", puzzle)
        print("  PASS", evaluate(puzzle["plays"]))

        policy = learn(policy, words, puzzle["plays"])
        save(folder / f"policy_v{policy['version']}.json", policy)


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    load_dotenv()
    if sys.argv[1:] != ["dev"]:
        raise SystemExit("Usage: python run.py dev")
    run_rounds(DEV_DAYS, "dev", Path("output/dev"))
    print("API usage this run:", llm.usage or "none, everything came from cache")
