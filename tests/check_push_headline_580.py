"""Phone alert titles: model, price and percent under value; falls back when unknown."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from scrapers.mic_focus import push_headline as h

cases = [
    ({"name": "Neumann U87", "delivered": 1450, "pct": 38, "ref_kind": "used"},
     "🎤 Neumann U87 $1,450 · 38% under used"),
    ({"name": "Neumann U87", "delivered": 1450, "pct": None, "ref_kind": None}, "🎤 Neumann U87 $1,450"),
    ({"name": "Neumann U87", "delivered": 1450, "pct": 12, "ref_kind": "new", "check": True},
     "🎤 Neumann U87 $1,450 · 12% under new (double-check)"),
    ({"name": "Neumann U87", "delivered": 1450, "pct": 20, "ref_kind": "its old price"},
     "🎤 Neumann U87 $1,450 · 20% off its old price"),
    ({"name": "Neumann U87", "qty": 2, "total": 2600, "delivered": 1300, "pct": 30, "ref_kind": "used"},
     "🎤 Neumann U87 pair $2,600 · 30% under used"),
    ({"name": "Neumann U87"}, "🎤 Neumann U87"),
]
bad = 0
for m, want in cases:
    got = h(m)
    ok = got == want and len(got) <= 80
    bad += not ok
    print("ok " if ok else "BAD", got)
sys.exit(1 if bad else 0)
