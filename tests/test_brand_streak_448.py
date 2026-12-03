import sys
sys.path.insert(0, "/tmp/gs")
sys.path.insert(0, ".")
from scrapers.brand_streak import is_streak_brand
from scrapers.enrich import canonical_brand


def run():
    bad = []
    title = "Neumann U87 Ai microphone"
    b = canonical_brand(title)
    if not b:
        return [("no brand found", title)]
    if not is_streak_brand(title, {b: 3}):
        bad.append(("expected streak at 3", title))
    if not is_streak_brand(title, {b: 7}):
        bad.append(("expected streak at 7", title))
    if is_streak_brand(title, {b: 2}):
        bad.append(("2 is not a streak", title))
    if is_streak_brand(title, {}):
        bad.append(("empty counts", title))
    if is_streak_brand(title, {"other": 9}):
        bad.append(("other brand", title))
    if is_streak_brand(None, {b: 5}) or is_streak_brand("", {b: 5}):
        bad.append(("empty title", ""))
    if is_streak_brand(title, "garbage"):
        bad.append(("bad counts must be false", title))
    return bad


if __name__ == "__main__":
    b = run()
    print("FAIL" if b else "OK", b)
    sys.exit(1 if b else 0)
