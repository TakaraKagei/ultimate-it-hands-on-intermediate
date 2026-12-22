"""hours.py のテスト。

実行（06-testable フォルダで）:
    python -m pytest test_hours.py
"""

from datetime import datetime

import pytest

from hours import is_open, next_open, status_message


@pytest.mark.parametrize(
    ("now", "expected"),
    [
        (datetime(2027, 1, 18, 7, 59), False),  # 月曜・開店の1分前
        (datetime(2027, 1, 18, 8, 0), True),  # 月曜・開店ちょうど
        (datetime(2027, 1, 18, 19, 59), True),  # 月曜・閉店の1分前
        (datetime(2027, 1, 18, 20, 0), False),  # 月曜・閉店ちょうど
        (datetime(2027, 1, 19, 12, 0), False),  # 火曜（定休日）の昼
    ],
)
def test_is_open(now, expected):
    assert is_open(now) is expected


@pytest.mark.parametrize(
    ("now", "expected"),
    [
        (datetime(2027, 1, 18, 12, 0), datetime(2027, 1, 18, 12, 0)),  # 営業中ならそのまま
        (datetime(2027, 1, 18, 6, 0), datetime(2027, 1, 18, 8, 0)),  # 開店前なら今日の8時
        (datetime(2027, 1, 18, 21, 0), datetime(2027, 1, 20, 8, 0)),  # 月曜の夜→火曜は定休→水曜
        (datetime(2027, 1, 19, 7, 0), datetime(2027, 1, 20, 8, 0)),  # 火曜の朝→水曜
    ],
)
def test_next_open(now, expected):
    assert next_open(now) == expected


def fixed_clock(dt):
    """いつ呼んでも dt を返す時計を作る。"""
    return lambda: dt


@pytest.fixture
def monday_night():
    """月曜日の21時（閉店後。次の日の火曜日は定休日）。"""
    return datetime(2027, 1, 18, 21, 0)


def test_status_message_営業中():
    assert status_message(fixed_clock(datetime(2027, 1, 18, 10, 0))) == "営業中です（20:00まで）"


def test_status_message_準備中(monday_night):
    message = status_message(fixed_clock(monday_night))
    assert message == "準備中です（次の開店：1月20日 08:00）"
