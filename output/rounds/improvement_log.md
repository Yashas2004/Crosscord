# Improvement log

Written by the code. Target: 5 or 6 of 8 words for each persona.

## round-1 (2026-12-24), policy v0

- sports_fan: 6 of 8
- entertainment_fan: 4 of 8
- current_affairs_fan: 7 of 8
- In the 5-6 band: 1 of 3. Mean distance: 0.667

What the creator changed:

- Solve rate for `full|headline|direct`: 0.5 -> 0.83 (4 of 4 solved so far)
- Solve rate for `full|headline|oblique`: 0.5 -> 0.33 (0 of 1 solved so far)
- Solve rate for `full|body|direct`: 0.5 -> 0.67 (1 of 1 solved so far)
- Solve rate for `full|body|oblique`: 0.5 -> 0.75 (2 of 2 solved so far)
- Solve rate for `headlines|headline|direct`: 0.5 -> 0.7 (6 of 8 solved so far)
- Solve rate for `headlines|headline|oblique`: 0.5 -> 0.75 (2 of 2 solved so far)
- Solve rate for `headlines|body|direct`: 0.5 -> 0.25 (0 of 2 solved so far)
- Solve rate for `headlines|body|oblique`: 0.5 -> 0.5 (2 of 4 solved so far)
- Lesson added: Include a unique, news‑specific detail (e.g., exact date or venue) that only the correct answer shares.
- Lesson added: Avoid generic surnames or titles that could apply to multiple people; pick a fact that distinguishes the answer.
- Lesson added: When naming a person or place in a direct clue, add a qualifier that ties them uniquely to the answer.
- Lesson added: Use a specific role or action from the story rather than a broad category to reduce ambiguity.
- Lesson added: If a clue led to multiple plausible guesses, rephrase to eliminate the alternative by referencing a detail only the answer possesses.

## round-2 (2026-12-25), policy v1

- sports_fan: 8 of 8
- entertainment_fan: 8 of 8
- current_affairs_fan: 8 of 8
- In the 5-6 band: 0 of 3. Mean distance: 2.0

What the creator changed:

- Solve rate for `full|headline|direct`: 0.83 -> 0.9 (8 of 8 solved so far)
- Solve rate for `full|headline|oblique`: 0.33 -> 0.71 (4 of 5 solved so far)
- Solve rate for `headlines|headline|direct`: 0.7 -> 0.83 (14 of 16 solved so far)
- Solve rate for `headlines|headline|oblique`: 0.75 -> 0.92 (10 of 10 solved so far)
- Lesson added: Add an exact numeric or measurable fact (percentage, score, time) that only the answer can match.
- Lesson removed: Avoid generic surnames or titles that could apply to multiple people; pick a fact that distinguishes the answer.

## round-3 (2026-12-26), policy v2

- sports_fan: 6 of 8
- entertainment_fan: 4 of 8
- current_affairs_fan: 3 of 8
- In the 5-6 band: 1 of 3. Mean distance: 1.0

What the creator changed:

- Solve rate for `full|headline|direct`: 0.9 -> 0.92 (10 of 10 solved so far)
- Solve rate for `full|headline|oblique`: 0.71 -> 0.78 (6 of 7 solved so far)
- Solve rate for `full|body|direct`: 0.67 -> 0.6 (2 of 3 solved so far)
- Solve rate for `full|body|oblique`: 0.75 -> 0.83 (4 of 4 solved so far)
- Solve rate for `headlines|headline|direct`: 0.83 -> 0.77 (16 of 20 solved so far)
- Solve rate for `headlines|headline|oblique`: 0.92 -> 0.94 (14 of 14 solved so far)
- Solve rate for `headlines|body|direct`: 0.25 -> 0.12 (0 of 6 solved so far)
- Solve rate for `headlines|body|oblique`: 0.5 -> 0.3 (2 of 8 solved so far)
- Lesson added: Include a unique, news‑specific detail that only the answer possesses.
- Lesson added: When naming a person or place, add a qualifier that ties them uniquely to the answer.
- Lesson added: Use a specific role or action from the story rather than a broad category.
- Lesson added: If a clue yields multiple plausible guesses, reference a detail only the answer has to eliminate alternatives.
- Lesson removed: Include a unique, news‑specific detail (e.g., exact date or venue) that only the correct answer shares.
- Lesson removed: When naming a person or place in a direct clue, add a qualifier that ties them uniquely to the answer.
- Lesson removed: Use a specific role or action from the story rather than a broad category to reduce ambiguity.
- Lesson removed: If a clue led to multiple plausible guesses, rephrase to eliminate the alternative by referencing a detail only the answer possesses.
- Lesson removed: Add an exact numeric or measurable fact (percentage, score, time) that only the answer can match.

## round-4 (2026-12-27), policy v3

- sports_fan: 5 of 8
- entertainment_fan: 5 of 8
- current_affairs_fan: 5 of 8
- In the 5-6 band: 3 of 3. Mean distance: 0.0

What the creator changed:

- Solve rate for `full|headline|oblique`: 0.78 -> 0.83 (9 of 10 solved so far)
- Solve rate for `full|body|oblique`: 0.83 -> 0.82 (8 of 9 solved so far)
- Solve rate for `headlines|headline|oblique`: 0.94 -> 0.95 (20 of 20 solved so far)
- Solve rate for `headlines|body|oblique`: 0.3 -> 0.25 (4 of 18 solved so far)
- Lesson added: State a concrete result or event (e.g., scored, injured) to make the clue decisive.
- Lesson removed: When naming a person or place, add a qualifier that ties them uniquely to the answer.
- Lesson removed: If a clue yields multiple plausible guesses, reference a detail only the answer has to eliminate alternatives.

## round-5 (2026-12-28), policy v4

- sports_fan: 8 of 8
- entertainment_fan: 6 of 8
- current_affairs_fan: 6 of 8
- In the 5-6 band: 2 of 3. Mean distance: 0.667

What the creator changed:

- Solve rate for `full|headline|direct`: 0.92 -> 0.92 (11 of 11 solved so far)
- Solve rate for `full|headline|oblique`: 0.83 -> 0.88 (13 of 14 solved so far)
- Solve rate for `full|body|direct`: 0.6 -> 0.75 (5 of 6 solved so far)
- Solve rate for `headlines|headline|direct`: 0.77 -> 0.79 (18 of 22 solved so far)
- Solve rate for `headlines|headline|oblique`: 0.95 -> 0.97 (28 of 28 solved so far)
- Solve rate for `headlines|body|direct`: 0.12 -> 0.21 (2 of 12 solved so far)
- Lesson added: State a concrete result or event (e.g., promised, considered, negotiating) to make the clue decisive.
- Lesson added: Avoid clues that rely on a single quoted line or phrase that few readers recall.
- Lesson added: When using direct clues, name a person or place that is a central focus of the article.
- Lesson removed: State a concrete result or event (e.g., scored, injured) to make the clue decisive.
