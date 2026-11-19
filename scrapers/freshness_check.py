"""Daily stale count for the accuracy step: of the ads Home last showed
(/data/shown_home.txt, written after the freshness filter, Local strip included), how many now fail the
shared freshness rule, and why. Other shown_* lists (the Telex List page, the old
Feed) list every match on purpose, so they aren't counted.
  docker exec gear-scout-dashboard python -m scrapers.freshness_check"""
import collections

from scrapers import freshness


def _check():
    urls = []
    for path in ("/data/shown_home.txt",):  # Local's own file also lists ads it filters out
        try:
            urls += [u for u in open(path).read().split("\n") if u.startswith("http")]
        except OSError:
            pass
    urls = list(dict.fromkeys(urls))
    return urls, freshness.stale_urls(urls)


def report() -> dict:
    """Stored data only: {"total": ads on Home, "rows": [{"url","title","reason"}]}."""
    urls, bad = _check()
    titles = {}
    if bad:
        try:
            from scrapers.store import _conn
            keys = list(bad)
            with _conn() as conn:
                for i in range(0, len(keys), 400):
                    chunk = keys[i:i + 400]
                    for u, t in conn.execute(f"SELECT url, title FROM seen WHERE url IN ({','.join('?' * len(chunk))})", chunk):
                        if t and u not in titles:
                            titles[u] = t
        except Exception:
            pass
    return {"total": len(urls), "rows": [{"url": u, "title": titles.get(u) or u, "reason": w} for u, w in bad.items()]}


def main() -> None:
    urls, bad = _check()
    why = collections.Counter(bad.values())
    print(f"Stale ads on Home: {len(bad)} of {len(urls)}" + (f" ({', '.join(f'{n} {w}' for w, n in why.most_common())})" if bad else ""))


if __name__ == "__main__":
    main()
