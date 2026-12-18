# Benchmark specification
Synthetic fixtures test software correctness only. For empirical quality, create 300 manually reviewed documents split by organisation and template. Stratify by language and source genre. Compare deterministic, generated code, specialised encoder, local generative, frontier and hybrid. Preserve unknown labels. Measure exact field match, set precision/recall/F1, attribution, evidence span correctness and entailment, abstention coverage, failure rate, wall time, cost and peak RAM/VRAM. Run held-out evaluation before prompt tuning or training. Model comparisons require pinned model revisions, prompts and parser versions. Retrieval: independent questions with relevant passage IDs; recall@k, nDCG, query latency. Start CPU FTS and dense BGE-M3, then test hybrid and reranking. No benchmark results yet.

## Runnable baseline
Gold JSONL rows require source URI, predicates (exhaustively annotated scope), and claims with subject, predicate, value, modality. Specify content_id when a URI has multiple versions. Duplicate rows after casefolding and whitespace normalisation are rejected. Use `vectoridata evaluate examples/gold.jsonl --extractor rules-v2` after ingest and rules. Metrics are micro and per-predicate precision/recall/F1 on casefolded whitespace-normalised exact tuples; invalid anchors are reported separately. Do not compare a partial annotation set as exhaustive. Real evaluation needs independently adjudicated evidence entailment and explicit per-field coverage.

The checked-in gold file is one synthetic report. On the current rules extractor its micro F1 is 1.0 and its invalid-anchor count is 0. That pair is a regression lock. It is not a quality result.

## Release thresholds
No empirical run has been recorded. The numbers below are the gates in ROADMAP.md. They apply to the iteration named there, on a held-out, organisation-stratified set, with parser, model revision and profile fingerprint stored beside the score.

| Gate | Threshold | Iteration |
|---|---|---|
| Title, author, publication year, digital-born English and French, each language reported alone | Precision ≥ 0.90, recall ≥ 0.85 | I4 system, measured from the I2 set |
| Evidence span exact-match among emitted claims | ≥ 0.95 | I4 |
| Emissions on fields marked insufficient | ≤ 0.05 | I4 |
| Subject-role accuracy on the institutional stratum | ≥ 0.85 | I4, tightened again at I6 for geographic roles |
| Adapter adoption | Held-out micro F1 up by ≥ 0.03 and bibliographic precision still ≥ 0.90 | I3 |
| Reference laptop | Peak VRAM ≤ 7.0 GB for one resident model; peak RAM ≤ 24 GB | I3 onward |
| Ingestion pilot, 1,000 small files plus 100 malformed | All failures recorded, unchanged re-ingest does no parse, peak RSS < 2 GB, files/minute written down | I1 |
| Lexical retrieval, ≥ 100k passages on the reference CPU | p95 < 200 ms | I5 |
| Hybrid versus the FTS baseline on the same questions | Recall@10 higher by ≥ 0.03, and no language row lower by more than 0.02 | I5 |
| ANN versus exact cosine on the same questions | Recall@10 within 0.01, and only if exact p95 is above 200 ms | I5 |

Report French and any African language as separate rows. A single micro average can be added and does not replace those rows. Quote match, attribution and entailment are three columns. Unknown stays a label of its own.
