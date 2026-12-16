# Evidence and evaluation
Separate source occurrences, immutable content, passages, documents/families, entities, mentions, assertions, evidence and review decisions. Record page/character offsets, exact quote, extractor version, source hash, temporal role and subject role. Evidence may span multiple passages. Do not silently overwrite conflicting claims.

Publication fields: title, authors and affiliations, publisher, publication date/year, language, type, DOI, original URL, topics, geographic roles, methodology, observation period, datasets, findings, policy recommendations, funding. Separate source-provided values from inference. Web statements: subject, predicate, object, modality (observed activity / stated mission / future plan / third-party report / negation), temporal scope and evidence. A partner is not automatically a funder.

Validation stages: exact quotation, attribution, entailment, taxonomy fit. Exact quote alone proves none of the last three. Unknown/insufficient is distinct from false. Human review decisions versioned.

Sources:
- https://github.com/allenai/scifact and https://github.com/dwadden/multivers — evidence entailment.
- https://github.com/run-llama/ExtractBench and https://github.com/unimib-datAI/UDA-Bench — comparative extraction evaluation.
- https://github.com/asreview/asreview — active-learning screening.
- https://github.com/inception-project/inception, https://github.com/HumanSignal/label-studio, https://github.com/argilla-io/argilla, https://github.com/cleanlab/cleanlab — annotation and label audit.
- https://www.w3.org/TR/annotation-model/ and https://www.w3.org/TR/prov-o/ — source anchoring and provenance.
- https://github.com/webrecorder/warcio, https://github.com/webrecorder/pywb, https://github.com/webrecorder/browsertrix-crawler — archives. Existing extracted text cannot recreate original HTML.

Benchmark: 300 manually reviewed items (50 each academic, policy, institutional, project, event, difficult/multilingual). Split by organisation/template, not random chunks. Compare rules, generated rules, specialised NLP, local LLM, frontier, hybrid. Report per-field precision/recall/F1, abstention coverage, attribution and evidence accuracy, cost/1000, wall-clock, peak VRAM, failures; by language, document type, country, age. No synthetic fixtures in real benchmark statistics. Retrieval recall@k and nDCG on independent queries. 
