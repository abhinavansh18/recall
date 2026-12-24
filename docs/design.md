# Design and evidence

```mermaid
flowchart LR
  Folder --> Hash --> FTS5 --> Rank --> CLI
  Rank --> SDK
  Synthetic --> Browser
  Synthetic --> EphemeralSQLite --> REST
```

## Decisions

1. [SQLite FTS5](https://www.sqlite.org/fts5.html) keeps the inverted index and stored text in one transactional file. Hashing reads all input bytes each sync but avoids rewriting unchanged rows. Identical bytes retain the first sorted path. BM25 weights title hits three times as heavily as body hits. The first 100 lexical candidates score 1/(10 + zero-based rank).
2. Six binary dimensions encode shared vocabulary across English, Spanish and Hindi. Bit intersection and population counts give cosine similarity, weighted by 0.08. This is auditable and offline but misses unseen synonyms. Concept matching scans rows and sorting costs O(m log m) for m candidates. The 16-entry LRU caps retained queries, with at most 50 previews of 900 characters each per entry. Candidate memory still grows with matches. Use one SDK writer and reopen readers after external changes.
3. [Dense semantic retrieval](https://www.sbert.net/examples/sentence_transformer/applications/semantic-search/README.html) merits a held-out comparison before adding model downloads, vector storage or approximate search. Measure peak resident memory and index build time first. No evidence yet justifies a Rust extension.
4. A future Relay adapter should accept explicitly authorized collections, enforce access at each peer, cap time and results, and merge ranked lists by reciprocal rank. No query leaves the local engine today.

## Evaluation

Eight hand-labeled queries over nine synthetic documents. On one Windows Python 3.13 run, lexical versus hybrid Recall@3 was 0.292 versus 1.000, MRR@3 0.500 versus 1.000 and binary NDCG@3 0.337 versus 0.990. Cache-cleared p95 was 0.097 versus 0.328 ms across 240 calls per mode with tracing enabled. Python allocation peaks were 135 and 44 KiB respectively. Initialization affects the first result and tracing excludes native SQLite memory. These are regression fixtures sharing the vocabulary, unsuitable for generalization or capacity claims. CI records fresh measurements and endpoint probes.

## Interview prompts

- Why can recall improve while ranking worsens? Additional relevant hits can displace the most useful result. Inspect first-hit rank and graded judgments separately.
- Why hash files instead of trusting timestamps? Timestamps may be preserved across edits. Content hashing trades sequential reads for reliable change detection.
- What fails if a sync aborts? SQLite rolls back the transaction. The old cache remains valid for the same writer.

## Resume bullets

- Built a local Python search engine with transactional SQLite FTS5 indexing, content deduplication and bounded result caching.
- Evaluated keyword and multilingual concept retrieval with Recall@3, MRR and NDCG across eight synthetic queries.
- Automated container smoke tests, weekly maintenance checks and isolated public demo releases with GitHub Actions.
