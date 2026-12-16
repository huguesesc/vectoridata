# Semantic pipelines and model economics
- https://github.com/ucbepic/docetl — declarative semantic operations, optimisers, entity resolution; optional backend, not canonical storage.
- https://github.com/lotus-data/lotus — semantic dataframe map/filter/join/aggregate.
- https://github.com/mitdbg/palimpzest — cost/quality/runtime optimisation at operation level.
- https://github.com/HazyResearch/evaporate — generate reusable extractors for recurring templates; code+ combines weak signals. Sandbox generated code, evaluate held-out templates, require approval.
- https://github.com/stanfordnlp/dspy and https://github.com/gepa-ai/gepa — optimise prompts using labelled data; prevent held-out leakage.
- https://github.com/lm-sys/RouteLLM — routing research; calibrate on extraction rather than chat preferences.
- https://github.com/BerriAI/litellm — unified inference; local by default, remote explicit allowlist.
- https://github.com/567-labs/instructor and https://github.com/dottxt-ai/outlines — structural validation/constrained outputs; not truth verification.
- https://github.com/ggml-org/llama.cpp and https://github.com/ollama/ollama — local inference, batch slots.
- https://github.com/argilla-io/distilabel, https://github.com/unslothai/unsloth, https://github.com/huggingface/trl — training/teacher supervision.
- https://github.com/snorkel-team/snorkel, https://github.com/norskregnesentral/skweak, https://github.com/huggingface/setfit, https://github.com/MaartenGr/BERTopic, https://github.com/MaartenGr/KeyBERT — weak supervision, taxonomy, topics.
- https://github.com/PrefectHQ/prefect, https://github.com/dagster-io/dagster, https://github.com/ray-project/ray, https://github.com/celery/celery — job execution; avoid complexity until single machine bottleneck measured.
- https://github.com/iterative/dvc — reproducibility.

Decision: route at field level, not just document level. Prefer deterministic candidates first; model adjudication only when needed. Frontier teacher improves scripts, classifiers and prompts with evaluation gates. Escalate when evidence missing, contradictory or ambiguous, not because of uncalibrated self-confidence. No remote transfer without explicit user configuration.
