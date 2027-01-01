# Write-up

## The first run stopped, and the rounds were restarted

The first `python run.py rounds` (tag `frozen`, Jan 1 2027) finished round 1 and stopped in round 2, on
Dec 25 news, with "No valid grid found from these words".

- **Why:** the word-proposal model returned an empty list for the entertainment articles. The code
  accepted that as a valid answer and cached it. Every puzzle needs a word from each topic, so no grid
  was possible. Running the same command again gave the same error.
- **What changed:** if a topic comes back empty, the same model is asked again with that topic's articles
  split into two halves. A test covers this. Prompts, models, settings, scoring and the learner did not
  change.
- **Restart:** the fixed code is tagged `frozen-2`. All 5 rounds were started again from policy v0, so no
  code changed between the rounds that are reported. Unchanged requests were reused from the cache.

## The second run stopped in round 5

The run from `frozen-2` finished rounds 1-4 and stopped in round 5, on Dec 28 news, with the same message
for a different reason: only 8 words had a usable clue, and those 8 do not fit together in a grid.

- **Why:** the model proposed only 4 sports words, and many of the day's other words were famous names
  (IRAN, TIKTOK, TRUMP) whose clues could be solved without the news, so the blind check rejected them.
- **What changed:** when no grid exists, and only then, the same model is asked for more words with each
  topic's articles split into two halves. The new words go through the same checks. Prompts, models,
  settings, scoring and the learner did not change.
- **Restart:** the code is tagged `frozen-3` and all 5 rounds were started again from policy v0. This fix
  was made after seeing the scores of rounds 1-4. It cannot affect them, because they never reach it.

## Known limitation: the fact check favours people

For places and companies, the fact-checking model often names the right subject but leaves its one-word
answer blank. The code reads only that answer, so some good clues are rejected and the puzzles contain
more people's names than they should. It was found after round 4. Fixing it would have changed rounds
whose scores were already known, so it was left as it is.
