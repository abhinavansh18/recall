# Recall

[Try the synthetic library](https://abhinavansh18.github.io/recall/) · [Build history](https://github.com/abhinavansh18/recall/actions) · [Engineering notes](docs/design.md)

Search UTF-8 notes and code locally. Try **memoria in code** to find an English Python cache example. The browser demo downloads nine synthetic records and searches in memory. It sends no search terms to the server. Browser scoring uses token overlap plus concept cosine and differs from Python BM25.

## Local use

Search and demo accept queries up to 160 characters. Longer queries fail before the database opens.

The index command checks that the notes directory exists before opening or creating the database.

Run from the checkout with Python 3.13 and SQLite FTS5. The core uses the standard library.

```sh
python -m recall demo "पासवर्ड"
python -m recall index ./my-notes --db library.db
python -m recall search "backup in notes" --db library.db
python -m unittest discover -s tests
python benchmark.py
```

Use one dedicated database per trusted directory. Reindexing replaces that database's collection, including removal of missing entries. The database contains plaintext copies. Keep it outside shared or synced folders. Never stage private inputs. The scanner accepts md, txt, py, rs, js and sql up to 256000 bytes per file. Invalid UTF-8 aborts the transaction. Hidden paths are skipped. Avoid untrusted or concurrently changing trees.

```python
from recall import Index

library = Index("library.db")
print(library.sync("my-notes"))
print(library.search("cache in code", k=5))
library.db.close()
```

## Synthetic REST service

In a virtual environment run `python -m pip install -r requirements.txt` then `python -m uvicorn recall.api:app --no-access-log`. Open http://127.0.0.1:8000/docs or request `GET /search?q=memoria&k=3`. Alternatively build with `docker build -t recall .` and run `docker run --rm -p 127.0.0.1:8000:8000 recall`. The service has no private index, upload route or filesystem parameters.

## Repository map

- `recall/` contains the SDK, CLI and API.
- `web/` contains the two public assets. The fixture doubles as the concept vocabulary.
- `tests/` and `benchmark.py` cover behavior and retrieval measurements.
- `.github/` runs checks on pushes, PRs and Mondays at 04:17 UTC. Dependabot proposes weekly updates for Python, Docker and Actions. Review and merge manually. Only successful main pushes deploy Pages. Revert a bad commit via PR to redeploy the previous version.

This first release uses a curated vocabulary. Neural embeddings, distributed peers and private web browsing are outside this release.

## Broad concept searches

Run `python benchmark_concepts.py` to measure top-three retrieval over 5,000
synthetic concept matches. The script reports the median of nine uncached
queries and measures Python allocations separately. SQLite native memory and
index construction are excluded. Hybrid search scans matching concept bits
but retains only the top k additional candidates plus existing keyword hits.
This trades up to k extra row lookups for lower memory use on broad matches.
