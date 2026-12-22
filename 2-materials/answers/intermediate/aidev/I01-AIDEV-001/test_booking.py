"""spec.md の受付ルールを、テストで書く。"""

from booking import check_booking


def r(start, minutes=90, people=2):
    return {"start": start, "minutes": minutes, "people": people}


def test_受け付けられる予約():
    assert check_booking([], r("18:00", people=4)) == []


def test_人数の境目():
    assert check_booking([], r("12:00", people=1)) == []
    assert check_booking([], r("12:00", people=8)) == []
    assert check_booking([], r("12:00", people=0)) == ["人数"]
    assert check_booking([], r("12:00", people=9)) == ["人数"]


def test_30分刻み():
    assert check_booking([], r("12:30")) == []
    assert check_booking([], r("12:15")) == ["時間"]


def test_開店と閉店の境目():
    assert check_booking([], r("10:00")) == []
    assert check_booking([], r("09:30")) == ["時間"]
    assert check_booking([], r("18:30", minutes=90)) == []
    assert check_booking([], r("19:00", minutes=90)) == ["時間"]


def test_重なりの境目():
    existing = [r("18:00", minutes=90, people=18)]
    assert check_booking(existing, r("19:00", minutes=60, people=4)) == ["満席"]
    assert check_booking(existing, r("19:30", minutes=30, people=4)) == []
    assert check_booking(existing, r("16:30", minutes=90, people=4)) == []


def test_席の数の境目():
    existing = [r("18:00", people=8), r("18:30", people=8)]
    assert check_booking(existing, r("18:00", people=4)) == []
    assert check_booking(existing, r("18:00", people=5)) == ["満席"]
    assert check_booking(existing, r("18:00", people=4), seats=19) == ["満席"]


def test_理由を全部_順に返す():
    existing = [r("10:00", minutes=120, people=20)]
    assert check_booking(existing, r("10:15", people=9)) == ["人数", "時間", "満席"]
