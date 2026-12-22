"""I01-PROG-003-H1 のチェック内容。"""

import dataclasses
import os
import subprocess
import sys
from datetime import date, time
from pathlib import Path

from helpers import load

TARGET = Path(os.environ["UITHO_TARGET"])


def make(m, **kw):
    base = {"name": "佐藤", "day": date(2027, 1, 15), "start": time(18, 30), "party": 4}
    base.update(kw)
    return m.Reservation(**base)


def test_1_データクラスで予約を作れる():
    m = load("models")
    assert dataclasses.is_dataclass(m.Reservation), "Reservation は @dataclass を付けたクラスにしよう"
    r = make(m)
    assert (r.name, r.day, r.start, r.party) == ("佐藤", date(2027, 1, 15), time(18, 30), 4), "name, day, start, party の順の欄にしよう"
    try:
        r.party = 10
    except dataclasses.FrozenInstanceError:
        pass
    else:
        raise AssertionError("作ったあとに party を変更できてしまいます。@dataclass(frozen=True) にしよう")


def test_2_正しくない値はエラーになる():
    m = load("models")
    for kw, why in [({"party": 0}, "人数0人"), ({"party": 9}, "人数9人"), ({"name": "  "}, "名前が空白だけ")]:
        try:
            make(m, **kw)
        except ValueError:
            continue
        raise AssertionError(f"{why}の予約が作れてしまいます。__post_init__ で ValueError を起こそう")
    make(m, party=8)
    make(m, party=1)


def test_3_終わる時刻とフォームからの変換():
    m = load("models")
    assert make(m).end() == time(20, 0), "18:30 開始の予約は、90分後の 20:00 に終わるはずです"
    assert make(m, start=time(23, 0)).end(30) == time(23, 30), "end(30) は 30分後を返すはずです"
    r = m.from_dict({"name": "鈴木", "day": "2027-01-16", "start": "12:00", "party": "2"})
    assert r == make(m, name="鈴木", day=date(2027, 1, 16), start=time(12, 0), party=2), \
        f"from_dict の結果が正しくありません：{r!r}。日付・時刻・人数を、文字列から変換しているか確かめよう"


def test_4_時間の重なりを判定する():
    m = load("models")
    a = make(m, start=time(18, 0))
    assert m.overlaps(a, make(m, start=time(19, 0))), "18:00 と 19:00 の予約（どちらも90分）は重なるはずです"
    assert not m.overlaps(a, make(m, start=time(19, 30))), "18:00〜19:30 と 19:30〜 は重ならないはずです（終わる時刻ちょうどに始まる）"
    assert m.overlaps(make(m, start=time(19, 0)), a), "順番を入れかえても、重なるはずです"
    assert not m.overlaps(a, make(m, day=date(2027, 1, 16), start=time(18, 0))), "日が違えば重ならないはずです"


def test_5_mypyの型チェックに合格する():
    result = subprocess.run([sys.executable, "-m", "mypy", "--strict", "--cache-dir=/dev/null", "models.py"],
                            capture_output=True, text=True, cwd=TARGET, timeout=120)
    assert result.returncode == 0, "mypy --strict で型の誤りが見つかりました：\n" + result.stdout[-600:]
