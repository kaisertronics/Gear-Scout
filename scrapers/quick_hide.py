"""Quick-hide report (build_next 284).

Lists ads the owner hid within 1 hour of a phone push being sent for them, by
maker and price band, for the last 30 days. Pushes are only logged by title (no
link to the ad), so a hide counts when the push title contains the hidden ad's
title. Stored data only; changes no alert rules; sends nothing; never raises.
"""
import re
from datetime import datetime, timedelta, timezone
from typing import Optional

BANDS = ["Under $500", "$500-1,000", "$1,000-2,000", "$2,000+"]
_WINDOW = timedelta(hours=1)


def _parse(s) -> Optional[datetime]:
    try:
        d = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except Exception:
        return None


def price_value(p) -> Optional[float]:
    """'$1,250.00' -> 1250.0; anything unreadable -> None."""
    m = re.search(r"\d[\d,]*(?:\.\d+)?", str(p or ""))
    if not m:
        return None
    try:
        v = float(m.group(0).replace(",", ""))
    except ValueError:
        return None
    return v if v > 0 else None


def band_of(price) -> str:
    """Price band label, or 'Price unknown'."""
    v = price_value(price)
    if v is None:
        return "Price unknown"
    if v < 500:
        return BANDS[0]
    if v < 1000:
        return BANDS[1]
    if v < 2000:
        return BANDS[2]
    return BANDS[3]


def _brand(title) -> str:
    try:
        from scrapers.enrich import canonical_brand
        b = canonical_brand(title)
        return b.title() if b else "Other / unknown"
    except Exception:
        return "Other / unknown"


def _norm(s) -> str:
    return re.sub(r"\s+", " ", str(s or "").lower()).strip()


def quick_hides(conn, now=None, days: int = 30) -> dict:
    """Pure (reads only). Returns {"total": n, "brands": [{brand, count, bands}],
    "bands": [{band, count}], "pushes": n_pushes_in_window}. Any error or a missing
    table gives the empty result."""
    empty = {"total": 0, "brands": [], "bands": [], "pushes": 0}
    try:
        now = now or datetime.now(timezone.utc)
        since = (now - timedelta(days=days)).isoformat()
        pushes = []
        for sent, title in conn.execute(
                "SELECT sent_at, title FROM push_log WHERE sent_at >= ?", (since,)).fetchall():
            t = _parse(sent)
            if t and title:
                pushes.append((t, _norm(title)))
        if not pushes:
            return empty
        hides = conn.execute(
            "SELECT DISTINCT title, created FROM hidden_keys WHERE created >= ?", (since,)).fetchall()
        price_of = {}
        counted = set()
        by_brand: dict = {}
        by_band: dict = {}
        total = 0
        for title, created in hides:
            h, nt = _parse(created), _norm(title)
            if not h or len(nt) < 8:
                continue
            # a hide counts when a push naming this ad went out in the hour before it
            if not any(t <= h <= t + _WINDOW and nt[:60] in pt for t, pt in pushes):
                continue
            if (nt, created) in counted:
                continue
            counted.add((nt, created))
            if title not in price_of:
                r = conn.execute("SELECT price FROM seen WHERE title = ? LIMIT 1", (title,)).fetchone()
                price_of[title] = r[0] if r else None
            band, brand = band_of(price_of[title]), _brand(title)
            total += 1
            e = by_brand.setdefault(brand, {"brand": brand, "count": 0, "bands": {}})
            e["count"] += 1
            e["bands"][band] = e["bands"].get(band, 0) + 1
            by_band[band] = by_band.get(band, 0) + 1
        brands = sorted(by_brand.values(), key=lambda e: (-e["count"], e["brand"]))
        bands = [{"band": b, "count": by_band[b]} for b in BANDS + ["Price unknown"] if b in by_band]
        return {"total": total, "brands": brands, "bands": bands, "pushes": len(pushes)}
    except Exception:
        return empty


def find() -> dict:
    """The report from the real database. Never raises."""
    try:
        from scrapers.store import _conn
        conn = _conn()
        try:
            return quick_hides(conn)
        finally:
            conn.close()
    except Exception:
        return {"total": 0, "brands": [], "bands": [], "pushes": 0}
