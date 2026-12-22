"""注文の読み込みと集計。"""

import csv
from pathlib import Path

from cafe.menu import price_of

DATA = Path(__file__).resolve().parent.parent / "data" / "orders.csv"


def read_orders(path=DATA):
    """注文のCSVを読み、{"table": int, "item": str, "quantity": int} のリストを返す。"""
    with open(path, encoding="utf-8", newline="") as f:
        return [
            {"table": int(row["table"]), "item": row["item"], "quantity": int(row["quantity"])}
            for row in csv.DictReader(f)
        ]


def order_amount(order):
    """1つの注文の金額（価格 × 個数）を返す。"""
    return price_of(order["item"]) * order["quantity"]


def totals_by_table(orders):
    """テーブル番号ごとの合計金額を辞書で返す。"""
    totals = {}
    for order in orders:
        totals[order["table"]] = totals.get(order["table"], 0) + order_amount(order)
    return totals
