"""Star-time ad snapshot (item 313). When an ad is starred, keep a copy of what it
looked like (title, price, link, source, description, first photo) so the owner can
still see it after the ad is gone. Stored data only: no network, nothing sent,
nothing deleted. Every public function swallows its own errors."""
import logging
import sqlite3
import threading
from datetime import datetime, timezone

from scrapers.price_num import parse_price

_SCHEMA = """
CREATE TABLE IF NOT EXISTS star_snapshots (
    url TEXT PRIMARY KEY,
    global_id TEXT,
    title TEXT,
    price TEXT,
    source TEXT,
    description TEXT,
    image_url TEXT,
    starred_at TEXT
)
"""
_backfilled = set()  # database files already backfilled in this process


def _open(conn_or_store=None):
    """Returns (connection, should_close)."""
    if isinstance(conn_or_store, sqlite3.Connection):
        return conn_or_store, False
    if conn_or_store is not None and hasattr(conn_or_store, "_conn"):
        return conn_or_store._conn(), True
    from scrapers import store
    return store._conn(), True


def _ensure(conn):
    conn.execute(_SCHEMA)
    # Clean number beside the price text (sorting, ranges, price-band learning).
    cols = {r[1] for r in conn.execute("PRAGMA table_info(star_snapshots)")}
    if "price_num" not in cols:
        try:
            conn.execute("ALTER TABLE star_snapshots ADD COLUMN price_num REAL")
        except sqlite3.OperationalError:
            pass  # another process added it first


def _first_photo(v):
    v = (v or "")
    if not isinstance(v, str):
        v = str(v)
    return v.split("|")[0].split("\n")[0].strip() or None


def _get(row, *keys):
    for k in keys:
        try:
            v = row[k]
        except (KeyError, IndexError, TypeError):
            continue
        if v not in (None, ""):
            return v
    return None


def save_snapshot(conn_or_store, listing_row) -> bool:
    """Saves one copy per listing url (INSERT OR IGNORE). Never raises."""
    conn, close = None, False
    try:
        url = _get(listing_row, "url")
        if not url:
            return False
        conn, close = _open(conn_or_store)
        _ensure(conn)
        cur = conn.execute(
            "INSERT OR IGNORE INTO star_snapshots "
            "(url, global_id, title, price, source, description, image_url, starred_at, price_num) "
            "VALUES (?,?,?,?,?,?,?,?,?)",
            (str(url), _get(listing_row, "global_id"), _get(listing_row, "title"),
             None if _get(listing_row, "price") is None else str(_get(listing_row, "price")),
             _get(listing_row, "source_name", "source"), _get(listing_row, "description"),
             _first_photo(_get(listing_row, "image_url")),
             _get(listing_row, "starred_at") or datetime.now(timezone.utc).isoformat(),
             parse_price(_get(listing_row, "price"))))
        conn.commit()
        return cur.rowcount > 0
    except Exception:
        logging.getLogger(__name__).exception("star snapshot save")
        return False
    finally:
        if close and conn is not None:
            try:
                conn.close()
            except Exception:
                pass


def _db_path(conn):
    path = ""
    for r in conn.execute("PRAGMA database_list"):
        if r[1] == "main":
            path = r[2] or ":memory:%d" % id(conn)
    return path


def _is_backfilled(conn):
    try:
        return _db_path(conn) in _backfilled
    except Exception:
        return True  # can't tell: don't spawn work


def _backfill(conn):
    """One time per database: snapshot already-starred ads still in the listings table."""
    try:
        path = _db_path(conn)
        if path in _backfilled:
            return
        _ensure(conn)
        conn.execute(
            "INSERT OR IGNORE INTO star_snapshots "
            "(url, global_id, title, price, source, description, image_url, starred_at) "
            "SELECT url, global_id, title, price, source_name, description, "
            "CASE WHEN image_url IS NULL THEN NULL ELSE trim(substr(image_url || '|', 1, instr(image_url || '|', '|') - 1)) END, "
            "COALESCE(starred_at, first_seen) "
            "FROM seen WHERE favorite = 1 AND url IS NOT NULL AND url != ''")
        # fill the clean number for older snapshots (one pass per process)
        for url, price in conn.execute(
                "SELECT url, price FROM star_snapshots WHERE price_num IS NULL AND price IS NOT NULL").fetchall():
            n = parse_price(price)
            if n is not None:
                conn.execute("UPDATE star_snapshots SET price_num = ? WHERE url = ?", (n, url))
        conn.commit()
        _backfilled.add(path)
    except Exception:
        logging.getLogger(__name__).exception("star snapshot backfill")


_bg_lock = threading.Lock()
_bg_running = False


def _backfill_async(conn_or_store=None):
    """First-use backfill off the page thread (own connection). Pages meanwhile just
    look up what is already saved; the next open sees the backfilled copies."""
    global _bg_running
    with _bg_lock:
        if _bg_running:
            return
        _bg_running = True

    def run():
        global _bg_running
        try:
            backfill_blocking(conn_or_store)
        finally:
            with _bg_lock:
                _bg_running = False
    threading.Thread(target=run, name="star-snapshot-backfill", daemon=True).start()


def backfill_blocking(conn_or_store=None):
    """The backfill, waiting for it. Only for background threads / the start-up warmer."""
    conn = None
    try:
        if conn_or_store is not None and hasattr(conn_or_store, "_conn"):
            conn = conn_or_store._conn()
        else:
            from scrapers import store
            conn = store._conn()
        _backfill(conn)
    except Exception:
        logging.getLogger(__name__).exception("star snapshot backfill (blocking)")
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass


def _fetch(where, arg, conn_or_store):
    conn, close = None, False
    try:
        conn, close = _open(conn_or_store)
        if close:  # the page path: never wait for the one-time backfill
            if not _is_backfilled(conn):
                _backfill_async(conn_or_store)
                _ensure(conn)  # cheap; lets the lookup below run before the backfill is done
        else:      # caller handed us its own connection: keep it simple and synchronous
            _backfill(conn)
        conn.row_factory = sqlite3.Row
        row = conn.execute("SELECT * FROM star_snapshots WHERE %s = ?" % where, (arg,)).fetchone()
        return dict(row) if row else None
    except Exception:
        logging.getLogger(__name__).exception("star snapshot get")
        return None
    finally:
        if close and conn is not None:
            try:
                conn.close()
            except Exception:
                pass


def get_snapshot(url, conn_or_store=None):
    """The saved copy for a listing url, or None."""
    if not url:
        return None
    return _fetch("url", url, conn_or_store)


def get_snapshot_listing(global_id, conn_or_store=None):
    """The saved copy shaped like a listings row (for the verdict page), or None."""
    if not global_id:
        return None
    s = _fetch("global_id", global_id, conn_or_store)
    if not s:
        return None
    return {"global_id": s["global_id"], "title": s["title"], "price": s["price"],
            "url": s["url"], "source_name": s["source"], "description": s["description"],
            "price_num": s.get("price_num"), "image_url": s["image_url"], "starred_at": s["starred_at"], "favorite": 1}
