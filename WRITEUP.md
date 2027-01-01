# Write-up: a crossword engine that learns

**Result.** The creator learned something real about its player, but I can't show that its puzzles got
better. On three days never used for learning, its misses were smaller after training, but it hit the 5-6
band no more often.

| Words solved (sports, entertainment, current affairs) | Dec 21 | Dec 22 | Dec 23 | In the band | Mean distance from it |
|---|---|---|---|---|---|
| First creator (v0) | 6, 8, 5 | 3, 2, 4 | 6, 5, 5 | 5 of 9 | 0.89 |
| Last creator (v5) | 5, 5, 4 | 4, 4, 5 | 5, 6, 3 | 5 of 9 | 0.56 |
| First, same puzzles played again | 6, 8, 5 | 4, 2, 5 | 7, 5, 5 | 5 of 9 | 0.78 |
| Last, same puzzles played again | 5, 4, 4 | 4, 4, 5 | 6, 6, 3 | 4 of 9 | 0.67 |

Both creators got the same news and proposed words. Playing again moved 5 of 18 scores by one word, which
was enough to shrink the gap from 0.33 to 0.11.

| Learning rounds and finals | 1 | 2 | 3 | 4 | 5 | Final-1 | Final-2 | Final-3 |
|---|---|---|---|---|---|---|---|---|
| Solved | 6, 4, 7 | 8, 8, 8 | 6, 4, 3 | 5, 5, 5 | 8, 6, 6 | 6, 6, 6 | 7, 3, 3 | 5, 6, 4 |

**How it works.** Models handle language and code handles rules. Groq models propose words and write clues.
Two checks by models that are not the player follow: one without the news must fail to solve the clue, and
one with the passage must reach my answer. Backtracking code fills the grid, because letters must match
exactly. The player (Gemini Flash-Lite) does no other job and never changes. Code enforces miss limits and
scores. The creator learns a table of solve rates, which picks the grid expected to land nearest 5.5 solves
per persona, and up to five short clue-writing lessons.

**What it learned.** Where an answer appears decides who can solve it. Personas who saw only a story's
headline solved 46 of 50 answers that were in a headline, but 6 of 30 that were not. After round 2 was too
easy, it mixed body-only answers back in. The trained table also predicts scores: over its 18 eval and final
scores it was off by 0.8 words on average, against 1.1 for always guessing 5.5. It expected four scores
below 5, and all four were. The lessons were often just reworded, and I can't show that they helped.

**What I would build next.** The table expected about 4 solves from two personas on final-2, and both got 3.
My code used that puzzle anyway, because it asks for more words only when no grid exists. It should also ask
when the best grid is expected to miss. I found this after the results, so I left the code alone.

**What I rejected.** An LLM rewriting its own settings: three scores a round are too few to steer it.
Writing clues after filling the grid: too many failed the checks. A backup player model for rate limits:
that would change the player. Round scores as proof: the news changes every round.

**Where the player is unlike a person.** It looks answers up rather than puzzling them out: over 14 puzzles
it left 92 blanks and made only 18 wrong guesses. It forgets nothing, reads every headline, never gets bored
and learns at once whether a guess is right. Shown the clues without any news it solved 1 of 112, so the
clues do depend on the news, though its instructions also tell it to guess only from what it read.

**Weak spots.** Every clue starts with "This", every final answer is a name, and some are little-known
people. HERZOG is inaccurate (he was asked to record an audiobook, not a volume for a film collaborator),
CHIESA describes a match from last season, BOLAND is hard to follow and BURNHAM is ungrammatical. The
fact-checker often leaves its answer blank for places and companies, so good clues are lost. I found that
after round 4 and left it, because a fix would have changed rounds I had already seen.

**Reruns.** The rounds stopped twice, once on an empty model reply and once when no grid fitted. I fixed the
code each time and restarted from the untrained creator. I made the second fix after seeing rounds 1-4,
which then replayed identically. The eval stalled once on a daily limit before giving any scores. I built
this with an AI coding assistant, Claude Code.
