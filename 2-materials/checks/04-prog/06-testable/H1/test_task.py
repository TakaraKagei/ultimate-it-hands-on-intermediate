"""I01-PROG-006-H1 のチェック内容。

1. 学習者の hours.py が、決まった日時で正しく判定できるか
2. 学習者の test_hours.py が、正しい hours.py では合格し、わざと壊した hours.py では不合格になるか
"""

import os
from datetime import datetime
from pathlib import Path

from helpers import load, run_learner_tests

TARGET = Path(os.environ["UITHO_TARGET"])
CORRECT = (Path(__file__).resolve().parent / "hours_correct.py").read_text(encoding="utf-8")
MON, TUE, WED = 18, 19, 20


def test_1_営業中かを判定できる():
    m = load("hours")
    cases = [((MON, 8, 0), True), ((MON, 19, 59), True), ((MON, 20, 0), False), ((MON, 7, 59), False), ((TUE, 12, 0), False)]
    for (d, h, mi), expected in cases:
        got = m.is_open(datetime(2027, 1, d, h, mi))
        assert got is expected, f"is_open(1月{d}日 {h}:{mi:02d}) は {expected} のはずですが、{got!r} でした"


def test_2_次の開店日時を求められる():
    m = load("hours")
    cases = [((MON, 12, 0), (MON, 12, 0)), ((MON, 6, 0), (MON, 8, 0)), ((MON, 21, 0), (WED, 8, 0)), ((TUE, 7, 0), (WED, 8, 0))]
    for (d, h, mi), (ed, eh, emi) in cases:
        got = m.next_open(datetime(2027, 1, d, h, mi))
        expected = datetime(2027, 1, ed, eh, emi)
        assert got == expected, f"next_open(1月{d}日 {h}:{mi:02d}) は {expected} のはずですが、{got!r} でした"


def test_3_時計を外から渡せる():
    m = load("hours")
    assert m.status_message(lambda: datetime(2027, 1, MON, 10, 0)) == "営業中です（20:00まで）", \
        "status_message(clock) は、clock() が返す日時で判定するはずです"
    got = m.status_message(lambda: datetime(2027, 1, MON, 21, 0))
    assert got == "準備中です（次の開店：1月20日 08:00）", f"月曜21時の案内は「準備中です（次の開店：1月20日 08:00）」のはずですが、「{got}」でした"


def require_tests_pass_on_correct():
    result = run_learner_tests(TARGET / "test_hours.py", "hours", CORRECT)
    assert result.returncode == 0, "正しい hours.py で、あなたのテストが不合格になります：\n" + result.stdout[-600:]


def must_catch(broken_source, why):
    require_tests_pass_on_correct()
    assert broken_source != CORRECT, "（制作者向け）壊し方が当てはまりません"
    result = run_learner_tests(TARGET / "test_hours.py", "hours", broken_source)
    assert result.returncode != 0, f"{why}hours.py でも、あなたのテストが合格してしまいます"


def test_4_正しいhoursでテストが合格する():
    require_tests_pass_on_correct()


def test_5_閉店時刻の間違いを見つけられる():
    must_catch(CORRECT.replace("OPEN <= now.time() < CLOSE", "OPEN <= now.time() <= CLOSE"), "20:00ちょうどを営業中にしてしまう")


def test_6_定休日の間違いを見つけられる():
    must_catch(CORRECT.replace("now.weekday() not in CLOSED_WEEKDAYS and ", ""), "定休日も営業中にしてしまう")


def test_7_次の開店日の間違いを見つけられる():
    must_catch(CORRECT.replace("    while day.weekday() in CLOSED_WEEKDAYS:\n        day += timedelta(days=1)\n", ""), "定休日を飛ばさずに次の開店日を決める")


def test_8_時計を使わない間違いを見つけられる():
    must_catch(CORRECT.replace("now = clock()", "now = datetime.now()"), "渡された時計を使わない")
