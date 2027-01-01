# Improvement log

Written by the code. Target: 5 or 6 of 8 words for each persona.

## dev-1 (2026-12-18), policy v0

- sports_fan: 4 of 8
- entertainment_fan: 0 of 8
- current_affairs_fan: 5 of 8
- In the 5-6 band: 1 of 3. Mean distance: 2.0

What the creator changed:

- Solve rate for `full|headline|direct`: 0.5 -> 0.33 (0 of 1 solved so far)
- Solve rate for `full|headline|oblique`: 0.5 -> 0.67 (1 of 1 solved so far)
- Solve rate for `full|body|direct`: 0.5 -> 0.67 (1 of 1 solved so far)
- Solve rate for `full|body|oblique`: 0.5 -> 0.71 (4 of 5 solved so far)
- Solve rate for `headlines|headline|direct`: 0.5 -> 0.75 (2 of 2 solved so far)
- Solve rate for `headlines|headline|oblique`: 0.5 -> 0.67 (1 of 1 solved so far)
- Solve rate for `headlines|body|direct`: 0.5 -> 0.33 (0 of 1 solved so far)
- Solve rate for `headlines|body|oblique`: 0.5 -> 0.11 (0 of 7 solved so far)
- Lesson added: Include a unique, concrete detail (e.g., exact height, age) that only the answer possesses.
- Lesson added: When using a direct clue, name a specific person or entity involved to anchor the answer.
- Lesson added: Avoid vague occupational descriptions; add a distinctive action or context.
- Lesson added: Ensure the fact chosen cannot plausibly apply to another plausible answer; eliminate ambiguity.
- Lesson added: Oblique clues should reference a notable event or outcome that only the target is linked to.
