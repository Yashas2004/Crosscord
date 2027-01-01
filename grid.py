"""Fill a 9x9 grid with 8 connected words by backtracking. No LLM here."""
import random
from collections import Counter

SIZE = 9
WORDS = 8
MAX_PER_ARTICLE = 2
MIN_ARTICLES = 5
TOPICS = {"sports", "entertainment", "current_affairs"}
ACROSS, DOWN = (0, 1), (1, 0)


def find_grids(candidates, seed, want=200):
    """Collect different valid layouts.

    Each try leans by a random amount towards headline or body words. So the layouts cover every
    mix, and the learned table, not this search, decides which mix is used.
    """
    rng = random.Random(seed)
    layouts, seen = [], set()
    for _ in range(want * 5):
        if len(layouts) == want:
            break
        lean = rng.random()
        layout = fill({}, [], candidates, rng, lean, [400])
        if layout:
            key = frozenset((w["answer"], row, col) for w, row, col, _ in layout)
            if key not in seen:
                seen.add(key)
                layouts.append(layout)
    return layouts


def fill(cells, placed, candidates, rng, lean, budget):
    """Add one word, recurse, and undo it if the rest cannot be completed."""
    if len(placed) == WORDS:
        topics = {w["topic"] for w, *_ in placed}
        articles = {w["article_id"] for w, *_ in placed}
        return placed if topics >= TOPICS and len(articles) >= MIN_ARTICLES else None
    if budget[0] <= 0:
        return None
    budget[0] -= 1

    used = {w["answer"] for w, *_ in placed}
    from_article = Counter(w["article_id"] for w, *_ in placed)
    unused = [w for w in candidates
              if w["answer"] not in used and from_article[w["article_id"]] < MAX_PER_ARTICLE]
    unused.sort(key=lambda w: rng.random() * (lean if w["in_headline"] else 1 - lean), reverse=True)
    for word in unused:
        spots = find_spots(cells, word["answer"], rng)
        for row, col, step in spots[:2]:
            new_cells = dict(cells)
            for i, letter in enumerate(word["answer"]):
                new_cells[row + i * step[0], col + i * step[1]] = letter
            result = fill(new_cells, placed + [(word, row, col, step)], candidates, rng, lean, budget)
            if result:
                return result
    return None


def find_spots(cells, answer, rng):
    """Every legal place for a word. After the first word, only try squares where letters cross."""
    if cells:
        starts = {(row - i * step[0], col - i * step[1], step)
                  for (row, col), letter in cells.items()
                  for i in range(len(answer)) if answer[i] == letter
                  for step in (ACROSS, DOWN)}
    else:
        starts = {(row, col, step) for row in range(SIZE) for col in range(SIZE) for step in (ACROSS, DOWN)}
    spots = [spot for spot in sorted(starts) if fits(cells, answer, *spot)]
    rng.shuffle(spots)
    return spots


def fits(cells, answer, row, col, step):
    down, right = step
    last = len(answer) - 1
    if row < 0 or col < 0:
        return False
    if row + last * down >= SIZE or col + last * right >= SIZE:
        return False
    # The cells just before and after the word must be empty.
    if (row - down, col - right) in cells or (row + (last + 1) * down, col + (last + 1) * right) in cells:
        return False
    crossings, previous_filled = 0, False
    for i, letter in enumerate(answer):
        r, c = row + i * down, col + i * right
        if (r, c) in cells:
            # Two filled cells in a row would mean lying on top of another word.
            if cells[r, c] != letter or previous_filled:
                return False
            crossings += 1
            previous_filled = True
        else:
            # A new letter may not touch a word beside it: that would make an accidental word.
            if (r + right, c + down) in cells or (r - right, c - down) in cells:
                return False
            previous_filled = False
    return crossings > 0 or not cells


def number(layout):
    """Turn a layout into grid rows plus words with standard crossword ids."""
    cells = {}
    for word, row, col, step in layout:
        for i, letter in enumerate(word["answer"]):
            cells[row + i * step[0], col + i * step[1]] = letter
    rows = ["".join(cells.get((r, c), "#") for c in range(SIZE)) for r in range(SIZE)]

    starts = sorted({(row, col) for _, row, col, _ in layout})
    words = []
    for word, row, col, step in layout:
        direction = "across" if step == ACROSS else "down"
        words.append({**word, "id": f"{starts.index((row, col)) + 1}{direction[0].upper()}",
                      "direction": direction, "row": row + 1, "col": col + 1})
    words.sort(key=lambda w: (int(w["id"][:-1]), w["id"][-1]))
    return rows, words
