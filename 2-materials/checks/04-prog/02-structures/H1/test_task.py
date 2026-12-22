"""I01-PROG-002-H1 のチェック内容。"""

import time

from helpers import load

RESERVATIONS = [
    {"name": "佐藤", "day": "01-15", "time": "18:00"},
    {"name": "鈴木", "day": "01-15", "time": "18:00"},
    {"name": "佐藤", "day": "01-15", "time": "18:00"},
    {"name": "佐藤", "day": "01-16", "time": "18:00"},
    {"name": "鈴木", "day": "01-15", "time": "18:00"},
    {"name": "佐藤", "day": "01-15", "time": "18:00"},
]


def test_1_重複した予約を見つける():
    got = load("booking").find_duplicates(RESERVATIONS)
    expected = [("佐藤", "01-15", "18:00"), ("鈴木", "01-15", "18:00"), ("佐藤", "01-15", "18:00")]
    assert got == expected, f"重複は {expected} のはずですが、{got!r} でした。日付が違う予約は別の予約です"
    assert load("booking").find_duplicates([]) == [], "予約がないときは [] のはずです"


def test_2_空いている枠を順番どおりに返す():
    m = load("booking")
    got = m.free_slots(["11:00", "12:00", "13:00", "14:00"], ["13:00", "11:00"])
    assert got == ["12:00", "14:00"], f"空いている枠は ['12:00', '14:00'] のはずですが、{got!r} でした"


def test_3_予約が多くても速い():
    m = load("booking")
    slots = [f"slot{i}" for i in range(40000)]
    booked = [f"slot{i}" for i in range(0, 40000, 2)]
    start = time.perf_counter()
    got = m.free_slots(slots, booked)
    elapsed = time.perf_counter() - start
    assert len(got) == 20000, "空いている枠の数が合いません"
    assert elapsed < 1.0, f"4万枠で {elapsed:.1f} 秒かかりました。booked を集合（set）にしてから調べよう"


def test_4_座れる最初のテーブルを探す():
    m = load("booking")
    tables = [(1, 2), (2, 4), (3, 6), (4, 4)]
    assert m.first_fit(tables, 3) == 2, f"3人なら テーブル2 のはずですが、{m.first_fit(tables, 3)!r} でした"
    assert m.first_fit(tables, 2) == 1, "2人なら テーブル1 のはずです"
    assert m.first_fit(tables, 7) is None, "7人が座れるテーブルはないので None のはずです"
