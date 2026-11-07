"""Daily stale count for the accuracy step: of the ads Home last showed
(/data/shown_home.txt, written after the freshness filter, Local strip included), how many now fail the
shared freshness rule, and why. Other shown_* lists (the Telex List page, the old
Feed) list every match on purpose, so they aren't counted.
  docker exec gear-scout-dashboard python -m scrapers.freshness_check"""
import collections

from scrapers import freshness


def main() -> None:
    urls = []
    for path in ("/data/shown_home.txt",):  # Local's own file also lists ads it filters out
        try:
            urls += [u for u in open(path).read().split("\n") if u.startswith("http")]
        except OSError:
            pass
    urls = list(dict.fromkeys(urls))
    bad = freshness.stale_urls(urls)
    why = collections.Counter(bad.values())
    print(f"Stale ads on Home: {len(bad)} of {len(urls)}" + (f" ({', '.join(f'{n} {w}' for w, n in why.most_common())})" if bad else ""))


if __name__ == "__main__":
    main()
