"""Round 2: merge everything discovered so far (round-1 arXiv candidates +
round-2 S2 snowball candidates + round-2 S2 topic-search candidates) into
one pool, deduplicated by arXiv id / S2 paperId / normalized title. Then
authoritatively (re)confirm venue for the WHOLE pool using Semantic
Scholar's structured venue/publicationVenue fields via the batch endpoint
-- catching in-scope papers that arXiv's self-reported metadata and DBLP's
fuzzy title search both missed in round 1 (the report's ESBN/MPNN example).

Also records `_raw_venue` for every candidate whenever any source reports
one, even if it's not on the allow-list -- needed for the final
excluded-but-cited venue-flagging deliverable, which needs to know WHAT
venue an excluded-but-cited paper actually appeared in, not just that it
isn't on the list."""
import json
import re
from lib_s2 import paper_batch
from venues import venue_matches

def norm_title(t):
    return re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).strip()

def arxiv_key(aid):
    if not aid:
        return None
    return re.sub(r"v\d+$", "", aid)

# --- 1. Load round-1 arXiv pool (227 candidates, with round-1 venue resolution) ---
with open("raw/05_venue_resolved_all.json") as f:
    round1 = json.load(f)

# --- 2. Load round-2 S2 pools ---
with open("raw/09_s2_snowball_candidates.json") as f:
    snowball = json.load(f)
with open("raw/10_s2_topic_results.json") as f:
    topic_raw = json.load(f)

pool = {}  # unified key -> candidate dict

def unified_key(arxiv_id=None, s2_id=None, title=None):
    ak = arxiv_key(arxiv_id)
    if ak:
        return f"ARXIV:{ak}"
    if s2_id:
        return f"S2:{s2_id}"
    return f"TITLE:{norm_title(title)}"

# seed the pool with round-1 candidates, keeping their round-1 resolution
for aid, h in round1.items():
    key = unified_key(arxiv_id=aid)
    pool[key] = {
        **h,
        "arxiv_id": aid,
        "_topics": h.get("_topics", []),
        "_sources": ["round1_arxiv"],
        "_venue": h.get("_venue"),
        "_venue_source": h.get("_venue_source"),
        "_raw_venue": h.get("_venue"),  # round-1 only recorded in-scope venues
    }

def merge_in(cand, source_tag):
    key = unified_key(arxiv_id=cand.get("arxiv_id"), s2_id=cand.get("s2_paper_id"), title=cand.get("title"))
    if key in pool:
        existing = pool[key]
        existing["_sources"].append(source_tag)
        for t in cand.get("_topics", []):
            if t not in existing["_topics"]:
                existing["_topics"].append(t)
        if not existing.get("s2_paper_id") and cand.get("s2_paper_id"):
            existing["s2_paper_id"] = cand["s2_paper_id"]
        if not existing.get("summary") and cand.get("summary"):
            existing["summary"] = cand["summary"]
        # if round-1 had no in-scope venue but this new source already
        # carries one, take it (still to be re-confirmed below anyway)
        if not existing.get("_venue") and cand.get("_venue"):
            existing["_venue"] = cand["_venue"]
            existing["_venue_source"] = cand.get("_venue_source")
            existing["_raw_venue"] = cand.get("_venue")
    else:
        pool[key] = {
            **cand,
            "_topics": cand.get("_topics", []),
            "_sources": [source_tag],
            "_venue": cand.get("_venue"),
            "_venue_source": cand.get("_venue_source"),
            "_raw_venue": cand.get("_venue") or (cand.get("s2_venue")),
        }

n_before = len(pool)
for cand in snowball.values():
    merge_in(cand, "round2_s2_snowball")
n_after_snowball = len(pool)

new_from_topic = 0
for label, hits in topic_raw.items():
    for h in hits:
        ext = h.get("externalIds") or {}
        cand = {
            "s2_paper_id": h.get("paperId"),
            "arxiv_id": ext.get("ArXiv"),
            "title": h.get("title"),
            "published": f"{h.get('year')}-01-01T00:00:00Z" if h.get("year") else None,
            "summary": h.get("abstract"),
            "s2_venue": h.get("venue"),
            "s2_publication_venue": h.get("publicationVenue"),
            "_topics": [label],
        }
        key = unified_key(arxiv_id=cand.get("arxiv_id"), s2_id=cand.get("s2_paper_id"), title=cand.get("title"))
        if key not in pool:
            new_from_topic += 1
        merge_in(cand, f"round2_s2_topic:{label}")
n_after_topic = len(pool)

print(f"Pool sizes: round1={n_before}, +snowball={n_after_snowball} (+{n_after_snowball-n_before}), "
      f"+topic_search={n_after_topic} (+{n_after_topic-n_after_snowball}, {new_from_topic} were brand new)")

# --- 3. Authoritative venue (re)confirmation via S2 batch, for the WHOLE pool ---
# Build id list: prefer ARXIV:<id> (works for any arxiv-sourced candidate,
# round1 or round2), else the S2 paperId directly.
keys = list(pool.keys())
batch_ids = []
for k in keys:
    c = pool[k]
    if c.get("arxiv_id"):
        batch_ids.append(f"ARXIV:{arxiv_key(c['arxiv_id'])}")
    elif c.get("s2_paper_id"):
        batch_ids.append(c["s2_paper_id"])
    else:
        batch_ids.append(None)

lookup_ids = [b for b in batch_ids if b]
print(f"\nBatch-confirming venue for {len(lookup_ids)}/{len(keys)} candidates via S2 (title-only, no id, excluded from batch: {len(keys)-len(lookup_ids)}) ...")
batch_results = paper_batch(lookup_ids)
by_id = {}
i = 0
for k, bid in zip(keys, batch_ids):
    if bid is None:
        continue
    by_id[k] = batch_results[i]
    i += 1

n_reclaimed = 0
n_raw_venue_added = 0
for k, c in pool.items():
    s2 = by_id.get(k)
    if not s2:
        continue
    s2_venue_name = s2.get("venue")
    s2_pub_venue = s2.get("publicationVenue")
    match = venue_matches(s2_venue_name, s2_pub_venue)
    raw_name = (s2_pub_venue or {}).get("name") or s2_venue_name
    if match and not c.get("_venue"):
        c["_venue"] = match
        c["_venue_source"] = "s2_batch_confirmed"
        n_reclaimed += 1
    if raw_name and not c.get("_raw_venue"):
        c["_raw_venue"] = raw_name
        n_raw_venue_added += 1
    elif raw_name and not match and c.get("_venue"):
        # already in-scope from another source; keep raw_venue as-is if set
        pass
    c["_s2_confirmed_venue_name"] = raw_name
    c["_s2_paper_id_confirmed"] = s2.get("paperId")
    if not c.get("s2_paper_id"):
        c["s2_paper_id"] = s2.get("paperId")

print(f"Reclaimed into in-scope via S2 batch confirmation (missed by arXiv+DBLP in round 1): {n_reclaimed}")
print(f"Raw (possibly out-of-scope) venue names newly captured: {n_raw_venue_added}")

in_scope = {k: c for k, c in pool.items() if c.get("_venue")}
excluded = {k: c for k, c in pool.items() if not c.get("_venue")}

print(f"\n=== ROUND 2 FINAL ===")
print(f"Total unique candidates: {len(pool)}")
print(f"In-scope (confirmed top-tier venue): {len(in_scope)}")
print(f"Excluded (no confirmed top-tier venue): {len(excluded)}")

with open("raw/11_venue_resolved_round2.json", "w") as f:
    json.dump(pool, f, indent=2)
with open("raw/11_in_scope_round2.json", "w") as f:
    json.dump(in_scope, f, indent=2)
with open("raw/11_excluded_round2.json", "w") as f:
    json.dump(excluded, f, indent=2)
print("\nSaved raw/11_venue_resolved_round2.json, raw/11_in_scope_round2.json, raw/11_excluded_round2.json")
