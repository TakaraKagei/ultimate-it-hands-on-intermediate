"""I01-DB-003-H1 のチェック内容。"""

import os
import sqlite3
import tempfile
import threading
from pathlib import Path

from helpers import load

TARGET = Path(os.environ["UITHO_TARGET"])
SLOT = "2027-02-14 18:30"


def new_db(seats):
    path = Path(tempfile.mkdtemp()) / "test.db"
    con = sqlite3.connect(path)
    con.executescript((TARGET / "schema.sql").read_text(encoding="utf-8"))
    con.execute("INSERT INTO seats VALUES (?, ?)", (SLOT, seats))
    con.commit()
    con.close()
    return path


def state(path):
    con = sqlite3.connect(path)
    left = con.execute("SELECT left_count FROM seats WHERE slot = ?", (SLOT,)).fetchone()[0]
    names = [r[0] for r in con.execute("SELECT name FROM reservations ORDER BY id")]
    con.close()
    return left, names


def rush(func, args_list):
    results = []
    lock = threading.Lock()
    start = threading.Barrier(len(args_list))

    def run(args):
        start.wait()
        try:
            r = func(*args)
        except Exception as e:  # noqa: BLE001
            r = e
        with lock:
            results.append(r)

    threads = [threading.Thread(target=run, args=(a,)) for a in args_list]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return results


def test_1_予約できて満席なら断る():
    m = load("booking_db")
    path = new_db(2)
    assert m.reserve(path, SLOT, "佐藤") is True, "席があるときは True を返すはずです"
    assert m.reserve(path, SLOT, "鈴木") is True
    assert m.reserve(path, SLOT, "田中") is False, "満席のときは False を返すはずです"
    assert state(path) == (0, ["佐藤", "鈴木"]), f"残りの席と予約の表が正しくありません：{state(path)}"


def test_2_途中で失敗したら席の数も元に戻る():
    m = load("booking_db")
    path = new_db(3)
    try:
        result = m.reserve(path, SLOT, "")  # 名前が空 → reservations の CHECK で失敗する
    except sqlite3.Error:
        result = False
    assert result is False, "名前が空の予約は、記録できないので True を返してはいけません"
    assert state(path) == (3, []), \
        f"予約の記録に失敗したのに、席の数が減っています：{state(path)}。席を減らすことと記録することを、1つのトランザクションにしよう"


def test_3_30人が同時に予約しても5席を超えない():
    m = load("booking_db")
    path = new_db(5)
    results = rush(m.reserve, [(path, SLOT, f"お客さま{i}") for i in range(30)])
    errors = [r for r in results if isinstance(r, Exception)]
    assert not errors, f"同時に予約したとき、エラーになりました：{errors[0]!r}"
    left, names = state(path)
    assert results.count(True) == 5 and len(names) == 5 and left == 0, (
        f"5席に30人が同時に予約したら、5人だけ予約できるはずです。"
        f"True を返した人：{results.count(True)}人、予約の行：{len(names)}行、残りの席：{left}。"
        "残りの席を読んでから書くのではなく、1つのUPDATEで「残りがあれば減らす」にしよう"
    )


def test_4_取り消すと席が戻る():
    m = load("booking_db")
    path = new_db(1)
    m.reserve(path, SLOT, "佐藤")
    assert m.cancel(path, 1) is True, "ある予約の取り消しは True を返すはずです"
    assert state(path) == (1, []), f"取り消したら、席が1つ戻り、予約が消えるはずです：{state(path)}"
    assert m.cancel(path, 1) is False, "もうない予約の取り消しは False を返すはずです"
    assert m.cancel(path, 99) is False, "ない番号の取り消しは False を返すはずです"
    assert state(path) == (1, []), "ない予約を取り消そうとして、席の数が変わってしまいました"


def test_5_同時に取り消しても席は1つだけ戻る():
    m = load("booking_db")
    path = new_db(1)
    m.reserve(path, SLOT, "佐藤")
    results = rush(m.cancel, [(path, 1) for _ in range(10)])
    errors = [r for r in results if isinstance(r, Exception)]
    assert not errors, f"同時に取り消したとき、エラーになりました：{errors[0]!r}"
    assert results.count(True) == 1 and state(path) == (1, []), (
        f"同じ予約を10回同時に取り消しても、取り消せるのは1回、戻る席は1つのはずです。"
        f"True：{results.count(True)}回、残りの席：{state(path)[0]}"
    )
