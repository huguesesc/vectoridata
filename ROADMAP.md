# VectoriData — engineering roadmap

Updated 2026-12-16. This is a living plan; update alongside implementation, not aspirational checkmarks.

## Mission
Turn heterogeneous local documents and collected webpages into auditable research metadata, searchable passages, entities, and evidence-backed assertions. Local-first, model-agnostic, efficient on 8 GB VRAM / 32 GB RAM. No remote transfer by default.

## Milestones
- [ ] M0: Research archive, architecture decisions, runnable standard-library CLI, synthetic fixtures, tests.
- [ ] M1: Content-addressed ingestion, source occurrences, immutable text, exact-offset chunks, SQLite FTS, deterministic candidate metadata, JSONL export.
- [ ] M2: PDF/HTML/Office adapters, GROBID/Docling optional, page-level evidence, document families, incremental manifests.
- [ ] M3: BGE-M3 and alternative multilingual encoders, model-versioned vector index, hybrid retrieval, reranker, retrieval evaluation.
- [ ] M4: Typed extraction tasks, local llama.cpp backend, schema validation, evidence anchors, explicit unknowns, attribution and role extraction.
- [ ] M5: Field-level routing, frontier opt-in and budgets, caching, job recovery, calibrated escalation, audit samples.
- [ ] M6: Institutional entity linking, temporal assertions, research activities, contradictions, taxonomy and multilingual evaluation.
- [ ] M7: Reusable extractor factory (sandboxed), active learning, prompt optimisation, human annotation UI, distributed workers.
- [ ] M8: Research analysis/export, graph and Workbench integration; economic claims and numerical tables as separate experimental tracks.

## Release gates
M0/M1: test restart/idempotency, exact source spans, duplicate occurrences, malformed inputs and reproducible export. M2: gold fixture coverage for PDF/HTML and page mapping. M3: retrieval recall@k and latency, no cross-model vector mixing. M4–M6: field precision/recall, correct subject/role, evidence entailment and missingness by language and source type. M7: no untrusted generated code outside sandbox; human approvals and held-out evaluation. M8: documented sampling and coverage limitations.

## Operating principles
Keep raw data and derived records separate; store competing assertions, not silent overwrites. Unknown != false. Quotation matching != entailment. Model confidence != calibrated probability. No unapproved paid calls, credentials, corpus uploads, or personal data in Git. Synthetic fixtures only. Prefer simple queues and one inference server before distributed orchestration. Benchmark before selecting final model. Maintain CHANGELOG and research archive.

## Current sprint
Create the research knowledge base and a tested ingestion/search baseline. Then add optional model adapters and evaluation. Status is tracked in subsequent commits.

## Sprint 01 checkpoint
Implemented on main: research archive, dependency-free CLI and schema, UTF-8/HTML/JSONL ingestion, optional pypdf, lexical retrieval, basic candidate extraction, exact character anchors, JSONL export, optional local embedding and LLM adapters, explicit review history and rank-fusion retrieval. CI added for Linux/Windows. M0/M1 remain open until tests are confirmed; M2–M5 are partially prototyped, not complete. Next: page-aware parsing, deterministic ingestion manifest, model-adapter tests with local checkpoints, and a real stratified benchmark.

## Sprint 02 — first ingestion milestone
Prior sprint CI passed all four OS/Python combinations. Added schema v3, page-aware PDF provenance, parser-versioned ingestion manifest, unchanged-file skip, failure reporting, search page anchors, and PDF tests. Existing records are preserved; reingest PDFs for new parser identity. Next: typed extraction profiles, retry budgets and evaluation; M2 remains open pending OCR, HTML and Office adapters.

- Sprint 02 continued: schema v4, typed general/publication/institution and custom extraction profiles, model/prompt/profile fingerprint, bounded retries, atomic claim writes, runnable exact-match gold evaluation. These are local baseline mechanisms; routing, calibration, GLiNER and real-model benchmarks remain open.
