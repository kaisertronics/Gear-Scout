"""Tests for scrapers/neighbour_compare.py (run inside the container or project root)."""
from scrapers.neighbour_compare import annotate, compare_lines

fails = []


def check(name, cond):
    if not cond:
        fails.append(name)
    print(("ok   " if cond else "FAIL ") + name)


def ad(title, price):
    return {"title": title, "price": price}


a = ad("Neumann U87 Ai microphone", "$2,500")
b = ad("Neumann U87ai mic", "$2,000")
c = ad("Neumann U87 Ai", "$300")      # under 60%: ignored
d = ad("Shure SM7B", "$250")
e = ad("Neumann U87 Ai", None)         # no price: ignored
lines = compare_lines([a, b, c, d, e])
check("dearer gets line", lines[0] == "1 other at $2,000")
check("cheapest gets none", lines[1] == "")
check("tiny price ignored as neighbour", "300" not in lines[0])
check("lone model none", lines[3] == "")
check("no price none", lines[4] == "")

items = [a, b]
out = annotate(items)
check("same order and length", len(out) == 2 and out[0]["title"] == a["title"] and out[1]["title"] == b["title"])
check("annotated", out[0]["neighbour_line"] == "1 other at $2,000" and out[1]["neighbour_line"] == "")
check("originals untouched (shared cache)", "neighbour_line" not in a and "neighbour_line" not in b)
check("junk safe", compare_lines([None, "x", {}]) == ["", "", ""])
print("FAILED: " + ", ".join(fails) if fails else "ALL PASSED")
raise SystemExit(1 if fails else 0)
