import creator
from learner import new_policy

ARTICLES = [{"id": "a1", "topic": "sports", "headline": "Marsh wins it in Perth",
             "body": "Marsh made 102 in Perth on Friday and Smith took four wickets for the visitors."}]
CANDIDATES = [{"answer": a, "article_id": "a1", "topic": "sports", "evidence": "Marsh made 102 in Perth"}
              for a in ("MARSH", "PERTH")]


def run(monkeypatch, blind, facts, quote="made 102 in Perth"):
    """Write clues while a fake LLM plays the writer and both checkers. Clue ids: 0-1 MARSH, 2-3 PERTH."""
    prompts = {}

    def fake_ask(model, prompt, job):
        prompts[job] = prompt
        if job == "clues":
            return {"clues": [
                {"answer": "MARSH", "direct": "this batter made 102 in Perth", "oblique": "This batter won it on Friday."},
                {"answer": "PERTH", "direct": "This city saw Smith on Friday.", "oblique": "This city hosted on Friday."}]}
        guesses = blind if job == "blind check" else facts
        return {"guesses": [{"id": i, "guess": g, "quote": quote} for i, g in enumerate(guesses)]}

    monkeypatch.setattr(creator, "ask", fake_ask)
    ready = creator.write_clues(CANDIDATES, ARTICLES, new_policy())
    return {word["answer"]: word["clues"] for word in ready}, prompts


def test_good_clues_pass_and_are_tidied(monkeypatch):
    ready, prompts = run(monkeypatch, ["", "", "", ""], ["MARSH", "MARSH", "PERTH", "PERTH"])
    assert ready["MARSH"]["direct"] == "This batter made 102 in Perth."
    assert set(ready["PERTH"]) == {"direct", "oblique"}
    assert "wickets" not in prompts["blind check"] and "MARSH" not in prompts["blind check"]


def test_clue_solved_without_news_is_dropped(monkeypatch):
    ready, _ = run(monkeypatch, ["MARSH", "", "", ""], ["MARSH", "MARSH", "PERTH", "PERTH"])
    assert set(ready["MARSH"]) == {"oblique"}


def test_word_whose_clues_lead_elsewhere_is_dropped(monkeypatch):
    ready, _ = run(monkeypatch, ["", "", "", ""], ["SMITH", "", "PERTH", "PERTH"])
    assert set(ready) == {"PERTH"}


def test_fact_check_must_quote_the_words_own_passage(monkeypatch):
    ready, _ = run(monkeypatch, ["", "", "", ""], ["MARSH", "MARSH", "PERTH", "PERTH"], "from another story")
    assert ready == {}
