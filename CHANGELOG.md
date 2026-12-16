# Changelog
## 0.2.0 — provenance and extraction profiles
- Page-aware PDF parsing, incremental manifests, typed local tasks and evaluation.

## 0.1.0 — initial development
- Research archive and milestone roadmap.
- SQLite content/source/passage storage and FTS search.
- UTF-8/HTML/JSONL ingestion; optional pypdf.
- Candidate rule extraction, exact evidence offsets, JSONL export.
- Optional local dense embeddings and loopback LLM extraction.
- Initial synthetic regression tests. No real corpus or GPU benchmark yet.

- Added explicit review history, content inspection, source-linked retrieval and reciprocal rank fusion; prioritise unattempted local jobs before retries.

- Schema v3: page segments, ingestion manifest, incremental file skip, page-linked search, DOI mention classification and real PDF smoke fixture.

- Schema v4: typed extraction profiles, bounded job attempts, atomic per-passage writes, model/prompt fingerprints and exact-match evaluation CLI.
