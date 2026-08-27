# Scoping review — literature-coverage validation

Scripts and raw output for the literature-coverage validation search
reported in full at [`docs/scoping-review.html`](../docs/scoping-review.html)
(the published report, with a browsable list of every paper found). This
README covers the pipeline itself, for anyone who wants to re-run or extend
it.

## Pipeline order

| Script | Purpose |
|---|---|
| `extract_bib_titles.py` | Pulls every title out of the existing bibliography, so search results can be checked against "is this already cited?" |
| `01_resolve_seeds.py` / `01b_retry_missing_seeds.py` | First (superseded) attempt at seed resolution via the unauthenticated Semantic Scholar API |
| `02_keyword_search.py`, `03_arxiv_seeds.py` | arXiv-based seed identification |
| `04_identify.py` / `04b_retry_fix.py` | The 14 topic-query keyword search against arXiv |
| `05_confirm_venues.py` (+ `05b`, `05c`) | Venue confirmation: arXiv metadata first, DBLP title-lookup as fallback |
| `06_crossref_bib.py` | Cross-references confirmed in-scope papers against the existing bibliography |
| `07_reverify_dblp_hits.py` | Correction pass tightening DBLP title-matching to ≥85% word overlap |
| `08_s2_resolve_seeds.py` | Resolves the 10 rationale-chain seed papers to Semantic Scholar paper IDs |
| `09_s2_snowball.py` | Citation-graph snowball (backward references + forward citations) from the resolved seeds |
| `10_s2_topic_search.py` | The same 14 topics, searched against Semantic Scholar's own search endpoint |
| `11_s2_merge_and_confirm.py` | Merges all three discovery passes, deduplicates, and batch-confirms venue via Semantic Scholar's structured fields |
| `12_recount_and_crossref.py` | Final accounting: in-scope vs. excluded, already-cited vs. new |
| `13_manuscript_venue_audit.py` | Independent audit: of the papers actually cited in the manuscript, how many already record a whitelisted venue in their own bibliography entry |
| `14_out_of_scope_authors_venues.py` | Venue/author breakdown of manuscript citations outside the allow-list |
| `15_find_arxiv_preprint_venues.py` | Resolves manuscript citations still recorded as arXiv-only preprints to their actual publication venue, where one exists |

Supporting modules: `venues.py` (the venue allow-list and matching rules),
`lib_arxiv.py` / `lib_s2.py` / `lib_dblp.py` (thin API clients).

## How eligibility is decided

Venue matching is exact/regular-expression matching against the allow-list
in `venues.py`. Title deduplication and seed-to-citation-graph matching use
fixed word-overlap thresholds. No natural-language-understanding or NLP-based
relevance model is used anywhere in this pipeline — every decision reduces to
string matching and conditional (if/then/else) logic over structured API
fields.

## Reproducing

Each script writes checkpointed output to `raw/` and can be re-run
independently; a crash never loses more than the item in flight. Venue
confirmation via Semantic Scholar requires an API key (`x-api-key` header,
see `lib_s2.py`) — without one, the arXiv- and DBLP-only scripts (`01`–`07`)
still run standalone.
