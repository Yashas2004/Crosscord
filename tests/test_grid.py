import json

from check_puzzle import check
from creator import choose_layout, clue_problem
from grid import find_grids, number
from learner import cell_name, new_policy

ANSWERS = ("WICKET MEDAL TRAILER ALBUM ACTOR SINGER BUDGET MERGER STRIKER GOAL COACH ALBANIA TENNIS "
           "OSCAR DRAMA GUITAR COMEDY TARIFF SENATE BANK ROBOT MINISTER LEAGUE STAGE ART PARTS").split()
TOPICS = ["sports", "entertainment", "current_affairs"]
CANDIDATES = [{"answer": a, "topic": TOPICS[i % 3], "in_headline": i % 2 == 0} for i, a in enumerate(ANSWERS)]


def test_100_grids_pass_the_checker():
    sample = json.load(open("sample_puzzle.json", encoding="utf-8"))
    layouts = find_grids(CANDIDATES, seed="test", want=100)
    assert len(layouts) == 100
    for layout in layouts:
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
    _, words = choose_layout(CANDIDATES, policy, "seed", explore=True)
    assert {w["level"] for w in words} == {"oblique"}


def test_clue_problem():
    assert clue_problem("The actor who won the big prize", "ACTOR")
    assert clue_problem("He is acting in a new film", "ACTOR") == ""
    assert clue_problem("Two rival airlines merged this week", "MERGER")
    assert clue_problem("Deal turning two rival airlines into one", "MERGER") == ""


def test_cell_name_depends_on_what_the_persona_reads():
    word = {"topic": "sports", "in_headline": False}
    assert cell_name("sports_fan", word, "direct") == "full|body|direct"
    assert cell_name("entertainment_fan", word, "direct") == "headlines|body|direct"
