"""discount.py のテスト（PR #57）。"""

from datetime import date

from discount import apply

COUPON = {"percent": 10, "expires": date(2027, 2, 28)}


def test_割引される():
    assert apply(1000, COUPON, date(2027, 2, 1)) == 900
