"""Map a Yahoo Finance sector/industry string to one of the benchmark buckets."""
from __future__ import annotations

from typing import Optional

# Priority-ordered mapping: first keyword hit wins.
_INDUSTRY_RULES = [
    ("construction", ["construction", "engineering & construction", "homebuilder", "building products"]),
    ("financial",    ["bank", "banks", "capital markets", "insurance", "diversified financial"]),
    ("groceries",    ["grocery", "grocer", "food retail", "discount stores", "supermarket"]),
    ("telecom",      ["telecom", "communication services", "wireless"]),
    ("healthcare",   ["health", "biotech", "pharma", "medical", "drug"]),
    ("energy",       ["oil", "gas", "energy", "renewable", "utilities"]),
    ("industrials",  ["electrical equipment", "electrical components", "specialty industrial machinery",
                      "industrial machinery", "farm & heavy construction machinery",
                      "industrial distribution", "conglomerates", "industrials"]),
]


def classify(sector: Optional[str], industry: Optional[str]) -> Optional[str]:
    """Return one of the sector benchmark buckets, or None if unknown."""
    text = " ".join(filter(None, [sector or "", industry or ""])).lower()
    if not text:
        return None
    for bucket, keywords in _INDUSTRY_RULES:
        if any(k in text for k in keywords):
            return bucket
    return None
