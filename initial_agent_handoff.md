# VectoriData — senior developer handoff
Date: 2026-12-18. Repository: https://github.com/huguesesc/vectoridata.git. Branch main. Code baseline before this handoff: 5bd4aebec221bf76b08a33026ce312a9bfe60b11 (v0.2.0, schema v4). Fetch current HEAD before editing; preserve concurrent changes.

## Status after the 2026-12-18 audit
CI is red because GitHub never assigns a runner. The check annotation on runs 49865714513, 49865976333, 50281128546 and 50281134612 is: recent account payments have failed or the spending limit needs to be increased. There are no job logs (404) because no step started. The last green run is 49852256860 at eb29222, all four matrix cells. Local `python -m unittest discover -s tests -v` and the CLI smoke pass. v0.2.1 records that diagnosis, namespace source URIs, migration and fixture regression tests, and a roadmap with measured gates. The next build is ingestion anchors and a 1,000-file throughput baseline (ROADMAP iteration I1), after the owner restores Actions billing if GitHub confirmation is required.

## Mission
Build a general-purpose local-first corpus intelligence engine for large collections of research publications and previously collected webpage text. Extract bibliographic metadata (title, author, publisher, date, topics, geographic roles), institutional activities, attributed statements and contextual relationships with exact source evidence. Enable multilingual search, structured exports and later quantitative research. Initial use case African policy research; do not hardcode FERDI taxonomy or private corpus. Target 8 GB VRAM / 32 GB RAM Windows laptop; CPU fallbacks. 

## Read first
ROADMAP.md, README.md, CHANGELOG.md, docs/ARCHITECTURE.md, docs/BENCHMARK.md, all seven research/*.md files. Research archive is a catalogue of leads, not verified compatibility or reproduced benchmarks. Key precedents: DocETL, Evaporate, NGEC, Climate Policy Radar, Causal Claims in Economics, Enlace, World Bank NLP. Keep frameworks replaceable.

## Current implementation
Python package src/vectoridata; SQLite canonical store and FTS5; content hashes, separate sources, incremental manifest, PDF page segments, HTML/text/JSONL ingestion, basic rules, exact quote offsets, candidate assertions, review history, exports, optional local sentence-transformers dense vectors and reciprocal rank fusion, loopback-only local LLM, typed profiles, fingerprinted tasks, bounded retries and exact-match gold evaluation. Tests are synthetic. Optional dependencies and real hardware remain unvalidated. No frontier backend, GLiNER, Docling, GROBID or LanceDB integration yet.

## P0: restore green CI
Last known green code: eb29222e9eb8bdd671e6f8015cd18e0a9d4ca436 (run 49852256860). Runs 49865714513 and 49865976333 failed after ingestion/profile changes. Latest run reports Windows Python 3.10 failed, other matrix jobs cancelled. Logs could not be retrieved (404 BlobNotFound); root cause unknown. Handoff disables matrix fail-fast to improve diagnostics. Do not assume failure is Windows-specific. Clone, install python -m pip install -e ".[pdf]", run python -m unittest discover -s tests -v, reproduce CLI smoke workflow, inspect diff from green baseline, fix root cause and add regression tests. Verify all four CI jobs. Do not suppress failing tests or mark milestones complete without evidence.

## Next engineering sequence
1. Harden ingestion: manifest identity and source namespaces, page/section anchors, malformed inputs, DOCX/HTML metadata, optional OCR/Docling/GROBID. Test migration and restart safety.
2. Build stratified gold benchmark and retrieval relevance fixtures. Measure per-field precision/recall, attribution, evidence entailment, abstention, language/genre bias, throughput, peak RAM/VRAM. Synthetic tests are not model quality evidence.
3. Add pluggable lightweight entity/classification adapters (GLiNER multilingual, deterministic date/geography, EconBERTa as experiment). Benchmark local quantised 4B and NuExtract, BGE-M3 vs smaller multilingual embeddings. Pin model snapshots; sequential GPU loading by default.
4. Implement field-level cascade: deterministic -> specialist -> local generative -> optional frontier -> human. Route by evidence and calibrated errors, not self-reported confidence. Frontier opt-in with budget, cache, allowlist and explicit data-transfer consent.
5. Add hybrid ANN retrieval and reranking only after baseline measurements; entity resolution, typed geographic/temporal roles, multi-passage assertions, document families, contradiction handling.
6. Reusable extractor factory inspired by Evaporate (sandbox and held-out tests), active learning, distributed workers, review UI and Workbench integration. Economic claim graphs and regression table extraction are separate experimental tracks.

## Non-negotiable contracts
Raw data immutable; preserve parser/model/prompt/profile versions and evidence offsets. Exact quote match is not entailment. Mention is not attribution; mission/plan is not completed activity; unknown is not false. Keep competing claims and review history. No private data, secrets, models or databases in Git. No unapproved paid calls, remote corpus transfer or generated-code execution outside sandbox. Treat corpus text as untrusted. Maintain dependency-light core and optional integrations. 

## Working style
Act as senior engineer: inspect current code and tests, update roadmap early, implement coherent vertical slices, run tests and realistic smoke checks, commit small reviewable changes, push to repo without force, verify CI and report exact commit and unresolved issues. Be ambitious but do not claim untested capabilities. Continue through meaningful milestones rather than stopping at a plan; do not change the user's selected ChatGPT model or mode. Ask only for essential approvals or unavailable data/hardware. 
