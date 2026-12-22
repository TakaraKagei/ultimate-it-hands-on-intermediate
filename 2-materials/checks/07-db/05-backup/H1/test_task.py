"""I01-DB-005-H1 のチェック内容。"""

import sqlite3
import tempfile
from datetime import datetime
from pathlib import Path

from helpers import load

NOW = datetime(2027, 2, 14, 3, 0)


def workdir():
    return Path(tempfile.mkdtemp())


def live_db(folder, n=50):
    """接続したまま書き込んだ（WALモードの）データベースと、その接続を返す。"""
    path = folder / "cafe.db"
    con = sqlite3.connect(path)
    con.execute("PRAGMA journal_mode = WAL")
    con.execute("CREATE TABLE reservations (id INTEGER PRIMARY KEY, name TEXT)")
    con.executemany("INSERT INTO reservations (name) VALUES (?)", [(f"客{i}",) for i in range(n)])
    con.commit()
    return path, con


def count(path):
    con = sqlite3.connect(path)
    try:
        return con.execute("SELECT COUNT(*) FROM reservations").fetchone()[0]
    finally:
        con.close()


def test_1_バックアップの名前():
    m = load("backup")
    assert m.backup_name(NOW) == "cafe-20270214-0300.db", f"backup_name の結果が違います：{m.backup_name(NOW)}"
    assert m.backup_name(datetime(2027, 12, 1, 23, 5)) == "cafe-20271201-2305.db", "月・日・時・分は2けたにそろえよう"


def test_2_動いているデータベースのバックアップ():
    m = load("backup")
    d = workdir()
    db, app = live_db(d)  # アプリが接続したまま
    out = m.make_backup(db, d / "backups", NOW)
    app.close()
    assert Path(out) == d / "backups" / "cafe-20270214-0300.db", f"バックアップの場所が違います：{out}"
    try:
        n = count(out)
    except sqlite3.Error as e:
        raise AssertionError(f"バックアップが読めません（{e}）。ファイルのコピーではなく、sqlite3 の backup を使おう") from None
    assert n == 50, f"バックアップの予約が {n} 件です（50件のはず）"


def test_3_壊れたバックアップを見分ける():
    m = load("backup")
    d = workdir()
    db, app = live_db(d)
    good = m.make_backup(db, d / "backups", NOW)
    app.close()
    assert m.verify(good) is True, "正しいバックアップは True のはずです"
    broken = d / "broken.db"
    broken.write_bytes(Path(good).read_bytes()[:3000])
    assert m.verify(broken) is False, "途中で切れたファイルは False のはずです"
    text = d / "memo.db"
    text.write_text("これはデータベースではありません", encoding="utf-8")
    assert m.verify(text) is False, "データベースでないファイルは False のはずです"
    missing = d / "nothing.db"
    assert m.verify(missing) is False, "ないファイルは False のはずです"
    assert not missing.exists(), "verify で、ないファイルを作ってしまいました（sqlite3.connect は、ないファイルを作る）"


def test_4_古いバックアップを消す():
    m = load("backup")
    d = workdir()
    names = [f"cafe-202702{day:02d}-0300.db" for day in range(1, 11)]
    for n in names:
        (d / n).write_bytes(b"x")
    (d / "memo.txt").write_text("消さないで", encoding="utf-8")
    (d / "cafe-old.db").write_bytes(b"x")
    deleted = m.rotate(d, keep=7)
    assert sorted(Path(p).name for p in deleted) == names[:3], f"消したファイルが違います：{sorted(Path(p).name for p in deleted)}"
    left = sorted(p.name for p in d.iterdir())
    assert left == sorted(names[3:] + ["memo.txt", "cafe-old.db"]), f"残ったファイルが違います：{left}"


def test_5_戻せるが壊れていたら戻さない():
    m = load("backup")
    d = workdir()
    db, app = live_db(d, n=30)
    good = m.make_backup(db, d / "backups", NOW)
    app.execute("DELETE FROM reservations")  # まちがえて全部消した
    app.commit()
    app.close()
    m.restore(good, db)
    assert count(db) == 30, f"戻したあと、予約は30件のはずですが、{count(db)} 件でした"
    broken = d / "broken.db"
    broken.write_text("こわれたファイル", encoding="utf-8")
    try:
        m.restore(broken, db)
    except ValueError:
        pass
    else:
        raise AssertionError("壊れたバックアップから戻そうとしたら、ValueError にしよう")
    assert count(db) == 30, "壊れたバックアップから戻そうとして、今のデータベースが変わってしまいました"
