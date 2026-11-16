"""Mic-lineage price ladder for the /model page.

For a model that belongs to a famous-mic clone family (U87, U47, C12, 251, 67),
lists the original and its main clones with each one's used value side by side.
Show-time only: reads values through a callable, writes nothing, sends nothing.

Keys are the ones scrapers.enrich.model_key really produces.
"""
from typing import Callable, Optional

# (family name, [(model key, display name), ...]) - original first, 4-6 entries.
FAMILIES = [
    ("U87", [("neumann:u87", "Neumann U87"), ("neumann:u87ai", "Neumann U87 Ai"),
             ("warm-audio:wa87", "Warm Audio WA-87"), ("united:ut87", "United UT87")]),
    ("U47", [("neumann:u47", "Neumann U47"), ("telefunken:u47", "Telefunken U47"),
             ("warm-audio:wa47", "Warm Audio WA-47"), ("warm-audio:wa47jr", "Warm Audio WA-47jr")]),
    ("U47 FET", [("neumann:u47fet", "Neumann U47 FET"), ("warm-audio:wa47f", "Warm Audio WA-47F"),
                 ("soyuz:017fet", "Soyuz 017 FET")]),
    ("C12", [("akg:c12", "AKG C12"), ("advanced:cm12", "Advanced Audio CM12"),
             ("peluso:ce12", "Peluso CE12"), ("warm-audio:wa12", "Warm Audio WA-12")]),
    ("251", [("telefunken:m251", "Telefunken ELA M 251"), ("telefunken:m251e", "Telefunken ELA M 251E"),
             ("peluso:251", "Peluso 22 251"), ("warm-audio:wa251", "Warm Audio WA-251")]),
    ("67", [("neumann:u67", "Neumann U67"), ("telefunken:u67", "Telefunken U67"),
            ("peluso:p67", "Peluso P-67"), ("warm-audio:wa67", "Warm Audio WA-67")]),
]


def ladder(base_key: Optional[str], value_lookup: Callable[[str], Optional[float]]) -> Optional[dict]:
    """Returns {"family": name, "rows": [{"key","name","value","current"}]} or None
    when the model is not in a clone family. value_lookup(key) -> dollars or None."""
    base = (base_key or "").split("|")[0].strip()
    if not base:
        return None
    for fam, members in FAMILIES:
        if any(k == base for k, _ in members):
            rows = []
            for k, name in members:
                try:
                    v = value_lookup(k)
                except Exception:
                    v = None
                rows.append({"key": k, "name": name, "value": v if v else None, "current": k == base})
            return {"family": fam, "rows": rows}
    return None
