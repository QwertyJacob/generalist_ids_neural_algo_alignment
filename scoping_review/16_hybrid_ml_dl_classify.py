"""RC 2.3 support: of the 195 new (not-yet-cited) in-scope candidates found by
the round-2 scoping-review search (raw/12_new_candidates.json), how many
describe combining classical/shallow statistical-learning methods (clustering,
regression, decision trees, random forests, SVMs, etc. -- supervised or
unsupervised, but NOT deep neural networks) together with deep learning, e.g.
in a two-stage or hybrid pipeline?

Method: keyword-based classification over title+abstract. Two vocabularies
(SHALLOW_ML, DEEP_ML) are matched as whole-word/phrase regexes; a paper is
"co-occurring" if at least one term from each list appears. A stricter
"explicit hybrid/staged" flag additionally requires a combination cue word
(hybrid, combine[d], two-stage, two-phase, cascade, pipeline, followed by,
stacked, ensemble of ... and, coupled with, integrat*) within the same
abstract. This is a coarse text-mining pass, not a manual read of every paper
-- it is intended to bound the phenomenon's prevalence and surface concrete
examples, not to be a precise per-paper ground truth.
"""
import json
import re
from lib_s2 import paper_batch

with open("raw/12_new_candidates.json") as f:
    candidates = json.load(f)

# --- fill in the 8 records with no arXiv summary, via S2 paper batch ---
missing_ids = [k for k, v in candidates.items() if not (v.get("summary") or v.get("abstract"))]
if missing_ids:
    print(f"Fetching abstracts for {len(missing_ids)} records with no stored summary...")
    s2_ids = [candidates[k].get("s2_paper_id") for k in missing_ids]
    fetched = paper_batch(s2_ids, fields="title,abstract,paperId")
    for k, rec in zip(missing_ids, fetched):
        if rec and rec.get("abstract"):
            candidates[k]["_fetched_abstract"] = rec["abstract"]
            print(f"  + {candidates[k]['title'][:70]!r}")
        else:
            print(f"  - no abstract available: {candidates[k]['title'][:70]!r}")

def text_of(rec):
    return " ".join(filter(None, [
        rec.get("title"), rec.get("summary"), rec.get("abstract"), rec.get("_fetched_abstract"),
    ]))

SHALLOW_ML_TERMS = [
    r"random forest", r"decision tree", r"gradient boost\w*", r"xgboost", r"adaboost",
    r"support vector machine", r"\bsvm\b", r"k-means", r"\bk-nearest neighbou?rs?\b", r"\bknn\b",
    r"naive bayes", r"bayesian network", r"gaussian mixture", r"hidden markov",
    r"logistic regression", r"linear regression", r"\bregression tree", r"principal component analysis",
    r"\bpca\b", r"\bclustering\b", r"unsupervised clustering", r"ensemble (?:learning|method|classifier)",
    r"\bisolation forest\b", r"markov chain", r"conditional random field", r"\bcrf\b",
    r"shallow (?:learning|model|classifier)", r"traditional machine learning",
    r"classical machine learning", r"statistical learning",
]

DEEP_ML_TERMS = [
    r"deep learning", r"deep neural network", r"\bcnn\b", r"convolutional neural network",
    r"\brnn\b", r"recurrent neural network", r"\blstm\b", r"gated recurrent unit", r"\bgru\b",
    r"transformer", r"self-attention", r"attention mechanism", r"autoencoder", r"variational autoencoder",
    r"generative adversarial network", r"\bgan\b", r"graph neural network", r"\bgnn\b",
    r"multilayer perceptron", r"\bmlp\b", r"deep reinforcement learning", r"neural network",
]

HYBRID_CUES = [
    r"\bhybrid\b", r"\bcombin\w*", r"\btwo[- ]stage\b", r"\btwo[- ]phase\b", r"\bmulti[- ]stage\b",
    r"\bcascad\w*", r"\bpipeline\b", r"\bstacked\b", r"\bstacking\b", r"followed by",
    r"\bcoupled with\b", r"\bintegrat\w*", r"\bjointly\b", r"\bensemble of\b",
]

def compile_any(terms):
    return re.compile("|".join(terms), re.I)

RE_SHALLOW = compile_any(SHALLOW_ML_TERMS)
RE_DEEP = compile_any(DEEP_ML_TERMS)
RE_HYBRID = compile_any(HYBRID_CUES)

def classify(rec):
    t = text_of(rec)
    shallow_hits = sorted(set(m.group(0).lower() for m in RE_SHALLOW.finditer(t)))
    deep_hits = sorted(set(m.group(0).lower() for m in RE_DEEP.finditer(t)))
    hybrid_cue = bool(RE_HYBRID.search(t)) if (shallow_hits and deep_hits) else False
    return {
        "has_text": bool(t.strip()),
        "shallow_hits": shallow_hits,
        "deep_hits": deep_hits,
        "co_occurs": bool(shallow_hits and deep_hits),
        "explicit_hybrid_cue": hybrid_cue,
    }

results = {}
for k, rec in candidates.items():
    c = classify(rec)
    results[k] = {
        "title": rec.get("title"),
        "arxiv_id": rec.get("arxiv_id"),
        "s2_paper_id": rec.get("s2_paper_id"),
        "venue": rec.get("_venue"),
        "year": (rec.get("published") or "")[:4] or rec.get("_dblp_year"),
        "topics_matched": rec.get("_topics"),
        "abstract": rec.get("summary") or rec.get("abstract") or rec.get("_fetched_abstract"),
        **c,
    }

n_total = len(results)
n_has_text = sum(1 for r in results.values() if r["has_text"])
n_co = [k for k, r in results.items() if r["co_occurs"]]
n_hybrid = [k for k, r in results.items() if r["explicit_hybrid_cue"]]

print(f"\nTotal candidates: {n_total}")
print(f"With usable title/abstract text: {n_has_text}")
print(f"Shallow-ML + DL term co-occurrence: {len(n_co)}")
print(f"...of which also carry an explicit combination/staging cue: {len(n_hybrid)}")

with open("raw/16_hybrid_classification_195.json", "w") as f:
    json.dump(results, f, indent=2)

with open("raw/16_hybrid_cooccurrence_list.txt", "w") as f:
    f.write(f"195-candidate pool: {len(n_co)} co-occur shallow-ML + DL terms, "
            f"{len(n_hybrid)} of those also carry an explicit hybrid/staged cue.\n\n")
    f.write("=== EXPLICIT HYBRID/STAGED (strict) ===\n")
    for k in n_hybrid:
        r = results[k]
        f.write(f"\n[{r['venue']} {r['year']}] {r['title']}\n")
        f.write(f"  shallow: {r['shallow_hits']}\n  deep: {r['deep_hits']}\n")
        f.write(f"  abstract: {r['abstract']}\n")
    f.write("\n\n=== CO-OCCURRENCE ONLY (no explicit staging cue) ===\n")
    for k in n_co:
        if k in n_hybrid:
            continue
        r = results[k]
        f.write(f"\n[{r['venue']} {r['year']}] {r['title']}\n")
        f.write(f"  shallow: {r['shallow_hits']}\n  deep: {r['deep_hits']}\n")

print("\nSaved raw/16_hybrid_classification_195.json, raw/16_hybrid_cooccurrence_list.txt")
