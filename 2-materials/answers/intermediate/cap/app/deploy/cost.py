"""クラウドの費用を見積もり、予算の知らせを決める。

値段（pricing）は {"items": {項目: {"unit_price": 単価, "free": 無料の量}}} の形。
使う量（usage）は {項目: 量} の形。
"""

import math

THRESHOLDS = (0.5, 0.9, 1.0)


def line_cost(unit_price, used, free=0):
    """無料の量を引いてから、単価をかける。"""
    return max(0, used - free) * unit_price


def estimate(pricing, usage):
    """項目ごとの費用と、合計（円・切り上げ）を返す。値段の分からない項目があればエラー。"""
    items = pricing["items"]
    unknown = [name for name in usage if name not in items]
    if unknown:
        raise ValueError(f"値段が分からない項目があります：{', '.join(unknown)}")
    costs = {}
    for name, price in items.items():
        costs[name] = line_cost(price["unit_price"], usage.get(name, 0), price.get("free", 0))
    return {"items": costs, "total": math.ceil(sum(costs.values()))}


def alerts(amount, budget, thresholds=THRESHOLDS):
    """予算の何％を超えたか（知らせを出す線）を、小さい順のリスト（例：[50, 90]）で返す。"""
    return [round(t * 100) for t in thresholds if amount >= budget * t]


def forecast(spent, day, days_in_month):
    """ここまでの使い方が続いたときの、月末の見込み（円・切り上げ）。"""
    if not 1 <= day <= days_in_month:
        raise ValueError("day は 1 から days_in_month までにしよう")
    return math.ceil(spent / day * days_in_month)
