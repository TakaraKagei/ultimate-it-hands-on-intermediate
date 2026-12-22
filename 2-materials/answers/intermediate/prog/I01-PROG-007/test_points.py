"""points.py のテスト（実行：python -m pytest test_points.py）。"""

from datetime import date

import pytest

from points import PointCard

DAY = date(2027, 3, 10)


def card_with(points, birth_month=6, today=DAY):
    """points ポイントを持ったカードを作る（誕生月でない6月生まれ。100円で1ポイント）。"""
    card = PointCard(birth_month=birth_month)
    card.earn(points * 100, today)
    return card


@pytest.mark.parametrize(("amount", "expected"), [(99, 0), (100, 1), (199, 1), (1050, 10)])
def test_100円ごとに1ポイント(amount, expected):
    assert PointCard(birth_month=1).earn(amount, DAY) == expected


def test_誕生月は2倍():
    assert PointCard(birth_month=3).earn(1050, DAY) == 20


def test_ポイントを使うと支払いが減る():
    card = card_with(50)
    assert card.use(30, 500, DAY) == 470
    assert card.balance(DAY) == 20


def test_残高より多くは使えない():
    with pytest.raises(ValueError):
        card_with(10).use(11, 500, DAY)


def test_会計より多くは使えない():
    with pytest.raises(ValueError):
        card_with(50).use(40, 30, DAY)


def test_365日ちょうどは使える_366日目は消える():
    card = card_with(10, today=date(2027, 1, 1))
    assert card.balance(date(2028, 1, 1)) == 10  # 365日後
    assert card.balance(date(2028, 1, 2)) == 0  # 366日後


def test_マイナスはエラー():
    with pytest.raises(ValueError):
        PointCard(birth_month=1).earn(-100, DAY)
