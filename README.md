# Crossword engine that learns

One agent turns a day's news into a 9x9 crossword with 8 words. A second, fixed agent plays it as three
personas. After each round the creator updates itself, using only how the personas played.

**Start here**

- **Play the 3 final puzzles:** download or clone the repo and open `play.html` in a browser. No setup or keys.
- **One-page write-up:** [WRITEUP.md](WRITEUP.md)
- **Improvement log:** [output/rounds/improvement_log.md](output/rounds/improvement_log.md)
- **Final puzzle files:** [final-1](output/final/final-1.json), [final-2](output/final/final-2.json),
  [final-3](output/final/final-3.json)

## How it works

```
news of one day -> propose words -> write and check clues -> choose a grid -> 3 personas play
                                            ^                      ^                 |
                                         lessons            solve-rate table <--- learner
```

Models propose words, write clues, check clues and play. Code does the rest: filling the grid, rejecting bad
words and clues, enforcing miss limits, scoring, and keeping the table that decides which grid to use.

## Results

The goal is for each persona to solve 5 or 6 of the 8 words. Scores are in the order sports, entertainment,
current affairs.

| Final puzzle | News day | Solved | Passes the checker |
|---|---|---|---|
| final-1 | Dec 29 | 6, 6, 6 | Yes |
| final-2 | Dec 30 | 7, 3, 3 | Yes |
| final-3 | Dec 31 | 5, 6, 4 | Yes |

On three days never used for learning, the last creator's misses were smaller than the first's (mean distance
0.56 against 0.89), but it hit the band no more often, and most of the gap went away when the same puzzles
were played again. I don't claim that the puzzles improved. The write-up says what the creator did learn.

## Setup

Needs Python 3.10 or later.

```
git clone https://github.com/Yashas2004/Crosscord.git
cd Crosscord
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and add three free API keys:

| Key | Where to get it | Used for |
|---|---|---|
| `GUARDIAN_API_KEY` | https://open-platform.theguardian.com/access/ | News |
| `GEMINI_API_KEY` | https://aistudio.google.com/ | The player |
| `GROQ_API_KEY` | https://console.groq.com/ | Words, clues, clue checks and lessons |

## Commands

| Command | What it does |
|---|---|
| `python run.py rounds` | Runs all 5 learning rounds (Dec 24-28), starting from policy v0 |
| `python run.py final` | Makes the 3 final puzzles (Dec 29-31) with policy v5. Learns nothing |
| `python run.py eval` | Compares policy v0 and v5 on Dec 21-23. Learns nothing |
| `python run.py dev` | Two practice rounds on Dec 18 news |
| `python check_puzzle.py output/final/final-1.json` | Checks a puzzle file |
| `python -m pytest tests` | Runs the tests. No API calls |
| `python make_page.py` | Rebuilds `play.html` from the final puzzles |
| `python extra_checks.py plays` | Plays the eval puzzles again, and shows all 14 puzzles to the player without news |
| `python extra_checks.py predict` | Compares the table's expected solves with the real ones. Needs my cache |

Run `rounds` first: `final` and `eval` need the policies it writes. Each command replaces its own earlier
output. If a command stops on a quota limit, run it again: finished calls are cached and not repeated.

## Files

| File | Job |
|---|---|
| `run.py` | The commands, dates and main loop |
| `news.py` | Fetches one finished day of Guardian news |
| `creator.py`, `grid.py` | Propose words, write and check clues, choose the grid |
| `player.py` | The three personas, miss limits and scores |
| `learner.py` | Solve-rate table, clue lessons and improvement log |
| `metric.py` | The success metric |
| `llm.py` | Every model call: cache, rate limits and retries |
| `extra_checks.py` | Measurements made after the results were final. Changes no puzzle or score |
| `make_page.py`, `page_template.html` | Build the playable page |
| `prompts/` | All prompts |

## What is tracked

- **In the repo:** code, prompts, tests, `policies/` (v0 to v5) and `output/`, which holds every puzzle,
  the eval result and the improvement log (`output/rounds/improvement_log.md`).
- **Not in the repo:** `.env` (keys) and `cache/` (article text, model replies and run logs).

Without my cache, a fresh clone calls the models again, so its puzzles and scores will differ from mine.
The tags `frozen`, `frozen-2` and `frozen-3` mark the code before each start of the rounds. The results
here come from `frozen-3`.
