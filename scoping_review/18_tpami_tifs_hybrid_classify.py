"""Classify the TPAMI/TIFS pool (raw/17_tpami_tifs_search_raw.json) with the
same shallow-ML / DL / hybrid-cue vocabulary used in
16_hybrid_ml_dl_classify.py, for a like-for-like comparison against the
195-candidate pool from the main RC 2.1/3.1 search."""
import json
import re

with open("raw/17_tpami_tifs_search_raw.json") as f:
    data = json.load(f)
papers = data["papers"]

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
    t = " ".join(filter(None, [rec.get("title"), rec.get("abstract")]))
    shallow_hits = sorted(set(m.group(0).lower() for m in RE_SHALLOW.finditer(t)))
    deep_hits = sorted(set(m.group(0).lower() for m in RE_DEEP.finditer(t)))
    hybrid_cue = bool(RE_HYBRID.search(t)) if (shallow_hits and deep_hits) else False
    return shallow_hits, deep_hits, hybrid_cue

results = {}
for pid, rec in papers.items():
    shallow_hits, deep_hits, hybrid_cue = classify(rec)
    results[pid] = {
        "title": rec.get("title"),
        "year": rec.get("year"),
        "venue": rec.get("venue") or (rec.get("publicationVenue") or {}).get("name"),
        "abstract": rec.get("abstract"),
        "matched_queries": rec.get("_matched_queries"),
        "shallow_hits": shallow_hits,
        "deep_hits": deep_hits,
        "co_occurs": bool(shallow_hits and deep_hits),
        "explicit_hybrid_cue": hybrid_cue,
        "externalIds": rec.get("externalIds"),
    }

n_total = len(results)
n_with_abstract = sum(1 for r in results.values() if r["abstract"])
n_co = [pid for pid, r in results.items() if r["co_occurs"]]
n_hybrid = [pid for pid, r in results.items() if r["explicit_hybrid_cue"]]

print(f"Total distinct TPAMI/TIFS papers retrieved: {n_total}")
print(f"With abstract text available: {n_with_abstract}")
print(f"Shallow-ML + DL co-occurrence: {len(n_co)}")
print(f"...of which also carry explicit hybrid/staged cue: {len(n_hybrid)}")

by_venue = {}
for pid in n_hybrid:
    v = results[pid]["venue"]
    by_venue[v] = by_venue.get(v, 0) + 1
print("Explicit-hybrid breakdown by venue:", by_venue)

with open("raw/18_tpami_tifs_hybrid_classification.json", "w") as f:
    json.dump(results, f, indent=2)

with open("raw/18_tpami_tifs_hybrid_list.txt", "w") as f:
    f.write(f"TPAMI+TIFS pool: {n_total} distinct papers retrieved, {n_with_abstract} with abstracts.\n")
    f.write(f"{len(n_co)} co-occur shallow-ML + DL terms; {len(n_hybrid)} of those also carry an explicit hybrid/staged cue.\n\n")
    f.write("=== EXPLICIT HYBRID/STAGED (strict) ===\n")
    for pid in sorted(n_hybrid, key=lambda p: results[p]["year"] or 0, reverse=True):
        r = results[pid]
        f.write(f"\n[{r['venue']} {r['year']}] {r['title']}\n")
        f.write(f"  shallow: {r['shallow_hits']}\n  deep: {r['deep_hits']}\n")
        f.write(f"  abstract: {r['abstract']}\n")
    f.write("\n\n=== CO-OCCURRENCE ONLY (no explicit staging cue) ===\n")
    for pid in n_co:
        if pid in n_hybrid:
            continue
        r = results[pid]
        f.write(f"\n[{r['venue']} {r['year']}] {r['title']}\n")
        f.write(f"  shallow: {r['shallow_hits']}\n  deep: {r['deep_hits']}\n")

print("\nSaved raw/18_tpami_tifs_hybrid_classification.json, raw/18_tpami_tifs_hybrid_list.txt")
