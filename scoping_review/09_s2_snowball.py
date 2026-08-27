"""Round 2: citation-graph snowballing from the resolved seed papers -- the
discovery mode Semantic Scholar was originally chosen for (16h plan H3-H5)
but couldn't deliver in round 1 because the unauthenticated API was too
rate-limited. For each seed, pull its references (backward) and citations
(forward), then keep only the ones that are topically in-scope: either
their own venue already matches the allow-list, or their title/abstract
hits one of the same keyword themes the 14 arXiv queries used. This keeps
the snowball bounded and defensible rather than pulling in the whole
citation graph."""
import json
import re
from lib_s2 import search, paper_refs, paper_cites
from venues import venue_matches

with open("raw/08_s2_seed_results.json") as f:
    seed_results = json.load(f)

KEYWORDS = [
    "algorithmic alignment", "algorithmic reasoning", "equivariant", "equivariance",
    "out-of-distribution generalization", "graph neural network", "intrusion detection",
    "message passing", "network security", "variable binding", "relational bottleneck",
    "rule learning", "systematic generalization", "compositional generalization",
    "memory-augmented", "binding", "representation learning", "inductive bias",
    "neuroscience-inspired", "relational reasoning", "symbolic",
]
KW_PATTERNS = [re.compile(re.escape(k), re.I) for k in KEYWORDS]

def topically_relevant(title, abstract):
    blob = f"{title or ''} {abstract or ''}"
    return any(p.search(blob) for p in KW_PATTERNS)

def norm_title(t):
    return re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).strip()

# Pick the best top hit per seed query: first result whose title normalized
# form shares >=60% word overlap with the query itself (guards against a
# query returning an unrelated top hit, as happened for "relational
# bottleneck" alone -- that seed is skipped rather than snowballed from a
# wrong paper).
seeds = {}
for q, hits in seed_results.items():
    if not hits or isinstance(hits, dict):
        print(f"SKIP (no hits): {q}")
        continue
    top = hits[0]
    qn, tn = set(norm_title(q).split()), set(norm_title(top.get("title")).split())
    overlap = len(qn & tn) / max(1, min(len(qn), len(tn)))
    if overlap < 0.5:
        print(f"SKIP (top hit too dissimilar, overlap={overlap:.2f}): {q!r} -> {top.get('title')!r}")
        continue
    seeds[q] = top
    print(f"SEED OK: {q!r} -> {top.get('title')!r} ({top.get('paperId')})")

print(f"\n{len(seeds)}/{len(seed_results)} seeds resolved to a confident paperId.\n")

candidates = {}  # key: s2 paperId -> hit dict (unified schema)

def add_candidate(p, source_label, venue_match):
    pid = p.get("paperId")
    if not pid or not p.get("title"):
        return
    ext = p.get("externalIds") or {}
    arxiv_id = ext.get("ArXiv")
    key = f"ARXIV:{arxiv_id}" if arxiv_id else f"S2:{pid}"
    if key not in candidates:
        candidates[key] = {
            "s2_paper_id": pid,
            "arxiv_id": arxiv_id,
            "title": p.get("title"),
            "published": f"{p.get('year')}-01-01T00:00:00Z" if p.get("year") else None,
            "summary": p.get("abstract"),
            "s2_venue": p.get("venue"),
            "s2_publication_venue": p.get("publicationVenue"),
            "_venue": venue_match,
            "_venue_source": "s2_snowball_venue_field",
            "_topics": [],
            "_s2_source": [],
        }
    if source_label not in candidates[key]["_topics"]:
        candidates[key]["_topics"].append(source_label)
    candidates[key]["_s2_source"].append(source_label)

for q, seed in seeds.items():
    pid = seed["paperId"]
    label_base = f"snowball:{q[:40]}"
    for direction, fetch in (("refs", paper_refs), ("cites", paper_cites)):
        print(f"  fetching {direction} for {seed['title']!r} ...")
        try:
            resp = fetch(pid, limit=500)
        except Exception as e:
            print(f"    ERROR: {e}")
            continue
        items = resp.get("data") or []
        kept = 0
        for item in items:
            p = item.get("citedPaper") or item.get("citingPaper") or item
            if not p or not p.get("title"):
                continue
            # Precision over recall: keep an item only if it is BOTH already
            # at an allow-listed venue (known directly from this same
            # response, no extra request) AND on-topic by keyword -- not an
            # OR. An OR filter here pulls in hundreds of generically-worded
            # ML papers citing/cited-by highly-cited seeds like the
            # Geometric DL survey, which would flood the pool with noise
            # this snowball step isn't meant to introduce.
            venue_match = venue_matches(p.get("venue"), p.get("publicationVenue"))
            if not (venue_match and topically_relevant(p.get("title"), p.get("abstract"))):
                continue
            add_candidate(p, f"{label_base} ({direction})", venue_match)
            kept += 1
        print(f"    {len(items)} {direction}, {kept} kept (in-scope venue + on-topic)")

print(f"\n=== TOTAL SNOWBALL CANDIDATES (post topical filter): {len(candidates)} ===")
with open("raw/09_s2_snowball_candidates.json", "w") as f:
    json.dump(candidates, f, indent=2)
print("Saved raw/09_s2_snowball_candidates.json")
