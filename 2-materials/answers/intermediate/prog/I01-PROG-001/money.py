"""お会計の金額を、1円もずれずに計算する関数。"""

from decimal import ROUND_DOWN, Decimal


def subtotal(items):
    """items（[(価格の文字列, 個数), ...]）の小計を Decimal で返す。"""
    # ヒント：Decimal("480") のように、文字列から Decimal を作る
    total = Decimal("0")
    for price, quantity in items:
        total += Decimal(price) * quantity
    return total


def apply_discount(amount, rate):
    """amount 円を rate（"0.3" のような文字列）だけ割り引き、1円未満を切り捨てた int を返す。"""
    # ヒント：float を使わずに Decimal で計算し、quantize(Decimal("1"), rounding=ROUND_DOWN) で切り捨てる
    discounted = Decimal(amount) * (1 - Decimal(rate))
    return int(discounted.quantize(Decimal("1"), rounding=ROUND_DOWN))


def split_bill(total, people):
    """total 円を people 人で割り勘した金額のリストを返す。

    合計は必ず total と同じにする。割り切れない分は、前の人から1円ずつ多く払う。
    people が1未満なら ValueError を起こす。
    """
    # ヒント：divmod(total, people) で、商と余りを一度に求められる
    if people < 1:
        raise ValueError("人数は1人以上にしてください")
    base, rest = divmod(total, people)
    return [base + 1 if i < rest else base for i in range(people)]
