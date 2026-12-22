"""クーポンの割引（PR #57：クーポン機能を追加）。"""

import os
from datetime import date


def is_valid(coupon, today: date) -> bool:
    """クーポンが今日使えるなら True。有効期限（expires）の日まで使える。"""
    return today <= coupon["expires"]


def apply(amount: int, coupon, today: date) -> int:
    """使えるクーポンなら、amount を percent % 割り引いた金額を返す。使えなければ amount のまま。"""
    if not is_valid(coupon, today):
        return amount
    return amount - amount * coupon["percent"] // 100


def api_headers() -> dict:
    """クーポンのサービスに送るヘッダーを返す。キーは環境変数 COUPON_API_KEY から読む。"""
    return {"Authorization": f"Bearer {os.environ['COUPON_API_KEY']}"}
