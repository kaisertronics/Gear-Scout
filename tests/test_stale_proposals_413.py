import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scrapers import stale_proposals


def _log(entries):
    f = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False)
    json.dump(entries, f)
    f.close()
    return f.name


def test_flags_built_idea_and_leaves_proposals_alone():
    path = _log([{"date": "2026-12-01", "title": "Hourly", "items": ["Added a stale proposal sweeper to the health page."]}])
    props = [
        {"id": "a1", "title": "Stale proposal sweeper", "why": "x", "status": "proposed", "at": "2026-11-30T10:00:00+00:00"},
        {"id": "a2", "title": "Gigantic vintage synthesizer tracker", "why": "y", "status": "proposed", "at": "2026-11-30"},
        {"id": "a3", "title": "Stale proposal sweeper", "why": "z", "status": "built", "at": "2026-11-30"},
        {"id": "a4", "title": "Stale proposal sweeper", "why": "old", "status": "proposed", "at": "2026-12-02"},
    ]
    before = json.dumps(props)
    res = stale_proposals.report(path, props)
    assert [r["id"] for r in res] == ["a1"]
    assert json.dumps(props) == before
    os.unlink(path)


def test_never_raises():
    assert stale_proposals.report("/nonexistent/file.json", []) == []


if __name__ == "__main__":
    test_flags_built_idea_and_leaves_proposals_alone()
    test_never_raises()
    print("ok")
