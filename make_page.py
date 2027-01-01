"""Build play.html, a playable page of the 3 final puzzles: python make_page.py"""
import json
from pathlib import Path


def main():
    puzzles = [json.loads(path.read_text(encoding="utf-8"))
               for path in sorted(Path("output/final").glob("final-*.json"))]
    # "</" inside a string could close the script tag early.
    data = json.dumps(puzzles, ensure_ascii=False).replace("</", "<\\/")
    page = Path("page_template.html").read_text(encoding="utf-8").replace("/*PUZZLES*/", data)
    Path("play.html").write_text(page, encoding="utf-8")
    print(f"play.html has {len(puzzles)} puzzles")


if __name__ == "__main__":
    main()
