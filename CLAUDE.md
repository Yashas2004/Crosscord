# Working notes for this repo

A creator agent makes news crosswords and learns from how a fixed player does on them.
Results and reasoning are in `WRITEUP.md`. Commands are in `README.md`.

## Rules

- Simple readable loops. No agent frameworks.
- Never print keys. Never commit `.env` or `cache/` (it holds article text).
- Use only Dec 18 news for development. Never debug on a round, eval or final day.
- No hand edits to puzzles, clues, policies or logs. If a clue is wrong, fix the code and regenerate.
- The code behind the results is tagged `frozen-3`. A change to the creator, player, prompts or models
  needs a new tag and new rounds from v0. Dec 21-31 have now been seen, so a new test needs other days.
- The player's model does no other job and never falls back to another one.
- Code, not a model, enforces miss limits, scores and grid rules. `check_puzzle.py` is never edited.

## Design

- **Player input** is built only in `player.build_input`, and a test guards it. It never includes
  answers, sources, topics, evidence, policy or earlier plays.
- **Play:** one attempt per word, most confident first. Pass 1 plays guesses with confidence of at least
  0.7. Pass 2 adds crossing letters from correct answers and plays the rest. Blanks count as misses.
- **Table:** 8 cells, `full or headlines | headline or body | direct or oblique`.
  Rate = (solved + 1) / (tried + 2). Words never reached are not counted.
- **Lessons:** at most 5. Any lesson containing a puzzle answer is rejected.
- **Metric** (`metric.py`): scores in the 5-6 band, and mean distance from it. Fixed before round 1.
- **News days** are UTC, so a day can be fetched from 05:30 IST the next morning.
