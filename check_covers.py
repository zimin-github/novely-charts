#!/usr/bin/env python3
"""Проверяет обложки отобранных подборок так, как их найдёт приложение.

Запускается руками после правки `curated_shelves.json`, нужен Pillow. На каждую
книгу — запрос к поиску Apple, как в приложении, не чаще 20 в минуту. Картинка
читается в память, считается и выбрасывается: обложки Apple мы не храним.

    python3 check_covers.py
"""
import io
import json
import time
import unicodedata
import urllib.parse
import urllib.request

from PIL import Image

from build_charts import CURATED_FILE

AGENT = {"User-Agent": "book-list-check/1.0"}
LATIN = dict(zip("абвгдеёжзийклмнопрстуфхцчшщъыьэюя", [
    "a", "b", "v", "g", "d", "e", "e", "zh", "z", "i", "y", "k", "l", "m", "n", "o", "p", "r",
    "s", "t", "u", "f", "h", "ts", "ch", "sh", "sch", "", "y", "", "e", "yu", "ya"]))


def fetch(url: str) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=40) as response:
        return response.read()


def compact(text: str) -> str:
    folded = unicodedata.normalize("NFKD", text.lower().replace("&", "и"))
    return "".join(c for c in folded if c.isalnum())


def latin(text: str) -> str:
    return compact("".join(LATIN.get(c, c) for c in text.lower()))


def apple_artwork(title: str, author: str) -> str | None:
    """Первый из пяти ответов с этим названием и фамилией — его и берёт приложение."""
    query = urllib.parse.urlencode({"term": f"{title} {author}", "media": "ebook", "limit": 5})
    time.sleep(3.3)
    results = json.loads(fetch(f"https://itunes.apple.com/search?{query}"))["results"]
    for result in results:
        if compact(title) in compact(result.get("trackName", "")) and \
                latin(author.split()[-1]) in latin(result.get("artistName", "")):
            return result.get("artworkUrl100")
    return None


def is_plain(url: str) -> bool:
    """Заглушка — один шаблон: 5:7, ровный цветной фон и белый текст."""
    image = Image.open(io.BytesIO(fetch(url.replace("100x100bb", "200x300bb")))).convert("RGB")
    if image.size != (200, 280):
        return False
    pixels = image.resize((60, 90), Image.BILINEAR).load()
    rows, background = [], 0
    for y in range(90):
        row = [pixels[x, y] for x in range(60)]
        edge = row[:4] + row[-4:]
        middle = tuple(sorted(p[i] for p in edge)[4] for i in range(3))
        rows.append(middle)
        background += sum(max(abs(p[i] - middle[i]) for i in range(3)) < 22 for p in row)
    jump = max(max(abs(a[i] - b[i]) for i in range(3)) for a, b in zip(rows, rows[1:]))
    saturation = sum(max(r) - min(r) for r in rows) / 90
    light = sum(sum(r) / 3 for r in rows) / 90
    return background / 5400 > 0.6 and jump <= 5 and 40 <= saturation <= 195 and 75 <= light <= 142


def main() -> int:
    problems = 0
    for slug, books in json.loads(CURATED_FILE.read_text(encoding="utf-8")).items():
        counts = {"real": 0, "plain": 0, "missing": 0}
        for title, author, *marks in books:
            url = apple_artwork(title, author)
            kind = "missing" if url is None else "plain" if is_plain(url) else "real"
            counts[kind] += 1
            if kind == "missing":
                print(f"{slug}: нет у Apple, проверить Фантлаб: {title} — {author}")
            elif (kind == "plain") != ("plain" in marks):
                problems += 1
                print(f"{slug}: пометка plain не сходится ({kind}): {title} — {author}")
        print(slug, counts)
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
