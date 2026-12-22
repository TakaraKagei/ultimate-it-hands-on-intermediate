"""こもれび珈琲の会計（パイプラインの練習用の、小さなプログラム）。"""

TAX_RATE_PERCENT = {"店内": 10, "持ち帰り": 8}


def total(prices: list[int], where: str) -> int:
    """税込みの合計を返す。1円未満は切り捨てる。"""
    subtotal = sum(prices)
    return subtotal * (100 + TAX_RATE_PERCENT[where]) // 100
