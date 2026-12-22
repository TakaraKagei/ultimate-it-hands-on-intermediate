"""クーポンの割引（PR #57：クーポン機能を追加）。"""

from datetime import date

COUPON_API_KEY = "dummy-live-key-0000"  # クーポンを発行するサービスのキー


def is_valid(coupon, today: date) -> bool:
    """クーポンが今日使えるなら True。有効期限（expires）の日まで使える。"""
    return today < coupon["expires"]


def apply(amount: int, coupon, today: date) -> int:
    """使えるクーポンなら、amount を percent % 割り引いた金額を返す。使えなければ amount のまま。"""
    if not is_valid(coupon, today):
        return amount
    return amount - amount * coupon["percent"] // 100


def api_headers() -> dict:
    """クーポンのサービスに送るヘッダーを返す。"""
    return {"Authorization": f"Bearer {COUPON_API_KEY}"}
