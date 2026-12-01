from scrapers.monitor_strip import is_monitor_title, pick

assert is_monitor_title("Yamaha NS-10M studio monitors")
assert is_monitor_title("Genelec 8030A pair")
assert is_monitor_title("Auratone 5C Super Sound Cube")
assert is_monitor_title("HEDD Type 05 monitors")
assert is_monitor_title("ATC SCM20 studio monitor")
assert not is_monitor_title("Genelec 8030 stand")
assert not is_monitor_title("Yamaha NS-10M woofer only for parts")
assert not is_monitor_title("WTB Genelec monitors")
assert not is_monitor_title("Speaker cable for studio monitors")
assert not is_monitor_title("Neumann TLM 103 microphone")
assert not is_monitor_title(None)
assert not is_monitor_title("Omron NS10-TV00-V1 Interractive Display 24V DC 25W")
assert not is_monitor_title("Presonus Central Station Remote for Studio Monitor Speaker Controller")
assert not is_monitor_title("ADAM Audio A7 Powered Studio Monitors (Pair)")  # only the named brands

VAL = {"Gen": 500, "Over": 3000, "Meh": 600, "Atc": 800}


def value_of(t):
    for k, v in VAL.items():
        if k in t:
            return v
    return None


rows = [
    {"url": "fresh", "title": "Gen Genelec studio monitor", "price": "$300"},          # 40% under: shown
    {"url": "pair", "title": "Gen Genelec studio monitors matched pair", "price": "$600"},  # 600 vs 2x500 = 40% under: shown
    {"url": "pairbad", "title": "Gen Genelec studio monitors pair", "price": "$900"},  # 900 vs 2x500: only 10% under
    {"url": "over", "title": "Over Genelec monitor", "price": "$2100"},                 # over budget
    {"url": "meh", "title": "Meh Genelec monitor", "price": "$500"},                    # only 17% under
    {"url": "stand", "title": "Gen Genelec monitor stand", "price": "$50"},             # accessory
    {"url": "none", "title": "Unknown Genelec monitor", "price": "$100"},               # no used value
    {"url": "thin", "title": "Atc SCM20 studio monitor", "price": "$300"},              # value not trusted
]
got = pick(rows, value_of, lambda t: "Atc" not in t)
urls = [r["url"] for r in got]
assert urls == ["fresh", "pair"] or urls == ["pair", "fresh"], got
assert all(r["lane"]["pct"] == 40 for r in got), got
assert len(got) <= 8

# Old ads: the strip itself never reads age; Home drops them with freshness.py + the age check.
# Prove the Home wiring keeps that rule (source check, no database needed).
src = open("dashboard.py").read() if __import__("os").path.exists("dashboard.py") else ""
if src:
    assert "monitor_strip" in src and "FEED_RECENT_DAYS" in src.split("monitor_strip as _MS")[1][:400]
    assert '"monitor_strip"' in src
print("ok")
