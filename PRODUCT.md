# Product requirements

## Product mission
Help a researcher discover, inspect, compare and write about scholarly literature while making the evidence supporting each important academic statement visible and reviewable. Literature discovery and academic writing have equal priority. The software must not invent papers, DOI, data or verified claims.

## Core requirements

1. Search multiple lawful metadata providers, preserve provenance and normalize DOI. Do not silently treat a search hit as a verified reference.
2. Maintain a local library with versioned document text and stable evidence addresses. Track extraction errors and distinguish extracted page numbers from print labels.
3. Retrieve relevant passages, expose source identity, quote and offsets; abstain when retrieval is empty.
4. Generate useful draft text and literature-review comparisons only from evidence or clearly label unsupported reasoning. Human review is required for semantic entailment.
5. Provide citation formatting, metadata reconciliation and export; do not infer missing authors, venue, dates or DOI. These advanced features remain roadmap items.
6. Keep personal manuscripts local by default. Require explicit opt-in before sending excerpts to an LLM. Never include credentials in repository files.

## Acceptance criteria for v0.1
- Offline document ingestion, persistent library, ranked search and Markdown output work without an LLM.
- Exact source spans are checked and unknown citations are rejected.
- LLM paraphrases remain labeled for semantic review; unavailable evidence yields an explicit abstention.
- Web UI and CLI operate on the same local library.
- Tests exercise positive and negative cases. External providers are clearly marked as unverified until tested with actual access.

## Research evaluation plan (not yet performed)
Build a small labeled corpus of legally accessible papers and manually judged queries. Evaluate retrieval recall@k, precision@k, MRR, metadata duplicate precision, evidence span correctness and unsupported-claim rate. Separate bibliographic correctness from human-annotated semantic support. Compare lexical retrieval to dense/hybrid baselines. Keep evaluation documents and annotations disjoint from prompt tuning. Record repeated runs, API/model versions, costs and failure categories. Do not report hypothetical metrics as real results.
