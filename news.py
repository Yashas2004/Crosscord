"""Fetch one finished day of Guardian news and cache it on disk."""
import json
import os
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

import requests

SECTIONS = {
    "sports": "sport|football",
    "entertainment": "film|music|culture|tv-and-radio|stage",
    "current_affairs": "politics|business|technology|world|uk-news|us-news",
}
ARTICLES_PER_TOPIC = 8
MAX_WORDS = 400
SKIP = re.compile(r"\blive\b|quiz|crossword|in review|of the year|best .* of 20\d\d|as it happened", re.I)

# Grim stories make poor puzzles. They are used only when a topic has too few others.
GRIM = re.compile(r"obituar|kill|murder|dead|death|\bdie[sd]?\b|dying|shoot|\bshot|\bguns?\b|stabb|rape|abuse|assault|"
                  r"cancer|suicide|terror|bomb|massacre|victim|funeral|genocide|famine|epstein|\bsex", re.I)


def words_in(text):
    """The words of a text as plain capital letters: "Pelé's win" -> PELE, S, WIN."""
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.findall(r"[A-Z]+", plain.upper().replace("'", " "))


def get_news(day):
    path = Path("cache/news") / f"{day}.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))

    # The Guardian dates articles in UTC. A day that is not over would be cached half empty.
    if day >= datetime.now(timezone.utc).date().isoformat():
        raise SystemExit(f"{day} is not over yet in UTC. Try again after 05:30 IST the next day.")

    articles = []
    for topic, sections in SECTIONS.items():
        found = usable(fetch(day, sections), day)
        if len(found) < ARTICLES_PER_TOPIC:
            print(f"  warning: only {len(found)} {topic} articles on {day}")
        pleasant = [item for item in found if not GRIM.search(item["webTitle"])]
        grim = [item for item in found if GRIM.search(item["webTitle"])]
        chosen = spread(pleasant, ARTICLES_PER_TOPIC)
        chosen += grim[:ARTICLES_PER_TOPIC - len(chosen)]
        for item in chosen:
            articles.append({
                "id": f"a{len(articles) + 1:02d}",
                "topic": topic,
                "headline": item["webTitle"].split(" | ")[0].strip(),
                "body": " ".join(item["fields"]["bodyText"].split()[:MAX_WORDS]),
                "url": item["webUrl"],
                "published_date": item["webPublicationDate"][:10],
            })
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(articles, indent=1, ensure_ascii=False), encoding="utf-8")
    return articles


def fetch(day, sections):
    params = {
        "section": sections, "from-date": day, "to-date": day, "type": "article",
        "page-size": 50, "show-fields": "bodyText", "api-key": os.environ["GUARDIAN_API_KEY"],
    }
    response = requests.get("https://content.guardianapis.com/search", params=params, timeout=30)
    if response.status_code != 200:  # do not print the URL: it contains the key
        raise SystemExit(f"Guardian API returned status {response.status_code}")
    return response.json()["response"]["results"]


def usable(items, day):
    good = []
    for item in items:
        long_enough = len(item["fields"].get("bodyText", "").split()) >= 150
        same_day = item["webPublicationDate"][:10] == day
        if long_enough and same_day and not SKIP.search(item["webTitle"]):
            good.append(item)
    return good


def spread(items, count):
    """Take items evenly across the day instead of only the newest ones."""
    if len(items) <= count:
        return items
    return [items[i * len(items) // count] for i in range(count)]
