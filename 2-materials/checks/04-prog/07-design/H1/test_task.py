"""I01-PROG-007-H1 のチェック内容。

中の分け方は自由。決まっている使い方（PointCard の earn・use・balance）と、要件だけを確かめる。
"""

import os
from datetime import date
from pathlib import Path

from helpers import load, run_learner_tests

TARGET = Path(os.environ["UITHO_TARGET"])
CORRECT = (Path(__file__).resolve().parent / "points_correct.py").read_text(encoding="utf-8")
DAY = date(2027, 3, 10)


def card(birth_month=6):
    return load("points").PointCard(birth_month=birth_month)


def raises(f, why):
    try:
        f()
    except ValueError:
        return
    raise AssertionError(f"{why}は ValueError を起こすはずです")


def test_1_設計メモがある():
    text = (TARGET / "DESIGN.md").read_text(encoding="utf-8")
    assert len(text.strip()) >= 50, "DESIGN.md に、どう分けたか・なぜそうしたかを書こう"


def test_2_ポイントがたまる():
    for amount, expected in [(99, 0), (100, 1), (1050, 10)]:
        got = card().earn(amount, DAY)
        assert got == expected, f"{amount}円の会計では {expected} ポイントのはずですが、{got!r} でした"
    assert card(birth_month=3).earn(1050, DAY) == 20, "誕生月（3月生まれの人の3月）は2倍の20ポイントのはずです"


def test_3_ポイントを使える():
    c = card()
    c.earn(5000, DAY)
    assert c.use(30, 500, DAY) == 470, "50ポイントのうち30を500円の会計に使うと、支払いは470円のはずです"
    assert c.balance(DAY) == 20, "使ったあとの残高は20ポイントのはずです"
    raises(lambda: c.use(21, 500, DAY), "残高より多く使うとき")
    raises(lambda: c.use(20, 10, DAY), "会計の金額より多く使うとき")
    raises(lambda: card().earn(-100, DAY), "マイナスの金額")


def test_4_期限が切れると消える():
    c = card()
    c.earn(1000, date(2027, 1, 1))
    assert c.balance(date(2028, 1, 1)) == 10, "最後にためた日から365日後は、まだ使えるはずです"
    assert c.balance(date(2028, 1, 2)) == 0, "366日後には、残高が0になるはずです"


def require_tests_pass_on_correct():
    result = run_learner_tests(TARGET / "test_points.py", "points", CORRECT)
    assert result.returncode == 0, "正しい points.py（模範解答）で、あなたのテストが不合格になります。テストは PointCard の使い方（earn・use・balance）だけを使って書こう：\n" + result.stdout[-600:]


def must_catch(broken, why):
    require_tests_pass_on_correct()
    assert broken != CORRECT, "（制作者向け）壊し方が当てはまりません"
    assert run_learner_tests(TARGET / "test_points.py", "points", broken).returncode != 0, f"{why}points.py でも、あなたのテストが合格してしまいます"


def test_5_正しいpointsでテストが合格する():
    require_tests_pass_on_correct()


def test_6_誕生月の間違いを見つけられる():
    must_catch(CORRECT.replace("return base * BIRTHDAY_RATE if birthday_month else base", "return base"), "誕生月を2倍にしない")


def test_7_期限の境目の間違いを見つけられる():
    must_catch(CORRECT.replace("(today - last_used).days > EXPIRE_DAYS", "(today - last_used).days >= EXPIRE_DAYS"), "365日ちょうどで消してしまう")


def test_8_会計より多く使える間違いを見つけられる():
    must_catch(CORRECT.replace("        if points > bill:\n            raise ValueError(\"会計の金額より多くは使えません\")\n", ""), "会計の金額より多く使えてしまう")
