# Parsing, metadata and contextual extraction
## Deterministic
- https://github.com/docling-project/docling — layout and structure, tables, hierarchical chunks.
- https://github.com/grobidOrg/grobid — scholarly bibliography; grey literature may require fallbacks.
- https://github.com/pymupdf/PyMuPDF — fast PDF text and metadata; review AGPL/commercial terms.
- https://github.com/adbar/trafilatura — web content, metadata and boilerplate.
- https://github.com/adbar/htmldate — date candidates, not definitive dates.
- https://github.com/scrapinghub/extruct — JSON-LD, OpenGraph.
- https://github.com/apache/tika — many file formats.
- https://github.com/ekzhu/datasketch — near duplicate candidate generation.
- https://github.com/huggingface/datatrove and https://github.com/allenai/dolma — corpus-scale processing.
- OCR fallback: https://github.com/RapidAI/RapidOCR, https://github.com/PaddlePaddle/PaddleOCR, https://github.com/datalab-to/surya, https://github.com/datalab-to/marker, https://github.com/allenai/olmocr, https://github.com/opendatalab/MinerU. Measure VRAM and licence compatibility.

## Semantic extraction
- https://github.com/google/langextract — structured extraction tied to character spans.
- https://github.com/docling-project/docling-graph — schema-driven relationships.
- https://github.com/urchade/GLiNER and https://github.com/fastino-ai/GLiNER2 — lightweight entities and extraction; benchmark multilingual checkpoints.
- https://github.com/jackboyla/GLiREL — relation classification.
- https://github.com/SapienzaNLP/relik — entity linking and relationships.
- https://github.com/Babelscape/rebel — multilingual triplets.
- https://github.com/hitz-zentroa/GoLLIE — extraction following detailed guidelines.
- https://github.com/universal-ie/UIE — unified extraction.
- https://github.com/msg-systems/coreferee — coreference resolution.
- https://github.com/sirisacademic/affilgood — institution matching cascade.
- https://github.com/moj-analytical-services/splink — probabilistic matching.
- https://github.com/ahalterman/mordecai3 and https://github.com/HeidelTime/heideltime — geographic and temporal resolution.
- https://github.com/thunlp/DocRED and https://github.com/allenai/SciREX — document-level relationships requiring multiple passages.

## External metadata
Crossref https://www.crossref.org/documentation/retrieve-metadata/rest-api/ ; OpenAlex https://docs.openalex.org/ ; RePEc https://repec.org/ ; ROR https://ror.org/ ; ORCID https://orcid.org/. Match before enriching, retain conflicts and provenance. Do not equate publication date with crawl date, mention with subject, partner with funder, publisher with author, or headquarters with study location.
