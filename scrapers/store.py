"""
SQLite-backed store for seen listings.
Prevents re-sending listings across multiple daily runs, and keeps enough
detail (price, url, image, etc.) for the dashboard to display them.
"""
import logging
import re
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

DB_PATH = Path("/data/seen_listings.db")


_schema_ready = False


def _conn() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    # Several background jobs (hourly refresh, Facebook post search, price
    # lookups, the dashboard) use the database at once: wait for a busy
    # database instead of failing, and use WAL so reads never block writes.
    conn = sqlite3.connect(str(DB_PATH), timeout=60)
    conn.execute("PRAGMA busy_timeout = 60000")
    # Table setup and upgrades only need to happen once per process — this
    # function is called for nearly every database read.
    global _schema_ready
    if _schema_ready:
        return conn
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS seen (
            global_id TEXT PRIMARY KEY,
            source_name TEXT,
            title TEXT,
            first_seen TEXT
        )
    """)
    # Migrate older databases (from before listing details were stored) —
    # CREATE TABLE IF NOT EXISTS above is a no-op on an existing table, so
    # new columns have to be added explicitly.
    existing_cols = {row[1] for row in conn.execute("PRAGMA table_info(seen)")}
    for col in ("url", "price", "image_url", "description", "posted_at"):
        if col not in existing_cols:
            conn.execute(f"ALTER TABLE seen ADD COLUMN {col} TEXT")
    if "favorite" not in existing_cols:
        conn.execute("ALTER TABLE seen ADD COLUMN favorite INTEGER NOT NULL DEFAULT 0")
    if "tags" not in existing_cols:
        conn.execute("ALTER TABLE seen ADD COLUMN tags TEXT NOT NULL DEFAULT ''")
    # 1 = only ever found by a one-off live search (any phrase the user typed,
    # e.g. "octavia" pulls in furniture and books from FB Marketplace), not by
    # a scrape against the standing keyword list. Kept for the Search page but
    # hidden from the Dashboard's recent listings.
    if "live_only" not in existing_cols:
        conn.execute("ALTER TABLE seen ADD COLUMN live_only INTEGER NOT NULL DEFAULT 0")
    # hidden: dismissed by the user. duplicate: the same item already stored
    # from another source (same link, or same title + price cross-posted to a
    # different site). previous_price/price_dropped_at: set when a listing is
    # seen again cheaper; drop_notified tracks whether that was reported.
    for col, ddl in (
        ("hidden", "INTEGER NOT NULL DEFAULT 0"),
        ("duplicate", "INTEGER NOT NULL DEFAULT 0"),
        ("dup_key", "TEXT"),
        ("previous_price", "TEXT"),
        ("price_dropped_at", "TEXT"),
        ("drop_notified", "INTEGER NOT NULL DEFAULT 1"),
        ("location", "TEXT"),
        ("sold", "INTEGER NOT NULL DEFAULT 0"),
        ("pending", "INTEGER NOT NULL DEFAULT 0"),
        ("sold_at", "TEXT"),
        ("last_seen", "TEXT"),
        ("sold_checked_at", "TEXT"),
        ("confirmed_live_at", "TEXT"),
        ("shipping", "REAL"),  # US shipping in USD (0 = free); NULL = not known / local pickup
        ("country", "TEXT"),   # where it's sold from; NULL = not known (US/Canada sources)
        ("seller", "TEXT"),    # seller / shop name (Reverb, eBay); NULL = not known
        ("offers_ok", "INTEGER"),  # 1 = the listing accepts offers (Reverb); 0 = no; NULL = not known
        ("starred_at", "TEXT"),  # when the owner starred it (UTC ISO); kept even if un-starred
        ("cl_region", "TEXT"),  # Craigslist region search that first found it ("US West"...); NULL = not known
        ("seller_rep", "TEXT"),  # "99.8|1200" seller rating % | sales count (eBay, Reverb); NULL = not known
        ("edited_title", "TEXT"),  # a different title a re-scrape saw (saved title is kept); NULL = unchanged
        ("back_on_market_at", "TEXT"),  # when a sold/pending ad turned live again (UTC ISO); NULL = never
    ):
        if col not in existing_cols:
            conn.execute(f"ALTER TABLE seen ADD COLUMN {col} {ddl}")
    conn.execute("CREATE INDEX IF NOT EXISTS seen_url ON seen(url)")
    conn.execute("CREATE INDEX IF NOT EXISTS seen_dup_key ON seen(dup_key)")
    # The lookups every page and job makes: newest first, per site, favorites.
    conn.execute("CREATE INDEX IF NOT EXISTS seen_first_seen ON seen(first_seen)")
    conn.execute("CREATE INDEX IF NOT EXISTS seen_source ON seen(source_name, first_seen)")
    conn.execute("CREATE INDEX IF NOT EXISTS seen_seller ON seen(seller) WHERE seller IS NOT NULL")
    conn.execute("CREATE INDEX IF NOT EXISTS seen_favorite ON seen(favorite) WHERE favorite = 1")
    # Ads you dismissed with ✕, remembered forever (they outlive the listing
    # row, which is purged after 90 days unseen) by link, ID and title+price,
    # so a repost or relist of the same ad stays hidden too.
    conn.execute("CREATE TABLE IF NOT EXISTS hidden_keys (key TEXT PRIMARY KEY, title TEXT, created TEXT)")
    if not conn.execute("SELECT 1 FROM hidden_keys LIMIT 1").fetchone():
        for gid, url, key, title in conn.execute(
                "SELECT global_id, url, dup_key, title FROM seen WHERE hidden = 1").fetchall():
            _remember_hidden(conn, gid, url, key, title)
    # Every price a listing has had, oldest first (for the price-cut sparkline).
    conn.execute("CREATE TABLE IF NOT EXISTS price_history "
                 "(global_id TEXT, price TEXT, value REAL, at TEXT)")
    conn.execute("CREATE INDEX IF NOT EXISTS price_history_gid ON price_history(global_id)")
    # Lazy, idempotent backfill from previous_price: only rows with no history yet.
    conn.execute("""
        INSERT INTO price_history (global_id, price, value, at)
        SELECT global_id, previous_price, NULL, COALESCE(first_seen, price_dropped_at) FROM seen
        WHERE previous_price IS NOT NULL AND price_dropped_at IS NOT NULL
          AND NOT EXISTS (SELECT 1 FROM price_history h WHERE h.global_id = seen.global_id)""")
    conn.execute("""
        INSERT INTO price_history (global_id, price, value, at)
        SELECT global_id, price, NULL, price_dropped_at FROM seen
        WHERE previous_price IS NOT NULL AND price_dropped_at IS NOT NULL AND price IS NOT NULL
          AND (SELECT COUNT(*) FROM price_history h WHERE h.global_id = seen.global_id) = 1""")
    if conn.execute("SELECT 1 FROM price_history WHERE value IS NULL LIMIT 1").fetchone():
        from scrapers.enrich import parse_price
        for rowid, p in conn.execute("SELECT rowid, price FROM price_history WHERE value IS NULL").fetchall():
            conn.execute("UPDATE price_history SET value = ? WHERE rowid = ?", (parse_price(p), rowid))
    # Ads the owner tapped "Gone" on: sticky (a re-scan must not bring them back), and the
    # evidence for which sources show ads that are already taken down.
    conn.execute("CREATE TABLE IF NOT EXISTS reported_gone (url TEXT PRIMARY KEY, global_id TEXT, title TEXT, "
                 "source_name TEXT, first_seen TEXT, last_seen TEXT, confirmed_live_at TEXT, "
                 "reported_at TEXT, restored_at TEXT)")
    conn.execute("PRAGMA optimize")
    conn.commit()
    if "dup_key" not in existing_cols:
        _backfill_duplicates(conn)
    _schema_ready = True
    return conn


def _find_original(conn, global_id: str, url: str, key: str, family: str) -> bool:
    """True if another stored row is the same item: identical link, or the
    same title+price posted on a different site (a cross-post)."""
    from scrapers.enrich import source_family
    if url and conn.execute(
        "SELECT 1 FROM seen WHERE url = ? AND global_id != ? AND duplicate = 0 LIMIT 1",
        (url, global_id),
    ).fetchone():
        return True
    # Title+price matching is only for private-seller cross-posts between
    # Facebook and Craigslist — dealer listings on Reverb/eBay often use the
    # bare product name, so the same title and price there can be two units.
    if key and family in _CROSSPOST_FAMILIES:
        for (other_url,) in conn.execute(
            "SELECT url FROM seen WHERE dup_key = ? AND global_id != ? AND duplicate = 0",
            (key, global_id),
        ):
            other = source_family(other_url)
            if other != family and other in _CROSSPOST_FAMILIES:
                return True
    return False


_CROSSPOST_FAMILIES = {"facebook", "craigslist"}


def _backfill_duplicates(conn):
    from scrapers.enrich import dup_key, source_family
    rows = conn.execute(
        "SELECT global_id, url, title, price FROM seen ORDER BY first_seen"
    ).fetchall()
    for gid, url, title, price in rows:
        key = dup_key(title, price)
        conn.execute("UPDATE seen SET dup_key = ? WHERE global_id = ?", (key, gid))
    conn.execute("UPDATE seen SET duplicate = 0")
    for gid, url, title, price in rows:
        if _find_original(conn, gid, url, dup_key(title, price), source_family(url)):
            conn.execute("UPDATE seen SET duplicate = 1 WHERE global_id = ?", (gid,))
    conn.commit()


def is_seen(global_id: str) -> bool:
    with _conn() as conn:
        row = conn.execute(
            "SELECT 1 FROM seen WHERE global_id = ?", (global_id,)
        ).fetchone()
        return row is not None


def _record_status(conn, listing) -> None:
    """Pending/sold labels a source shows on the listing itself (Facebook
    Marketplace cards). None means the source doesn't say."""
    pending = getattr(listing, "pending", None)
    if pending is not None:
        if not pending:
            conn.execute("UPDATE seen SET back_on_market_at = ? WHERE url = ? AND pending = 1",
                         (datetime.now(timezone.utc).isoformat(), listing.url))
        conn.execute("UPDATE seen SET pending = ? WHERE url = ?", (1 if pending else 0, listing.url))
    if getattr(listing, "sold", None):
        conn.execute("UPDATE seen SET sold = 1, sold_at = COALESCE(sold_at, ?) WHERE url = ?",
                     (datetime.now(timezone.utc).isoformat(), listing.url))


def set_posted_at(url: str, posted) -> None:
    """Saves when the seller posted the ad, learned from the ad's own page
    (Facebook "Listed 3 weeks ago", Craigslist's posting time) — the search
    results on those sites don't say."""
    if not posted:
        return
    with _conn() as conn:
        conn.execute("UPDATE seen SET posted_at = ? WHERE url = ? AND (posted_at IS NULL OR posted_at = '')",
                     (posted.isoformat(), url))
        conn.commit()


def set_location(url: str, location) -> None:
    """Saves the ad's town ("Portland, OR") when we don't have one yet."""
    if not location:
        return
    with _conn() as conn:
        conn.execute("UPDATE seen SET location = ? WHERE url = ? AND (location IS NULL OR location = '')",
                     (location, url))
        conn.commit()


HOME_COUNTRIES = ("US", "CA")  # anything else is overseas and kept out of your results
HOME_SQL = "(country IS NULL OR country IN ('US', 'CA'))"  # SQL: not overseas


def is_overseas(country) -> bool:
    return bool(country) and country not in HOME_COUNTRIES


def set_country(url: str, country) -> None:
    if not country:
        return
    with _conn() as conn:
        conn.execute("UPDATE seen SET country = ? WHERE url = ?", (country, url))
        conn.commit()


def set_shipping(url: str, shipping) -> None:
    """Saves a listing's US shipping cost (USD, 0 = free), learned when its
    page or API record is re-checked."""
    if shipping is None:
        return
    with _conn() as conn:
        conn.execute("UPDATE seen SET shipping = ? WHERE url = ?", (float(shipping), url))
        conn.commit()


def set_pending(url: str, pending: bool) -> None:
    with _conn() as conn:
        if not pending:
            conn.execute("UPDATE seen SET back_on_market_at = ? WHERE url = ? AND pending = 1",
                         (datetime.now(timezone.utc).isoformat(), url))
        conn.execute("UPDATE seen SET pending = ? WHERE url = ?", (1 if pending else 0, url))
        conn.commit()


def _record_price(conn, global_id: str, price, at: str) -> None:
    """Appends a price to the listing's history unless it equals the last one."""
    from scrapers.enrich import parse_price

    value = parse_price(price)
    if value is None:
        return
    last = conn.execute(
        "SELECT value FROM price_history WHERE global_id = ? ORDER BY at DESC, rowid DESC LIMIT 1",
        (global_id,)).fetchone()
    if last and last[0] is not None and abs(last[0] - value) < 0.005:
        return
    conn.execute("INSERT INTO price_history (global_id, price, value, at) VALUES (?,?,?,?)",
                 (global_id, price, value, at))


def price_history_for(global_ids: list) -> dict:
    """{global_id: [(at, value), ...]} oldest first, in one query."""
    ids = list(dict.fromkeys(g for g in global_ids if g))
    out: dict = {}
    with _conn() as conn:
        for i in range(0, len(ids), 500):
            chunk = ids[i:i + 500]
            marks = ",".join("?" * len(chunk))
            for gid, at, value in conn.execute(
                    f"SELECT global_id, at, value FROM price_history WHERE global_id IN ({marks}) "
                    "AND value IS NOT NULL ORDER BY at, rowid", chunk):
                out.setdefault(gid, []).append((at, value))
    return out


def mark_seen(listing, live_only: bool = False) -> str:
    """Stores a listing. Returns "new", "duplicate" (same item already
    stored from elsewhere), "price_drop" (seen before, now cheaper) or
    "seen"."""
    from scrapers.enrich import dup_key, parse_price, source_family

    now = datetime.now(timezone.utc).isoformat()
    with _conn() as conn:
        # Take the write lock up front: a read that later turns into a write can't wait
        # for another writer (SQLite fails it at once with "database is locked"); this waits.
        if not conn.in_transaction:  # (a caller that already holds one keeps it)
            conn.execute("BEGIN IMMEDIATE")
        existing = conn.execute(
            "SELECT price FROM seen WHERE global_id = ?", (listing.global_id,)
        ).fetchone()
        if existing:
            status = "seen"
            # Still in a site's results, so still up: remember that (old ads
            # aren't purged while they're live), and undo a "sold" mark from a
            # sold check that got it wrong. A sold label on the card itself is
            # applied again just below (_record_status).
            conn.execute("UPDATE seen SET last_seen = ?, confirmed_live_at = ? WHERE global_id = ?",
                         (now, now, listing.global_id))
            if not getattr(listing, "sold", None):
                conn.execute("UPDATE seen SET back_on_market_at = ? WHERE global_id = ? AND sold = 1"
                             " AND url NOT IN (SELECT url FROM reported_gone WHERE restored_at IS NULL)",
                             (now, listing.global_id))
                conn.execute("UPDATE seen SET sold = 0, sold_at = NULL WHERE global_id = ? AND sold = 1"
                             " AND url NOT IN (SELECT url FROM reported_gone WHERE restored_at IS NULL)",
                             (listing.global_id,))
            # Facebook picture links expire after a few days; a listing seen
            # again comes with a fresh one.
            if getattr(listing, "image_url", None):
                conn.execute("UPDATE seen SET image_url = ? WHERE global_id = ? AND COALESCE(image_url, '') != ?",
                             (listing.image_url, listing.global_id, listing.image_url))
            if getattr(listing, "location", None):
                conn.execute(
                    "UPDATE seen SET location = ? WHERE global_id = ? AND location IS NULL",
                    (listing.location, listing.global_id),
                )
            if getattr(listing, "country", None):
                conn.execute("UPDATE seen SET country = ? WHERE global_id = ?", (listing.country, listing.global_id))
            if getattr(listing, "seller", None):
                conn.execute("UPDATE seen SET seller = ? WHERE global_id = ?", (listing.seller, listing.global_id))
            if getattr(listing, "seller_rep", None):
                conn.execute("UPDATE seen SET seller_rep = ? WHERE global_id = ?", (listing.seller_rep, listing.global_id))
            if getattr(listing, "shipping", None) is not None:
                conn.execute("UPDATE seen SET shipping = ? WHERE global_id = ?", (listing.shipping, listing.global_id))
            if getattr(listing, "offers_ok", None) is not None:
                conn.execute("UPDATE seen SET offers_ok = ? WHERE global_id = ?", (int(listing.offers_ok), listing.global_id))
            if getattr(listing, "title", None):
                from scrapers.ad_edit import titles_differ
                saved_title = conn.execute("SELECT title FROM seen WHERE global_id = ?", (listing.global_id,)).fetchone()
                if saved_title and titles_differ(saved_title[0], listing.title):
                    conn.execute("UPDATE seen SET edited_title = ? WHERE global_id = ?",
                                 (listing.title, listing.global_id))
            old_value, new_value = parse_price(existing[0]), parse_price(listing.price)
            if old_value and new_value and new_value < old_value * 0.99:
                conn.execute(
                    """UPDATE seen SET price = ?, previous_price = ?, price_dropped_at = ?,
                       drop_notified = 0 WHERE global_id = ?""",
                    (listing.price, existing[0], now, listing.global_id),
                )
                _record_price(conn, listing.global_id, existing[0], now)
                _record_price(conn, listing.global_id, listing.price, now)
                status = "price_drop"
            elif old_value and new_value and new_value > old_value * 1.01:
                # Price went up: show the current price (no "was" price).
                conn.execute("UPDATE seen SET price = ?, previous_price = NULL WHERE global_id = ?",
                             (listing.price, listing.global_id))
                _record_price(conn, listing.global_id, existing[0], now)
                _record_price(conn, listing.global_id, listing.price, now)
            _record_status(conn, listing)
            if not live_only:
                # A standing-keyword scrape found something a live search
                # already stored — it's a real match, so show it on the
                # Dashboard now.
                conn.execute(
                    "UPDATE seen SET live_only = 0 WHERE global_id = ? AND live_only = 1",
                    (listing.global_id,),
                )
            conn.commit()
            return status

        key = dup_key(listing.title, listing.price)
        duplicate = _find_original(
            conn, listing.global_id, listing.url, key, source_family(listing.url)
        )
        # An ad you dismissed with ✕ (or a repost of it) stays dismissed.
        hidden = is_hidden_ad(listing.global_id, listing.url, key, conn)
        conn.execute(
            """INSERT INTO seen
               (global_id, source_name, title, url, price, image_url,
                description, posted_at, first_seen, live_only, dup_key, duplicate,
                location, last_seen, shipping, country, hidden, seller, offers_ok, cl_region, seller_rep)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                listing.global_id,
                listing.source_name,
                listing.title,
                listing.url,
                listing.price,
                listing.image_url,
                listing.description,
                listing.posted_at.isoformat() if listing.posted_at else None,
                now,
                1 if live_only else 0,
                key,
                1 if duplicate else 0,
                getattr(listing, "location", None),
                now,
                getattr(listing, "shipping", None),
                getattr(listing, "country", None),
                1 if hidden else 0,
                getattr(listing, "seller", None),
                None if getattr(listing, "offers_ok", None) is None else int(listing.offers_ok),
                getattr(listing, "cl_region", None),
                getattr(listing, "seller_rep", None),
            ),
        )
        _record_price(conn, listing.global_id, listing.price, now)
        _record_status(conn, listing)
        if hidden:
            conn.commit()
            return "seen"  # never "new": no push, no email, no Feed
        if duplicate and listing.url:
            # Seen again through another source (another Facebook region, a
            # Telex search): the original row is what's shown, so it's the one
            # that must count as still listed.
            conn.execute("UPDATE seen SET last_seen = ? WHERE url = ? AND duplicate = 0", (now, listing.url))
        conn.commit()
        return "duplicate" if duplicate else "new"


def filter_new(listings) -> list:
    """Stores every listing and returns only the genuinely new ones — not
    previously seen, and not a duplicate of an item already stored from
    another source."""
    return [l for l in listings if mark_seen(l) == "new"]


def update_price(url: str, price: str) -> str:
    """Records a re-checked price for every stored row with this link.
    Returns "drop", "raise" or "same"."""
    from scrapers.enrich import parse_price

    new_value = parse_price(price)
    result = "same"
    with _conn() as conn:
        for gid, old in conn.execute("SELECT global_id, price FROM seen WHERE url = ?", (url,)).fetchall():
            old_value = parse_price(old)
            if not new_value or not old_value or abs(new_value - old_value) < 0.5:
                continue
            if new_value < old_value:
                conn.execute(
                    """UPDATE seen SET price = ?, previous_price = ?, price_dropped_at = ?,
                       drop_notified = 0 WHERE global_id = ?""",
                    (price, old, datetime.now(timezone.utc).isoformat(), gid),
                )
                result = "drop"
                _record_price(conn, gid, old, datetime.now(timezone.utc).isoformat())
                _record_price(conn, gid, price, datetime.now(timezone.utc).isoformat())
            else:
                conn.execute(
                    "UPDATE seen SET price = ?, previous_price = NULL WHERE global_id = ?",
                    (price, gid),
                )
                _record_price(conn, gid, old, datetime.now(timezone.utc).isoformat())
                _record_price(conn, gid, price, datetime.now(timezone.utc).isoformat())
                result = "raise" if result == "same" else result
        conn.commit()
    return result


def mark_sold(url: str):
    """Marks a listing sold/removed and remembers when it was noticed — how
    long gear takes to sell is something Gear Scout learns from."""
    with _conn() as conn:
        cols = {r[1] for r in conn.execute("PRAGMA table_info(seen)")}
        if "sold_at" not in cols:
            conn.execute("ALTER TABLE seen ADD COLUMN sold_at TEXT")
        conn.execute("UPDATE seen SET sold = 1, sold_at = COALESCE(sold_at, ?) WHERE url = ?",
                     (datetime.now(timezone.utc).isoformat(), url))
        conn.commit()


def report_gone(global_id: str) -> Optional[dict]:
    """The owner says this ad is gone (removed or sold): marks every row with its link sold and
    remembers who reported it, from which source and how old it was. None if the ad is unknown."""
    now = datetime.now(timezone.utc).isoformat()
    with _conn() as conn:
        row = conn.execute("SELECT url, title, source_name, first_seen, last_seen, confirmed_live_at "
                           "FROM seen WHERE global_id = ?", (global_id,)).fetchone()
        if not row or not row[0]:
            return None
        url = row[0]
        conn.execute("INSERT OR REPLACE INTO reported_gone (url, global_id, title, source_name, first_seen, last_seen, "
                     "confirmed_live_at, reported_at, restored_at) VALUES (?,?,?,?,?,?,?,?,NULL)",
                     (url, global_id, row[1], row[2], row[3], row[4], row[5], now))
        conn.execute("UPDATE seen SET sold = 1, sold_at = COALESCE(sold_at, ?) WHERE url = ?", (now, url))
        conn.commit()
    return {"url": url, "title": row[1], "source_name": row[2]}


def restore_gone(url: str) -> bool:
    """Undo report_gone (a mistaken tap): the ad is live again and the report no longer counts."""
    with _conn() as conn:
        hit = conn.execute("SELECT 1 FROM reported_gone WHERE url = ? AND restored_at IS NULL", (url,)).fetchone()
        if not hit:
            return False
        conn.execute("UPDATE reported_gone SET restored_at = ? WHERE url = ?",
                     (datetime.now(timezone.utc).isoformat(), url))
        conn.execute("UPDATE seen SET sold = 0, sold_at = NULL WHERE url = ?", (url,))
        conn.commit()
    return True


def recent_gone(days: int = 7) -> list[dict]:
    """Owner reports from the last `days` days, newest first (restored ones flagged)."""
    since = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    with _conn() as conn:
        conn.row_factory = sqlite3.Row
        return [dict(r) for r in conn.execute(
            "SELECT * FROM reported_gone WHERE reported_at >= ? ORDER BY reported_at DESC", (since,))]


def gone_report(days: int = 7) -> dict:
    """For the Health page: owner reports per source (not restored), the typical age of those ads,
    and the sources where 3+ were still 'seen live' within 72 hours of the report."""
    def ts(v):
        try:
            d = datetime.fromisoformat(str(v))
            return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
        except (TypeError, ValueError):
            return None
    by = {}
    for r in recent_gone(days):
        if r["restored_at"]:
            continue
        rep, first = ts(r["reported_at"]), ts(r["first_seen"])
        live = ts(r["confirmed_live_at"]) or ts(r["last_seen"])
        e = by.setdefault(r["source_name"] or "?", {"source": r["source_name"] or "?", "n": 0, "ages": [], "live72": 0})
        e["n"] += 1
        if rep and first:
            e["ages"].append(max(0.0, (rep - first).total_seconds() / 86400))
        if rep and live and (rep - live).total_seconds() <= 72 * 3600:
            e["live72"] += 1
    rows = []
    for e in by.values():
        ages = sorted(e.pop("ages"))
        e["median_age"] = round(ages[len(ages) // 2], 1) if ages else None
        e["max_age"] = round(ages[-1], 1) if ages else None
        e["lying"] = e["live72"] >= 3
        rows.append(e)
    rows.sort(key=lambda e: -e["n"])
    return {"total": sum(e["n"] for e in rows), "rows": rows}


def pending_favorite_price_drops() -> list[dict]:
    with _conn() as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            """SELECT * FROM seen WHERE favorite = 1 AND drop_notified = 0 AND sold = 0
               ORDER BY price_dropped_at DESC"""
        ).fetchall()
        return [dict(r) for r in rows]


def mark_price_drops_notified(global_ids: list[str]):
    with _conn() as conn:
        conn.executemany(
            "UPDATE seen SET drop_notified = 1 WHERE global_id = ?",
            [(g,) for g in global_ids],
        )
        conn.commit()


def norm_url(url) -> str:
    """A listing's link without tracking bits (query string, #anchor,
    trailing slash, http/www differences), so the same ad matches however
    it was linked."""
    u = (url or "").strip().lower()
    u = re.sub(r"[?#].*$", "", u)
    u = re.sub(r"^https?://(www\.|m\.)?", "", u)
    return u.rstrip("/")


def same_ad_key(url) -> str:
    """Show-time key for 'is this the same ad?'. An eBay ad found by two search
    terms is saved with two links that differ only after the ?, so eBay links
    key on the /itm/<number>; every other link keys on norm_url. Nothing stored
    changes."""
    m = re.search(r"ebay\.[a-z.]+/itm/(?:[^/?#]*/)?(\d{9,14})", (url or "").lower())
    return f"ebay:{m.group(1)}" if m else norm_url(url)


def _hidden_keys_for(global_id, url, dup_key_value) -> list[str]:
    keys = [f"gid:{global_id}"] if global_id else []
    if norm_url(url):
        keys.append(f"url:{norm_url(url)}")
    # Title + price only for Facebook/Craigslist, where a repost gets a new
    # link; on Reverb/eBay two dealers can list identical units that way.
    if dup_key_value and _is_crosspost_site(url):
        keys.append(f"dup:{dup_key_value}")
    return keys


def _is_crosspost_site(url) -> bool:
    from scrapers.enrich import source_family
    return source_family(url or "") in _CROSSPOST_FAMILIES


def _remember_hidden(conn, global_id, url, dup_key_value, title) -> None:
    now = datetime.now(timezone.utc).isoformat()
    conn.executemany("INSERT OR IGNORE INTO hidden_keys (key, title, created) VALUES (?, ?, ?)",
                     [(k, title, now) for k in _hidden_keys_for(global_id, url, dup_key_value)])


def is_hidden_ad(global_id, url, dup_key_value, conn=None) -> bool:
    """True if you dismissed this ad (or the same ad under another link or
    another site) with ✕."""
    keys = _hidden_keys_for(global_id, url, dup_key_value)
    if not keys:
        return False
    own = conn is None
    conn = conn or _conn()
    try:
        q = "SELECT 1 FROM hidden_keys WHERE key IN (%s) LIMIT 1" % ",".join("?" * len(keys))
        return conn.execute(q, keys).fetchone() is not None
    finally:
        if own:
            conn.close()


def set_hidden(global_id: str, hidden: bool):
    """✕ on an ad: hides it now and for good, including every other stored
    copy of it (same link, or same title + price) and any repost later."""
    with _conn() as conn:
        row = conn.execute("SELECT url, dup_key, title FROM seen WHERE global_id = ?", (global_id,)).fetchone()
        url, key, title = row if row else (None, None, None)
        keys = _hidden_keys_for(global_id, url, key)
        if hidden:
            _remember_hidden(conn, global_id, url, key, title)
        else:
            conn.executemany("DELETE FROM hidden_keys WHERE key = ?", [(k,) for k in keys])
        conn.execute("UPDATE seen SET hidden = ? WHERE global_id = ?", (1 if hidden else 0, global_id))
        # Other copies of the same ad.
        if norm_url(url):
            for (gid, other_url) in conn.execute("SELECT global_id, url FROM seen WHERE url LIKE ?",
                                                 (f"%{norm_url(url).split('/')[-1]}%",)).fetchall():
                if norm_url(other_url) == norm_url(url):
                    conn.execute("UPDATE seen SET hidden = ? WHERE global_id = ? AND (? = 0 OR COALESCE(favorite, 0) = 0)",
                                 (1 if hidden else 0, gid, 1 if hidden else 0))  # other copies: never hide a starred one (599)
        if key and _is_crosspost_site(url):
            for (gid, other_url) in conn.execute("SELECT global_id, url FROM seen WHERE dup_key = ?", (key,)).fetchall():
                if _is_crosspost_site(other_url):
                    conn.execute("UPDATE seen SET hidden = ? WHERE global_id = ? AND (? = 0 OR COALESCE(favorite, 0) = 0)",
                                 (1 if hidden else 0, gid, 1 if hidden else 0))
        conn.commit()


def count_hidden() -> int:
    with _conn() as conn:
        return conn.execute("SELECT COUNT(*) FROM seen WHERE hidden = 1").fetchone()[0]


def unhide_all() -> int:
    with _conn() as conn:
        n = conn.execute("SELECT COUNT(*) FROM seen WHERE hidden = 1").fetchone()[0]
        conn.execute("UPDATE seen SET hidden = 0 WHERE hidden = 1")
        conn.execute("DELETE FROM hidden_keys")
        conn.commit()
    return n


def all_priced_rows() -> list[dict]:
    """Title/price/description of every stored listing — input for the
    typical-price index."""
    with _conn() as conn:
        conn.row_factory = sqlite3.Row
        return [dict(r) for r in conn.execute(
            "SELECT title, price, description FROM seen WHERE price IS NOT NULL AND duplicate = 0"
        )]


def purge_old(days: int = 90):
    """Remove listings no site has shown for `days` days, to keep the DB
    small. (By last sighting, not first: deleting a long-running ad that's
    still up made it come back as "new" the next time it was scraped.)"""
    cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    with _conn() as conn:
        conn.execute("DELETE FROM seen WHERE COALESCE(last_seen, first_seen) < ? AND favorite = 0", (cutoff,))
        conn.commit()
    logger.info("Purged seen entries older than %d days", days)


def stats() -> dict:
    with _conn() as conn:
        total = conn.execute("SELECT COUNT(*) FROM seen").fetchone()[0]
        today = conn.execute(
            "SELECT COUNT(*) FROM seen WHERE first_seen >= ?",
            (datetime.now(timezone.utc).date().isoformat(),)
        ).fetchone()[0]
    return {"total_seen": total, "seen_today": today}


def recent_listings(limit: int = 100, source_name: str = None) -> list[dict]:
    """Most recently seen listings, newest first, for the dashboard.

    Excludes rows with no URL — those all predate the columns added for
    listing details (url/price/image/etc.), from back when this table only
    tracked dedup fingerprints, and have nothing real to link to or show."""
    query = ("SELECT * FROM seen WHERE url IS NOT NULL AND url != '' AND live_only = 0"
             " AND hidden = 0 AND duplicate = 0 AND sold = 0")
    params: tuple = ()
    if source_name:
        query += " AND source_name = ?"
        params = (source_name,)
    query += " ORDER BY first_seen DESC LIMIT ?"
    params = params + (limit,)
    with _conn() as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(query, params).fetchall()
        return [dict(r) for r in rows]


def search_listings(query_text: str, limit: int = 300, include_stale: bool = False,
                    stale_out: list = None) -> list[dict]:
    """Keyword search across title/description/tags, all sources at once,
    newest first.

    The SQL LIKE below is only a coarse prefilter (fast, uses the substring
    as-is) — the real match is keyword_match()'s whole-word check, applied
    in Python after. Without it, a query like "neve" would also match
    "never used" or "Never Installed", since "neve" is a plain substring of
    "never"; keyword_match requires it as a whole word (optionally plural),
    same as the scheduled run's keyword filter uses everywhere else.

    Same URL-not-null filter as recent_listings, for the same reason
    (legacy pre-migration rows with nothing to show).

    Ads the shared browse rule hides (sold, pending, or not seen live lately:
    scrapers/freshness.py) are left out unless include_stale; they are
    appended to stale_out when a list is given (to show "N older ads hidden")."""
    from scrapers.base import keyword_match

    # Coarse SQL prefilter, one clause per word (all must hit, any order) —
    # same rule as keyword_match for a single search phrase. Model-number
    # words ("c38", "km184") also compare with spaces/hyphens stripped from
    # the stored text, so "C-38B" and "KM 184" pass through to the real check.
    strip = lambda col: f"lower(replace(replace(coalesce({col},''),' ',''),'-',''))"
    clauses, params = [], []
    words = [w for w in query_text.split() if re.search(r'[a-z0-9]', w, re.I)] or [query_text]
    for word in words:
        like = f"%{word}%"
        clause = "title LIKE ? OR description LIKE ? OR tags LIKE ?"
        params += [like, like, like]
        compact = re.sub(r'[^a-z0-9]', '', word.lower())
        if re.search(r'[a-z]', compact) and re.search(r'\d', compact):
            clause += f" OR {strip('title')} LIKE ? OR {strip('description')} LIKE ?"
            params += [f"%{compact}%", f"%{compact}%"]
        clauses.append(f"({clause})")
    with _conn() as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            f"""SELECT * FROM seen
               WHERE url IS NOT NULL AND url != '' AND hidden = 0 AND duplicate = 0 AND sold = 0
                 AND {' AND '.join(clauses)}
               ORDER BY first_seen DESC""",
            params,
        ).fetchall()

    keywords = [query_text]
    matched = [
        dict(r) for r in rows
        if keyword_match(r["title"] or "", keywords)
        or keyword_match(r["description"] or "", keywords)
        or keyword_match(r["tags"] or "", keywords)
    ]
    if not include_stale:
        from scrapers import freshness
        now = datetime.now(timezone.utc)
        shown = []
        for r in matched:
            if freshness.why_unbrowsable(r, now):
                if stale_out is not None:
                    stale_out.append(r)
            else:
                shown.append(r)
        matched = shown
    return matched[:limit]


def favorite_listings(limit: int = 300) -> list[dict]:
    with _conn() as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            """SELECT * FROM seen
               WHERE url IS NOT NULL AND url != '' AND favorite = 1
               ORDER BY first_seen DESC LIMIT ?""",  # hidden stars stay visible (599)
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]


def set_favorite(global_id: str, favorite: bool):
    with _conn() as conn:
        if favorite:
            try:  # item 313: keep a copy of the ad as it looks now; never blocks starring
                from scrapers import star_snapshot
                conn.row_factory = sqlite3.Row
                _row = conn.execute("SELECT * FROM seen WHERE global_id = ?", (global_id,)).fetchone()
                conn.row_factory = None
                if _row is not None:
                    _d = dict(_row)
                    _d["starred_at"] = datetime.now(timezone.utc).isoformat()
                    star_snapshot.save_snapshot(conn, _d)
            except Exception:
                pass
            conn.execute(
                "UPDATE seen SET starred_at = ? WHERE global_id = ? "
                "AND (COALESCE(favorite, 0) = 0 OR starred_at IS NULL OR starred_at = '')",
                (datetime.now(timezone.utc).isoformat(), global_id),
            )
        conn.execute(
            "UPDATE seen SET favorite = ? WHERE global_id = ?",
            (1 if favorite else 0, global_id),
        )
        conn.commit()


def set_tags(global_id: str, tags: list[str]):
    """Stores tags as a comma-separated string; empty/blank entries dropped."""
    cleaned = ",".join(t.strip() for t in tags if t.strip())
    with _conn() as conn:
        conn.execute(
            "UPDATE seen SET tags = ? WHERE global_id = ?",
            (cleaned, global_id),
        )
        conn.commit()


def count_mismatched(keywords: list[str]) -> int:
    """How many stored listings don't match any of the given keywords —
    e.g. leftovers from a live search for a term that isn't in the
    standing keyword list. Used by the Settings page to show a count
    before you commit to deleting them."""
    from scrapers.base import keyword_match

    with _conn() as conn:
        rows = conn.execute("SELECT title FROM seen").fetchall()
    return sum(1 for (title,) in rows if not keyword_match(title or "", keywords))


def purge_mismatched(keywords: list[str]) -> int:
    """Deletes every stored listing that doesn't match any of the given
    keywords. Returns how many rows were deleted."""
    from scrapers.base import keyword_match

    with _conn() as conn:
        rows = conn.execute("SELECT global_id, title FROM seen").fetchall()
        to_delete = [gid for gid, title in rows if not keyword_match(title or "", keywords)]
        conn.executemany("DELETE FROM seen WHERE global_id = ?", [(gid,) for gid in to_delete])
        conn.commit()
    return len(to_delete)


def purge_all() -> int:
    """Deletes every stored listing, favorite, and tag. Does not touch
    config.yaml, the Facebook session, or anything outside this database.
    Returns how many rows were deleted."""
    with _conn() as conn:
        count = conn.execute("SELECT COUNT(*) FROM seen").fetchone()[0]
        conn.execute("DELETE FROM seen")
        conn.commit()
    return count


# Ads you tapped to open (counted per ad, at most once per 10 minutes so a
# double tap doesn't count twice). Used by the Second chance page.
#
# Home strips a tap can be tagged with (anything else is stored as "other").
HOME_STRIPS = frozenset({
    "new", "swap-meets", "local", "desk-shelf", "deals", "quiet-auctions", "maker-auctions",
    "quiet-makers", "clone-makers", "your-makers", "lot-hunter", "wanted-sniper", "fixer-uppers",
    "modded-mics", "preamp-lane", "big-ticket", "interface-stepup", "mastering-chain", "gem-lane",
    "monitor-strip", "parts-radar", "price-windows", "buy-sheet", "motivated-sellers", "mislabeled",
    "proposals", "other"})


def clean_strip(strip) -> str:
    s = (strip or "").strip().lower()[:40]
    if not s:
        return ""
    return s if s in HOME_STRIPS else "other"


def _ensure_ad_opens(conn) -> None:
    conn.execute("CREATE TABLE IF NOT EXISTS ad_opens (global_id TEXT PRIMARY KEY, opens INTEGER, last_open TEXT)")
    cols = [r[1] for r in conn.execute("PRAGMA table_info(ad_opens)")]
    if "strip" not in cols:
        conn.execute("ALTER TABLE ad_opens ADD COLUMN strip TEXT")


def record_open(global_id: str, strip: str = "") -> int:
    from datetime import datetime, timezone, timedelta
    if not global_id:
        return 0
    strip = clean_strip(strip)
    now = datetime.now(timezone.utc)
    with _conn() as conn:
        _ensure_ad_opens(conn)
        row = conn.execute("SELECT opens, last_open FROM ad_opens WHERE global_id = ?", (global_id,)).fetchone()
        if row and row[1]:
            try:
                if now - datetime.fromisoformat(row[1]) < timedelta(minutes=10):
                    return row[0]
            except ValueError:
                pass
        n = (row[0] if row else 0) + 1
        # Keeps the strip of the last tap; a tap outside Home leaves the earlier tag alone.
        keep = conn.execute("SELECT strip FROM ad_opens WHERE global_id = ?", (global_id,)).fetchone()
        conn.execute("INSERT OR REPLACE INTO ad_opens (global_id, opens, last_open, strip) VALUES (?, ?, ?, ?)",
                     (global_id, n, now.isoformat(), strip or (keep[0] if keep else None) or None))
        conn.commit()
    return n


def second_chance_rows(min_opens: int = 2, limit: int = 300) -> list[dict]:
    """Stored listings opened min_opens+ times, never starred, not hidden or sold."""
    with _conn() as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS ad_opens (global_id TEXT PRIMARY KEY, opens INTEGER, last_open TEXT)")
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            """SELECT s.*, o.opens AS opens FROM seen s JOIN ad_opens o ON o.global_id = s.global_id
               WHERE o.opens >= ? AND s.favorite = 0 AND s.hidden = 0 AND s.duplicate = 0 AND s.sold = 0
                 AND s.url IS NOT NULL AND s.url != ''
               ORDER BY COALESCE(s.price_dropped_at, '') DESC, o.last_open DESC LIMIT ?""",
            (min_opens, limit)).fetchall()
        rows = [dict(r) for r in rows]
    return [r for r in rows if not is_hidden_ad(r["global_id"], r.get("url"), r.get("dup_key"))]
