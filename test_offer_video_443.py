import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers.deal_checks import offer

LINE = "Could you send a short video of it working, plus the serial number?"


def ad(desc=""):
    return {"title": "Neve 1073 preamp", "description": desc, "source": "craigslist"}


def test_big_no_mentions():
    o = offer(ad("Great unit, selling my studio."), 1500, None)
    assert LINE in o["msg"] and o.get("ask_video") is True
    assert o["msg"].endswith(" Thanks!")


def test_big_with_serial():
    o = offer(ad("Serial number 1234 on the back"), 1500, None)
    assert LINE not in o["msg"] and "ask_video" not in o


def test_small():
    o = offer(ad("Great unit"), 800, None)
    assert LINE not in o["msg"] and "ask_video" not in o


def test_tested_working():
    o = offer(ad("tested working, no issues"), 1500, None)
    assert LINE not in o["msg"] and "ask_video" not in o


if __name__ == "__main__":
    test_big_no_mentions()
    test_big_with_serial()
    test_small()
    test_tested_working()
    print("ok")
