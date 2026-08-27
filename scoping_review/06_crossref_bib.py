"""Cross-reference the 56 in-scope candidates against the existing
manual.bib/sn-bibliography.bib corpus (normalized-title match), and dump a
compact, readable screening sheet (title/venue/year/abstract) for manual
title-abstract screening -- the step a script cannot honestly do alone."""
import json
import re

def norm(t):
    return re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).strip()

with open("raw/05_in_scope_candidates.json") as f:
    candidates = json.load(f)
with open("raw/bib_entries.json") as f:
    bib = json.load(f)

bib_norms = {norm(e["title"]): e for e in bib if e["title"]}

already_cited = {}
new_candidates = {}
for aid, h in candidates.items():
    n = norm(h["title"])
    if n in bib_norms:
        already_cited[aid] = {**h, "_bib_key": bib_norms[n]["key"]}
    else:
        new_candidates[aid] = h

print(f"In-scope total: {len(candidates)}")
print(f"  Already cited in manuscript: {len(already_cited)}")
print(f"  New (not currently cited):   {len(new_candidates)}")

with open("raw/06_already_cited.json", "w") as f:
    json.dump(already_cited, f, indent=2)
with open("raw/06_new_candidates.json", "w") as f:
    json.dump(new_candidates, f, indent=2)

# Screening sheet for the 56 -- grouped, for actual reading
with open("raw/06_screening_sheet.txt", "w") as f:
    for aid, h in sorted(candidates.items(), key=lambda kv: kv[1]["_venue"]):
        cited = " [ALREADY CITED: " + already_cited[aid]["_bib_key"] + "]" if aid in already_cited else " [NEW]"
        f.write(f"### {h['title']}{cited}\n")
        f.write(f"venue={h['_venue']} ({h.get('_venue_source')}) | arxiv_id={aid} | year={(h.get('published') or '')[:4]}\n")
        f.write(f"topics_matched={h.get('_topics')}\n")
        f.write(f"abstract: {h.get('summary')}\n\n")

print("\nSaved raw/06_already_cited.json, raw/06_new_candidates.json, raw/06_screening_sheet.txt")
