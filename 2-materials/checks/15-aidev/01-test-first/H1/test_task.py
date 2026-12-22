"""I01-AIDEV-001-H1 のチェック内容。学習者のテストが、正しい実装で合格し、間違った実装で不合格になるか。"""

from pathlib import Path

from helpers import TARGET, run_learner_tests

CORRECT = (Path(__file__).resolve().parent / "booking_correct.py").read_text(encoding="utf-8")
TESTS = TARGET / "test_booking.py"


def mutant(old, new):
    assert old in CORRECT
    return CORRECT.replace(old, new)


def catches(source):
    return run_learner_tests(TESTS, "booking", source).returncode != 0


def test_1_テストを書いた():
    assert TESTS.exists(), "15-aidev/01-test-first/test_booking.py に、テストを書こう"
    text = TESTS.read_text(encoding="utf-8")
    assert text.count("def test_") >= 3, "テストの関数（def test_…）を、確かめたいことごとに分けて書こう"


def test_2_正しい実装で合格する():
    result = run_learner_tests(TESTS, "booking", CORRECT)
    assert result.returncode == 0, "仕様どおりの booking.py で、テストが不合格になります。テストの期待値を spec.md と見比べよう：\n" + result.stdout[-600:]


def test_3_人数の境目を確かめている():
    assert catches(mutant("1 <= new[\"people\"] <= MAX_PEOPLE", "1 <= new[\"people\"] <= MAX_PEOPLE + 1")), "9人を受け付けてしまう実装を、見つけられません（8人と9人の境目）"
    assert catches(mutant("1 <= new[\"people\"]", "0 <= new[\"people\"]")), "0人を受け付けてしまう実装を、見つけられません"


def test_4_時間のルールを確かめている():
    assert catches(mutant("start % 30 or ", "")), "18:15 のような、30分刻みでない始まりを受け付ける実装を、見つけられません"
    assert catches(mutant("start < OPEN", "start <= OPEN")), "ちょうど10:00の始まりを断ってしまう実装を、見つけられません"
    assert catches(mutant("end > CLOSE", "start > CLOSE")), "20:00より後に終わる予約を受け付ける実装を、見つけられません"


def test_5_重なりと席の境目を確かめている():
    assert catches(mutant("a_start < b_start + b[\"minutes\"] and b_start < a_start + a[\"minutes\"]",
                          "a_start <= b_start + b[\"minutes\"] and b_start <= a_start + a[\"minutes\"]")), \
        "前の予約が終わった時間に始まる予約を「重なる」と数える実装を、見つけられません"
    assert catches(mutant("used + new[\"people\"] > seats", "used + new[\"people\"] >= seats")), "ちょうど満席になる予約を断ってしまう実装を、見つけられません"
    assert catches(mutant("return reasons", "return reasons[:1]")), "理由を1つしか返さない実装を、見つけられません（当てはまる理由は全部、順に返す）"
