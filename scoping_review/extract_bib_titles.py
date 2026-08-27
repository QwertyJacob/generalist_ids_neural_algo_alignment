"""Pull (key, title, year) triples out of the two existing .bib files for
later fuzzy cross-referencing against scoping-review search results."""
import re
import json

def parse_bib(path):
    text = open(path, encoding="utf-8").read()
    entries = re.split(r"\n@", text)
    out = []
    for i, chunk in enumerate(entries):
        if i > 0:
            chunk = "@" + chunk
        m_key = re.match(r"@(\w+)\{([^,]+),", chunk)
        if not m_key:
            continue
        etype, key = m_key.group(1), m_key.group(2)
        m_title = re.search(r"title\s*=\s*\{+(.*?)\}+\s*,?\s*\n", chunk, re.S)
        m_year = re.search(r"year\s*=\s*\{+(\d{4})\}+", chunk)
        title = re.sub(r"\s+", " ", m_title.group(1)).strip() if m_title else None
        year = m_year.group(1) if m_year else None
        out.append({"key": key, "type": etype, "title": title, "year": year})
    return out

if __name__ == "__main__":
    all_entries = parse_bib("../manual.bib") + parse_bib("../sn-bibliography.bib")
    print(f"Parsed {len(all_entries)} bib entries total")
    missing_title = [e for e in all_entries if not e["title"]]
    print(f"  {len(missing_title)} entries with no parsed title (check manually): "
          f"{[e['key'] for e in missing_title]}")
    with open("raw/bib_entries.json", "w") as f:
        json.dump(all_entries, f, indent=2)
    print("Saved raw/bib_entries.json")
