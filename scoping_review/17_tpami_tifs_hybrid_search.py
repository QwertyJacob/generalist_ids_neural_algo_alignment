"""RC 2.3 support, part 2: a separately scoped search (distinct from the
main RC 2.1/3.1 literature-coverage search) restricted to two venues that are
directly relevant to the reviewer's point -- IEEE TPAMI (general pattern
recognition/ML) and IEEE TIFS (security/forensics) -- with no date limit,
looking for papers that describe combining classical/shallow statistical
learning with deep learning (e.g. a shallow-ML stage feeding a DL stage, or
vice versa) for network/system intrusion detection or closely related
security tasks. This is intentionally a different, narrower pool than the
195 candidates in raw/12_new_candidates.json (which come from an
algorithmic-alignment/NAR-topic search, not a security-application one).
"""
import json
from lib_s2 import _request, BASE

VENUES = "IEEE Transactions on Pattern Analysis and Machine Intelligence,IEEE Transactions on Information Forensics and Security"
FIELDS = "title,year,venue,publicationVenue,abstract,paperId,authors,externalIds"

QUERIES = [
    "hybrid machine learning deep learning intrusion detection",
    "two-stage machine learning deep learning network security classification",
    "combining classical machine learning deep learning cyber attack detection",
    "random forest deep learning hybrid intrusion detection",
    "clustering deep neural network hybrid anomaly detection",
    "feature engineering deep learning hybrid network intrusion detection",
    "support vector machine deep learning hybrid intrusion detection",
    "ensemble machine learning deep learning intrusion detection",
    "decision tree deep learning hybrid malware detection",
    "shallow classifier deep feature extraction intrusion detection",
    "hybrid statistical learning deep learning anomaly detection network",
    "gradient boosting deep learning hybrid cyber security detection",
]

def search_venue(query, limit=100):
    return _request("GET", f"{BASE}/paper/search", params={
        "query": query, "venue": VENUES, "limit": limit, "fields": FIELDS,
    })

all_hits = {}
per_query_counts = {}
for q in QUERIES:
    print(f"\n=== query: {q!r}")
    r = search_venue(q)
    hits = r.get("data") or []
    total = r.get("total")
    per_query_counts[q] = {"total_reported": total, "returned": len(hits)}
    print(f"  total={total} returned={len(hits)}")
    for h in hits:
        pid = h.get("paperId")
        if not pid:
            continue
        if pid not in all_hits:
            all_hits[pid] = h
            all_hits[pid]["_matched_queries"] = [q]
        else:
            all_hits[pid]["_matched_queries"].append(q)

print(f"\nDeduplicated pool: {len(all_hits)} distinct papers across TPAMI+TIFS")

with open("raw/17_tpami_tifs_search_raw.json", "w") as f:
    json.dump({"per_query_counts": per_query_counts, "papers": all_hits}, f, indent=2)
print("Saved raw/17_tpami_tifs_search_raw.json")
