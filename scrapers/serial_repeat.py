"""Repeat-serial check. Flags an ad whose serial number (written in the ad, or
read from its photo) also appears in a DIFFERENT seller's ad of the same kind
of gear in stored data. A re-listed, cross-posted or scam / stolen-gear signal.
Stored data only: no network, no AI. Never raises."""
import re
import time

_TTL = 300          # seconds a lookup is remembered
_MAX_SERIALS = 40   # serials looked up per page
_MAX_ROWS = 400     # stored ads scanned per lookup
_cache: dict = {}   # serial -> (timestamp, [candidate dicts])

_STOP = {
    "the", "and", "for", "with", "pair", "used", "new", "mint", "vintage", "rare", "great",
    "microphone", "mic", "audio", "pro", "studio", "condition", "excellent", "serial", "number",
    "preamp", "compressor", "case", "rack", "channel", "stereo", "free", "shipping", "ship",
    "tested", "working", "sale", "only", "original", "box", "set", "kit", "unit", "black",
    "silver", "white", "interface", "monitor", "monitors", "speaker", "speakers", "guitar",
}


def _seller_key(name):
    """Seller name with case, spaces and punctuation ignored ("Top Track" = "toptrack")."""
    return re.sub(r"[^a-z0-9]", "", (name or "").lower())


def _words(title):
    return {w for w in re.findall(r"[a-z0-9]+", (title or "").lower())
            if len(w) >= 3 and w not in _STOP and not w.isdigit()}


def _serials_in(text):
    from scrapers.serial_check import _SERIAL
    out = set()
    for m in _SERIAL.finditer(text or ""):
        s = m.group(1)
        if len(s) < 4:
            continue
        if len(s) == 4 and 1900 <= int(s) <= 2099:
            continue  # looks like a year
        out.add(s)
    return out


def _candidates(conn, serials):
    """Stored ads whose text mentions any of the serials. Cached per serial."""
    now = time.time()
    need = [s for s in serials if s not in _cache or now - _cache[s][0] > _TTL]
    if need:
        found = {s: [] for s in need}
        clause = " OR ".join("description LIKE ? OR title LIKE ?" for _ in need)
        args = []
        for s in need:
            args += [f"%{s}%", f"%{s}%"]
        rows = conn.execute(
            f"SELECT url, title, description, seller, source_name FROM seen WHERE {clause} LIMIT {_MAX_ROWS}",
            args).fetchall()
        for url, title, desc, seller, src in rows:
            text = f"{title or ''} {desc or ''}"
            for s in _serials_in(text):
                if s in found:
                    found[s].append({"url": url, "title": title, "seller": _seller_key(seller),
                                     "src": src})
        for s in need:
            _cache[s] = (now, found[s])
    return {s: _cache[s][1] for s in serials}


def notes(rows):
    """{url: short warning text}. Never raises."""
    try:
        by_url = {}
        for r in rows:
            if not r.get("url"):
                continue
            ser = _serials_in(f"{r.get('title') or ''} {r.get('description') or ''}")
            by_url[r["url"]] = (r, ser)
        if not by_url:
            return {}
        from scrapers.store import _conn
        with _conn() as conn:
            try:
                urls = list(by_url)
                for i in range(0, len(urls), 500):
                    chunk = urls[i:i + 500]
                    for u, s in conn.execute(
                            f"SELECT url, serial FROM serial_reads WHERE url IN ({','.join('?' * len(chunk))}) AND serial != ''",
                            chunk):
                        if u in by_url and len(s or "") >= 4 and not (len(s) == 4 and 1900 <= int(s) <= 2099):
                            by_url[u][1].add(s)
            except Exception:
                pass  # photo reads are optional
            wanted = []
            for _, ser in by_url.values():
                for s in sorted(ser):
                    if s not in wanted:
                        wanted.append(s)
            wanted = wanted[:_MAX_SERIALS]
            if not wanted:
                return {}
            cand = _candidates(conn, wanted)
        out = {}
        for url, (r, ser) in by_url.items():
            mine = _words(r.get("title"))
            seller = _seller_key(r.get("seller"))
            if not seller:
                continue  # no seller name (Facebook): can't tell a cross-post from a different seller
            for s in sorted(ser):
                for c in cand.get(s, []):
                    if c["url"] == url:
                        continue
                    if not c["seller"] or seller == c["seller"]:
                        continue  # same seller re-posting their own ad, or the other ad names no seller
                    if not (mine & _words(c["title"])):
                        continue  # different kind of gear: coincidence
                    out[url] = f"Same serial {s} is in another seller's ad"
                    break
                if url in out:
                    break
        return out
    except Exception:
        return {}
