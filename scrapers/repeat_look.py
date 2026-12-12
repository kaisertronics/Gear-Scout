"""Saved page: gentle note on starred ads the owner has opened 3+ times.

Read-only. Sends nothing, writes nothing (apart from making sure the table exists).
"""
MIN_OPENS = 3


def notes_for(listings) -> dict:
    try:
        from scrapers import store
        ids = [l.get("global_id") for l in (listings or []) if l.get("global_id")]
        if not ids:
            return {}
        out = {}
        with store._conn() as conn:
            conn.execute("CREATE TABLE IF NOT EXISTS ad_opens (global_id TEXT PRIMARY KEY, opens INTEGER, last_open TEXT)")
            for i in range(0, len(ids), 500):
                chunk = ids[i:i + 500]
                q = "SELECT global_id, opens FROM ad_opens WHERE global_id IN (%s)" % ",".join("?" * len(chunk))
                for gid, opens in conn.execute(q, chunk).fetchall():
                    if opens and opens >= MIN_OPENS:
                        out[gid] = "you keep coming back (opened %d times) - make an offer?" % opens
        return out
    except Exception:
        return {}
