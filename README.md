# ScholarTrace

**Evidence-Grounded Academic Research & Writing Agent** · v0.1.0

ScholarTrace is a standalone local research assistant, separate from the AI-Agent-Learning-Journey course repository. It combines literature metadata discovery, local full-text retrieval, traceable evidence and assisted writing. It is a functional single-user MVP, not a validated academic truth engine or autonomous researcher.

## Features

| Component | Implemented in v0.1 | Boundary |
|---|---|---|
| Literature discovery | Crossref/OpenAlex search, DOI lookup (CLI), DOI-based deduplication | Live providers require connectivity and may require credentials; no bypass of paywalls |
| Local library | SQLite, PDF/TXT/Markdown ingestion, content-version hashing | Text extraction only; scanned pages require OCR, tables and formulas need manual inspection |
| Retrieval | Local BM25 lexical ranking, source/page/character spans | No pretrained dense embedding, reranker or large-corpus index yet |
| Writing | Extractive evidence reports; optional configured LLM for draft claims | No semantic entailment guarantee, no invented bibliography, human review required |
| Citation trace | Evidence IDs, exact quote and offset checking, rejection of unknown citation IDs | Metadata identity, exact text match and semantic support are different tests |
| User interface | Local CLI and browser UI, Markdown export | Single-user loopback service, no authentication or public deployment hardening |

## Quick start (Windows PowerShell, Python 3.12)

    py -3.12 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -e '.[pdf,web,dev]'
    .\.venv\Scripts\python.exe -m pytest -q
    .\.venv\Scripts\python.exe -m uvicorn scholartrace.web:app --host 127.0.0.1 --port 8000

Open http://127.0.0.1:8000. Import a local document, enter a research query, retrieve evidence or generate a report, and save Markdown. The UI uses the local SQLite library. Stop the server using Ctrl+C. Keep it on loopback; do not expose it to the internet.

### Offline CLI demonstration

No API key or external request is needed for the extractive mode. The bundled example is explicitly fictional; it must never be cited as a real paper.

    .\.venv\Scripts\python.exe -m scholartrace.cli --db demo.sqlite ingest examples/fictional-paper.txt
    .\.venv\Scripts\python.exe -m scholartrace.cli --db demo.sqlite retrieve 'graph multimodal clustering'
    .\.venv\Scripts\python.exe -m scholartrace.cli --db demo.sqlite draft 'graph multimodal clustering' --output demo-report.md

### Live academic metadata search (requires network)

    .\.venv\Scripts\python.exe -m scholartrace.cli discover 'multimodal graph clustering' --provider crossref
    .\.venv\Scripts\python.exe -m scholartrace.cli discover 'graph contrastive learning' --provider openalex
    .\.venv\Scripts\python.exe -m scholartrace.cli doi '10.1007/978-3-030-58621-8_45'

Optional environment variables: `SCHOLARTRACE_CONTACT` for Crossref contact email and `OPENALEX_API_KEY` for OpenAlex. Provider access policies may change; follow their documentation. Search records are `METADATA_ONLY`, not evidence. Obtain papers through lawful access, then import the actual full text. No automatic full-text downloading is performed.

### Optional LLM-assisted writing

Configure an OpenAI-compatible chat completions endpoint of your choice. The base URL should include any provider API version prefix (for example, `/v1` if required). API keys are not stored by the project. A remote provider receives the question and selected document excerpts only when you explicitly enable LLM writing.

    $env:SCHOLARTRACE_LLM_BASE_URL = 'https://YOUR_PROVIDER_HOST/v1'
    $env:SCHOLARTRACE_LLM_MODEL = 'YOUR_MODEL_ID'
    $env:SCHOLARTRACE_LLM_API_KEY = 'YOUR_API_KEY'
    .\.venv\Scripts\python.exe -m scholartrace.cli --db demo.sqlite draft 'Compare the methods' --llm --output draft.md

The browser's LLM checkbox performs the same opt-in action. This adapter is tested with mock responses, not a live model. Only HTTPS or loopback HTTP is allowed. Do not commit real keys, private manuscripts, local databases or generated reports containing sensitive research data. No provider is required for offline use.

## Evidence policy

- `METADATA_ONLY`: bibliographic search result, not evidence supporting a claim.
- `EXACT_QUOTE`: extracted text matches the stored source version and offsets. This does not prove the study is correct or relevant to a broader claim.
- `NEEDS_SEMANTIC_REVIEW`: an LLM draft references supplied evidence IDs, but entailment and context must be reviewed by a human.
- `INSUFFICIENT_EVIDENCE`: no usable matched text or no supported draft statements; no automatic invention.

Reports label sources by extracted page number and character offsets. PDF extracted page numbers may differ from printed page labels. Text files are treated as page 1. The report's source list is deliberately **not** a certified IEEE bibliography; missing metadata is not guessed. The user should inspect the original PDF before publication.

## Architecture

    Crossref / OpenAlex  ->  metadata candidates
                                 |
                         user obtains full text
                                 v
    PDF / TXT / MD  ->  SQLite source versions & pages
                                 |
                              BM25
                                 v
                       retrieved evidence spans
                                 |
               extractive report / optional LLM draft
                                 |
                 evidence ID validation + review flags
                                 v
                         Markdown report + source trace

The current workflow is deterministic and bounded, with optional model-based drafting. Future releases can add explicit planning/tool loops with restricted tools and review gates; not every deterministic workflow needs to be described as autonomous.

## Tests and validation

11 offline tests passed during initial packaging: retrieval offsets, duplicate versions, abstention, exact quotations, semantic review flags, fake citation rejection, missing citation rejection, chunk offsets, text ingestion, mocked Crossref mapping, and in-process browser API workflow. Live Crossref/OpenAlex and LLM requests were not run in the development environment. Real-world retrieval relevance and semantic citation accuracy have not been benchmarked.

## Roadmap

- v0.2: hybrid retrieval, persistent indexing, PDF layout-aware parsing, bibliography metadata reconciliation and citation export.
- v0.3: literature review comparison matrix, citation-aware writing editor, evidence entailment evaluation and human annotation.
- v0.4: configurable research planner, bounded tool calls, retry/checkpoint logic, user approval for external actions.
- v1.0 target: tested research workflow, source provenance, reliable citation exports, security and evaluation with a labeled corpus. No claim of publication-ready output without human review.

## Development

    scholartrace/
      store.py       # local sources, pages, evidence validation
      retrieval.py   # exact spans and BM25
      discovery.py   # metadata providers
      writing.py     # evidence-grounded drafting and export
      cli.py         # command-line interface
      web.py         # local FastAPI browser interface
    tests/          # offline unit/API tests
    examples/       # fictional test document only

Use a separate GitHub repository named `ScholarTrace`. No user credentials, real thesis documents, or data files are included.
