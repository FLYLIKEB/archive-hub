"""Exercise the API against a cached article without calling GitHub."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "mini-app"))
import app


class ArchiveTests(unittest.TestCase):
    def test_cover_source(self):
        path = "frontend-design/guide.md"
        body = (
            "```md\n![example](example.png)\n```\n"
            "![build](https://img.shields.io/badge/build.svg)\n"
            "<img src='https://example.com/open' width='1' height='1'>\n"
            "![studio](<images/studio photo.jpg>)"
        )
        self.assertEqual(app._article_image({"cover": "/img/cover.jpg"}, body, path),
                         app.RAW + "img/cover.jpg")
        self.assertEqual(app._article_image({"image": "javascript:alert(1)"}, body, path),
                         app.RAW + "archive/frontend-design/images/studio%20photo.jpg")
        self.assertEqual(app._article_image({}, '<img src="https://example.com/photo.webp">', path),
                         "https://example.com/photo.webp")
        self.assertEqual(app._article_image({}, "![bad](https://127.0.0.1/x)", path),
                         app.SITE + "assets/covers/frontend-design.webp")
        self.assertEqual(app._parse("new-topic/item.md", "# Item")["image"],
                         app.SITE + "assets/covers/general.webp")

    def test_read_cached_article(self):
        path = "frontend-design/2026-12-04-guide.md"
        text = "# Design guide\n\nArticle body.\n![Guide](../covers/guide.png)"
        with tempfile.TemporaryDirectory() as temp, patch.multiple(
            app, CACHE_PATH=str(Path(temp) / "cache"), BODY_DIR=temp, DATA_DIR=temp
        ):
            article = app._parse(path, text)
            article.pop("image")  # legacy list cache from before image ingestion
            article["sha"] = "123"
            Path(app._body_path("123")).write_text(text)
            app._write_cache(app._cache_payload([article], "github"))
            client = app.app.test_client()
            listing = client.get("/api/load").get_json()
            self.assertEqual(listing["articles"][0]["image"], app.RAW + "archive/covers/guide.png")
            self.assertEqual(listing["total"], 1)
            self.assertEqual(listing["categories"][0]["key"], "frontend-design")
            self.assertEqual(client.get("/api/article", query_string={"path": path}).get_json()["markdown"], text)
            self.assertEqual(client.get("/api/article?path=bad").status_code, 400)
            with patch.dict(os.environ, ARCHIVE_RELEASE="test"):
                self.assertEqual(client.get("/api/version").get_json()["release"], "test")


if __name__ == "__main__":
    unittest.main()
