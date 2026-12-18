# Changelog
## 0.2.1 — CI diagnosis, source namespaces, measurable gates
- GitHub Actions runs since 49865714513 fail before a runner starts. The check annotation is an account spending limit or a failed payment, which matches the empty step list and the missing logs. The last green run remains 49852256860 at eb29222. Local unittest and the CLI smoke pass on Python 3.12.
- Workflow calls `python -m vectoridata`, searches the fixture token `agricultural`, runs the synthetic gold evaluation, sets a 15 minute job timeout, and keeps `fail-fast` off.
- Filesystem source prefixes are namespaces. `set` plus `report.txt` is stored as `set/report.txt`, so a prefix cannot alias another file name. Backslashes are normalised. Control characters, absolute paths and dot segments are rejected.
- Regression coverage for namespace identity, reopen-and-skip, schema v2 migration with FTS still answering, duplicate normalised gold rows, and the synthetic examples contract (including accent folding and the absence of stemming).
- Roadmap, architecture and benchmark notes now carry iteration gates for accuracy, traceability, memory, VRAM and throughput. No new model-quality claim.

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
