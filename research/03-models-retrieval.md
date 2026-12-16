# Local models and vector retrieval
Target: RTX 5070 laptop, 8 GB VRAM, 32 GB RAM. These are candidates, not verified compatibility or accuracy results. Quantised weights plus KV cache and runtime overhead must fit; benchmark peak allocation with realistic contexts. Prefer sequential model loading and one persistent inference server; CPU workers parallelise parsing. 

| Model | Intended operation |
|---|---|
| https://huggingface.co/numind/NuExtract-2.0-2B-GGUF | Specialised structured extraction, Q4 candidate |
| https://huggingface.co/numind/NuExtract-2.0-4B | Larger extraction candidate, check licence |
| https://huggingface.co/unsloth/Qwen3.5-4B-GGUF | General contextual extraction, Q4 |
| Qwen3 8B / Qwen3.5 9B | Tight VRAM, limited context; benchmark rather than assume |
| GLiNER/GLiNER2 | CPU entity prework |
| EconBERTa | Domain vocabulary and classification |
| https://huggingface.co/BAAI/bge-m3 | Multilingual dense/sparse/multi-vector baseline |
| https://huggingface.co/Qwen/Qwen3-Embedding-0.6B | Small multilingual dense alternative |
| https://huggingface.co/Qwen/Qwen3-Embedding-4B | Larger alternative |
| https://huggingface.co/intfloat/multilingual-e5-large | Multilingual baseline |
| https://huggingface.co/BAAI/bge-reranker-v2-m3 | Rerank relevant passages |
| https://huggingface.co/Qwen/Qwen3-Reranker-0.6B | Smaller reranker |
| https://github.com/LLMforLRL/FlagEmbedding-AfriE5 | African language embedding candidate |
| https://github.com/castorini/afriberta | African-language encoder |
| https://github.com/masakhane-io/masakhane-ner | African-language entity data |

Retrieval: SQLite FTS/BM25 baseline; https://github.com/lancedb/lancedb, https://github.com/qdrant/qdrant, https://github.com/facebookresearch/faiss, https://github.com/asg017/sqlite-vec; https://github.com/qdrant/fastembed CPU ONNX; https://github.com/huggingface/sentence-transformers; https://github.com/FlagOpen/FlagEmbedding. Evaluate hybrid fusion, not raw-score addition across incomparable models. Index model name, revision, dimensions, preprocessing and source hashes. Never mix embeddings from different models.

Advanced: https://github.com/stanford-futuredata/ColBERT, https://github.com/castorini/pyserini, https://github.com/jina-ai/late-chunking, https://github.com/VectifyAI/PageIndex, https://github.com/parthsarthi03/raptor. Compare independent chunks, metadata-prefixed chunks, late chunking and document-tree navigation. Visual retrieval: https://github.com/illuin-tech/colpali, https://github.com/illuin-tech/vidore-benchmark, https://huggingface.co/vidore/colSmol-256M; only selectively index pages with tables/figures. Evaluate recall, latency, disk usage and language bias.
