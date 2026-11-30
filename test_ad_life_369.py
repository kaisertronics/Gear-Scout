"""Test for typical ad life per starred model (item 369). Run from the project folder."""
import sys
from datetime import datetime, timezone, timedelta

sys.path.insert(0, ".")
from scrapers import ad_life as al
from scrapers.enrich import model_key

base = datetime(2026, 11, 1, tzinfo=timezone.utc)


def row(title, days):
    return (title, base.isoformat(), (base + timedelta(days=days)).isoformat())


rows = [row("Avalon 737SP preamp", d) for d in (2, 4, 6, 8, 10)]          # median 6
rows += [row("Neve 1073 preamp", d) for d in (1, 2, 3, 4)]                # only 4 samples
rows += [row("Avalon 737SP old", 400), row("Avalon 737SP weird", -3)]     # ignored
stats = al.compute(rows)
fails = []


def check(name, cond):
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails.append(name)


k = model_key("Avalon 737SP")
print("key:", k, "stats:", stats)
check("5 samples gives a median of 6 days", k in stats and stats[k] == (6, 5))
check("4 samples gives nothing", model_key("Neve 1073 preamp") not in stats)
check("text", al.text_for(6, 5) == "Ads of this model last about 6 days (5 sold ads)")
check("one day wording", al.text_for(1.2, 7).startswith("Ads of this model last about 1 day ("))
out = al.build([{"term": "Avalon 737SP"}, {"term": "Neve 1073"}, {"term": "banana"}], stats)
check("only the model with enough samples shown", list(out) == ["Avalon 737SP"])
check("nothing learned: empty", al.build([{"term": "Avalon 737SP"}], {"x:y": (3, 5)}) == {})

if fails:
    print("FAILED:", fails)
    sys.exit(1)
print("ALL PASSED")
