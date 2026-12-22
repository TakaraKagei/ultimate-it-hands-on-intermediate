"""I01-AIDEV-001-H2 のチェック内容。Claude と作った booking.py が、仕様どおりに動くか。"""

from helpers import load


def r(start, minutes=90, people=2):
    return {"start": start, "minutes": minutes, "people": people}


def test_1_人数と時間():
    m = load("booking")
    assert m.check_booking([], r("18:00", people=4)) == []
    assert m.check_booking([], r("11:00", people=8)) == [] and m.check_booking([], r("11:00", people=9)) == ["人数"]
    assert m.check_booking([], r("11:00", people=0)) == ["人数"]
    assert m.check_booking([], r("10:00")) == [] and m.check_booking([], r("09:30")) == ["時間"]
    assert m.check_booking([], r("11:45")) == ["時間"]
    assert m.check_booking([], r("18:30", 90)) == [] and m.check_booking([], r("19:00", 90)) == ["時間"]


def test_2_重なりと席():
    m = load("booking")
    ex = [r("18:00", 90, 18)]
    assert m.check_booking(ex, r("19:00", 60, 4)) == ["満席"]
    assert m.check_booking(ex, r("19:30", 30, 4)) == [], "終わった時間に始まる予約は、重ならない"
    assert m.check_booking(ex, r("16:30", 90, 4)) == [], "始まった時間に終わる予約も、重ならない"
    assert m.check_booking(ex, r("17:00", 120, 2)) == [], "ちょうど席の数になるのはよい"
    assert m.check_booking(ex, r("17:00", 120, 3), seats=20) == ["満席"]
    assert m.check_booking(ex, r("17:00", 120, 3), seats=21) == []


def test_3_理由を全部返す():
    m = load("booking")
    assert m.check_booking([r("10:00", 120, 20)], r("10:15", 90, 9)) == ["人数", "時間", "満席"]
    assert m.check_booking([], r("10:15", 90, 9)) == ["人数", "時間"]
