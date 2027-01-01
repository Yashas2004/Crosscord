"""The creator: propose words, write and check clues, then choose a grid with the policy."""
import itertools
import json
import random
import re
from pathlib import Path

from grid import find_grids, number
from learner import cell_name, rate
from llm import BLIND_MODEL, CLUE_MODEL, FACT_MODEL, PROPOSE_MODEL, ask
from news import GRIM, words_in
from player import PERSONAS

TARGET = 5.5        # middle of the 5-6 band
ABOUT_EQUAL = 0.25  # layouts this close to the best count as ties while training
PASSAGE = 25          # words shown on each side of the quoted fact
WORDS_PER_BATCH = 10  # keeps one batch of clues under the clue model's output limit
ENOUGH_WORDS = 14     # with fewer, a grid of 8 may not exist
LEVELS = ("direct", "oblique")
PROPOSE_WORDS = 180  # words of each article the proposer reads (the player reads up to 400)
GENERIC_AFTER = 3    # a lower-case word used in this many of the day's articles is too generic
NOT_A_NAME = {"the", "a", "an", "in", "on", "at", "for", "but", "and", "as", "when", "after", "if", "with", "by"}


def create_puzzle(puzzle_id, day, articles, policy, explore, seed):
    """Return (puzzle without plays, words with the notes the learner needs)."""
    candidates = propose_words(articles)
    ready = write_clues(candidates, articles, policy)
    if len(ready) < ENOUGH_WORDS:  # a thin day: give the failed words one more try
        done = {word["answer"] for word in ready}
        ready += write_clues([c for c in candidates if c["answer"] not in done], articles, policy)
    in_headline = sum(word["in_headline"] for word in ready)
    print(f"  {len(candidates)} words proposed, {len(ready)} have a good clue ({in_headline} in a headline)")
    layout = choose_layout(ready, policy, seed, explore)
    if not layout:
        print("  no grid fits these words, asking for more")
        known = {word["answer"] for word in candidates}
        extra = [word for word in propose_more_words(articles) if word["answer"] not in known]
        ready += write_clues(extra, articles, policy)
        print(f"  {len(extra)} more words proposed, {len(ready)} now have a good clue")
        layout = choose_layout(ready, policy, seed, explore)
    if not layout:
        raise SystemExit("No valid grid found from these words")
    rows, words = number(layout)
    return build_puzzle(puzzle_id, day, rows, words, articles), words


# --- step 1: words ---------------------------------------------------------

def propose_words(articles):
    """One call per topic, because a whole day does not fit Groq's tokens-per-minute limit."""
    proposed = []
    for topic in ("sports", "entertainment", "current_affairs"):
        news = news_to_read(articles, topic)
        words = ask_for_words(news)
        if not words:  # an empty reply would be cached for good, so ask again in two halves
            words = ask_in_halves(news)
        proposed += words
    return check_words(proposed, articles)


def propose_more_words(articles):
    """Used only when no grid exists: shorter article lists give the model a fresh look."""
    proposed = []
    for topic in ("sports", "entertainment", "current_affairs"):
        proposed += ask_in_halves(news_to_read(articles, topic))
    return check_words(proposed, articles)


def news_to_read(articles, topic):
    return [{"id": a["id"], "headline": a["headline"],
             "body": " ".join(a["body"].split()[:PROPOSE_WORDS])}
            for a in articles if a["topic"] == topic and not GRIM.search(a["headline"])]


def ask_in_halves(news):
    half = len(news) // 2
    return ask_for_words(news[:half]) + ask_for_words(news[half:])


def ask_for_words(news):
    if not news:
        return []
    prompt = Path("prompts/propose.txt").read_text(encoding="utf-8")
    prompt = prompt.replace("{articles}", json.dumps(news, ensure_ascii=False, indent=1))
    return ask(PROPOSE_MODEL, prompt, "propose").get("words", [])


def check_words(proposed, articles):
    """Keep only specific, complete words that really appear in the article the LLM named."""
    by_id = {a["id"]: a for a in articles}
    headline_words = {word for a in articles for word in words_in(a["headline"])}
    article_words = {a["id"]: words_in(a["headline"] + " " + a["body"]) for a in articles}
    lower_case_words = [set(re.findall(r"\b[a-z]+\b", a["body"])) for a in articles]
    good, seen = [], set()
    for item in proposed:
        answer = str(item.get("answer", "")).upper()
        article = by_id.get(item.get("article_id"))
        if not article or answer in seen or not re.fullmatch(r"[A-Z]{3,9}", answer):
            continue
        evidence_words = words_in(str(item.get("evidence", "")))
        quote_is_real = " ".join(evidence_words) in " ".join(article_words[article["id"]])
        if answer not in evidence_words or not quote_is_real or GRIM.search(item["evidence"]):
            continue
        text = article["headline"] + ". " + article["body"]
        if is_half_name(answer, text, item.get("kind")):
            continue
        if sum(answer.lower() in found for found in lower_case_words) >= GENERIC_AFTER:
            continue  # an ordinary word found in several stories is too generic
        seen.add(answer)
        good.append({"answer": answer, "article_id": article["id"], "topic": article["topic"],
                     "evidence": item["evidence"], "in_headline": answer in headline_words})
    return good


def is_half_name(answer, text, kind):
    """ABU or DHABI from "Abu Dhabi" is half a name. A person's surname alone is fine."""
    tokens = re.findall(r"[^\W\d_]+|[^\w\s]", text)  # words and punctuation, in order
    alone, first_part, last_part = 0, 0, 0
    for i, token in enumerate(tokens):
        if "".join(words_in(token)) != answer or not token[0].isupper():
            continue
        before = tokens[i - 1] if i > 0 else "."
        after = tokens[i + 1] if i + 1 < len(tokens) else "."
        if after[0].isupper():
            first_part += 1
        elif before[0].isupper() and before.lower() not in NOT_A_NAME:
            last_part += 1
        else:
            alone += 1
    if kind in ("surname", "person"):  # rejects first names, keeps surnames
        return first_part > alone + last_part
    return last_part > 0 or first_part > alone  # CITY from "Manchester City" is never complete


# --- step 3: grid ----------------------------------------------------------

def choose_layout(candidates, policy, seed, explore):
    """Pick the grid and clue levels whose expected solves are closest to the target.

    Returns None if these words do not fit together in any grid.
    """
    layouts = find_grids(candidates, seed)
    if not layouts:
        return None

    known = look_up(policy)
    options = []  # (distance from target, how often its cells were tried, layout, levels)
    for layout in layouts:
        words = [placed[0] for placed in layout]
        for levels in itertools.product(*(word["clues"] for word in words)):  # levels with a good clue
            options.append((*score(words, levels, known), layout, levels))

    best = min(option[0] for option in options)
    slack = ABOUT_EQUAL if explore else 1e-9
    ties = [option for option in options if option[0] <= best + slack]
    if explore:  # prefer the least-tried cells so the table learns about all of them
        least = min(option[1] for option in ties)
        ties = [option for option in ties if option[1] == least]
    _, _, layout, levels = random.Random(seed).choice(ties)

    return [({**word, "level": level, "clue": word["clues"][level]}, row, col, step)
            for (word, row, col, step), level in zip(layout, levels)]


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


# --- step 2: clues ---------------------------------------------------------

def write_clues(candidates, articles, policy):
    """Draft a direct and an oblique clue for every word. Return the words with a good one.

    One batch per topic. Each batch costs three calls: write, check from memory, check the facts.
    """
    by_id = {a["id"]: a for a in articles}
    ready = []
    for topic in ("sports", "entertainment", "current_affairs"):
        words = [{**c, "clues": {}} for c in candidates if c["topic"] == topic][:WORDS_PER_BATCH]
        drafts = [draft for draft in draft_clues(words, by_id, policy)
                  if not clue_problem(draft["clue"], draft["word"]["answer"], by_id[draft["word"]["article_id"]])]
        from_memory = solve_from_memory(drafts)
        from_passage = solve_from_passage(drafts, by_id)
        for draft, memory, passage in zip(drafts, from_memory, from_passage):
            answer = draft["word"]["answer"]
            # Without the news a clue must not be solvable. With the passage it must lead to our answer.
            if memory != answer and passage == answer:
                draft["word"]["clues"][draft["level"]] = draft["clue"]
        ready += [word for word in words if word["clues"]]
    return ready


def tidy(clue):
    clue = " ".join(clue.split())
    if clue and clue[-1] not in ".!?":
        clue += "."
    return clue[:1].upper() + clue[1:]


def draft_clues(words, by_id, policy):
    entries = []
    for word in words:
        article = by_id[word["article_id"]]
        entries.append({"answer": word["answer"], "headline": article["headline"],
                        "text": text_around(word["evidence"], article)})
    lessons = "\n".join("- " + lesson["text"] for lesson in policy["lessons"]) or "- none yet"
    prompt = Path("prompts/clue.txt").read_text(encoding="utf-8")
    prompt = prompt.replace("{lessons}", lessons)
    prompt = prompt.replace("{words}", json.dumps(entries, ensure_ascii=False, indent=1))
    reply = ask(CLUE_MODEL, prompt, "clues")
    found = {str(item.get("answer")).upper(): item for item in reply.get("clues", [])}
    return [{"word": word, "level": level, "clue": tidy(str(found[word["answer"]].get(level, "")))}
            for word in words if word["answer"] in found for level in LEVELS]


def text_around(evidence, article):
    """The quoted fact with a few words on each side, so the clue writer understands it."""
    tokens = (article["headline"] + ". " + article["body"]).split()
    quote = words_in(evidence)
    for i in range(len(tokens)):
        nearby = words_in(" ".join(tokens[i:i + len(quote) + 5]))
        if nearby[:len(quote)] == quote:
            return " ".join(tokens[max(0, i - PASSAGE):i + len(quote) + PASSAGE])
    return evidence


def solve_from_memory(drafts):
    """A model that has not seen the news tries the clues."""
    clues = [{"id": i, "clue": draft["clue"], "length": len(draft["word"]["answer"])}
             for i, draft in enumerate(drafts)]
    replies = ask_checker(BLIND_MODEL, "prompts/blind.txt", clues, "blind check")
    return [guess_of(replies.get(i)) for i in range(len(drafts))]


def solve_from_passage(drafts, by_id):
    """A fact-checker reads the passage. It gets no lengths, which would tempt it to force a fit.

    It must quote its evidence. A quote that is not in this word's own passage does not count.
    """
    items, passages = {}, []
    for i, draft in enumerate(drafts):
        word = draft["word"]
        article = by_id[word["article_id"]]
        passage = article["headline"] + ". " + text_around(word["evidence"], article)
        passages.append(" ".join(words_in(passage)))
        items.setdefault(word["answer"], {"passage": passage, "clues": []})
        items[word["answer"]]["clues"].append({"id": i, "clue": draft["clue"]})
    replies = ask_checker(FACT_MODEL, "prompts/open_book.txt", list(items.values()), "fact check")
    guesses = []
    for i, passage in enumerate(passages):
        quote = " ".join(words_in(str(replies.get(i, {}).get("quote", ""))))
        guesses.append(guess_of(replies.get(i)) if quote and quote in passage else "")
    return guesses


def ask_checker(model, prompt_file, items, job):
    """Return the checker's replies as {clue id: reply}."""
    if not items:
        return {}
    prompt = Path(prompt_file).read_text(encoding="utf-8")
    prompt = prompt.replace("{clues}", json.dumps(items, ensure_ascii=False, indent=1))
    reply = ask(model, prompt, job)
    return {item.get("id"): item for item in reply.get("guesses", [])}


def guess_of(reply):
    return "".join(words_in(str(reply.get("guess") or ""))) if reply else ""


def clue_problem(clue, answer, article):
    """Return why a clue is unusable, or an empty string if it is fine."""
    count = len(clue.split())
    if count < 5 or count > 18:
        return "use 5 to 18 words"
    if len(re.findall(r"[.!?](?:\s|$)", clue)) > 1 or ";" in clue:
        return "write one sentence only"
    if not {"THIS", "THESE"} & set(words_in(clue)):
        return "say what the answer is: this striker, this city"
    if {"ARTICLE", "STORY", "HEADLINE", "NAME", "WORD"} & set(words_in(clue)):
        return "state a fact from the news, not something about the article"
    if answer in "".join(words_in(clue)):
        return "it contains the answer"
    stem = answer[:max(4, len(answer) - 2)]
    for word in words_in(clue):
        if word.startswith(stem) or (len(word) >= 4 and answer.startswith(word)):
            return f"{word} is too close to the answer"
    # Names and numbers must come from the article, or the clue has invented a fact.
    source = article["headline"] + ". " + article["body"]
    for token in re.findall(r"[^\W\d_]+", clue)[1:]:
        if token[0].isupper() and not set(words_in(token)) <= set(words_in(source)):
            return f"{token} is not in the article"
    # "Mikel warned..." gives away half of Mikel Arteta.
    for first_name in re.findall(rf"\b([A-Z][^\W\d_]+) {answer}\b", source, re.I):
        if first_name[0].isupper() and first_name.lower() not in NOT_A_NAME and first_name in clue:
            return f"{first_name} is part of the answer's name"
    for figure in re.findall(r"\d+", clue):
        if figure not in re.findall(r"\d+", source):
            return f"{figure} is not in the article"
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
