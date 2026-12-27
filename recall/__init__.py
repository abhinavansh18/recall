import hashlib
import heapq
import json
import math
import re
import sqlite3
from functools import lru_cache
from pathlib import Path

WEB = Path(__file__).resolve().parent.parent / "web"
DATA = json.loads((WEB / "sample.json").read_text(encoding="utf8"))
GROUPS = [set(g.split()) for g in DATA["groups"]]


def tokens(text):
    return re.findall(r"[a-z0-9À-ÿ\u0900-\u097f]+|[^\W_]+", text.lower())


def vector(words):
    terms = set(words)
    return frozenset(i for i, group in enumerate(GROUPS) if terms & group)


MAX_QUERY_LENGTH = 160


class Index:
    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.execute("CREATE VIRTUAL TABLE IF NOT EXISTS docs USING fts5(title,body,kind UNINDEXED,digest UNINDEXED,bits UNINDEXED)")
        self.cached = lru_cache(maxsize=16)(self._search)

    def sync(self, folder=None):
        def sources():
            if folder is None:
                yield from DATA["docs"]
                return
            root = Path(folder).resolve(strict=True)
            if not root.is_dir():
                raise ValueError("Expected directory")
            for p in sorted(root.rglob("*")):
                rel = p.relative_to(root)
                if any(x.startswith(".") or x in {"node_modules","venv"} for x in rel.parts):
                    continue
                if p.suffix.lower() not in {".py",".js",".rs",".sql",".md",".txt"}:
                    continue
                if p.is_symlink() or not p.is_file() or not p.resolve().is_relative_to(root):
                    continue
                with p.open("rb") as f:
                    raw = f.read(256001)
                if len(raw) <= 256000 and b"\0" not in raw:
                    yield str(rel), "Notes" if p.suffix.lower() in {".md",".txt"} else "Code", raw.decode("utf8")

        old = {r["title"]:r["digest"] for r in self.db.execute("SELECT title,digest FROM docs")}
        seen = set()
        changed = 0
        with self.db:
            for title, kind, body in sources():
                digest = hashlib.sha256(body.encode()).hexdigest()
                if digest in seen:
                    continue
                seen.add(digest)
                if old.pop(title, None) == digest:
                    continue
                self.db.execute("DELETE FROM docs WHERE title=?", (title,))
                bits = sum(1 << i for i in vector(tokens(title+" "+body)))
                self.db.execute("INSERT INTO docs VALUES(?,?,?,?,?)", (title,body,kind,digest,bits))
                changed += 1
            self.db.executemany("DELETE FROM docs WHERE title=?", [(t,) for t in old])
        self.cached.cache_clear()
        return dict(total=len(seen), updated=changed, removed=len(old))

    def search(self, q="", k=10, hybrid=True):
        if len(q)>MAX_QUERY_LENGTH or not 1<=k<=50:
            raise ValueError(f"Query limit {MAX_QUERY_LENGTH} characters, k 1..50")
        return json.loads(self.cached(q,k,hybrid))

    def _search(self,q,k,hybrid):
        match = re.search(r"\b(?:in |type:)(code|notes|guide)\b",q,re.I)
        kind = match[1].title() if match else "%"
        if match:
            q = q[:match.start()] + q[match.end():]
        words = tokens(q)
        scores = {}
        def add(row, reason, score):
            item = scores.setdefault(row["rowid"], dict(title=row["title"],kind=row["kind"],
                preview=row["preview"],score=0,why=[]))
            item["score"] += score
            item["why"].append(reason)

        sql = "SELECT rowid,title,kind,substr(body,1,900) preview,bits FROM docs WHERE kind LIKE ?"
        if words:
            expr = " OR ".join('"'+w+'"' for w in words)
            rows = self.db.execute(sql+" AND docs MATCH ? ORDER BY bm25(docs,3,1) LIMIT 100",(kind,expr))
            for i,row in enumerate(rows):
                add(row,"Keyword",1/(10+i))
        else:
            for row in self.db.execute(sql+" LIMIT ?",(kind,k)):
                add(row,"Browse",0)
        mask = sum(1<<i for i in vector(words)) if hybrid else 0
        if mask:
            # Keyword hits may gain concept credit even outside the concept top k.
            # Only the best k remaining candidates can enter the final ranking.
            def concept_only():
                query = "SELECT rowid,bits FROM docs WHERE kind LIKE ? AND (bits & ?) != 0"
                for row in self.db.execute(query, (kind, mask)):
                    bits = row["bits"]
                    sim = (mask & bits).bit_count() / math.sqrt(mask.bit_count()*bits.bit_count())
                    score = .08 * sim
                    if row["rowid"] in scores:
                        item = scores[row["rowid"]]
                        item["score"] += score
                        item["why"].append("Concept")
                    else:
                        yield score, row["rowid"]

            # nlargest preserves scan order for ties. Fetch previews only for finalists.
            for score, rowid in heapq.nlargest(k, concept_only(), key=lambda pair: pair[0]):
                row = self.db.execute(sql+" AND rowid=?", (kind, rowid)).fetchone()
                if row is not None:
                    add(row, "Concept", score)
        return json.dumps(sorted(scores.values(),key=lambda x:-x["score"])[:k],ensure_ascii=False)
