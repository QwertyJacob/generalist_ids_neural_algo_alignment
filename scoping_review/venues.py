"""Venue allow-list for the scoping review.

Restrict the evidence base to top-tier, community-vetted venues in the
three relevant fields: machine learning, cybersecurity, and
computational/cognitive neuroscience.
"""

ML_VENUES = [
    "neural information processing systems", "neurips", "nips",
    "international conference on machine learning", "icml",
    "international conference on learning representations", "iclr",
    "journal of machine learning research", "jmlr",
    "transactions on machine learning research", "tmlr",
]

SEC_VENUES = [
    "ieee symposium on security and privacy",
    "usenix security symposium",
    "acm conference on computer and communications security",
    "computer and communications security",
    "network and distributed system security symposium", "ndss",
]

NEURO_VENUES = [
    "cognitive computational neuroscience", "ccn",
    "computational and systems neuroscience", "cosyne",
]

ALL_VENUES = ML_VENUES + SEC_VENUES + NEURO_VENUES

EXCLUDED_PUBLISHERS_NOTE = (
    "The evidence base is restricted to the top-tier conference and "
    "journal venues listed above, by protocol decision, independent of "
    "topical fit."
)

def venue_matches(venue_str, publication_venue=None):
    """Return the matched allow-list venue name, or None."""
    candidates = []
    if venue_str:
        candidates.append(venue_str.lower())
    if publication_venue:
        name = (publication_venue or {}).get("name")
        if name:
            candidates.append(name.lower())
    for c in candidates:
        for v in ALL_VENUES:
            if v in c:
                return v
    return None

# Text patterns for arXiv comment/journal_ref fields (self-reported venue).
# Broader than ALL_VENUES substrings alone since authors phrase this freely
# ("Accepted to NeurIPS 2024", "37th Conference on Neural Information
# Processing Systems (NeurIPS 2023)", "To appear in ICML 2025", etc.)
import re

VENUE_PATTERNS = {
    "NeurIPS": re.compile(r"\b(NeurIPS|NIPS|Neural Information Processing Systems)\b", re.I),
    "ICML": re.compile(r"\b(ICML|International Conference on Machine Learning)\b", re.I),
    "ICLR": re.compile(r"\b(ICLR|International Conference on Learning Representations)\b", re.I),
    "JMLR": re.compile(r"\b(JMLR|Journal of Machine Learning Research)\b", re.I),
    "TMLR": re.compile(r"\b(TMLR|Transactions on Machine Learning Research)\b", re.I),
    "IEEE S&P": re.compile(r"\b(IEEE Symposium on Security and Privacy|IEEE S\&P|Oakland Security)\b", re.I),
    "USENIX Security": re.compile(r"\bUSENIX Security\b", re.I),
    "ACM CCS": re.compile(r"\b(ACM CCS|Computer and Communications Security)\b", re.I),
    "NDSS": re.compile(r"\b(NDSS|Network and Distributed System Security)\b", re.I),
    "CCN": re.compile(r"\bCognitive Computational Neuroscience\b", re.I),
    "COSYNE": re.compile(r"\bCOSYNE\b", re.I),
}

def venue_from_text(*texts):
    """Scan comment/journal_ref free text for a recognizable in-scope venue name."""
    blob = " ".join(t for t in texts if t)
    if not blob:
        return None
    for venue_name, pattern in VENUE_PATTERNS.items():
        if pattern.search(blob):
            return venue_name
    return None
