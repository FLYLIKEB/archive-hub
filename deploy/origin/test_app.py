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
    def test_read_cached_article(self):
        path = "frontend-design/2026-12-04-guide.md"
        text = "# Design guide\n\nArticle body."
        with tempfile.TemporaryDirectory() as temp, patch.multiple(
            app, CACHE_PATH=str(Path(temp) / "cache"), BODY_DIR=temp, DATA_DIR=temp
        ):
            article = app._parse(path, text)
            article["sha"] = "123"
            Path(app._body_path("123")).write_text(text)
            app._write_cache(app._cache_payload([article], "github"))
            client = app.app.test_client()
            listing = client.get("/api/load").get_json()
            self.assertEqual(listing["total"], 1)
            self.assertEqual(listing["categories"][0]["key"], "frontend-design")
            self.assertEqual(client.get("/api/article", query_string={"path": path}).get_json()["markdown"], text)
            self.assertEqual(client.get("/api/article?path=bad").status_code, 400)
            with patch.dict(os.environ, ARCHIVE_RELEASE="test"):
                self.assertEqual(client.get("/api/version").get_json()["release"], "test")


if __name__ == "__main__":
    unittest.main()
