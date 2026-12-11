import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_tmp = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False)
_tmp.write(json.dumps([
    {"id": "a", "at": "2026-01-05T10:00:00", "url": "http://x/a", "title": "=HYPERLINK(evil)", "source": "Reverb", "paid": 500},
    {"id": "b", "at": "2026-03-01T10:00:00", "url": "http://x/b", "title": "Neve 1073", "source": "eBay", "paid": 1200,
     "seller": "bob", "ship_in": 40},
]))
_tmp.close()
os.environ["FLIPS_PATH"] = _tmp.name

from scrapers import flips, ledger  # noqa: E402


def test_rows_newest_first_and_blanks():
    rs = ledger.rows(flips.load())
    assert [r["title"] for r in rs] == ["Neve 1073", "=HYPERLINK(evil)"]
    assert rs[0]["seller"] == "bob" and rs[0]["ship"] == 40
    assert rs[1]["seller"] == "—" and rs[1]["ship"] == "—"


def test_total():
    assert ledger.total(ledger.rows(flips.load())) == 1700
    assert ledger.total([]) == 0


def test_csv_escaping():
    out = ledger.to_csv(ledger.rows(flips.load()))
    assert "'=HYPERLINK(evil)" in out
    assert ",=HYPERLINK" not in out and "\r\n=" not in out
    assert "Total,,,,1700.00" in out


def test_pages():
    import dashboard
    c = dashboard.app.test_client()
    with c.session_transaction() as s:
        s["authenticated"] = True
    h = {"X-GearScout-Test": "1"}
    assert c.get("/ledger", headers=h).status_code == 200
    assert c.get("/ledger.csv", headers=h).status_code == 200


if __name__ == "__main__":
    test_rows_newest_first_and_blanks()
    test_total()
    test_csv_escaping()
    print("ok")
