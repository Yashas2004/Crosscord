"""The creator: propose words, choose a grid with the policy, write the clues."""
import itertools
import json
import random
import re
from pathlib import Path

from grid import find_grids, number
from learner import cell_name, rate
from llm import CLUE_MODEL, PROPOSE_MODEL, ask
from news import words_in
from player import PERSONAS

TARGET = 5.5        # middle of the 5-6 band
ABOUT_EQUAL = 0.25  # layouts this close to the best count as ties while training


def create_puzzle(puzzle_id, day, articles, policy, explore):
    """Return (puzzle without plays, words with the notes the learner needs)."""
    candidates = propose_words(articles)
    print(f"  {len(candidates)} usable words")
    for attempt in range(3):
        rows, words = choose_layout(candidates, policy, f"{puzzle_id}-{attempt}", explore)
        bad = write_clues(words, articles, policy)
        if not bad:
            return build_puzzle(puzzle_id, day, rows, words, articles), words
        print(f"  no clean clue for {bad}, choosing another grid")
        candidates = [c for c in candidates if c["answer"] not in bad]
    raise SystemExit("Could not write 8 clean clues in 3 tries")


# --- step 1: words ---------------------------------------------------------

def propose_words(articles):
    news = [{key: a[key] for key in ("id", "topic", "headline", "body")} for a in articles]
    prompt = Path("prompts/propose.txt").read_text(encoding="utf-8")
    prompt = prompt.replace("{articles}", json.dumps(news, ensure_ascii=False, indent=1))
    return check_words(ask(PROPOSE_MODEL, prompt).get("words", []), articles)


def check_words(proposed, articles):
    """Keep only words that really appear in the article the LLM named."""
    by_id = {a["id"]: a for a in articles}
    headline_words = {word for a in articles for word in words_in(a["headline"])}
    good, seen = [], set()
    for item in proposed:
        answer = str(item.get("answer", "")).upper()
        article = by_id.get(item.get("article_id"))
        if not article or answer in seen or not re.fullmatch(r"[A-Z]{3,9}", answer):
            continue
        article_words = words_in(article["headline"] + " " + article["body"])
        evidence_words = words_in(str(item.get("evidence", "")))
        quote_is_real = " ".join(evidence_words) in " ".join(article_words)
        if answer in evidence_words and quote_is_real:
            seen.add(answer)
            good.append({"answer": answer, "article_id": article["id"], "topic": article["topic"],
                         "evidence": item["evidence"], "in_headline": answer in headline_words})
    return good


# --- step 2: grid ----------------------------------------------------------

def choose_layout(candidates, policy, seed, explore):
    """Pick the grid and clue levels whose expected solves are closest to the target."""
    layouts = find_grids(candidates, seed)
    if not layouts:
        raise SystemExit("No valid grid found from these words")

    known = look_up(policy)
    options = []  # (distance from target, how often its cells were tried, layout, levels)
    for layout in layouts:
        words = [placed[0] for placed in layout]
        for levels in itertools.product(("direct", "oblique"), repeat=len(words)):
            options.append((*score(words, levels, known), layout, levels))

    best = min(option[0] for option in options)
    slack = ABOUT_EQUAL if explore else 1e-9
    ties = [option for option in options if option[0] <= best + slack]
    if explore:  # prefer the least-tried cells so the table learns about all of them
        least = min(option[1] for option in ties)
        ties = [option for option in ties if option[1] == least]
    _, _, layout, levels = random.Random(seed).choice(ties)

    layout = [({**placed[0], "level": level}, *placed[1:]) for placed, level in zip(layout, levels)]
    return number(layout)


def look_up(policy):
    """Read the table once per kind of word: (topic, in_headline, level) -> rates and tries."""
    known = {}
    for topic in ("sports", "entertainment", "current_affairs"):
        for in_headline in (True, False):
            for level in ("direct", "oblique"):
                word = {"topic": topic, "in_headline": in_headline}
                cells = [cell_name(persona, word, level) for persona in PERSONAS]
                rates = [rate(policy, cell) for cell in cells]
                known[topic, in_headline, level] = rates, sum(policy["cells"][c]["tried"] for c in cells)
    return known


def score(words, levels, known):
    """How far the expected solves are from the target, and how often these cells were tried."""
    facts = [known[word["topic"], word["in_headline"], level] for word, level in zip(words, levels)]
    expected = [sum(persona_rates) for persona_rates in zip(*(rates for rates, _ in facts))]
    return sum(abs(solves - TARGET) for solves in expected), sum(tried for _, tried in facts)


# --- step 3: clues ---------------------------------------------------------

def write_clues(words, articles, policy):
    """Add a clue to every word. Return the answers still without a clean clue."""
    todo, problems = words, {}
    for _ in range(2):  # first try, then one retry for the clues that failed
        clues = ask_for_clues(todo, articles, policy, problems)
        problems = {}
        for word in todo:
            word["clue"] = str(clues.get(word["id"], "")).strip()
            problem = clue_problem(word["clue"], word["answer"])
            if problem:
                problems[word["id"]] = f"'{word['clue']}' was rejected: {problem}"
        todo = [word for word in todo if word["id"] in problems]
        if not todo:
            return []
    return [word["answer"] for word in todo]


def ask_for_clues(words, articles, policy, problems):
    by_id = {a["id"]: a for a in articles}
    entries = []
    for word in words:
        entry = {"id": word["id"], "answer": word["answer"], "level": word["level"],
                 "headline": by_id[word["article_id"]]["headline"], "fact": word["evidence"]}
        if word["id"] in problems:
            entry["last_try"] = problems[word["id"]]
        entries.append(entry)
    lessons = "\n".join("- " + lesson["text"] for lesson in policy["lessons"]) or "- none yet"
    prompt = Path("prompts/clue.txt").read_text(encoding="utf-8")
    prompt = prompt.replace("{lessons}", lessons)
    prompt = prompt.replace("{words}", json.dumps(entries, ensure_ascii=False, indent=1))
    reply = ask(CLUE_MODEL, prompt)
    return {item.get("id"): item.get("clue", "") for item in reply.get("clues", [])}


def clue_problem(clue, answer):
    """Return why a clue is unusable, or an empty string if it is fine."""
    count = len(clue.split())
    if count < 4 or count > 16:
        return "use 4 to 16 words"
    if answer in "".join(words_in(clue)):
        return "it contains the answer"
    stem = answer[:max(4, len(answer) - 2)]
    for word in words_in(clue):
        if word.startswith(stem) or (len(word) >= 4 and answer.startswith(word)):
            return f"{word} is too close to the answer"
    return ""


# --- step 4: the puzzle file ----------------------------------------------

def build_puzzle(puzzle_id, day, rows, words, articles):
    by_id = {a["id"]: a for a in articles}
    listed = []
    for word in words:
        article = by_id[word["article_id"]]
        entry = {key: word[key] for key in ("id", "direction", "row", "col", "answer", "clue", "topic")}
        entry["source"] = {"title": article["headline"], "url": article["url"],
                           "published_date": article["published_date"]}
        listed.append(entry)
    return {"puzzle_id": puzzle_id, "news_date": day, "grid": rows, "words": listed, "plays": []}
