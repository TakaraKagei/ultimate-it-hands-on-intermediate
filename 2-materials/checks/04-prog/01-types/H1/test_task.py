"""I01-PROG-001-H1 のチェック内容。"""

from decimal import Decimal

from helpers import load


def test_1_小計をDecimalで計算する():
    m = load("money")
    result = m.subtotal([("480", 2), ("450", 1)])
    assert isinstance(result, Decimal), f"subtotal は Decimal を返すはずですが、{type(result).__name__} が返りました"
    assert result == Decimal("1410"), f"480円×2 と 450円×1 の小計は 1410 のはずですが、{result} でした"
    assert m.subtotal([]) == 0, "注文がないときの小計は 0 のはずです"


def test_2_割引で1円もずれない():
    m = load("money")
    got = m.apply_discount(90, "0.3")
    assert got == 63, f"apply_discount(90, \"0.3\") は 63 のはずですが、{got!r} でした。float で計算していないか確かめよう"
    assert isinstance(got, int), "apply_discount は int を返すはずです"
    assert m.apply_discount(100, "0.15") == 85, "apply_discount(100, \"0.15\") は 85 のはずです"
    assert m.apply_discount(999, "0.1") == 899, "apply_discount(999, \"0.1\") は 899（899.1 の切り捨て）のはずです"


def test_3_割り勘の合計が元の金額と同じ():
    m = load("money")
    got = m.split_bill(1000, 3)
    assert got == [334, 333, 333], f"split_bill(1000, 3) は [334, 333, 333] のはずですが、{got!r} でした"
    assert sum(m.split_bill(1001, 4)) == 1001, "割り勘の合計は、元の金額と同じになるはずです"
    assert m.split_bill(900, 3) == [300, 300, 300], "割り切れるときは、全員同じ金額のはずです"


def test_4_人数が0ならエラー():
    m = load("money")
    try:
        m.split_bill(1000, 0)
    except ValueError:
        return
    raise AssertionError("split_bill(1000, 0) は ValueError を起こすはずです")
