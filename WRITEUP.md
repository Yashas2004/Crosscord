# Write-up: a crossword engine that learns

**Key choices.** I let models handle language and code handle rules. Groq models propose words and write
clues; backtracking code fills the grid, because exact letter constraints need a guarantee. Each clue is
checked twice by models that are not the player: one without the news must fail to solve it, and one with
the passage must reach my answer. The player (Gemini Flash-Lite) does no other job and never changes. Code
enforces miss limits and scores. The creator learns in two ways: a table of solve rates, which picks the
grid expected to land nearest 5.5 solves per persona, and up to five short clue-writing lessons.

**What I rejected.** An LLM rewriting its own settings, because three scores a round are too few to steer
it. Writing clues only after the grid was filled, because too many failed the checks. Falling back to
another player model on rate limits, because that would change the player. Using round scores as proof,
because the news changes every round.

**What the creator learned.** Mostly that where an answer appears decides who can solve it. Personas who
saw only a story's headline solved 46 of 50 answers that were in a headline, but 6 of 30 that were not.
Round 2 used only headline answers and was too easy (8, 8, 8), so the creator mixed body-only answers back
in. The lessons were often just reworded, and I can't show that they helped.

**Did it improve?** Scores are words solved by the sports, entertainment and current affairs fans.

| Learning rounds and finals | 1 | 2 | 3 | 4 | 5 | Final-1 | Final-2 | Final-3 |
|---|---|---|---|---|---|---|---|---|
| Solved | 6, 4, 7 | 8, 8, 8 | 6, 4, 3 | 5, 5, 5 | 8, 6, 6 | 6, 6, 6 | 7, 3, 3 | 5, 6, 4 |

The fair test is three earlier days that were never used for learning. The first and last creators got the
same news and the same proposed words.

| Held-out days | Dec 21 | Dec 22 | Dec 23 | In the 5-6 band | Mean distance from it |
|---|---|---|---|---|---|
| First creator (v0) | 6, 8, 5 | 3, 2, 4 | 6, 5, 5 | 5 of 9 | 0.89 |
| Last creator (v5) | 5, 5, 4 | 4, 4, 5 | 5, 6, 3 | 5 of 9 | 0.56 |

The result is mixed. The last creator did not hit the band more often. Its misses were smaller on average:
four of the nine scores moved closer to the band, two moved further away and three stayed inside it. With
nine scores this could be chance, so I don't claim that it improved.

**Two stops.** The first run stopped in round 2: a model returned no entertainment words and my code
accepted the empty list. I made it ask again with the articles split in half. The second run stopped in
round 5: only 8 words had usable clues and no grid fitted them. I made it ask for more words when no grid
exists. Each time I restarted from the untrained creator. I made the second fix after seeing rounds 1-4,
which then replayed identically from the cache. Prompts, models and scoring did not change.
The eval also stalled once on Groq's daily limit before producing any scores, and completed on a second try.

**How the player is unlike a person.** It remembers everything it reads, reads every headline, never gets
bored, and knows far more than a typical fan. It is told at once whether each guess is right, and gets one
try per word.

**Limitations.** Final-2 missed the band for all three personas; only 2 usable words that day were in a
headline. Some final clues are weak: HERZOG is inaccurate (he was asked to record an audiobook, not a
volume for a film collaborator), CHIESA describes a match from last season, BOLAND is hard to follow and
BURNHAM is ungrammatical. Every final answer is a name. One cause is a flaw I found after round 4: for
places and companies the fact-checker often leaves its answer blank, so good clues are rejected. I left it,
because fixing it would have changed rounds I had already seen. Each puzzle was played once per persona,
so I have not measured how much scores vary by chance.
