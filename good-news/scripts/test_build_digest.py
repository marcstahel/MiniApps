import unittest
from datetime import datetime, timedelta, timezone
from build_digest import clean, parse, pick

NOW = datetime(2026, 12, 21, 12, tzinfo=timezone.utc)
CONFIG = {"max_items": 3, "max_age_days": 5, "skip_title_words": ["horoscope"],
          "sources": [{"name": "A"}, {"name": "B"}]}


def item(source, n, hours, title="Story"):
    return {"source": source, "link": f"https://x/{source}{n}", "title": title, "date": NOW - timedelta(hours=hours)}


class Tests(unittest.TestCase):
    def test_clean(self):
        self.assertEqual(clean("<p>Bees &amp; trees.</p> <p>The post Bees appeared first on Positive News.</p>"), "Bees & trees.")
        self.assertEqual(clean("Guter Text. Der Beitrag X erschien zuerst auf Good News."), "Guter Text.")
        self.assertEqual(clean('<img src="https://x/a.webp" hspace="5">Ein Satz.'), "Ein Satz.")
        self.assertEqual(clean('&lt;img src="https://x/a.webp"&gt;Ein Satz.'), "Ein Satz.")
        self.assertEqual(clean("Dirt is good for kids. Source"), "Dirt is good for kids.")
        self.assertLessEqual(len(clean("word " * 200)), 241)

    def test_parse_drops_unsafe_links_and_missing_dates(self):
        xml = """<rss><channel>
        <item><title>Ok</title><link>https://a/1</link><pubDate>Mon, 21 Dec 2026 08:00:00 +0000</pubDate></item>
        <item><title>Bad</title><link>javascript:alert(1)</link><pubDate>Mon, 21 Dec 2026 08:00:00 +0000</pubDate></item>
        <item><title>No date</title><link>https://a/2</link></item></channel></rss>"""
        self.assertEqual([i["title"] for i in parse(xml, {"name": "A", "lang": "en"})], ["Ok"])

    def test_pick_mixes_sources_and_filters(self):
        items = [item("A", 1, 1), item("A", 2, 2), item("A", 3, 3), item("B", 1, 9), item("B", 2, 500),
                 item("B", 3, 1, "Your Horoscope")]
        links = [i["link"] for i in pick(items, {"https://x/A1": "2026-12-20"}, CONFIG, NOW)]
        self.assertEqual(links, ["https://x/A2", "https://x/B1", "https://x/A3"])


if __name__ == "__main__":
    unittest.main()
