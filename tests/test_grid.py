import json
from collections import Counter

import pytest

import creator
from check_puzzle import check
from creator import check_words, choose_layout, clue_problem, is_half_name
from grid import find_grids, number
from learner import cell_name, new_policy

ANSWERS = ("WICKET MEDAL TRAILER ALBUM ACTOR SINGER BUDGET MERGER STRIKER GOAL COACH ALBANIA TENNIS "
           "OSCAR DRAMA GUITAR COMEDY TARIFF SENATE BANK ROBOT MINISTER LEAGUE STAGE ART PARTS").split()
TOPICS = ["sports", "entertainment", "current_affairs"]
CANDIDATES = [{"answer": a, "topic": TOPICS[i % 3], "in_headline": i % 2 == 0,
               "article_id": f"a{i % 9}",
               "clues": {"direct": "This one.", "oblique": "This other one."}} for i, a in enumerate(ANSWERS)]


def test_100_grids_pass_the_checker():
    sample = json.load(open("sample_puzzle.json", encoding="utf-8"))
    layouts = find_grids(CANDIDATES, seed="test", want=100)
    assert len(layouts) == 100
    for layout in layouts:
        used = Counter(placed[0]["article_id"] for placed in layout)
        assert len(used) >= 5 and max(used.values()) <= 2
        rows, words = number(layout)
        plays = [{**p, "attempts": [], "gave_up": False, "words_solved": 0} for p in sample["plays"]]
        words = [{**w, "clue": "a clue", "source": sample["words"][0]["source"]} for w in words]
        assert check({**sample, "grid": rows, "words": words, "plays": plays}) == []


def test_training_prefers_the_least_tried_cells():
    policy = new_policy()
    # All rates stay 0.5, so every option ties; only the direct cells have been tried.
    for name, counts in policy["cells"].items():
        if name.endswith("direct"):
            counts.update(solved=5, tried=10)
    layout = choose_layout(CANDIDATES, policy, "seed", explore=True)
    assert {placed[0]["level"] for placed in layout} == {"oblique"}


ARTICLE = {"id": "a1", "topic": "sports", "headline": "Marsh hits 102 as Perth wins",
           "body": "Mitchell Marsh made 102 in Perth on Friday. Marsh praised the growth of the side in Abu Dhabi. "
                   "Crystal Palace and Manchester City watched. City won."}


def test_clue_problem():
    def problem(clue, answer="MARSH"):
        return clue_problem(clue, answer, ARTICLE)
    assert problem("This batter made 102 runs in Perth on Friday.") == ""
    assert "contains" in problem("This Marsh made 102 runs on Friday.")
    assert "not in the article" in problem("This batter made 150 runs in Perth.")
    assert "not in the article" in problem("This batter made 102 runs in Sydney.")
    assert "part of the answer" in problem("This Mitchell made 102 runs on Friday.")
    assert "about the article" in problem("This name appears in the article about Perth.")
    assert "say what" in problem("He made 102 runs in Perth on Friday.")
    assert "one sentence" in problem("This batter made 102 in Perth. He won the match.")
    assert "too close" in problem("This man bats on Mars and in Perth.")


def test_half_names_are_rejected_but_surnames_are_fine():
    text = ARTICLE["headline"] + ". " + ARTICLE["body"]
    for half in ("ABU", "DHABI", "CRYSTAL", "PALACE", "CITY"):
        assert is_half_name(half, text, "place")
    assert is_half_name("MITCHELL", text, "surname")
    assert not is_half_name("MARSH", text, "surname")
    assert not is_half_name("PERTH", text, "place")


def test_generic_and_invented_words_are_rejected():
    articles = [{**ARTICLE, "id": f"a{i}"} for i in range(3)]
    quote = "praised the growth of the side"
    proposed = [{"answer": "GROWTH", "kind": "thing", "article_id": "a1", "evidence": quote},
                {"answer": "SYDNEY", "kind": "place", "article_id": "a1", "evidence": "in Sydney"},
                {"answer": "PERTH", "kind": "place", "article_id": "a1", "evidence": "made 102 in Perth"}]
    assert [w["answer"] for w in check_words(proposed, articles)] == ["PERTH"]


def test_cell_name_depends_on_what_the_persona_reads():
    word = {"topic": "sports", "in_headline": False}
    assert cell_name("sports_fan", word, "direct") == "full|body|direct"
    assert cell_name("entertainment_fan", word, "direct") == "headlines|body|direct"


def run_create_puzzle(monkeypatch, first_words, more_words):
    """Run create_puzzle with prepared words. Return its words and how often more were requested."""
    requests = []

    def fake_more(articles):
        requests.append(1)
        return more_words

    monkeypatch.setattr(creator, "propose_words", lambda articles: first_words)
    monkeypatch.setattr(creator, "propose_more_words", fake_more)
    monkeypatch.setattr(creator, "write_clues", lambda words, articles, policy: list(words))
    articles = [{"id": f"a{i}", "headline": "h", "url": "http://x", "published_date": "2026-12-18"} for i in range(9)]
    _, words = creator.create_puzzle("test", "2026-12-18", articles, new_policy(), True, "seed")
    return words, len(requests)


def test_more_words_are_requested_only_when_no_grid_exists(monkeypatch):
    words, requests = run_create_puzzle(monkeypatch, CANDIDATES, [])
    assert len(words) == 8 and requests == 0
    words, requests = run_create_puzzle(monkeypatch, CANDIDATES[:5], CANDIDATES)
    assert len(words) == 8 and requests == 1


def test_it_stops_if_more_words_do_not_help(monkeypatch):
    with pytest.raises(SystemExit):
        run_create_puzzle(monkeypatch, CANDIDATES[:5], CANDIDATES[:6])
