"""テスト (ネットワークを使わずに実行できる)。  python -m unittest discover tests"""
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from scraper.config import FieldRule, load_config, parse_config
from scraper.exporters import export
from scraper.fetcher import FetchError, PoliteFetcher
from scraper.parser import convert, parse_items
from scraper.runner import scrape

ROOT = Path(__file__).resolve().parent.parent
FIX = ROOT / "tests" / "fixtures"
BASE = "https://shop.example.com"


def page(name):
    return (FIX / name).read_text(encoding="utf-8")


class FakeSession:
    """URL ごとに決まった応答を返す requests.Session の代わり。"""

    def __init__(self, pages, robots="", statuses=None):
        self.pages = pages
        self.robots = robots
        self.statuses = statuses or {}
        self.headers = {}
        self.calls = []

    def get(self, url, timeout=None):
        self.calls.append(url)
        if url.endswith("/robots.txt"):
            return SimpleNamespace(status_code=200, text=self.robots, encoding="utf-8")
        queue = self.statuses.get(url)
        status = queue.pop(0) if queue else 200
        return SimpleNamespace(status_code=status, text=self.pages.get(url, ""), encoding="utf-8",
                               apparent_encoding="utf-8")


CONFIG = {
    "name": "test",
    "start_url": f"{BASE}/list?page=1",
    "item_selector": ".item",
    "fields": {
        "title": {"selector": ".title"},
        "price": {"selector": ".price", "type": "int"},
        "rating": {"selector": ".star", "attr": "class", "map": {"One": 1, "Three": 3, "Five": 5}},
        "url": {"selector": "a", "attr": "href", "type": "url"},
    },
    "next_page_selector": "a.next",
    "max_pages": 5,
    "delay_sec": 0.5,
    "detail": {"url_field": "url", "fields": {
        "stock": {"selector": ".stock", "regex": r"残り (\d+) 点", "type": "int", "default": 0},
        "tags": {"selector": ".tags li", "all": True},
    }},
}


def fetcher_for(session):
    f = PoliteFetcher("test-agent", delay_sec=0.5, session=session)
    f.delay_sec = 0  # テストでは待たない
    return f


class ConvertTest(unittest.TestCase):
    def test_types(self):
        self.assertEqual(convert("¥1,280", FieldRule(type="int")), 1280)
        self.assertEqual(convert("£51.77", FieldRule(type="number")), 51.77)
        self.assertEqual(convert("価格未定", FieldRule(type="int", default=None)), None)
        self.assertEqual(convert("/a", FieldRule(type="url"), "https://x.com/list/"), "https://x.com/a")
        self.assertEqual(convert("star-rating Four", FieldRule(map={"Four": 4})), 4)
        self.assertEqual(convert("In stock (22 available)", FieldRule(regex=r"\((\d+) available", type="int")), 22)


class ConfigTest(unittest.TestCase):
    def test_sample_config_is_valid(self):
        cfg = load_config(ROOT / "configs" / "books_toscrape.json")
        self.assertEqual(cfg.detail.url_field, "url")

    def test_too_fast_is_rejected(self):
        with self.assertRaises(ValueError):
            parse_config({**CONFIG, "delay_sec": 0.1})

    def test_bad_type(self):
        bad = {**CONFIG, "fields": {"x": {"selector": "a", "type": "date"}}}
        with self.assertRaises(ValueError):
            parse_config(bad)


class ScrapeTest(unittest.TestCase):
    def setUp(self):
        self.session = FakeSession({
            f"{BASE}/list?page=1": page("list_page1.html"),
            f"{BASE}/list?page=2": page("list_page2.html"),
            f"{BASE}/items/a": page("detail_a.html"),
        })

    def test_pagination_detail_and_loop_guard(self):
        rows = scrape(parse_config(CONFIG), fetcher_for(self.session))
        self.assertEqual([r["title"] for r in rows], ["商品A", "商品B", "商品C"])
        self.assertEqual(rows[0]["price"], 1280)
        self.assertEqual(rows[0]["rating"], 3)
        self.assertEqual(rows[0]["stock"], 12)
        self.assertEqual(rows[0]["tags"], "雑貨 | ギフト")
        self.assertEqual(rows[2]["price"], "")       # 「価格未定」は空
        # page2 の「最初へ」リンクで無限ループしない
        self.assertEqual(self.session.calls.count(f"{BASE}/list?page=1"), 1)

    def test_robots_disallow(self):
        session = FakeSession({}, robots="User-agent: *\nDisallow: /list")
        with self.assertRaises(FetchError):
            scrape(parse_config(CONFIG), fetcher_for(session))

    def test_retry_on_503(self):
        url = f"{BASE}/items/a"
        session = FakeSession({url: "ok"}, statuses={url: [503, 200]})
        with mock.patch("scraper.fetcher.time.sleep"):
            self.assertEqual(fetcher_for(session).get(url), "ok")

    def test_404_is_not_retried(self):
        url = f"{BASE}/missing"
        session = FakeSession({}, statuses={url: [404]})
        with self.assertRaises(FetchError):
            fetcher_for(session).get(url)
        self.assertEqual(session.calls.count(url), 1)


class ExportTest(unittest.TestCase):
    def test_csv_and_json(self):
        rows = parse_items(page("list_page1.html"), ".item", parse_config(CONFIG).fields, BASE)
        with tempfile.TemporaryDirectory() as d:
            csv_text = export(rows, Path(d) / "r.csv").read_text(encoding="utf-8-sig")
            self.assertTrue(csv_text.startswith("title,price,rating,url"))
            self.assertIn("商品B", export(rows, Path(d) / "r.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
