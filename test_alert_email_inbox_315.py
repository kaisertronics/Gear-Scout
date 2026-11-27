"""Tests for scrapers/alert_email_inbox.py using a fake mailbox (no network).
Run: python3 test_alert_email_inbox_315.py"""
import imaplib
import os
import sys
from email.message import EmailMessage

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers import alert_email_inbox as inbox  # noqa: E402
from scrapers import alert_email_parser  # noqa: E402

CFG = {"alert_email_inbox": {"enabled": True, "host": "imap.test", "user": "me@test",
                             "password_env": "GS_TEST_PW", "folder": "INBOX"}}
os.environ["GS_TEST_PW"] = "secret-not-printed"


def _sample():
    m = EmailMessage()
    m["Subject"] = "New listing: Neve 1073"
    m["From"] = "alerts@reverb.com"
    m.set_content("x")
    m.add_alternative('<html><body><p><a href="https://reverb.com/item/123-neve-1073">'
                      'Neve 1073 Preamp</a></p><p>$1,200</p></body></html>', subtype="html")
    return m.as_bytes()


class FakeIMAP:
    calls = []
    fail = False

    def __init__(self, host, port=993):
        FakeIMAP.calls.append(("connect", host))
        if FakeIMAP.fail:
            raise OSError("boom")

    def login(self, user, pw):
        FakeIMAP.calls.append(("login",))
        return "OK", []

    def select(self, folder, readonly=False):
        FakeIMAP.calls.append(("select", folder, readonly))
        return "OK", [b"1"]

    def search(self, charset, crit):
        FakeIMAP.calls.append(("search", crit))
        return "OK", [b"1"]

    def fetch(self, mid, parts):
        FakeIMAP.calls.append(("fetch", parts))
        return "OK", [(b"1 (BODY[] {10}", _sample()), b")"]

    def logout(self):
        FakeIMAP.calls.append(("logout",))
        return "BYE", []


def _reset(fail=False):
    FakeIMAP.calls, FakeIMAP.fail = [], fail
    imaplib.IMAP4_SSL = FakeIMAP


def main():
    # Skip the shared filters' database lookups: pass parsed items straight through.
    alert_email_parser.filter_listings = lambda items: list(items)

    _reset()
    assert inbox.fetch_alert_listings({}) == []
    assert inbox.fetch_alert_listings({"alert_email_inbox": {"enabled": False, "host": "h"}}) == []
    assert inbox.fetch_alert_listings({"alert_email_inbox": {"enabled": True}}) == []  # unconfigured
    assert FakeIMAP.calls == [], "disabled/unconfigured must not touch the network"

    got = inbox.fetch_alert_listings(CFG)
    assert len(got) == 1, got
    assert got[0].title == "Neve 1073 Preamp" and got[0].price == "$1,200", got
    assert got[0].url == "https://reverb.com/item/123-neve-1073"

    fetches = [c for c in FakeIMAP.calls if c[0] == "fetch"]
    assert fetches and all("BODY.PEEK" in c[1] for c in fetches), "must peek, not mark read"
    assert ("select", "INBOX", True) in FakeIMAP.calls, "folder must be opened read-only"
    assert ("logout",) in FakeIMAP.calls

    del os.environ["GS_TEST_PW"]  # password variable missing
    _reset()
    assert inbox.fetch_alert_listings(CFG) == [] and FakeIMAP.calls == []
    os.environ["GS_TEST_PW"] = "secret-not-printed"

    _reset(fail=True)  # connection error
    assert inbox.fetch_alert_listings(CFG) == []

    print("alert_email_inbox_315: all tests passed")


if __name__ == "__main__":
    main()
