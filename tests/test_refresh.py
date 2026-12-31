from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from recall import Index


class SearchRefresh(unittest.TestCase):
    def test_caller_edits_do_not_change_cached_results(self):
        index = Index()
        self.addCleanup(index.db.close)
        with TemporaryDirectory() as folder:
            (Path(folder) / "sample.txt").write_text("firstterm", encoding="utf8")
            index.sync(folder)
            hit = index.search("firstterm")[0]
            original_title = hit["title"]
            original_reasons = hit["why"].copy()
            hit["title"] = "edited"
            hit["why"].append("edited")

            repeated = index.search("firstterm")[0]
            self.assertEqual(repeated["title"], original_title)
            self.assertEqual(repeated["why"], original_reasons)

    def test_cached_hits_and_misses_follow_replacement_and_removal(self):
        index = Index()
        self.addCleanup(index.db.close)
        with TemporaryDirectory() as folder:
            path = Path(folder) / "sample.txt"
            path.write_text("firstterm", encoding="utf8")
            index.sync(folder)
            self.assertTrue(index.search("firstterm"))
            self.assertFalse(index.search("secondterm"))
            path.write_text("secondterm", encoding="utf8")
            index.sync(folder)
            self.assertFalse(index.search("firstterm"))
            self.assertTrue(index.search("secondterm"))
            path.unlink()
            index.sync(folder)
            self.assertFalse(index.search("secondterm"))
