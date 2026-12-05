import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scrapers import nightly_backup as nb


def _make_db(path):
    c = sqlite3.connect(path)
    c.execute("create table t (a)")
    c.execute("insert into t values (1)")
    c.commit()
    c.close()


def test_copy_made_and_info_written(tmp_path):
    db = str(tmp_path / "seen_listings.db")
    _make_db(db)
    dest = str(tmp_path / "backups")
    out = nb.run_backup(db, dest, keep=14)
    assert out and os.path.exists(out)
    assert sqlite3.connect(out).execute("select a from t").fetchone() == (1,)
    info = nb.last_backup_info(dest)
    assert info["file"] == os.path.basename(out)
    assert info["size_bytes"] > 0
    assert not [n for n in os.listdir(dest) if n.endswith(".tmp")]
    # second run the same day is a no-op
    assert nb.run_backup(db, dest, keep=14) == out


def test_retention_keeps_newest_and_ignores_other_files(tmp_path):
    db = str(tmp_path / "seen_listings.db")
    _make_db(db)
    dest = tmp_path / "backups"
    dest.mkdir()
    for d in range(1, 21):
        (dest / ("seen_listings-2020-01-%02d.db" % d)).write_bytes(b"x")
    (dest / "notes.txt").write_text("keep me")
    (dest / "seen_listings-old.db").write_bytes(b"x")
    nb.run_backup(db, str(dest), keep=14)
    dated = sorted(n for n in os.listdir(dest) if nb._NAME_RE.match(n))
    assert len(dated) == 14
    assert "seen_listings-2020-01-01.db" not in dated
    assert dated[-1] > "seen_listings-2021"  # today's copy kept
    assert (dest / "notes.txt").exists()
    assert (dest / "seen_listings-old.db").exists()


def test_never_raises_and_info_missing(tmp_path):
    assert nb.run_backup(str(tmp_path / "nope" / "x.db"), str(tmp_path / "b")) is None
    assert nb.last_backup_info(str(tmp_path / "nothing")) is None


if __name__ == "__main__":
    import pathlib
    import tempfile
    for fn in (test_copy_made_and_info_written, test_retention_keeps_newest_and_ignores_other_files, test_never_raises_and_info_missing):
        with tempfile.TemporaryDirectory() as d:
            fn(pathlib.Path(d))
    print("ok")
