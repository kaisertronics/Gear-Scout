from datetime import datetime, timezone

import pytest

from scrapers import assistant as A, gemini_pause as G


class R:
    ok = False
    text = ""

    def __init__(self, code):
        self.status_code = code


def run(codes, monkeypatch, tmp_path):
    monkeypatch.setattr(G, "CALLS_FILE", str(tmp_path / "calls.json"))
    monkeypatch.setattr(A, "_pick_models", lambda key: [f"models/m{i}" for i in range(len(codes))])
    A._busy.clear()
    it = iter(codes)
    monkeypatch.setattr(A.requests, "post", lambda *a, **k: R(next(it)))
    with pytest.raises(RuntimeError) as e:
        A._generate("k", "p")
    return str(e.value)


def test_quota_wins_even_if_the_last_model_says_404(monkeypatch, tmp_path):
    assert "free-tier limit" in run([429, 429, 404], monkeypatch, tmp_path)
    assert G._failure["quota"] is True


def test_overload_only(monkeypatch, tmp_path):
    assert "overloaded" in run([503, 503], monkeypatch, tmp_path)
    assert G._failure["quota"] is False


def test_pause_lengths():
    now = datetime(2026, 11, 7, 5, 47, tzinfo=timezone.utc)  # 9:47pm Pacific
    G.note_failure(False)
    assert (G._pause_until(now) - now).total_seconds() == 900
    G.note_failure(True)
    assert G._pause_until(now).astimezone(timezone.utc).hour == 8  # 12:05am Pacific
