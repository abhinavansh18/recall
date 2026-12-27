import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from recall import Index


class Search(unittest.TestCase):
    def test_query_length_cli(self):
        with TemporaryDirectory() as tmp:
            db = Path(tmp) / "library.db"
            def search(size):
                return subprocess.run(
                    [sys.executable, "-m", "recall", "search", "x"*size, "--db", str(db)],
                    capture_output=True, text=True,
                )
            result = search(161)
            self.assertEqual(result.returncode, 2)
            self.assertIn("160", result.stderr)
            self.assertFalse(db.exists())
            self.assertEqual(search(160).returncode, 0)

    def test_missing_directory_leaves_no_database(self):
        with TemporaryDirectory() as tmp:
            db = Path(tmp) / "library.db"
            result = subprocess.run(
                [sys.executable, "-m", "recall", "index", str(Path(tmp) / "missing"), "--db", str(db)],
                capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 2)
            self.assertIn("directory", result.stderr)
            self.assertFalse(db.exists())

    def test_sync(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            idx = Index()
            for name in ["a.md","b.md",".hidden.md"]:
                (root/name).write_text("secret" if name.startswith(".") else "before")
            self.assertEqual(idx.sync(root)["total"],1)
            self.assertFalse(idx.search("secret"))
            self.assertEqual(idx.sync(root)["updated"],0)
            self.assertTrue(idx.search("before"))
            (root/"a.md").write_text("after")
            (root/"b.md").unlink()
            idx.sync(root)
            self.assertFalse(idx.search("before"))
            self.assertTrue(idx.search("after"))

    def test_search(self):
        idx = Index()
        idx.sync()
        self.assertEqual(idx.search("memoria in code")[0]["title"],"lookup.py")
        self.assertFalse(idx.search("memoria",hybrid=False))
        self.assertTrue(idx.search("पासवर्ड"))
        self.assertFalse(idx.search('xyz" *'))
        with self.assertRaises(ValueError):
            idx.search("x"*161)

    def test_concept_top_k(self):
        from recall import vector
        idx = Index()
        self.addCleanup(idx.db.close)
        bits = sum(1 << i for i in vector(["memoria"]))
        self.assertTrue(bits)
        rows = [(str(i), "x"*1000, "Code", str(i), bits) for i in range(200)]
        rows.append(("keyword", "memoria", "Code", "mixed", bits))
        rows.append(("filtered", "memoria", "Notes", "other", bits))
        idx.db.executemany("INSERT INTO docs VALUES(?,?,?,?,?)", rows)
        result = idx.search("memoria in code", 3)
        self.assertEqual([r["title"] for r in result], ["keyword", "0", "1"])
        self.assertEqual(result[0]["why"], ["Keyword", "Concept"])
        self.assertEqual(result[1]["preview"], "x"*900)
        self.assertEqual(len(idx.search("memoria in code", 50)), 50)
