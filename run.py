"""Commands: python run.py dev | rounds | eval | final"""
import json
import sys
from pathlib import Path

from dotenv import load_dotenv

import llm
from check_puzzle import check
from creator import create_puzzle
from learner import learn, log_as_markdown, log_entry, new_policy
from metric import evaluate
from news import get_news
from player import PERSONAS, play

DEV_DAYS = ["2026-12-18", "2026-12-18"]  # practice only; never a round, eval or final day
ROUND_DAYS = ["2026-12-24", "2026-12-25", "2026-12-26", "2026-12-27", "2026-12-28"]
EVAL_DAYS = ["2026-12-21", "2026-12-22", "2026-12-23"]
FINAL_DAYS = ["2026-12-29", "2026-12-30", "2026-12-31"]


def make_and_play(puzzle_id, day, policy, explore, seed, folder):
    """Create one puzzle, let all three personas play it, check it and save it."""
    print(f"{puzzle_id} ({day}) using policy v{policy['version']}")
    articles = get_news(day)
    puzzle, words = create_puzzle(puzzle_id, day, articles, policy, explore, seed)
    for persona in PERSONAS:
        puzzle["plays"].append(play(persona, articles, words))
    errors = check(puzzle)
    if errors:
        raise SystemExit(f"{puzzle_id} failed check_puzzle: {errors}")
    save(folder / f"{puzzle_id}.json", puzzle)
    print("  PASS", evaluate(puzzle["plays"]))
    return puzzle, words


def run_rounds(days, name, folder, policy_folder):
    """The learning loop. It always starts from version 0; the cache makes a restart cheap."""
    policy, entries = new_policy(), []
    save(policy_folder / "policy_v0.json", policy)
    for i, day in enumerate(days, start=1):
        puzzle_id = f"{name}-{i}"
        puzzle, words = make_and_play(puzzle_id, day, policy, True, puzzle_id, folder)
        new = learn(policy, puzzle_id, words, puzzle["plays"])
        entries.append(log_entry(puzzle, policy, new))
        policy = new
        save(policy_folder / f"policy_v{policy['version']}.json", policy)
        save(folder / "improvement_log.json", entries)
        (folder / "improvement_log.md").write_text(log_as_markdown(entries), encoding="utf-8")


def run_eval():
    """First and last creator on the same unseen days, words and seeds. Nothing is learned here."""
    result = {}
    for name, version in (("first", 0), ("last", len(ROUND_DAYS))):
        policy, plays = load_policy(version), []
        for i, day in enumerate(EVAL_DAYS, start=1):
            puzzle, _ = make_and_play(f"eval-{name}-{i}", day, policy, False, day, Path("output/eval"))
            plays += puzzle["plays"]
        result[name] = evaluate(plays)
        print(name, result[name])
    save(Path("output/eval/result.json"), result)


def run_final():
    policy = load_policy(len(ROUND_DAYS))
    for i, day in enumerate(FINAL_DAYS, start=1):
        make_and_play(f"final-{i}", day, policy, False, day, Path("output/final"))


def load_policy(version):
    path = Path(f"policies/policy_v{version}.json")
    if not path.exists():
        raise SystemExit("Run `python run.py rounds` first")
    return json.loads(path.read_text(encoding="utf-8"))


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    load_dotenv()
    command = sys.argv[1] if len(sys.argv) == 2 else ""
    try:
        if command == "dev":
            run_rounds(DEV_DAYS, "dev", Path("output/dev"), Path("output/dev"))
        elif command == "rounds":
            run_rounds(ROUND_DAYS, "round", Path("output/rounds"), Path("policies"))
        elif command == "eval":
            run_eval()
        elif command == "final":
            run_final()
        else:
            print(__doc__)
    finally:
        print("API usage this run:")
        for job, counts in llm.usage.items():
            print(f"  {job}: {counts}")
