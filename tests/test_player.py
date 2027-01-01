import json

import pytest

from learner import learn, log_as_markdown, log_entry, new_policy
from metric import distance, evaluate
from player import PERSONAS, build_input, play

SAMPLE = json.load(open("sample_puzzle.json", encoding="utf-8"))
WORDS = [{**w, "evidence": "SECRET", "in_headline": True, "level": "direct"} for w in SAMPLE["words"]]
ANSWERS = {w["id"]: w["answer"] for w in WORDS}
ARTICLES = [{"id": t, "topic": t, "headline": f"{t} headline", "body": f"{t} BODY", "url": "http://SECRET",
             "published_date": "2026-12-18"} for t in ("sports", "entertainment", "current_affairs")]


def fake_player(guesses_by_pass, prompts=None):
    """An LLM stand-in that returns prepared (guess, confidence) pairs for each pass."""
    replies = iter(guesses_by_pass)

    def ask_llm(model, prompt, job):
        if prompts is not None:
            prompts.append(prompt)
        return {"guesses": [{"word": w, "guess": g, "confidence": c} for w, (g, c) in next(replies).items()]}
    return ask_llm


@pytest.mark.parametrize("persona", PERSONAS)
def test_stops_exactly_at_the_miss_limit(persona):
    result = play(persona, ARTICLES, WORDS, fake_player([{}, {}]))
    assert len(result["attempts"]) == PERSONAS[persona]["miss_limit"]
    assert result["gave_up"] and result["words_solved"] == 0


def test_limit_reached_on_the_last_word_is_giving_up():
    right = {w: (ANSWERS[w], 0.9) for w in list(ANSWERS)[:5]}
    result = play("sports_fan", ARTICLES, WORDS, fake_player([right, {}]))
    assert len(result["attempts"]) == 8 and result["gave_up"] and result["words_solved"] == 5


def test_first_pass_defers_low_confidence_and_second_pass_sees_crossings():
    first = {w: (a, 0.69) for w, a in ANSWERS.items()}
    first["3A"] = ("ALBUM", 0.7)
    prompts = []
    result = play("sports_fan", ARTICLES, WORDS,
                  fake_player([first, {w: (a, 0.5) for w, a in ANSWERS.items()}], prompts))
    assert result["attempts"][0] == {"word": "3A", "guess": "ALBUM"}
    assert "??A????" in prompts[1] and "??A????" not in prompts[0]
    tried = [a["word"] for a in result["attempts"]]
    assert len(tried) == len(set(tried)) == 8 and result["words_solved"] == 8


def test_player_input_leaks_nothing():
    visible = build_input("sports_fan", ARTICLES, WORDS, set())
    text = json.dumps(visible)
    assert "SECRET" not in text and "example.com" not in text
    assert "sports BODY" in text and "entertainment BODY" not in text and "current_affairs BODY" not in text
    assert not any(answer in text for answer in ANSWERS.values())
    assert all(set(clue) == {"id", "clue", "length", "pattern"} for clue in visible["clues"])


def fake_lessons(model, prompt, job):
    return {"lessons": [
        {"text": "Name the event so only one answer fits.", "evidence": ["r1:1D"]},
        {"text": "Clue WICKET with the score.", "evidence": ["r1:2D"]},
        {"text": "No evidence for this one.", "evidence": ["r9:9Z"]}]}


def test_learner_counts_reached_words_and_filters_lessons():
    result = play("sports_fan", ARTICLES, WORDS, fake_player([{}, {}]))
    old = new_policy()
    new = learn(old, "r1", WORDS, [result], fake_lessons)
    assert sum(c["tried"] for c in new["cells"].values()) == 3  # 5 unreached words not counted
    assert sum(c["tried"] for c in old["cells"].values()) == 0  # the old version is untouched
    assert [lesson["evidence"] for lesson in new["lessons"]] == [["r1:1D"]]

    entry = log_entry({**SAMPLE, "plays": [result]}, old, new)
    assert entry["words_solved"] == {"sports_fan": 0} and len(entry["lessons_added"]) == 1
    assert "sports_fan: 0 of 8" in log_as_markdown([entry])


def test_metric():
    assert [distance(n) for n in (0, 4, 5, 6, 7, 8)] == [5, 1, 0, 0, 1, 2]
    result = evaluate(SAMPLE["plays"])
    assert result["in_band"] == 3 and result["mean_distance"] == 0
