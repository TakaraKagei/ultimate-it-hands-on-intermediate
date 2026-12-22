"""discount.py のテスト（PR #57）。"""

from datetime import date

from discount import api_headers, apply

COUPON = {"percent": 10, "expires": date(2027, 2, 28)}


def test_割引される():
    assert apply(1000, COUPON, date(2027, 2, 1)) == 900


def test_有効期限の当日は使える():
    assert apply(1000, COUPON, date(2027, 2, 28)) == 900


def test_有効期限の翌日は使えない():
    assert apply(1000, COUPON, date(2027, 3, 1)) == 1000


def test_キーは環境変数から読む(monkeypatch):
    monkeypatch.setenv("COUPON_API_KEY", "test-key")
    assert api_headers() == {"Authorization": "Bearer test-key"}
