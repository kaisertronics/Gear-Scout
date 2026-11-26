"""
Open-rate line for the Health page: of the last N phone pushes, how many were
opened, split into deal pushes, star nudges and digests. Read-only, cheap
query, never raises (returns [] on any problem).
"""
import logging

logger = logging.getLogger(__name__)

KINDS = ("Deal", "Star nudge", "Digest")


def kind_of(push_type, title) -> str:
    """Deal / Star nudge / Digest, or '' for system pushes that are not counted."""
    t = (title or "").lower()
    if (push_type or "") == "Star nudge":
        return "Star nudge"
    if "digest" in t:
        return "Digest"
    if (push_type or "") == "System":
        return ""
    return "Deal"


def open_rates(limit: int = 50, conn=None) -> list:
    """[{kind, sent, opened, percent}] over the last `limit` pushes (only kinds that have any)."""
    own = False
    try:
        if conn is None:
            from scrapers.push_log import _conn, _ensure
            conn = _conn()
            own = True
            _ensure(conn)
        rows = conn.execute(
            "SELECT type, title, opened_at FROM push_log ORDER BY id DESC LIMIT ?",
            (int(limit),)).fetchall()
        counts = {}
        for ptype, title, opened in rows:
            k = kind_of(ptype, title)
            if not k:
                continue
            sent, op = counts.get(k, (0, 0))
            counts[k] = (sent + 1, op + (1 if opened else 0))
        out = []
        for k in KINDS:
            if k in counts:
                sent, op = counts[k]
                out.append({"kind": k, "sent": sent, "opened": op,
                            "percent": int(round(100.0 * op / sent)) if sent else 0})
        return out
    except Exception as e:
        logger.debug("push open rate failed: %s", e)
        return []
    finally:
        if own:
            try:
                conn.close()
            except Exception:
                pass
