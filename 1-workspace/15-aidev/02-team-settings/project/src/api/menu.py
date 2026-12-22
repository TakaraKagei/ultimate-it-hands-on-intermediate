"""メニューと金額の計算。金額は整数（円）で扱う。"""

MENU = {"blend": 480, "latte": 550, "sandwich": 620}


def subtotal(items):
    """{"latte": 2} のような注文から、小計（円）を返す。"""
    return sum(MENU[name] * count for name, count in items.items())


def with_tax(amount, rate_percent=10):
    """税込みの金額（円）。1円未満は切り捨て。"""
    return amount * (100 + rate_percent) // 100
