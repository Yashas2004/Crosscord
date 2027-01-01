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
