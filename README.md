# Generalist IDS via Neural Algorithmic Alignment — project page

Source for the GitHub Pages site of the paper *"Generalist Intrusion Detection
through Neural Algorithmic Alignment: vision, applications & research
challenges"* (Cevallos-Moreno, Rizzardi, Sicari, Coen-Porisini — Università
degli Studi dell'Insubria).

## Layout

- **`docs/`** — the published site (GitHub Pages is configured to build from
  `main` / `docs`). No build step, no Jekyll (`docs/.nojekyll` disables
  GitHub's default Jekyll processing). Push to `main` and Pages redeploys
  automatically.
  - `docs/index.html` — the paper's project page
  - `docs/scoping-review.html` — full report of the literature-coverage
    validation search, with a browsable list of every paper it surfaced
  - `docs/assets/` — shared stylesheet and figures reproduced from the
    manuscript
  - `docs/data/scoping_review_papers.json` — the paper dataset backing the
    browsable list
- **`scoping_review/`** — the scripts and raw output of the literature-
  coverage validation search reported on `docs/scoping-review.html`. Fully
  reproducible: every script re-runs and reproduces (or extends) the files
  in `scoping_review/raw/`.

## Local preview

```
python3 -m http.server -d docs 8000
```
