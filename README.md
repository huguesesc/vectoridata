# VectoriData
Local-first, evidence-grounded corpus intelligence for research publications and collected webpages.

**Version 0.2.1 — early engineering baseline, not a production release.** Python 3.10+; core requires only the standard library and SQLite FTS5. Optional PDF and embedding adapters. No corpus data is uploaded or tracked by Git. Model-generated assertions remain candidates, not verified facts.

## Quickstart (PowerShell or Linux/macOS)
```sh
python -m pip install -e .
vectoridata --db workspace/corpus.sqlite init
vectoridata --db workspace/corpus.sqlite ingest examples
vectoridata --db workspace/corpus.sqlite stats
vectoridata --db workspace/corpus.sqlite search "agricultural productivity"
vectoridata --db workspace/corpus.sqlite export workspace/export.jsonl
python -m unittest discover -s tests -v
```

If the `vectoridata` script is not on `PATH`, the same commands work as `python -m vectoridata`. CI uses that form on Ubuntu and Windows, Python 3.10 and 3.12. A job that fails in a couple of seconds with no steps is the GitHub account spending limit or a failed payment; the test suite is not what stopped it. See the roadmap for the run that last went green.

Import pre-collected webpages (UTF-8 JSONL, each row has text and source; optional kind):
```sh
vectoridata --db workspace/corpus.sqlite import-jsonl examples/webpages.jsonl
```
Ingest walks supported files (.txt, .md, .html, .htm, .pdf); PDF requires `pip install -e ".[pdf]"`. Source paths are stored relative to the ingestion root. `--source-prefix` is a dataset namespace: a prefix without a trailing `/` or `:` gains a `/`, so `--source-prefix africa` stores `africa/report.txt` and cannot collide with a file named `africareport.txt`. A prefix may end in `:` (`dataset:report.txt`). Backslashes are stored as `/`. Absolute paths, control characters and `.` or `..` segments are rejected. Plain text offsets are Unicode character indices into the stored parsed text, not byte offsets into PDF/HTML. PDF page boundaries are represented for newly ingested PDFs. JSONL text and its `source` field are stored as supplied, not reconstructed HTML.

Lexical search uses SQLite FTS5 `unicode61`. Accents fold (`Senegal` matches `Sénégal`). Words are not stemmed (`agriculture` does not match `agricultural`).

## Optional model workflows
Install embedding dependencies: `pip install -e ".[embeddings]"`. Obtain a model locally yourself, then:
```sh
vectoridata --db workspace/corpus.sqlite embed --model /path/to/bge-m3 --revision my-local-snapshot
vectoridata --db workspace/corpus.sqlite semantic-search "public finance" --model /path/to/bge-m3 --revision my-local-snapshot
```
No model downloads by default; local path required. Exact cosine scan is deliberately a baseline, not a large-scale ANN index. CPU default; use --device cuda explicitly. Model revision must identify the actual immutable model snapshot.

For local inference, start an OpenAI-compatible llama.cpp server on loopback. Then:
```sh
vectoridata --db workspace/corpus.sqlite extract --model local-4b --endpoint http://127.0.0.1:8080/v1/chat/completions --limit 10
```
This extracts evidence-anchored claims, not verified classifications. Only loopback endpoints are accepted; no remote fallback. The server must already be running. Do not expose it publicly.

## Project map
- [ROADMAP](ROADMAP.md)
- [Research archive](research/README.md)
- [Architecture and contracts](docs/ARCHITECTURE.md)
- [Benchmark plan](docs/BENCHMARK.md)
- [Changelog](CHANGELOG.md)

Core is intentionally independent of model frameworks. DocETL, GROBID, Docling, GLiNER, LangExtract and LanceDB integrations are planned, not installed or required. 

## Evidence review and hybrid search
```sh
vectoridata --db workspace/corpus.sqlite rules
vectoridata --db workspace/corpus.sqlite validate
vectoridata --db workspace/corpus.sqlite inspect CONTENT_ID
vectoridata --db workspace/corpus.sqlite review 1 accepted --reviewer analyst --reason "Checked attribution and evidence"
vectoridata --db workspace/corpus.sqlite hybrid-search "agricultural productivity" --model /path/to/bge-m3 --revision my-local-snapshot
```
The review command records an explicit analyst decision; the software does not authenticate reviewer identities or itself establish entailment. Hybrid search combines lexical and dense rank lists using reciprocal rank fusion. Search results include source URIs.

### Incremental ingestion and PDF provenance
```sh
vectoridata ingest examples
vectoridata ingest examples
vectoridata manifest --failed-only
```
The second ingestion skips unchanged files after hashing bytes. Changed files create new versions, failures remain inspectable. PDF parsing with pypdf now preserves one-based page segments (including blank pages), and chunks never cross page boundaries. Existing v0.1 PDF records are retained; reingest originals for page-aware versions. DOI strings extracted by rules-v2 are mentions, not authoritative document identifiers. No OCR yet.

## Configurable extraction and evaluation
```sh
vectoridata profiles
vectoridata extract --model local-4b --revision pinned-gguf-sha --profile publication --max-attempts 3
vectoridata extract --model local-4b --revision pinned-gguf-sha --profile institution
vectoridata extract --model local-4b --revision pinned-gguf-sha --profile examples/custom-profile.json
vectoridata evaluate examples/gold.jsonl --extractor rules-v2
```
Profiles restrict predicates and describe their meaning. Each model task is fingerprinted by prompt, profile, endpoint, model and caller-supplied revision; changing the revision intentionally starts new jobs. Empty successful responses are not failures, while invalid claims roll back the entire passage. Exhausted jobs can be retried by explicitly increasing the attempt cap. Evaluation uses only predicates exhaustively labelled in each gold row, normalised exact matching, and unique content versions. The provided gold data are synthetic, not an accuracy benchmark.
