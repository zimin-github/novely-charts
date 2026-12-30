"""Отобранные подборки и раскладка по полкам. Сети не нужно."""
import datetime
import unittest

import build_charts as charts

SLUGS = ("nonFiction", "business", "psychology", "biography")


def chart_book(title, author="Автор"):
    return {"id": title, "title": title, "authors": [author], "coverURL": "https://example/c.jpg"}


def shelves():
    built = {
        slug: charts.build_shelf(slug, charts.GENRES[slug])
        for slug in SLUGS
    }
    # Чужие полки, в которых есть книги из списков — и латиницей подписанные.
    stolen = [chart_book("Стив Джобс", "Walter Isaacson"), chart_book("Космос: эволюция вселенной", "Carl Sagan")]
    built["popular"] = {"books": [chart_book(f"Популярная {n}") for n in range(30)]}
    built["fantasy"] = {"books": stolen + [chart_book(f"Сказка {n}") for n in range(40)]}
    return built


class CuratedShelves(unittest.TestCase):
    def test_lists_are_complete_and_unique(self):
        self.assertEqual(set(charts.CURATED), set(SLUGS))
        books = [book for slug in SLUGS for book in charts.CURATED[slug]]
        for slug in SLUGS:
            self.assertEqual(len(charts.CURATED[slug]), 36, slug)
        for book in books:
            title, author = book["title"], book["authors"][0]
            self.assertTrue(charts.has_cyrillic(title) and author.strip(), title)
            self.assertNotRegex(title, r"[/;]", title)
            self.assertFalse(any(marker in title.lower() for marker in charts.JUNK_MARKERS), title)
        self.assertEqual(len({charts.book_key(book) for book in books}), len(books))
        self.assertEqual(len({book["id"] for book in books}), len(books))

    def test_each_shelf_shows_24_and_nobody_else_takes_them(self):
        placed = charts.place_across_shelves(shelves(), "2027-01-01")
        for slug in SLUGS:
            self.assertEqual(len(placed[slug]["books"]), 24, slug)
            self.assertEqual(placed[slug]["source"], "curated")
        fantasy = [book["title"] for book in placed["fantasy"]["books"]]
        self.assertEqual(len(fantasy), 24)
        self.assertTrue(all(title.startswith("Сказка") for title in fantasy), fantasy)

    def test_plain_covers_are_few_and_never_up_front(self):
        for slug in SLUGS:
            plain = [b for b in charts.CURATED[slug] if b["id"] in charts.PLAIN_COVERS]
            self.assertLessEqual(len(plain), 3, slug)
        start = datetime.date(2027, 1, 1)
        for n in range(366):
            placed = charts.place_across_shelves(shelves(), str(start + datetime.timedelta(days=n)))
            for slug in SLUGS:
                front = [b["id"] for b in placed[slug]["books"][:charts.FRONT_BOOKS]]
                self.assertFalse(charts.PLAIN_COVERS & set(front), (slug, n))
                self.assertEqual(len(placed[slug]["books"]), 24)

    def test_first_books_change_from_day_to_day(self):
        start = datetime.date(2027, 1, 1)
        days = [str(start + datetime.timedelta(days=n)) for n in range(7)]
        for slug in SLUGS:
            leads = [charts.place_across_shelves(shelves(), day)[slug]["books"][0]["title"] for day in days]
            self.assertGreaterEqual(len(set(leads)), 5, f"{slug}: {leads}")

    def test_same_day_same_feed(self):
        self.assertEqual(
            charts.place_across_shelves(shelves(), "2027-01-01"),
            charts.place_across_shelves(shelves(), "2027-01-01"),
        )


if __name__ == "__main__":
    unittest.main()
