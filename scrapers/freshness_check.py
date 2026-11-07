"""Daily stale count for the accuracy step: of the ads the pages last showed (the
/data/shown_*.txt lists), how many now fail the shared freshness rule, and why.
  docker exec gear-scout-dashboard python -m scrapers.freshness_check"""
import collections
import glob

from scrapers import freshness


def main() -> None:
    urls = []
    for path in sorted(glob.glob("/data/shown_*.txt")):
        try:
            urls += [u for u in open(path).read().split("\n") if u.startswith("http")]
        except OSError:
            pass
    urls = list(dict.fromkeys(urls))
    bad = freshness.stale_urls(urls)
    why = collections.Counter(bad.values())
    print(f"Stale ads shown: {len(bad)} of {len(urls)}" + (f" ({', '.join(f'{n} {w}' for w, n in why.most_common())})" if bad else ""))


if __name__ == "__main__":
    main()
