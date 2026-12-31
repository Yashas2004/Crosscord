# Crossword engine that learns: approved plan

Rules for work in this repo: simple readable loops, never print keys, develop only on Dec 18 news, no hand edits between rounds.

## Context

The dubdub assignment asks for a creator agent that improves over 5 rounds using only play results, a fixed three-persona player, 3 final puzzles, a code-written log and a one-page write-up. You submit on Jan 1. The repo has only the checker, the sample (which passes) and `.gitignore`. Your architecture is sound. The changes below fix the places where it would run out of quota, fail to learn, or fail to prove that it learned.

## 1. Where the design is weak, and what to do

**1. Token quota is the limit, not call count.** Groq's page lists 10 requests/min, 100/day, 8K tokens/min and 200K tokens/day for `gpt-oss-120b`. The page was unclear whether those are the free-plan figures. The player needs about 460K tokens, so it cannot run on Groq. Gemini no longer publishes free limits; they appear only in your AI Studio.
- Player and word proposals: `gemini-3.5-flash-lite` (user-reported limit 1,000-1,500 requests/day). Clues and lessons: Groq `openai/gpt-oss-120b`.
- Milestone 0 finding: `gemini-3.8-flash` and `gemini-3.6-flash` timed out on one-line prompts, so they are not used. Groq's 8K tokens/min cannot hold a full proposal prompt.
- The clue writer and the player come from different model families, so they are less likely to share quirks. The word proposer shares the player's model; code checks every proposed word.

**2. The player must never fall back to another model.** The brief says it "never changes". A silent switch on a 429 would corrupt the learning signal. Wait and retry, or stop and resume from cache.

**3. Don't write clues for 30 words.** 22 of them are thrown away, and clue quality is what reviewers will feel. Propose about 30 words, fill the grid, then write 8 clues with the current lessons. This is still 2 calls per puzzle.

**4. "Changes policy.json" is too vague to learn from.** An LLM editing free-form settings on 3 scores per round will drift. Split the learner in two:
- **Code** keeps a solve-rate table and picks the grid closest to the target. This does most of the work.
- **LLM** writes at most 5 short clue-writing lessons.

**5. The target is a narrow band, set mostly by where answers appear.** An answer in a headline is available to all three personas. An answer only in an article body is available to one. With 8 words, about 4-5 headline answers plus 1-2 body-only answers per topic puts everyone on 5-6. Clue wording alone cannot get there.
- Do **not** hard-code this mix. Give the learner the feature and let it find the mix. That is your evidence of real learning.

**6. Round scores cannot prove improvement**, because the news changes each round. Your held-out eval is the right test, with three fixes:
- Both creators use the same cached word proposals, so only policy and lessons differ.
- The first creator must be a fair, neutral baseline, not a deliberately bad one.
- 9 paired scores is a small sample. Report every score, and claim no more than they show.

**7. Play order and feedback are undefined, and they change scores.** Fix these rules before round 1:
- One attempt per word, most confident first.
- Code marks each guess. Only correct letters go into the grid.
- Never re-attempt a solved word. The checker would accept it, but it resets the miss streak.

**8. Date traps.**
- Dec 31 is not over. In UTC it ends at **05:30 IST on Jan 1**, so build `final-3` after that. Code must refuse to cache an unfinished day.
- If you submit on Jan 2, the final dates must include Jan 1.
- Never debug on Dec 21-31. Use **Dec 18** for all development.
- Dec 25-27 may be thin on politics and film. Check article counts (not content) before round 1.

**9. Smaller traps.**
- `.gitignore` excludes `*.pdf`, so a PDF write-up would silently not be pushed. Use `WRITEUP.md`.
- Keep article text out of the public repo. I could not open the Guardian's terms, so read the caching and AI-use clauses yourself.

## 2. How it works

```
news(day) -> propose ~30 words -> choose grid with policy -> write 8 clues -> 3 personas play
                                       ^                          ^                  |
                                  solve-rate table            lessons  <--- learner --
```

**News pool:** up to 8 articles per topic. Bodies are cut to about 400 words, and the creator sees the same cut text as the player, so every answer is reachable. Skip liveblogs and year-end round-ups.

**Word checks (code):**
- 3-9 letters, A-Z, one word, no duplicates.
- Appears in its source article.
- Has an evidence quote that is really in the text.

**Grid:** backtracking with a fixed seed collects up to about 200 valid grids. No accidental runs, all words connected, at least one word per topic. For each grid, try direct/oblique clue combinations and keep the one whose expected solves are closest to 5.5 for every persona. **In training rounds, when options score within 0.25 of the best, pick the one using the least-tried table cells, so the table explores.** Eval and final runs do not explore.

**Clue checks (code):** clue does not contain the answer or an obvious variant. One retry for failing clues, then swap to the next grid.

**Player, at most 2 calls per persona:**
1. It sees its reading pack, the clues and the lengths, and returns guesses with confidence. Code plays **only guesses with confidence >= 0.7** (and the right length), highest first. Everything else is deferred and is not a miss.
2. It sees the deferred clues with crossing letters from correct answers. Code plays all of them, highest confidence first and blanks last; a blank or wrong-length guess is a miss.

Code stops play at the 3/4/6 miss limit, and sets `gave_up` and `words_solved`.

**Learner:** each play adds a solved/tried count to one of 8 cells: reads full article or not × answer in any headline or not × direct or oblique clue. Words never attempted after giving up are not counted. Every cell starts at a neutral 0.5. Lessons containing any puzzle answer are rejected, so it learns style and not news.

**Success metric (`metric.py`, fixed before any round runs):** (a) how many persona scores land in 5-6, and (b) mean distance from that band. A score of 4 or 7 has distance 1, and 5 or 6 has distance 0. Report both; do not change them after round 1.

## 3. Data contracts

**`cache/news/<date>.json`**: list of articles
```json
{"id":"a07","topic":"sports","headline":"...","body":"...","url":"https://...","published_date":"2026-12-24"}
```

**Word candidate**
```json
{"answer":"WICKET","article_id":"a07","topic":"sports","evidence":"exact quote","in_headline":true}
```

**`policy.json`**: starts as v0; a copy is saved after each round
```json
{"version":0,
 "cells":{"full|headline|direct":{"solved":0,"tried":0}},
 "lessons":[{"text":"...","evidence":["r1:4D"]}]}
```
Rate = (solved + 1) / (tried + 2).

**Player input:** persona, full articles for its topics, headlines for the rest, and `{id, clue, length, pattern}` per word. It never includes `answer`, `source`, `topic`, `evidence`, policy or earlier plays. One function builds this input and one test guards it.

**Player output**
```json
{"guesses":[{"word":"2D","guess":"WICKET","confidence":0.9}]}
```

**Learner input:** clue, answer, cell and each persona's result (solved, missed, not reached). No article text.

**Puzzle file:** exactly the `sample_puzzle.json` format. `source.title` is the headline. Ids are `round-1..5`, `eval-first-*`, `eval-last-*`, `final-1..3`.

**`improvement_log.json` and `.md`**: per round, the date, solves per persona, distance from the 5-6 band, table rates before and after, and lessons added or removed.

**`cache/llm/<hash>.json`**: the key is model + settings + full prompt. Store the response only.

## 4. File layout

```
run.py            commands: rounds | eval | final
news.py           Guardian fetch, topics, day-is-over check, cache
llm.py            Gemini/Groq calls, cache, throttle, retry, JSON parsing
creator.py        propose words, choose grid, write clues
grid.py           backtracking fill and numbering (no LLM)
player.py         reading packs, two passes, miss limits, scoring
metric.py         success metric: scores in band, mean distance
learner.py        table update, lessons, improvement log
prompts/          propose.txt, clue.txt, play.txt, lessons.txt
tests/            test_grid.py, test_player.py, test_learner.py
policies/         policy_v0.json ... policy_v5.json
output/           rounds/, eval/, final/, improvement_log.*
README.md  WRITEUP.md  requirements.txt  .env.example
check_puzzle.py   unchanged; run.py calls its check() on every puzzle
```

`python run.py rounds` always starts from v0. After a crash, the same command resumes through the cache. `eval` and `final` read v5 and never write policy.

## 5. Estimated API calls

11 news days and 14 puzzles (5 rounds + 3 final + 3 days × 2 creators).

| Step | Provider | Calls | Input tokens |
|---|---|---|---|
| News, 1 per topic per day | Guardian | 33 | - |
| Propose words, 1 per day | Gemini Flash-Lite | 11 | ~150K |
| Write clues, 1 per puzzle + retries | Groq | 14-20 | ~50K |
| Lessons, 1 per round | Groq | 5 | ~10K |
| Play, 14 × 3 personas × 2 passes | Gemini Flash-Lite | up to 84 | ~460K |
| **LLM total** | | **~115-120** | **~670K** |

Allow about 150 LLM calls with retries, plus development on Dec 18. Token figures are my estimates; log real usage from the first call.

**Rate limits:** a fixed gap between calls per model, obey `retry-after`, 4 retries with growing waits, then stop with a clear message. Gemini's daily quota resets at **13:30 IST**, so tonight and tomorrow morning share one quota.

The 1,000+ daily limit covers the two-pass player, so no fallback is needed.

## 6. Milestones

| # | Done when | Who |
|---|---|---|
| 0 | Keys work. Free limits read from AI Studio and Groq. Article counts for Dec 21-30 are fine | You: keys and limits. Me: checks |
| 1 | **Skeleton:** Dec 18 goes news → words → grid → clues → play → PASS, with a trivial learner, for 2 rounds | Me |
| 2 | Tests pass for grid, player limits and player input | Me |
| 3 | Real learner, log, cache resume | Me |
| 4 | Read 2 Dec 18 puzzles. Fix prompts, then **freeze and commit code and v0** | You judge, me fix |
| 5 | `rounds` runs once, untouched. Commit the output | Me |
| 6 | `eval` runs. Commit the result, good or bad | Me |
| 7 | `final` for Dec 29-30 tonight, and Dec 31 after 05:30 IST | Me |
| 8 | README and WRITEUP finished, fresh-clone run, email sent | Both |

Finish 0-6 tonight. Leave tomorrow for the Dec 31 puzzle, the write-up and slack. My coding is a matter of minutes per milestone. API throttling, debugging and your puzzle review will take most of the time.

## 7. Top risks

| Risk | Response |
|---|---|
| Gemini per-minute limits or outages | Fixed gap, retries, resume from cache. Never switch the player's model |
| Player knows answers without reading | Clues must rest on that day's facts. Admit it in the write-up |
| Puzzles too easy, because an LLM recalls text perfectly | The learner can use more body-only answers and oblique clues |
| No improvement on held-out days | Report it honestly and explain why. Do not tune and rerun |
| v0 scores well by luck, leaving no visible gain | Same: report it, and show the learned table |
| Clues invent facts | Evidence quote check, plus you read all 3 finals |
| Dull or grim puzzles | Ask for varied, recognisable answers. Avoid deaths and violence |

Do not hand-pick or edit final puzzles. If a clue is wrong, fix the code and regenerate, and say so in the write-up.

## 8. What to cut

**Already cut:** web UI, agent frameworks, database, async, embeddings, LLM judge, a call per guess, player retries of missed words.

**Cut next, in this order:**
1. The `.md` copy of the log.
2. Oblique clues (table drops to 4 cells).
3. The second player pass.
4. LLM lessons, keeping the table.

**Never cut:** the checker on every puzzle, the held-out eval, the log, the player input test, the write-up.

## 9. Verification

- **Grid test:** 100 seeded fills from a fixed word list all pass the checker's structure rules.
- **Player tests with a fake LLM:** stops at exactly 3/4/6 misses, limit reached on the last word gives `gave_up: true`, solved words are never replayed.
- **Leak test:** player input has no source, topic or evidence fields, and no full text outside the persona's topics.
- **Learner test:** fake plays move the right cells, and unreached words are ignored.
- **End to end:** delete `output/`, run `python run.py rounds`, and get 5 PASS files and 5 log entries. A second run makes 0 API calls.
- **Before sending:** `python check_puzzle.py output/final/*.json` shows 3 PASS (in PowerShell, name the 3 files). Confirm `.env` and `cache/` are not tracked and the repo link opens when logged out.
