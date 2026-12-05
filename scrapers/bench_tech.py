"""Bench-tech finder (slice 1): the owner's own list of repair shops, plus a
copy-ready quote-request draft for starred vintage gear.

Stored data only: nothing is looked up online and nothing is sent.
"""
import re
from datetime import datetime

VINTAGE_WORDS = (
    "ward beck", "studer", "ssl", "neve", "api", "neumann", "telefunken", "ampex",
    "emt", "fairchild", "pultec", "urei", "teletronix", "helios", "trident",
    "siemens", "revox",
)


def is_vintage(title) -> bool:
    """True when the title names a vintage studio maker (whole words only)."""
    t = " " + re.sub(r"[^a-z0-9]+", " ", str(title or "").lower()) + " "
    return any(" " + w + " " in t for w in VINTAGE_WORDS)


def split_location(loc) -> tuple:
    """'Austin, TX @ 12 mi' -> ('austin', 'tx'). Missing parts are ''."""
    s = str(loc or "").split(" @")[0].strip()
    parts = [p.strip().lower() for p in s.split(",") if p.strip()]
    city = parts[0] if parts else ""
    state = parts[1].split()[0] if len(parts) > 1 and parts[1].split() else ""
    return city, state


def rank_shops(shops, city) -> list:
    """Same city first, then same state, then the rest (name order inside each group).
    `city` may be 'Austin, TX' or just 'Austin'. Returns a new list."""
    c, st = split_location(city)
    out = []
    for s in shops or []:
        sc, sst = split_location(s.get("city"))
        if not sst and "," not in str(s.get("city") or ""):
            sst = str(s.get("state") or "").strip().lower()
        if c and sc == c and (not st or not sst or st == sst):
            rank = 0
        elif st and sst == st:
            rank = 1
        else:
            rank = 2
        out.append((rank, str(s.get("name") or "").lower(), s))
    out.sort(key=lambda x: (x[0], x[1]))
    return [x[2] for x in out]


def draft(title) -> str:
    """Plain-text quote request. Mentions the item, asks for a bench check and a
    quote, promises nothing about price."""
    t = str(title or "").strip()[:100] or "a piece of vintage studio gear"
    return (
        "Hi, I am thinking of buying " + t + " and would like it looked at by a "
        "technician before or right after it arrives. Do you do bench checks on "
        "this kind of gear? If so, could you tell me what a basic check involves, "
        "a rough quote, and your current turnaround time? I have not committed to "
        "anything yet. Thank you."
    )


def _ensure(conn):
    conn.execute(
        "CREATE TABLE IF NOT EXISTS bench_techs ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, city TEXT, phone TEXT, "
        "email TEXT, notes TEXT, created TEXT)"
    )


def list_shops() -> list:
    from scrapers.store import _conn
    with _conn() as conn:
        _ensure(conn)
        cur = conn.execute("SELECT id, name, city, phone, email, notes FROM bench_techs ORDER BY name COLLATE NOCASE")
        return [dict(zip(("id", "name", "city", "phone", "email", "notes"), r)) for r in cur.fetchall()]


def add_shop(name, city="", phone="", email="", notes="") -> bool:
    name = str(name or "").strip()[:100]
    if not name:
        return False
    from scrapers.store import _conn
    with _conn() as conn:
        _ensure(conn)
        conn.execute(
            "INSERT INTO bench_techs (name, city, phone, email, notes, created) VALUES (?,?,?,?,?,?)",
            (name, str(city or "").strip()[:80], str(phone or "").strip()[:40],
             str(email or "").strip()[:120], str(notes or "").strip()[:500],
             datetime.now().isoformat(timespec="seconds")),
        )
        conn.commit()
    return True


def delete_shop(shop_id) -> bool:
    try:
        sid = int(shop_id)
    except (TypeError, ValueError):
        return False
    from scrapers.store import _conn
    with _conn() as conn:
        _ensure(conn)
        conn.execute("DELETE FROM bench_techs WHERE id = ?", (sid,))
        conn.commit()
    return True


def rows_for(listings, shops=None) -> dict:
    """{global_id: {'draft': text, 'shops': [top 3 nearest]}} for vintage ads only."""
    out = {}
    cache = {}
    for l in listings or []:
        gid = l.get("global_id")
        if not gid or not is_vintage(l.get("title")):
            continue
        if shops is None:
            try:
                shops = list_shops()
            except Exception:
                shops = []
        loc = l.get("location") or ""
        if loc not in cache:
            cache[loc] = rank_shops(shops, loc)[:3]
        out[gid] = {"draft": draft(l.get("title")), "shops": cache[loc]}
    return out
