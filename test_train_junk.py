"""Model-train / hobby junk is dropped even when a brand-only Telex term ('ssl') matches; real gear stays."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "scrapers"))
from odd_gear import drop_odd_gear, is_hobby_junk  # noqa: E402


def kept(title, **extra):
    return bool(drop_odd_gear([dict(title=title, **extra)], wanted=lambda l: True))


assert not kept("SSL&S B&O 2-8-2 Partial Kit (10/23/26)", wanted=["ssl"])
assert not kept("HO Scale Locomotive Athearn")
assert not kept("N scale rolling stock lot")
assert not kept("Vintage model train set caboose")
assert not kept("Diecast 1:18 car")
assert not kept("Traxxas RC car 1/10")
assert not kept("Lionel railroad transformer")
assert kept("SSL&S B&O 2-8-2 Partial Kit", favorite=True)
for t in ("SSL XLogic G Series Channel Strip", "Neve 1073 Rail Kit", "API 500 series rack kit",
          "Neve 1073 DPA 10/23/26 listing", "Bang & Olufsen B&O Beolab speakers",
          "SSL Alpha Channel 2-8 rack", "Universal Audio 610 tube preamp", "Neumann U87"):
    assert kept(t), t
assert not is_hobby_junk({"title": None})
print("ok")
