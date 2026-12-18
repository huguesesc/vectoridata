# VectoriData — engineering roadmap

Updated 2026-12-18. Living plan. Check a gate only when the measurement in this file has been produced and stored with the run (command, commit, corpus description, hardware). Synthetic unit tests prove software behaviour. They are not model-quality evidence.

## Mission
Turn heterogeneous local documents and previously collected webpage text into auditable bibliographic metadata, searchable passages, entities, and evidence-backed assertions. Local-first and model-agnostic. The reference machine is a Windows laptop with 8 GB VRAM and 32 GB RAM; every adapter must also run on CPU. The same contracts have to scale later to stronger machines, sequential model swaps, and separate worker processes.

Initial subject matter is African policy research. FERDI labels and any private corpus stay outside the repository and outside the code. No remote transfer, paid API call, or frontier model without an explicit owner approval recorded for that run.

## Hardware and cost budgets
These budgets apply to every later iteration. A method that misses a budget is not a candidate, whatever its accuracy on a subset.

| Resource | Budget on the reference laptop | How it is measured |
|---|---|---|
| VRAM | Peak ≤ 7.0 GB during a single resident model, including weights, KV cache and runtime. 1 GB stays free. | One model loaded at a time. Record `nvidia-smi` or the runtime allocator peak for a 4k-token passage and for a 50-passage batch. |
| RAM | Peak resident set ≤ 24 GB while parsing or indexing, leaving headroom for the OS and one model. | Peak RSS of the one process that is doing the work. Parsing workers do not load a GPU model. |
| Disk | SQLite plus vectors for a 100k-document pilot must be estimated before ANN work. Raw bytes stay recoverable from the content hash. | Report bytes per document and bytes per passage for the chosen embedding width. |
| Remote spend | Zero unless a named run has an allowlist, a hard call budget, a cache key, and written consent to send those passages off the machine. | The run log shows endpoint, call count, cache hits, and the consent note. |
| GPU sharing | Default is sequential loading. Two GPU models are not resident together on the 8 GB card. | Startup rejects a second GPU load unless the operator passes an explicit override on a larger card. |

CPU-only operation is always a supported path. GPU is an accelerator, not a requirement.

## Current baseline (0.2.1)
Schema v4. The core package depends only on the Python 3.10+ standard library and SQLite FTS5. Optional extras: `pypdf` and `sentence-transformers`.

| Area | What exists | What it does not establish |
|---|---|---|
| Ingestion | UTF-8, HTML text, JSONL, optional page-aware PDF, content hashes, source occurrences, incremental manifest, restart skip | OCR, DOCX, HTML section anchors, document families, current-version search |
| Retrieval | FTS5 BM25 with `unicode61` (accent folding, no stemming), optional exact-cosine embeddings, reciprocal rank fusion | Recall@k, latency at 100k documents, ANN, reranking |
| Extraction | Line rules (`rules-v2`), typed profiles, loopback LLM jobs, bounded attempts, atomic passage writes, exact-offset quotes | Entailment, calibration, GLiNER, field-level routing |
| Evaluation | Normalised exact tuple match on predicates declared exhaustive in each gold row | A stratified human benchmark. `examples/gold.jsonl` is one synthetic file |
| Review | Append-only decisions with a self-reported reviewer name | Authentication, a review UI |
| CI | Workflow for Ubuntu/Windows and Python 3.10/3.12. Local unittest and the CLI smoke pass | GitHub-hosted confirmation. Runs since 49865714513 never receive a runner |

Last green GitHub Actions run: [49852256860](https://github.com/huguesesc/vectoridata/actions/runs/49852256860) at `eb29222`. Later red runs, including [50281134612](https://github.com/huguesesc/vectoridata/actions/runs/50281134612), carry the annotation that the job was not started because recent account payments failed or the spending limit must be increased. Logs are absent because no step ran. The code under test is not the cause of those red runs.

## Release gates that already apply
Every iteration keeps these, in addition to its own measurements:

- `python -m unittest discover -s tests -v` passes.
- The CLI smoke in `.github/workflows/ci.yml` passes on Ubuntu and Windows, Python 3.10 and 3.12, once runners are available.
- Re-opening a schema v2 database keeps passages, FTS hits and assertions, and lands on schema v4.
- A second ingest of unchanged bytes skips parsing. A changed file creates a new content id and keeps the old one.
- `examples/gold.jsonl` scored with `rules-v2` stays at micro F1 1.0 with zero invalid anchors. That file is a regression fixture, not an accuracy claim.
- Search for `agricultural` hits `report.txt`. Search for `agriculture` hits nothing until a stemmer or query expansion is explicitly adopted and re-measured. `Senegal` matches `Sénégal` under `unicode61`.
- A non-empty `--source-prefix` is a namespace: `set` + `report.txt` is stored as `set/report.txt`.
- Core install stays free of model frameworks. New parsers and models are optional extras.
- Tests and Git history contain synthetic text only.

## Iterations

### I0 — Confirm CI on GitHub
Owner action: restore Actions billing or raise the spending limit. No code change can assign a runner while that annotation is present.

Acceptance:
- All four matrix jobs of this workflow complete with steps, and the conclusion is success.
- The run URL is pasted into the changelog entry for the commit that went green.

### I1 — Ingestion identity, anchors, and a throughput baseline
Recommended next build. Extraction quality is not interpretable until a passage can name its parser version, page or section, and source namespace after a crash and a re-run.

Scope:
- Record HTML heading and title spans as segments, the way PDF pages are segments. Chunks stay inside one segment.
- Optional DOCX adapter with a pinned parser version, using a small dependency or the OOXML XML in the standard library. Broken files become manifest failures and processing continues.
- Optional OCR only behind an extra, default off, with a measured RAM/VRAM note before it is offered. No Docling or GROBID until I1's plain-text path has a throughput number.
- JSONL row failures are visible in the manifest and do not abort the rest of the file.
- Search results name the segment ordinals that contain the passage. Old content versions remain stored. Add an explicit current-version filter rather than deleting history.
- One-writer behaviour stays. Document what a second process observes (`busy_timeout`) instead of pretending there is a lease.

Acceptance, on CPU, synthetic corpus of 1,000 small UTF-8/HTML/PDF files plus 100 malformed files, measured in one local run and checked in as a short results note (no private text):
- Malformed inputs: 100 failures recorded, 1,000 successes, process exit distinguishes the two.
- Restart after killing the process mid-run: already committed files are skipped, the interrupted file is retried, no partial passage rows.
- Unchanged re-ingest issues zero parser calls (the existing skip test, extended to the 1,000-file set).
- Peak RSS under 2 GB for that set.
- Throughput reported as files/minute and MB/minute. No target number until the first measurement; the second run must stay within 10% of the first on the same machine or the variance is explained.
- Page or section segment present for every PDF page and every HTML document that has a title or heading.
- Migration test from a v2 file and from a v4 file, with FTS still returning the pre-migration passage.

### I2 — Stratified gold and retrieval fixtures
Build the measurement set before adding models. The research archive's 300-document design is the full gate. The first usable set is a 30-document pilot that follows the same strata, so the protocol is real before the volume is.

Strata for the 300 (50 each): academic, policy, institutional, project, event, difficult or multilingual. Split by organisation and template, not by random passages from one PDF. Languages reported separately for English, French, and at least one African language present in the pilot. Public or owner-supplied documents only. The repository stores annotations and source URIs, not the private corpus.

Per field, report precision, recall and F1. Also report:
- Evidence span exact-match rate (the quote is the unique span stored on the assertion).
- Attribution accuracy: the subject is the actor the gold names, not a nearby institution.
- Entailment: a separate human judgement from span exact-match. Quote match is recorded and is not counted as entailment.
- Abstention: gold rows include explicit insufficient evidence. A system emission on an insufficient field is a false positive.
- Modality errors: mission, plan, completed activity, third-party report and negation are different labels.
- Missingness by language, genre, and source type. Unknown is a stored label and is different from false.

Full-set gates, for the system that later claims I4, not for `rules-v2`:
- Title, author and publication year on digital-born English and French: precision ≥ 0.90 and recall ≥ 0.85, reported per language.
- Evidence span exact-match ≥ 0.95 of claims the system emits.
- False positives on fields marked insufficient ≤ 0.05.
- Subject-role accuracy ≥ 0.85 on the institutional-activity stratum.
- French and the African-language stratum are published as their own rows. A micro average across languages is additional, and it does not replace those rows.

Retrieval fixture: at least 50 questions with relevant passage ids, written against documents that were not used to tune the query. Report recall@10, nDCG@10, and p95 latency for FTS first. The dense and hybrid numbers come in I3 and I5 and must beat this FTS baseline on recall@10 by at least 0.03 on the same questions, or they stay experimental.

Pilot acceptance (30 documents) is a completed protocol: every field above computed, disagreements double-reviewed, and the annotation guide checked in. The pilot does not by itself satisfy the 0.90 / 0.85 field gates.

### I3 — Lightweight adapters, one model at a time
Candidates from the research archive, re-verified for licence and snapshot before download: GLiNER multilingual on CPU, a deterministic date and geography normaliser, EconBERTa as a domain encoder experiment, quantised NuExtract 2B and a 4B general model, BGE-M3 against Qwen3-Embedding-0.6B. The operator supplies local snapshots. The tool does not download weights.

Acceptance:
- Each model run records revision hash, prompt or extractor version, parser version, and profile fingerprint.
- Peak VRAM ≤ 7.0 GB and peak RAM ≤ 24 GB, or the model is rejected for the reference laptop.
- On the I2 held-out split, a new adapter replaces the previous stage only when micro F1 on the pre-registered fields rises by ≥ 0.03 and bibliographic precision stays ≥ 0.90. Otherwise it remains an experiment in the results note.
- CPU GLiNER and the deterministic normaliser are compared before any GPU model is fine-tuned.
- No two embedding revisions are written into one search without the model and revision in the query.

### I4 — Field-level cascade
Route each field independently: deterministic candidate, then specialist, then local generative, then an optional frontier call, then human review. Escalation uses the measured error from I2/I3 (missing evidence, contradiction, low held-out precision), not the model's self-reported confidence.

Acceptance:
- A field with a valid deterministic candidate is not sent to a model.
- Frontier calls require the I0-style consent record, an allowlist, a cache, and a numeric budget. A run stops at the budget.
- Interrupted jobs resume without duplicating a finished passage, and exhausted attempts stay exhausted until the operator raises the cap.
- An audit sample of at least 50 cascaded fields is reviewed by hand and compared with the automatic route. The route explanation is stored with the assertion.

### I5 — Hybrid retrieval at pilot scale
Only after the I2 FTS baseline exists. Exact cosine remains the correctness reference. ANN (sqlite-vec, LanceDB or FAISS) is adopted when exact scan p95 exceeds 200 ms at the indexed passage count on the reference CPU, and the ANN recall@10 is within 0.01 of exact scan on the same questions.

Acceptance at a constructed index of at least 100k passages (repeated public text is acceptable for the latency test; the relevance set stays the I2 questions):
- Lexical p95 latency under 200 ms.
- Hybrid recall@10 at least 0.03 above FTS, with no language row dropping by more than 0.02.
- Disk per 1,000 passages reported. Vectors from different models are not merged.

### I6 — Entities, roles, families, contradictions
Institutional linking, typed geographic and temporal roles, document families, and multi-passage assertions. Competing claims stay stored. A later assertion does not overwrite an earlier one. Mention, headquarters, study location, funder and partner remain distinct predicates.

Acceptance on the I2 institutional and geographic fields:
- Role label accuracy ≥ 0.85 where the gold distinguishes those roles.
- A contradiction fixture of at least 20 pairs remains queryable as two claims with two evidence spans.
- Family grouping is explained by a stored rule (DOI, title similarity threshold, or explicit link), and the threshold is frozen before scoring.

### I7 — Extractor factory, review, workers
Reusable extractors in the Evaporate sense: generate a candidate extractor, run it in a sandbox, score it on held-out templates, and require a person to accept it before it becomes a default. Active learning samples from the I2 disagreements. A review UI can append decisions. Worker processes come after a profiled single-machine queue is the bottleneck, not before.

Acceptance:
- Generated code cannot run outside the sandbox. A test demonstrates a rejected escape.
- Held-out template F1 is reported separately from the templates that produced the extractor.
- Human acceptance is an appended review row. The previous candidate remains in history.

### I8 — Analysis exports
Graph and tabular exports for coverage, collaboration, activities and recommendations, with sampling and missingness written next to every count. Economic claim graphs and regression-table extraction stay experimental tracks with their own gold sets. They do not block I1–I5.

Acceptance:
- An export of assertions, evidence offsets, extractor versions and review history round-trips into a new database.
- Any count that is published names the corpus filter, the stratum sizes, and the fields that were left unknown.

## Decisions needed before I1 is finished
1. Restore GitHub Actions billing so I0 can close.
2. Confirm the reference machine is still the 8 GB VRAM / 32 GB RAM Windows laptop.
3. Say whether the I2 pilot may use public documents only, and who adjudicates the 30 then 300 items. Private corpus text stays off GitHub and off remote models.
4. Choose the first HTML/DOCX depth: a small local parser in I1, or waiting for an optional Docling extra after the throughput baseline. OCR stays off until a licence and a VRAM measurement are attached to a specific engine.
5. Frontier models stay disabled until a later written approval. I1–I3 do not need one.

## History
- 0.1.0: research archive, SQLite store, FTS, rules, optional local embeddings and loopback extraction, review history, rank fusion.
- 0.2.0: schema v3–v4, PDF pages, ingestion manifest, typed profiles, bounded retries, exact-match evaluation.
- 0.2.1: billing diagnosis, namespace URIs, migration and fixture regression tests, this gate list.
