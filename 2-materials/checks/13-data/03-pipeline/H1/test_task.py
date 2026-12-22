"""I01-DATA-003-H1 のチェック内容（inbox を一時フォルダに写して確かめる）。"""

import shutil
import tempfile
from pathlib import Path

from helpers import TARGET, load

DAY26 = "date,store,qty,amount\n2027-03-26,三条,80,42210\n2027-03-26,北山,69,34720\n2027-03-26,駅前,71,36230\n"


def workdir():
    tmp = Path(tempfile.mkdtemp())
    shutil.copytree(TARGET / "inbox", tmp / "inbox")
    return tmp


def test_1_1日分を集計する():
    m = load("pipeline")
    text = (TARGET / "inbox" / "2027-03-26.csv").read_text(encoding="utf-8")
    assert m.summarize("2027-03-26", text) == DAY26, "店ごとの合計を、店の名前の順に、決めた形で書こう"
    for bad, hint in [(text, "ほかの日の行"), ("date,store,item,qty,amount\n", "行がない")]:
        try:
            m.summarize("2027-03-25" if bad == text else "2027-03-26", bad)
        except ValueError:
            continue
        raise AssertionError(f"{hint}ファイルは、ValueError にしよう")


def test_2_書きかけを残さない():
    m = load("pipeline")
    tmp = Path(tempfile.mkdtemp())
    path = tmp / "daily" / "x.csv"
    m.write_atomic(path, "first\n")
    assert path.read_text(encoding="utf-8") == "first\n", "フォルダがなければ作って、書こう"
    try:
        m.write_atomic(path, object())  # 書く途中で失敗させる
    except Exception:
        pass
    assert path.read_text(encoding="utf-8") == "first\n", "書く途中で失敗したら、前のファイルはそのまま残そう"
    assert [p.name for p in path.parent.iterdir()] == ["x.csv"], "失敗したときに、一時ファイルを残さないようにしよう"


def test_3_何度動かしても同じ():
    m = load("pipeline")
    tmp = workdir()
    days = ["2027-03-24", "2027-03-25", "2027-03-26", "2027-03-27", "2027-03-28"]
    first = m.backfill("2027-03-24", "2027-03-28", tmp / "inbox", tmp / "out")
    assert first == dict(zip(days, ["done", "done", "done", "waiting", "waiting"])), f"送り終わった印（.done）がない日は waiting：{first}"
    before = {p.name: p.read_text(encoding="utf-8") for p in (tmp / "out" / "daily").iterdir()}
    second = m.backfill("2027-03-24", "2027-03-28", tmp / "inbox", tmp / "out")
    assert second == dict(zip(days, ["skipped", "skipped", "skipped", "waiting", "waiting"]))
    after = {p.name: p.read_text(encoding="utf-8") for p in (tmp / "out" / "daily").iterdir()}
    assert before == after and sorted(after) == ["2027-03-24.csv", "2027-03-25.csv", "2027-03-26.csv"]
    assert after["2027-03-26.csv"] == DAY26
    (tmp / "inbox" / "2027-03-27.done").write_text("")
    assert m.run_day("2027-03-27", tmp / "inbox", tmp / "out") == "done", "印が届いたら、次に動かしたときに集計しよう"


def test_4_待ってやり直す():
    m = load("pipeline")
    waits, calls = [], []

    def flaky():
        calls.append(1)
        if len(calls) < 3:
            raise m.TransientError("つながらない")
        return "ok"

    assert m.with_retry(flaky, attempts=3, wait=1.0, sleep=waits.append) == "ok"
    assert waits == [1.0, 2.0], f"待つ時間を、1秒・2秒…と2倍にしよう：{waits}"
    waits.clear()
    try:
        m.with_retry(lambda: (_ for _ in ()).throw(m.TransientError("x")), attempts=4, wait=0.5, sleep=waits.append)
    except m.TransientError:
        pass
    else:
        raise AssertionError("最後まで失敗したら、TransientError をそのまま投げよう")
    assert waits == [0.5, 1.0, 2.0]
    count = []

    def broken():
        count.append(1)
        raise ValueError("データがおかしい")

    try:
        m.with_retry(broken, sleep=waits.append)
    except ValueError:
        pass
    assert len(count) == 1, "待っても直らない失敗（ValueError など）は、やり直さない"


def test_5_読み込みの失敗と作り直し():
    m = load("pipeline")
    tmp = workdir()
    tries = []

    def flaky_read(path):
        tries.append(path)
        if len(tries) < 2:
            raise m.TransientError("つながらない")
        return Path(path).read_text(encoding="utf-8")

    status = m.run_day("2027-03-26", tmp / "inbox", tmp / "out", read=flaky_read)
    assert status == "done" and len(tries) == 2, "読み込みの一時的な失敗は、with_retry でやり直そう"
    target = tmp / "out" / "daily" / "2027-03-26.csv"
    target.write_text("こわれた\n", encoding="utf-8")
    assert m.run_day("2027-03-26", tmp / "inbox", tmp / "out") == "skipped"
    assert m.run_day("2027-03-26", tmp / "inbox", tmp / "out", force=True) == "done"
    assert target.read_text(encoding="utf-8") == DAY26, "force=True なら、書いてあっても作り直そう"
